"""SARIMA likelihood, inference and prediction on dated, owned observations."""
import math
from collections.abc import Mapping
from . import _kalos
from ._preparation import prepare_series, prepare_regression, _ordered
from ._validation import _finite_number, _finite_vector, _fixed_integer, _ordered_vector

_BLOCKS = ("ar", "ma", "seasonal_ar", "seasonal_ma")


def prepare_inputs(series, *, start=(1970, 1), frequency=12, transformation="none",
                   regressors=(), coefficients=(), estimation_start=None, estimation_end=None,
                   d=0, seasonal_d=0, mean=0., include_mean=False, include_drift=False,
                   forecast_horizon=0, backcast_horizon=0):
    """Align dated regressors, select the estimation span, and transform observed data.

    Dates are (year, one-based period). None or NaN marks a missing observation.
    Regressors and coefficient specifications follow prepare_regression().
    """
    data = list(_ordered(series, "series", "prepare_inputs"))
    prepared = prepare_regression(len(data), start=start, frequency=frequency, regressors=regressors,
        coefficients=coefficients, estimation_start=estimation_start, estimation_end=estimation_end,
        d=d, seasonal_d=seasonal_d, mean=mean, include_mean=include_mean, include_drift=include_drift,
        forecast=forecast_horizon, backcast=backcast_horizon)
    offset = prepared["source_offset"]
    window = data[offset:offset + prepared["observed"]["length"]]
    mask = [x is None or math.isnan(x) for x in window]
    transformed = prepare_series([0. if missing else x for x, missing in zip(window, mask)],
        missing=mask, transformation=transformation, degree=d + frequency * seasonal_d, source_offset=offset)
    transformed["adjustment_terms"] = transformed["log_jacobian_terms"]
    transformed["log_jacobian_terms"] = [math.nan if absent else term for absent, term in
                                         zip(mask, transformed.pop("transform_jacobian_terms"))]
    return dict(prepared, **transformed, original=window, transformation=transformation,
                frequency=frequency, d=d, seasonal_d=seasonal_d, mean=mean,
                forecast_horizon=forecast_horizon, backcast_horizon=backcast_horizon)


def arma_parameter_map(ar=(), ma=(), seasonal_ar=(), seasonal_ma=(), *, initial=None, reflection_margin=1e-8):
    """Build fixed/free blocks. Use None for a free parameter and initial for its starting value."""
    initial = {} if initial is None else dict(initial)
    if initial.keys() - set(_BLOCKS):
        raise ValueError("unknown initial parameter block")
    starts, flags = [], []
    for name, block in zip(_BLOCKS, (ar, ma, seasonal_ar, seasonal_ma)):
        values = _ordered_vector(block, name, "arma_parameter_map")
        fixed = [x is not None for x in values]
        default = [0. if x is None else _finite_number(x, name, "arma_parameter_map") for x in values]
        start = _finite_vector(initial[name], name, "arma_parameter_map") if name in initial else default
        if len(start) != len(values) or any(f and v != x for f, v, x in zip(fixed, start, default)):
            raise ValueError(f"initial {name} must match the block length and fixed values")
        starts.append(start)
        flags.append(fixed)
    mapping = _kalos._ArmaParameterMap(starts, flags, reflection_margin)
    return dict(initial=starts, fixed=flags, reflection_margin=reflection_margin,
                initial_coordinates=mapping.initial_coordinates, modes=mapping.modes)


def _map(parameters):
    return _kalos._ArmaParameterMap(parameters["initial"], parameters["fixed"], parameters["reflection_margin"])


def _coordinates(obj, coordinates):
    return obj["initial_coordinates"] if coordinates is None else coordinates


def arma_decode(parameters, coordinates=None):
    result = _map(parameters).decode(_coordinates(parameters, coordinates))
    for field in ("coefficients", "reflections"):
        result[field] = dict(zip(_BLOCKS, result[field]))
    return result


def arma_identification(parameters, period, coordinates=None, *, rank_tolerance=1e-10, near_tolerance=1e-4):
    return _map(parameters).identify(_coordinates(parameters, coordinates), period, rank_tolerance, near_tolerance)


def arma_objective_setup(series, *, ar=(), ma=(), seasonal_ar=(), seasonal_ma=(), initial=None,
                         reflection_margin=1e-8, rank_tolerance=1e-10, **input_options):
    """Prepare a reusable concentrated SARIMA objective, including its forecast regressor context."""
    rank_tolerance = _finite_number(rank_tolerance, "rank_tolerance", "arma_objective_setup")
    if not 0 < rank_tolerance < 1:
        raise ValueError("rank_tolerance must be strictly between zero and one")
    parameters = arma_parameter_map(ar, ma, seasonal_ar, seasonal_ma, initial=initial,
                                    reflection_margin=reflection_margin)
    inputs = prepare_inputs(series, **input_options)
    period = inputs["frequency"]
    ar_order, ma_order, sar_order, sma_order = map(len, parameters["initial"])
    states = max(ar_order + period * sar_order, 1 + ma_order + period * sma_order)
    if states > 16 or states + inputs["d"] + period * inputs["seasonal_d"] > 32:
        raise ValueError("objective exceeds the 16 stationary or 32 total state limit")
    return dict(inputs, **parameters, rank_tolerance=rank_tolerance)


def _likelihood(series, variance, options, kernel):
    blocks = [_finite_vector(options.pop(name, ()), name, "likelihood") for name in _BLOCKS]
    tolerance = _finite_number(options.pop("rank_tolerance", 1e-10), "rank_tolerance", "likelihood")
    problem = prepare_inputs(series, **options)
    problem["rank_tolerance"] = tolerance
    out = kernel(problem, blocks, variance)
    out["adjusted_fixed"] = out["fixed_log_likelihood"] + problem["log_jacobian"]
    out["adjusted_profiled"] = out["profiled_log_likelihood"] + problem["log_jacobian"]
    out["log_jacobian"] = problem["log_jacobian"]
    out["domain"] = problem["observed"]
    return out


def fixed_likelihood(series, *, variance=1., **options):
    """Evaluate fixed SARIMA coefficients and return the exact innovations and likelihood."""
    if any(key in options for key in ("regressors", "coefficients", "include_mean", "include_drift")):
        raise TypeError("use regression_likelihood for a regression design")
    return _likelihood(series, variance, options, _kalos._fixed_likelihood)


def regression_likelihood(series, *, variance=1., **options):
    """Estimate free regression coefficients conditional on fixed SARIMA parameters."""
    return _likelihood(series, variance, options, _kalos._regression_likelihood)


def arma_objective(objective, coordinates=None):
    return _kalos._arma_objective(objective, _coordinates(objective, coordinates))


def arma_optimize(objective, coordinates=None, *, control=None):
    return _kalos._arma_optimize(objective, _coordinates(objective, coordinates), control or {})


def arma_information(objective, coordinates=None, *, control=None, method="profile_ml",
                     covariance="accurate", legacy_state=None):
    return _kalos._arma_information(objective, _coordinates(objective, coordinates), control or {},
                                    method, covariance, legacy_state)


def fitted_arma_information(fit):
    """Return a fitted X-13 or TRAMO score and covariance matrix as rows.

    Parameter order is regular AR, seasonal AR, regular MA, seasonal MA.
    X-13 evaluates derivatives on the saved regression-adjusted response.
    TRAMO retains the last estimation's derivatives. Return None if inference
    is unavailable, including for fixed models and older saved fits.
    """
    op = "fitted_arma_information"
    if not isinstance(fit, Mapping):
        raise TypeError(f"{op}: fit must be a mapping")
    likelihood = fit.get("likelihood")
    if not likelihood or not likelihood.get("arma"):
        return None
    info = likelihood["arma"]
    if info.get("response"):
        # X-13 stores regular terms together, while the derivative stencil
        # groups both AR blocks before both MA blocks.
        ar, ma, sar, sma = fit["coefficients"]
        blocks = [_finite_vector(block, "ARMA parameters", op) for block in (ar, sar, ma, sma)]
        nobs = (_fixed_integer(likelihood["effective"], "effective", op)
                - _fixed_integer(likelihood["estimated"], "estimated", op) + 1)
        info = _kalos._fitted_arma_derivatives(_finite_vector(info["response"], "ARMA response", op),
                                               blocks, _fixed_integer(fit["frequency"], "frequency", op), nobs)
    score = info.get("score", ())
    covariance = info.get("covariance", ())
    n = len(score)
    if (not n or len(covariance) != n * n
            or not all(map(math.isfinite, score)) or not all(map(math.isfinite, covariance))):
        return None
    return dict(score=list(score), covariance=[list(covariance[i:i + n]) for i in range(0, n * n, n)])


def regression_information(objective, coordinates=None, *, control=None, method="conditional_residual_df",
                           arma_method="profile_ml", covariance="accurate", legacy_state=None):
    if method == "conditional_residual_df":
        fit = arma_information(objective, coordinates, control=control, method=arma_method,
                               covariance=covariance, legacy_state=legacy_state)
        return fit["conditional_regression"]
    if method != "joint_profile_ml" or covariance != "accurate" or arma_method != "profile_ml" or legacy_state is not None:
        raise ValueError("joint information requires accurate profile ML covariance")
    return _kalos._joint_regression_information(objective, _coordinates(objective, coordinates), control or {})


def arma_residuals(objective, coordinates=None, *, scale="ml", reporting="accurate"):
    if reporting not in ("accurate", "legacy"):
        raise ValueError("unknown residual reporting mode")
    out = _kalos._arma_residuals(objective, _coordinates(objective, coordinates), scale,
                                  reporting == "legacy", objective["transformation"] == "log")

    def align(rows, values, available):
        aligned = [math.nan] * len(objective["values"])
        if available:
            for row, value in zip(rows, values, strict=True):
                aligned[row] = value
        return aligned

    observed = out["status"] == "available"
    out["observed"] = {key: align(out["rows"], out[key], observed)
                       for key in ("unit_innovations", "standardized_innovations")}
    out["observed"]["rows"] = out["rows"]
    complete = out["complete"]
    available = complete["status"] == "available"
    complete["unit_residuals"] = align(complete["rows"], complete["residuals"], available)
    complete["scaled_residuals"] = align(complete["rows"], out["scaled_complete_residuals"], available)
    return out


def _delta(method, scale, control):
    if method == "conditional" and not control:
        return False
    if method == "delta_profile_ml" and scale == "ml":
        return True
    raise ValueError("conditional uncertainty uses no derivative controls; delta_profile_ml requires ML scale")


def _prediction_uncertainty(result):
    """Publish uncertainty for the requested method and retain its conditional baseline."""
    if "propagated" in result:
        propagated = result["propagated"]
        for field in ("status", "covariance", "standard_errors"):
            result["conditional_" + field] = result[field]
            result[field] = propagated[field]
        result["message"] = propagated["message"]
        result["arma_increment"] = propagated["increment"]
    if result["status"] in ("no_requested_predictions", "no_internal_missing"):
        result["covariance"] = []
        if "propagated" in result:
            result["arma_increment"] = []


def interpolation_information(objective, coordinates=None, *, scale="ml", method="conditional", control=None):
    out = _kalos._interpolation_information(objective, _coordinates(objective, coordinates), scale,
                                             _delta(method, scale, control), control or {})
    completed = out["fit"]["complete"]
    rows, points = completed["missing_rows"], completed["interpolated"]
    out.update(rows=rows, points=points, original=list(objective["original"]))
    _prediction_uncertainty(out)
    covariance = out["covariance"]
    if points and covariance is not None:
        out["original_moments"] = prediction_moments(points, covariance, objective["transformation"])
    out["points_original"] = list(points)
    if points and objective["transformation"] == "log":
        # Use the same inverse as rkalos. The system exp can round differently.
        try:
            out["points_original"] = _kalos._inverse_log(points)
        except OverflowError:
            out["points_original"] = [math.nan] * len(points)
    for row, point in zip(rows, out["points_original"]):
        out["original"][row] = point
    return out


def prediction_moments(location, covariance, transformation="none"):
    if transformation not in ("log", "none"):
        raise ValueError("transformation must be log or none")
    return _kalos._prediction_moments(location, covariance, transformation == "log")


def arma_forecasts(objective, coordinates=None, *, forecast_horizon=None, backcast_horizon=None,
                   forecast_error_horizon=None, backcast_error_horizon=None, scale="ml", method="conditional", control=None):
    """Predict into the prepared regressor span. Points and covariance are ordered backcasts first."""
    old_b, old_f = objective["backcast_horizon"], objective["forecast_horizon"]
    b = old_b if backcast_horizon is None else backcast_horizon
    f = old_f if forecast_horizon is None else forecast_horizon
    be = b if backcast_error_horizon is None else backcast_error_horizon
    fe = f if forecast_error_horizon is None else forecast_error_horizon
    if not (0 <= be <= b <= old_b and 0 <= fe <= f <= old_f):
        raise ValueError("prediction horizons exceed the prepared domain or error horizons exceed point horizons")
    start = old_b - b
    stop = old_b + len(objective["values"]) + f
    context = dict(objective["design"], columns=[v[start:stop] for v in objective["columns"]])
    out = _kalos._forecast_information(objective, _coordinates(objective, coordinates), scale,
                                       _delta(method, scale, control), control or {}, context, b, f)
    _prediction_uncertainty(out)
    points, covariance = out["points"], out["covariance"]
    if points and covariance is not None:
        out["original_moments"] = prediction_moments(points, covariance, objective["transformation"])
    errors = out["standard_errors"]
    out.update(backcasts=points[:b], forecasts=points[b:], backcast_errors=errors[b-be:b], forecast_errors=errors[b:b+fe])
    return out
