"""Compare all locked-model outputs with fresh rkalos references on the same provider."""
import argparse
import json
from pathlib import Path

import pykalos
from compare import check


def main(path, *, fixed=False):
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
    if fixed:
        required.update(f"fixed_{route}_{restriction}_{release}"
                        for route in ("estimated", "automatic")
                        for restriction in ("both", "first") for release in ("replay", "extend"))
        required.update(f"window_{route}_{span}_{release}"
                        for route in ("estimated", "automatic")
                        for span in ("early", "late") for release in ("replay", "extend"))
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
        control = args.get("control", {})
        for outlier in control.get("outliers", []):
            outlier["position"] -= 1
        if "estimation" in control:
            control["estimation"][0] -= 1
        if "fixed_coefficients" in control:
            values = control["fixed_coefficients"]
            control["fixed_coefficients"] = [None if v == "NA" else v for v in values]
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
        if name.startswith("window_"):
            span = [0, 120] if "_early_" in name else [48, 132]
            if snapshot.get("estimation") != span:
                raise ValueError(f"{name} lost the estimation window")
        if name.startswith("fixed_") or name.startswith("window_") and "_late_" in name:
            requested = [-.5, -.5 if "_both_" in name else None]
            if snapshot.get("fixed_coefficients") != requested:
                raise ValueError(f"{name} lost the coefficient restrictions")
            for key, value in zip(("ma", "sma"), requested):
                if value is not None and refresh["arima"][key] != [value]:
                    raise ValueError(f"{name} changed the fixed {key} coefficient")
        if expected["regression"] == []:
            expected["regression"] = {}
        matched = check(expected, refresh, name, exact=True)
        total += matched
        print(f"{name}: {matched} matched values")
    print(f"{len(cases)} refresh cases, {total} exact values")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--fixed", action="store_true", help="Require fixed coefficients and estimation windows")
    main(**vars(parser.parse_args()))
