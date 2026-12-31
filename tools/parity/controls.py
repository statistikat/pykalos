"""Compare dated external regressors and fit controls with controls.R output."""
import argparse
import json
import math
from pathlib import Path

import pykalos
from compare import check, pick


SOLVERS = {"tramoseats": pykalos.native_tramoseats_fit,
           "x13_estimated": pykalos.native_x13_estimated_fit,
           "x13_automatic": pykalos.native_x13_fit_automatic}


def compare_case(name, case, *, exact_effects=False):
    method = case["method"]
    fit = SOLVERS[method](**case["args"])
    if fit["status"] != case["exact"]["status"]:
        raise ValueError(f"{name} returned {fit['status']}")
    ext = fit["external_regression"]
    table = ext["table"]
    residuals = fit["residuals"]
    exact = {key: fit[key] for key in ("status", "effective_backcast", "effective_forecast",
                                      "likelihood", "series_forecast_stdev", "series_forecast_stdev_status")}
    exact["residuals"] = {key: residuals[key] for key in ("tsres", "ser", "lb", "doornikhansen")}
    period = "start_period" if method == "x13_automatic" else "start_month"
    exact["residual_start"] = [residuals["start_year"], residuals[period]]
    exact["diagnostics"] = {k: fit["diagnostics"][k] for k in case["exact"]["diagnostics"]}
    exact["regression_covariance"] = fit["regression_covariance"]
    exact["external"] = {k: [r[k] for r in table] for k in ("name", "type", "value", "stde", "t")}
    exact["external"].update({k: ext[k] for k in ("df", "log", "effects", "covariance")})
    effects = {"adjusted_input": ext["adjusted_input"]}
    inference = {"pvalue": [r["pvalue"] for r in table], "joint": ext["joint"]}
    if fit["diagnostics"].get("td_regression") != ext["joint"]:
        raise ValueError(f"{name} lost the trading-day regression diagnostic")
    if method == "tramoseats":
        exact["model"] = {k: fit["model"][k] for k in case["exact"]["model"]}
        exact["initial"] = pick(fit, "@initial")
        exact["final"] = pick(fit, "@final")
        effects["merged"] = pick(fit, "@merged")
        for key in ("finalSA", "finalTrend", "finalIrregular", "finalSeasonal",
                    "calendar_effect", "calendar_effect_forecast"):
            effects[key] = fit[key]
    else:
        exact["model"] = {k: fit[k] for k in ("p", "d", "q", "bp", "bd", "bq", "log", "mean")}
        exact["model"]["coefficients"] = pick(fit, "@x13_coefficients")
        for key in ("preadjustment", "finals", "finalSA", "finalTrend", "finalIrregular"):
            exact[key] = fit[key]

    # R may use a different BLAS for its own matrix products. Its tail
    # probabilities can be tiny, so an absolute tolerance alone is unsafe.
    matched = check(case["exact"], exact, name, exact=True)
    restored = check(case["effects"], effects, name, exact=exact_effects)
    close = check(case["inference"], inference, name)
    expected = case["inference"]["pvalue"].copy()
    actual = inference["pvalue"].copy()
    if inference["joint"]:
        expected.append(case["inference"]["joint"]["pvalue"])
        actual.append(inference["joint"]["pvalue"])
    for a, b in zip(expected, actual, strict=True):
        if a is not None and not math.isclose(a, b, rel_tol=1e-10):
            raise ValueError(f"{name} p-value differs: R={a!r} Python={b!r}")
    return (matched + restored, close) if exact_effects else (matched, close + restored)


def main(path, *, exact_effects=False):
    reference = json.loads(Path(path).read_text())
    if reference["core"]["commit"] != pykalos.core_version()["commit"]:
        raise ValueError("The reference and Python build must use the same Kalos revision")
    cases = reference["cases"]
    required = {f"{method}_{freq}_{scenario}" for method in SOLVERS for freq in (4, 12)
                for scenario in ("retain", "select", "drop", "mixed", "span")}
    if cases.keys() != required:
        raise ValueError(f"Unexpected comparison cases {cases.keys() ^ required}")
    total_exact = total_close = 0
    for name, case in cases.items():
        exact, close = compare_case(name, case, exact_effects=exact_effects)
        total_exact += exact
        total_close += close
        print(f"{name}: {exact} exact, {close} within tolerance")
    print(f"{len(cases)} fits, {total_exact} exact, {total_close} within 1e-10 relative or absolute")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--exact-effects", action="store_true", help="Require exact host-side component restoration")
    main(**vars(parser.parse_args()))
