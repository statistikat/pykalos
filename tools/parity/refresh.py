"""Compare all locked-model outputs with fresh rkalos references on the same provider."""
import json
import sys
from pathlib import Path

import pykalos
from compare import check


def main(path):
    reference = json.loads(Path(path).read_text())
    if reference["core"]["commit"] != pykalos.core_version()["commit"]:
        raise ValueError("The reference and Python build must use the same Kalos revision")
    cases = reference["cases"]
    required = {"monthly_replay", "monthly_extend", "monthly_revise", "quarterly_extend",
                "quarterly_revise", "calendar", "calendar_extend", "drift", "quarterly_tc",
                "pseudo", "log_additive", "monthly_outliers", "quarterly_outliers", "sigma",
                "exclude", "nonseasonal"}
    overrides = {f"tc_{label}_{route}_{rate}_{release}": rate / 10
                 for label in ("monthly", "quarterly") for route in ("estimated", "automatic")
                 for rate in (5, 9) for release in ("replay", "revise", "extend")}
    required.update(overrides)
    if cases.keys() != required:
        raise ValueError(f"Unexpected refresh cases {cases.keys() ^ required}")
    total = 0
    for name, case in cases.items():
        expected = case["expected"]
        domain = expected["domain"]
        args = case["args"]
        frequency = domain["frequency"]
        # R controls refer to observations starting at 1. Python positions,
        # including the positions returned in the snapshot, start at 0.
        for outlier in args.get("control", {}).get("outliers", []):
            outlier["position"] -= 1
        if "template" in args:
            fit = pykalos.native_x13_estimated_fit(case["previous"], frequency=frequency,
                start_year=domain["start_year"], start_month=domain["start_period"], **args)
        else:
            fit = pykalos.native_x13_fit_automatic(case["previous"], frequency=frequency,
                first_year=domain["start_year"], start_period=domain["start_period"], **args)
        snapshot = pykalos.native_x13_structure(fit)
        if name in overrides:
            if args["control"]["tcrate"] != overrides[name] or snapshot["tcrate"] != overrides[name]:
                raise ValueError(f"{name} lost the explicit TC rate")
            if (2, 39) not in zip(snapshot["types"], snapshot["positions"], strict=True):
                raise ValueError(f"{name} lost the TC at zero-based position 39")
        refresh = pykalos.native_x13_refresh(case["series"], fit)
        if refresh["structure"] != snapshot:
            raise ValueError(f"{name} changed the selected structure")
        if expected["regression"] == []:
            expected["regression"] = {}
        matched = check(expected, refresh, name, exact=True)
        total += matched
        print(f"{name}: {matched} matched values")
    print(f"{len(cases)} refresh cases, {total} exact values")


if __name__ == "__main__":
    main(sys.argv[1])
