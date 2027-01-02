"""Compare the installed Python wheel to reference.R output. Run with the JSON path."""
import argparse
import json
import math
from pathlib import Path
import sys

import pykalos as p


TRACE_FIELDS = ("iteration", "evaluations", "value", "gradient_norm", "gradient_error", "step_norm",
                "function_change", "step_length", "gradient_bound")
TRACE_DERIVATIVE_COLUMNS = tuple(f"[{i}]" for i, field in enumerate(TRACE_FIELDS)
                                 if field in {"gradient_norm", "gradient_error", "gradient_bound"})

# Central differences amplify provider rounding. In the AirPassengers parity
# case, optimizer gradient diagnostics moved by up to 3.04e-9 and information
# gradients by 3.42e-10. Hessian and propagated covariance entries moved by
# up to 3.34e-8 relative. These bounds apply only to those fields.
CROSS_PROVIDER_RELATIVE_FIELDS = {
    "arma_information.covariance", "arma_information.hessian",
    "info_df.covariance", "info_df.hessian", "joint.joint_covariance",
    "forecasts_delta.original_moments.covariance",
    "interpolation_delta.original_moments.covariance",
}


def cross_provider_comparison(r_info, py_info):
    if r_info.get("provider") != "R-configured BLAS/LAPACK" or py_info.get("provider") != "OpenBLAS":
        return False
    # R can route its Fortran interface to OpenBLAS too. Require evidence
    # that at least one of its numerical libraries differs from OpenBLAS.
    lapack = r_info.get("LAPACK")
    libraries = (r_info.get("BLAS"), lapack.get("library") if isinstance(lapack, dict) else None)
    for library in libraries:
        if isinstance(library, str):
            path = library.lower().replace("\\", "/")
            name = path.rsplit("/", 1)[-1]
            if "accelerate.framework/" in path or name.startswith(("librblas.", "librlapack.", "rblas.", "rlapack.")):
                return True
    return False


def tolerances(path, cross_provider):
    relative, absolute = 1e-10, 1e-10
    if not cross_provider:
        return relative, absolute
    field = path.partition("[")[0]
    if field in {"arma_optimize.gradient", "arma_optimize.gradient_error"} or (
        field == "arma_optimize.trace" and path.count("[") == 2 and path.endswith(TRACE_DERIVATIVE_COLUMNS)
    ):
        absolute = 5e-9
    elif field in {"arma_information.gradient", "info_df.gradient"}:
        absolute = 5e-10
    elif field in CROSS_PROVIDER_RELATIVE_FIELDS:
        relative = 5e-8
    return relative, absolute


def evaluate(a, modules, *, gas=None):
    results = {}

    def run(name, *args, **kwargs):
        results[name] = getattr(p, name)(*args, **kwargs)
        return results[name]

    date = dict(start_year=1949, start_month=1)
    x = a.copy()
    x[10] = x[59] = None
    model = dict(start=(1949, 1), transformation="log")
    run("capabilities")
    run("core_version")
    run("prepare_inputs", x, **model)
    run("fixed_likelihood", x, ma=[-.35], d=1, **model)
    run("regression_likelihood", x, ma=[-.35], include_mean=True, **model)
    params = run("arma_parameter_map", ma=[None], initial={"ma": [.2]})
    run("arma_decode", params)
    run("arma_identification", params, 12)
    obj = run("arma_objective_setup", x, ma=[None], include_drift=True, d=1,
              forecast_horizon=4, backcast_horizon=2, **model)
    run("arma_objective", obj)
    z = run("arma_optimize", obj)["coordinates"]
    for name in ("arma_information", "regression_information", "arma_residuals",
                 "interpolation_information", "arma_forecasts"):
        run(name, obj, z)
    run("prediction_moments", [.2, .4], [[.1, .02], [.02, .3]], "log")
    run("x11_filter_spec", "trend", 12)
    run("x11_musgrave_spec", 12, 13, 3, 3.5)
    run("x11_seasonal_spec", "s3x3", 12, 1)
    run("x11_filter", x, "trend", endpoints="mean")
    run("x11_seasonal_process", a, "s3x3")
    run("x11_trend_policy", 12, ic_ratio=2.7)
    run("x11_trend_select", a)
    plan = run("x11_seasonal_plan", 12, "msr", "d_final")
    run("x11_msr_table", a, [v / 10 for v in a])
    run("x11_msr_policy", 3.8)
    run("x11_msr_pilot", a)
    selection = run("x11_msr_select", a)
    run("x11_msr_resolve", plan, selection)
    run("x11_seasonal_normalize", a, "s3x3", extend=2)
    run("x11_initial_additive", a, "s3x3")
    run("tramo_critical_value", len(a))
    run("tramo_seasonality", a)
    run("tramo_transform_decision", a, -.95, 1e-7)
    run("tramo_prepare_model", x, "TR3", **date)
    run("tramo_differencing_decision", a)
    run("monthly_adjusted_seasonality", a, 1)
    run("native_residual_trading_days_tests", a, [v / 10 for v in a], 1949, 1)
    airline = dict(d=1, bd=1, theta=[-.5], btheta=[-.4], **date)
    run("seats_extract_wk", a, 2, **airline)
    run("seats_from_tramo", a, 240, 131, 2, **airline)
    run("native_tramoseats_fit", a, template="RSA5", forecast=4, **date)
    run("native_tramo_preprocess", a, "TRfull", **date)
    run("native_x13_fit", a, seasonal=["s3x3"] * 12, trend_length=13, start_year=1949)
    run("native_x13_estimated_fit", a, template="RSA2c", **date)
    run("native_x13_fit_automatic", a, **modules, first_year=1949, start_period=1, frequency=12, forecast=4)
    variants = {
        "pseudo_level": p.native_x13_fit(a, seasonal=["s3x3"] * 12, trend_length=13,
            start_year=1949, mode="pseudo_additive", log=False),
        "forecasts_delta": p.arma_forecasts(obj, z, method="delta_profile_ml"),
        "interpolation_delta": p.interpolation_information(obj, z, method="delta_profile_ml"),
        "automatic_td": p.native_x13_fit_automatic(a, **modules, first_year=1949, start_period=1,
            frequency=12, forecast=4, trading_days=True, td_clustering=8, easter=True),
        "no_gaps": p.interpolation_information(p.arma_objective_setup(a, ma=[-.35])),
        "no_forecasts": p.arma_forecasts(obj, z, forecast_horizon=0, backcast_horizon=0),
        "legacy": p.arma_residuals(obj, z, reporting="legacy"),
        "joint": p.regression_information(obj, z, method="joint_profile_ml"),
        "residual_df": p.arma_residuals(obj, z, scale="residual_df"),
        "info_df": p.arma_information(obj, z, method="conditional_residual_df"),
        "henderson": p.x11_filter(a, "henderson", length=13, endpoints="musgrave", ic_ratio=3.5),
        "seasonal_endpoint": p.x11_filter(a, "s3x3", endpoints="seasonal"),
        "trend_relative": p.x11_trend_select(a, mode="pseudo_additive", backcasts=2, forecasts=4),
    }
    regressors = [dict(name=name, start=(1949, 1), values=[i % mod for i in range(1, len(a)+1)])
                  for name, mod in (("mod_seven", 7), ("mod_five", 5))]
    variants["regressors"] = p.regression_likelihood(x, regressors=regressors, ma=[-.35], variance=2,
        estimation_start=(1950, 2), estimation_end=(1959, 9), **model)
    q = [sum(a[i:i+3]) for i in range(15, len(a), 3)]
    for preset in ("RSA0", "RSA1", "RSA2", "RSA3", "RSA4", "RSA5", "RSAfull"):
        variants["seats_" + preset] = p.tramoseats_fit(q, template=preset, forecast=4,
                                                       frequency=4, start_year=1950, start_month=2)
    for preset in ("RSA0", "RSA1", "RSA2c"):
        variants["x13_" + preset] = p.x13_estimated(q, template=preset, frequency=4, start_year=1950, start_month=2)
    if gas is not None:
        quarterly_tramo = {
            "complete": q, "minimum": q[:22],
            "gaps": [math.nan if i in (6, 11) else v for i, v in enumerate(q)],
            "outlier": q[:15] + [3 * q[15]] + q[16:],
        }
        for case, values in quarterly_tramo.items():
            for preset in ("TR1", "TR3", "TRfull"):
                variants[f"tramo_{case}_{preset}"] = p.native_tramo_preprocess(
                    values, preset, frequency=4, start_year=1950, start_month=2)
        quarterly_gaps = q.copy()
        quarterly_gaps[0] = quarterly_gaps[-1] = None
        quarterly_gaps[6] = math.nan
        variants["prepare_quarterly"] = p.tramo_prepare_model(
            quarterly_gaps, "TR1", frequency=4, start_year=1950, start_month=2)
        variants["filter_quarterly"] = p.x11_filter(quarterly_gaps, "trend", frequency=4)
        variants["td_quarterly"] = p.native_residual_trading_days_tests(
            q, [v / 10 for v in q], 1950, 4, frequency=4)
        variants["fixed_quarterly"] = p.native_x13_fit(
            q, seasonal=["s3x3"] * 4, trend_length=5, frequency=4, start_year=1950, start_period=2)
        variants["automatic_quarterly"] = p.native_x13_fit_automatic(
            q, **modules, first_year=1950, start_period=2, frequency=4, backcast=3, forecast=2)
        estimated = results["native_x13_estimated_fit"]
        run("seasonal_spectral_peaks", estimated["residuals"]["tsres"])
        run("fitted_arma_information", estimated)
        quarterly = p.x13_estimated(gas, template="RSA0", frequency=4, start_year=1960, start_month=1)
        variants["peaks_quarterly"] = p.seasonal_spectral_peaks(quarterly["residuals"]["tsres"], frequency=4)
        variants["arma_tramo"] = p.fitted_arma_information(results["native_tramo_preprocess"])
        variants["arma_seats"] = p.fitted_arma_information(results["native_tramoseats_fit"])
        variants["arma_automatic"] = p.fitted_arma_information(results["native_x13_fit_automatic"])
        variants["arma_tr0"] = p.fitted_arma_information(variants["seats_RSA0"])
        variants["arma_quarterly"] = p.fitted_arma_information(variants["x13_RSA0"])
        variants["seats_kalman"] = p.seats_extract_wk(a, 2, method="kalman_smoother", **airline)
        variants["seats_variance"] = p.seats_extract_wk(a, 0, **airline)
        variants["seats_variance_quarterly"] = p.seats_extract_wk(
            q, 0, d=1, bd=1, theta=[-.5], btheta=[-.4], log=True, method="kalman_smoother",
            frequency=4, start_year=1950, start_month=2)
        gaps = a.copy()
        for i in (12, 15, 18, 19, 29):
            gaps[i] = math.nan
        variants["gaps_stock"] = p.x13_estimated(gaps, template="RSA0", **date)
        variants["gaps_auto"] = p.native_x13_fit_automatic(gaps, **modules,
            first_year=1949, start_period=1, frequency=12, forecast=4)
        variants["seats_gaps"] = p.tramoseats_fit(gaps, template="RSA0", forecast=4, **date)
        variants["gaps_tramo"] = p.native_tramo_preprocess(gaps, "TR1", **date)
        spike = a.copy()
        spike[80] += 300
        span = dict(modules, outliers=dict(modules["outliers"], used=True, types=["AO"], span=(10, 80)))
        variants["limited_span"] = p.native_x13_fit_automatic(spike, **span,
            first_year=1949, start_period=1, frequency=12, forecast=4)
    return results, variants


# A bare field names the same output in both bindings. R=Python explicitly
# maps different layouts. Each comparison consumes the complete vector/matrix.
FIELDS = {
    "capabilities": "fit tramo_seats_fit.templates estimated_x13_fit.templates=estimated_x13.templates automatic_fit.monthly_only=automatic.monthly_only",
    "core_version": "version commit blas_integer_bits",
    "prepare_inputs": "original missing transformed=@transformed log_jacobian=log_jacobian_terms",
    "fixed_likelihood": "likelihood.adjusted_fixed=adjusted_fixed likelihood.adjusted_profiled=adjusted_profiled likelihood.profiled_variance=profiled_variance traces.predictions=predictions traces.innovations=innovations traces.finite_variances=finite_variances traces.diffuse_variances=diffuse_variances",
    "regression_likelihood": "likelihood.adjusted_fixed=adjusted_fixed likelihood.adjusted_profiled=adjusted_profiled regression.coefficients=coefficients regression_kernel.whitened_residuals=whitened_residuals",
    "arma_parameter_map": "initial_coordinates reflection_margin initial.ma=initial.1",
    "arma_decode": "coefficients reflections failed_order",
    "arma_identification": "rank free_parameters singular_values minimum_reflection_slack numerator_jacobian",
    "arma_objective_setup": "period=frequency d seasonal_d mean rank_tolerance adjustment.log_jacobian=log_jacobian parameters.initial_coordinates=initial_coordinates prepared.inputs.transformed=@transformed",
    "arma_objective": "status value adjusted_log_likelihood likelihood.profiled_variance likelihood.profiled_log_likelihood",
    "arma_optimize": "coordinates working_coordinates gradient gradient_error difference_steps initial.value final.value iterations evaluations parameter_diagnostics.singular_values",
    "arma_information": "coefficients residual_df covariance_multiplier covariance=information.covariance gradient=information.gradient hessian=information.hessian",
    "regression_information": "coefficients covariance residual_df residual_variance effective_count",
    "arma_residuals": "scale_variance=variance residual_df observed.unit_innovations observed.standardized_innovations complete.unit_residuals complete.scaled_residuals complete.interpolated",
    "interpolation_information": "original points_transformed=points covariance known_regression_covariance regression_covariance standard_errors original_moments.means original_moments.covariance",
    "arma_forecasts": "points_transformed.backcast=backcasts points_transformed.forecast=forecasts standard_errors.backcast=backcast_errors standard_errors.forecast=forecast_errors covariance original_moments.means original_moments.covariance",
    "prediction_moments": "means medians standard_errors covariance",
    "x11_filter_spec": "radius weights offsets",
    "x11_musgrave_spec": "weights offsets",
    "x11_seasonal_spec": "weights offsets",
    "x11_filter": "values=@transformed missing weights offsets",
    "x11_seasonal_process": "values phase_lengths",
    "x11_trend_policy": "pilot_length comparison_ic_ratio selected_length endpoint_ic_ratio",
    "x11_trend_select": "pilot_length selected_length pilot_count change_count raw_ic_ratio comparison_ic_ratio trend_mean_change irregular_mean_change",
    "x11_seasonal_plan": "frequency base_filters requested_filters resolved_filters requires_msr",
    "x11_msr_table": "global_msr phases.observations=observations phases.changes=changes phases.msr=ratios phases.seasonal_mean=seasonal.corrected_mean phases.irregular_mean=irregular.corrected_mean",
    "x11_msr_policy": "ratio band selected_filter",
    "x11_msr_pilot": "seasonal irregular",
    "x11_msr_select": "frequency first_period selected_filter estimation_count calendar_count final_count pilot.seasonal pilot.irregular table.global_msr",
    "x11_msr_resolve": "frequency base_filters resolved_filters msr_selection.table.global_msr",
    "x11_seasonal_normalize": "values normalization",
    "x11_initial_additive": "tables drop first_period",
    "tramo_critical_value": ".",
    "tramo_seasonality": "to_int qs friedman differenced",
    "tramo_transform_decision": "log_ll level_ll log_correction choosing_log log_transform",
    "tramo_prepare_model": "interpolated orders=@orders missing=@one_based_missing",
    "tramo_differencing_decision": "tmean orders=@orders decision mean",
    "monthly_adjusted_seasonality": "qs seasonal_f",
    "native_residual_trading_days_tests": ".",
    "seats_extract_wk": "status initial=@initial final=@final",
    "seats_from_tramo": "status effective_backcast effective_forecast initial=@initial final=@final merged=@merged",
    "native_tramo_preprocess": "model.phi model.theta model.bphi model.btheta likelihood residuals.tsres residuals.ser residuals.lb.value residuals.doornikhansen.value",
    "native_tramoseats_fit": "initial=@initial final=@final merged=@merged finalSA finalTrend finalIrregular finalSeasonal series_forecast_stdev calendar_effect calendar_effect_forecast likelihood residuals.tsres residuals.lb.value",
}
TD_FIELDS = " diagnostics.td.ftest.sa diagnostics.td.ftest.i"
SEATS_MODEL_FIELDS = " parameters_cut_off model_approximated noisy_model_used model_changed effective_model"
X13 = "status finalSA finalTrend finalIrregular preadjustment.tables=preadjustment finals.tables=finals results.d10 results.d11 results.d12 results.d13 results.c17 selection.b.tables=selection.b.tables selection.c.tables=selection.c.tables selection.d.tables=selection.d.tables"
for route in ("native_x13_fit", "native_x13_estimated_fit", "native_x13_fit_automatic"):
    FIELDS[route] = X13
    if route != "native_x13_fit":
        FIELDS[route] += " series_forecast_stdev x11_mstats irregular_forecast residuals.tsres residuals.ser residuals.lb.value model.log_likelihood=log_likelihood model.aicc=aicc"


def r_missing(value):
    return value in (None, "NA", "NaN")


def masked(reference, data, path, *, exact):
    if exact:
        # A NaN placeholder can hide a cleared flag after masking. Compare
        # boolean identity first, including unboxed length-one R vectors.
        source = reference if isinstance(reference, list) else [reference]
        for i, (value, missing) in enumerate(zip(source, data["missing"], strict=True)):
            expected = r_missing(value)
            if missing is not expected:
                raise ValueError(f"{path}.missing[{i}] R={expected!r} Python={missing!r}")
    return [None if missing else value for value, missing in zip(data["values"], data["missing"], strict=True)]


for key in ("initial_finite_covariance", "initial_diffuse_covariance", "final_finite_covariance",
            "final_diffuse_covariance", "final_state", "finite_count", "diffuse_count", "observed_count",
            "rank_before", "rank_after", "sum_squared_standardized"):
    FIELDS["fixed_likelihood"] += f" kernel.{key}={key}"
FIELDS["arma_optimize"] += " trace=@trace"
for route in ("native_x13_estimated_fit", "native_x13_fit_automatic"):
    FIELDS[route] += " model.coefficients=@x13_coefficients model.variables=@x13_variables"
    for key in ("p", "d", "q", "bp", "bd", "bq", "effective_observations"):
        FIELDS[route] += f" model.{key}={key}"
for route in ("native_tramo_preprocess", "native_tramoseats_fit"):
    FIELDS[route] += " model.outliers=@outliers model.orders=@model_orders model.calendar=@calendar"


def pick(data, path):
    if path == ".":
        return data
    if path == "@transformed":
        # Keep the original flags until check() can validate them in exact mode.
        return {"values": data["values"], "missing": data["missing"]}
    if path == "@orders":
        return [data["orders"][key] for key in ("p", "d", "q", "bp", "bd", "bq")]
    if path == "@one_based_missing":
        return [v + 1 for v in data["missing"]]
    if path == "@trace":
        return [[row[key] for key in TRACE_FIELDS] for row in data["trace"]]
    if path == "@x13_coefficients":
        return dict(zip(("ar", "ma", "sar", "sma"), data["coefficients"], strict=True))
    if path == "@x13_variables":
        rows = data["variables"]
        columns = {k: [r[k] for r in rows] for k in ("name", "regeffect", "coefficient")}
        columns.update(type_index=[r["type"] for r in rows], position=[r["position"] + 1 for r in rows],
                       type=[("AO", "LS", "TC", "SO")[r["type"]] for r in rows], columns=[r["column"] for r in rows])
        return columns
    if path == "@outliers":
        rows = [r for r in data["variables"] if "type" in r]
        columns = {k: [r[k] for r in rows] for k in ("name", "type", "coefficient")}
        return dict(columns, position=[r["position"] + 1 for r in rows])
    if path == "@calendar":
        cal = data["model"]["calendar"]
        return dict(cal, coefficients=list(cal["coefficients"].values()))
    if path == "@model_orders":
        return pick(data["model"], "@orders")
    if path.startswith("@"):
        rows = data[path[1:]]
        return {key: [row[key] for row in rows] for key in rows[0]}
    while path:
        if isinstance(data, dict) and path in data:
            return data[path]
        key, _, path = path.partition(".")
        data = data[int(key)] if key.isdigit() else data[key]
    return data


def check(a, b, path, *, cross_provider=False, exact=False):
    if isinstance(b, dict) and "values" in b and "missing" in b and not isinstance(a, dict):
        b = masked(a, b, path, exact=exact)
    if isinstance(a, dict):
        if not isinstance(b, dict) or not a.keys() <= b.keys() or any(b[k] != [] for k in b.keys() - a.keys()):
            raise ValueError(f"{path} fields differ: {a.keys()} vs {list(b) if isinstance(b, dict) else type(b)}")
        return sum(check(a[k], b[k], f"{path}.{k}", cross_provider=cross_provider, exact=exact) for k in a)
    if isinstance(b, (tuple, list)) and not isinstance(a, list):
        # jsonlite unboxes scalar R vectors, including length-one matrix rows.
        a = [a]
    if isinstance(a, list):
        if not isinstance(b, (list, tuple)) or len(a) != len(b):
            raise ValueError(f"{path} expected length {len(a)}, got {len(b) if hasattr(b, '__len__') else b}")
        return sum(check(x, y, f"{path}[{i}]", cross_provider=cross_provider, exact=exact)
                   for i, (x, y) in enumerate(zip(a, b)))
    if r_missing(a):
        equal = b is None or isinstance(b, float) and math.isnan(b)
    elif exact and (isinstance(a, bool) or isinstance(b, bool)):
        equal = a is b
    elif exact and a == b == 0:
        equal = math.copysign(1, a) == math.copysign(1, b)
    elif not exact and isinstance(a, (int, float)) and isinstance(b, float):
        relative, absolute = tolerances(path, cross_provider)
        equal = math.isclose(a, b, rel_tol=relative, abs_tol=absolute)
    else:
        equal = a == b
    if not equal:
        raise ValueError(f"{path} R={a!r} Python={b!r}")
    return 1


def seats_fields(reference, archived):
    if not archived:
        return " diagnostics.seats_wk"
    if "seats_wk" in reference.get("diagnostics", {}):
        raise ValueError("Archived mode is only for references predating SEATS WK diagnostics")
    return ""


def paired_fields(reference, archived):
    fields = FIELDS.copy()
    if archived:
        if ("seasonal_spectral_peaks" in reference or "fitted_arma_information" in reference or
                any("arma" in value.get("likelihood", {}) for value in reference.values() if isinstance(value, dict))):
            raise ValueError("Archived mode is only for references predating fitted ARMA information")
        fields["native_tramoseats_fit"] += " diagnostics.td.ftest.sa"
        return fields
    fields.update(seasonal_spectral_peaks=".", fitted_arma_information=".")
    fields["capabilities"] += " td_tests.frequencies td_tests.fields"
    fields["capabilities"] += (" tramo_preprocessing.frequencies tramo_preprocessing.quarterly_templates"
                               " tramo_preprocessing.minimum_observations tramo_preprocessing.quarterly_minimum_observations")
    for route in ("seats_extract_wk", "seats_from_tramo", "native_tramoseats_fit"):
        fields[route] += SEATS_MODEL_FIELDS
    for route in ("native_x13_fit", "native_x13_estimated_fit", "native_x13_fit_automatic", "native_tramoseats_fit"):
        fields[route] += TD_FIELDS
    fields["interpolation_information"] += " points_original"
    fields["native_tramoseats_fit"] += " series_forecast_domain"
    for route in ("native_tramo_preprocess", "native_tramoseats_fit"):
        fields[route] += " regression_covariance model.parameters model.mean_coefficient template"
    fields["native_tramo_preprocess"] += (" status model.log model.mean_correction residuals.start_year"
                                          " residuals.start_month residuals.lb.pvalue residuals.lb.df residuals.lb.lags"
                                          " residuals.doornikhansen.pvalue residuals.doornikhansen.df")
    for route in ("native_x13_estimated_fit", "native_x13_fit_automatic"):
        fields[route] += " regression_covariance likelihood series fitted"
    return fields


def verify_core_sources(r_lock, py_lock, r_revision, py_revision):
    """Allow different pins only when both locks identify the same engine."""
    def files(lock, revision, directory):
        if lock["commit"] != revision or lock["generated_files"] != ["include/kalos/revision.hpp"]:
            raise ValueError(f"{directory} lock does not match the installed core")
        snapshot, = [s for s in lock["snapshots"] if s["directory"] == directory]
        result = snapshot["files"].copy()
        del result["include/kalos/revision.hpp"]
        return result

    r_files = files(r_lock, r_revision, "src/kalos")
    py_files = files(py_lock, py_revision, "vendor/kalos")
    # The Python snapshot also ships the upstream project licenses.
    for license_name in ("LICENSE", "LICENSE.md"):
        if license_name not in r_files:
            py_files.pop(license_name, None)
    if (not r_files or r_files != py_files or
            any(r_lock[k] != py_lock[k] for k in ("repository", "version", "source_manifest_sha256"))):
        raise ValueError("The Kalos core sources differ between the two locks")
    return len(r_files)


def variant_fields(manifest, variants, archived):
    extra = {
        "pseudo_level": manifest["native_x13_fit"],
        "forecasts_delta": FIELDS["arma_forecasts"] + " conditional_covariance",
        "interpolation_delta": manifest["interpolation_information"] + " conditional_covariance",
        "automatic_td": manifest["native_x13_fit_automatic"],
        "no_gaps": "status original covariance",
        "no_forecasts": "status covariance",
        "legacy": "legacy.sum_squares legacy.scaled_residuals legacy.unit_residuals=legacy.residuals",
        "regressors": FIELDS["regression_likelihood"] + " effects.fitted=fitted_effect effects.residual_series=residual_series regression_kernel.whitened_response=whitened_response",
        "joint": "coefficients covariance conditional_ml_covariance cross_covariance joint_covariance",
        "residual_df": FIELDS["arma_residuals"], "info_df": FIELDS["arma_information"],
        "henderson": FIELDS["x11_filter"], "seasonal_endpoint": FIELDS["x11_filter"],
        "trend_relative": FIELDS["x11_trend_select"],
    }
    if not archived:
        extra["prepare_quarterly"] = manifest["tramo_prepare_model"]
        extra["filter_quarterly"] = manifest["x11_filter"]
        extra["td_quarterly"] = manifest["native_residual_trading_days_tests"]
        extra["fixed_quarterly"] = manifest["native_x13_fit"]
        extra["automatic_quarterly"] = manifest["native_x13_fit_automatic"]
        for case in ("peaks_quarterly", "arma_tramo", "arma_seats", "arma_automatic", "arma_tr0", "arma_quarterly"):
            extra[case] = "."
        extra["gaps_stock"] = manifest["native_x13_estimated_fit"]
        extra["gaps_auto"] = extra["limited_span"] = manifest["native_x13_fit_automatic"]
        extra["gaps_tramo"] = manifest["native_tramo_preprocess"].replace(" model.calendar=@calendar", "")
    for name in variants:
        if name.startswith("tramo_"):
            extra[name] = manifest["native_tramo_preprocess"] if name.endswith("_TRfull") else extra["gaps_tramo"]
        if name.startswith("x13_"):
            extra[name] = manifest["native_x13_estimated_fit"]
        if name in ("seats_kalman", "seats_variance", "seats_variance_quarterly"):
            extra[name] = manifest["seats_extract_wk"]
        elif name.startswith("seats_"):
            extra[name] = "initial=@initial final=@final merged=@merged finalSA finalTrend finalIrregular finalSeasonal series_forecast_stdev residuals.tsres residuals.lb.value"
            if not archived:
                extra[name] += TD_FIELDS + SEATS_MODEL_FIELDS
                extra[name] += " likelihood regression_covariance model.mean_coefficient series series_forecast_domain"
                extra[name] += " model.d model.bd" if name in ("seats_RSA0", "seats_gaps") else " model.parameters"
    return extra


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("--legacy-seats", action="store_true",
                        help="Replay archived R exports predating the SEATS WK diagnostics")
    parser.add_argument("--legacy-arma", action="store_true",
                        help="Replay paired builds predating fitted ARMA inference and spectral peaks")
    parser.add_argument("--exact", action="store_true", help="Require numerical equality without tolerances")
    parser.add_argument("--r-core-lock", type=Path,
                        help="Verify equivalent source hashes for different pins using rkalos/core.lock.json")
    args = parser.parse_args()
    with open(args.reference) as f:
        # jsonlite can spell a negative floating-point zero as the integer -0.
        data = json.load(f, parse_int=lambda x: -0.0 if x == "-0" else int(x))
    r = data["reference"]
    manifest = paired_fields(r, args.legacy_arma)
    py, variants = evaluate(data["series"], data["modules"], gas=None if args.legacy_arma else data["gas"])
    if set(r) != set(py) or set(r) != set(manifest):
        raise ValueError("The R exports, Python calls and comparison manifest must agree")
    if args.r_core_lock:
        r_pin, py_pin = r["core_version"]["commit"], py["core_version"]["commit"]
        python_lock = Path(__file__).resolve().parents[2] / "core.lock.json"
        count = verify_core_sources(json.loads(args.r_core_lock.read_text()), json.loads(python_lock.read_text()),
                                    r_pin, py_pin)
        print(f"Verified {count} Kalos source files for R {r_pin} and Python {py_pin}")
        if r_pin != py_pin:
            manifest["core_version"] = "version blas_integer_bits"
    cross_provider = cross_provider_comparison(r["core_version"], py["core_version"])
    failures = []
    extra = variant_fields(manifest, variants, args.legacy_arma)
    if not data["variants"].keys() == variants.keys() == extra.keys():
        raise ValueError("The R and Python variants and comparison manifest must agree")
    r.update(data["variants"])
    py.update(variants)
    for op, fields in (manifest | extra).items():
        if op.startswith("seats_") or op == "native_tramoseats_fit":
            fields += seats_fields(r[op], args.legacy_seats)
        n = 0
        for field in fields.split():
            left, _, right = field.partition("=")
            try:
                n += check(pick(r[op], left), pick(py[op], right or left), f"{op}.{left}",
                           cross_provider=cross_provider, exact=args.exact)
            except (ValueError, KeyError, TypeError) as exc:
                failures.append(f"{op}.{field}: {exc}")
        print(f"{op}: {n} matched values")
    if failures:
        sys.exit("\n".join(failures))


if __name__ == "__main__":
    main()
