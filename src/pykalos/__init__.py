"""Python bindings for Kalos seasonal adjustment, SARIMA inference and X-11 filters."""

from . import _kalos
from ._batch import fit_batch, staged_fit as _staged_fit
from ._controls import controls as _controls, endpoint_flag as _endpoint_flag
from ._external import prepare_design as _prepare_design
from ._refresh import _save_release, native_x13_structure, native_x13_refresh
from ._estimation import estimate_sarima_fixed
from ._preparation import prepare_regression, prepare_series
from ._validation import (
    _TEXT_TYPES, _finite_number, _finite_vector, _fixed_integer,
    _request_flag, _request_float, _request_int, _request_series, _request_span,
)
from ._kalos import capabilities as _native_capabilities, convolve, core_version, x13_automatic_fit

from ._x11 import (
    x11_filter_spec,
    x11_musgrave_spec,
    x11_seasonal_spec,
    x11_filter,
    x11_seasonal_process,
    x11_trend_policy,
    x11_trend_select,
    x11_seasonal_plan,
    x11_msr_table,
    x11_msr_policy,
    x11_msr_pilot,
    x11_msr_select,
    x11_msr_resolve,
    x11_seasonal_normalize,
    x11_initial_additive,
)
from ._analysis import (
    prepare_inputs,
    arma_parameter_map,
    arma_decode,
    arma_identification,
    arma_objective_setup,
    fixed_likelihood,
    regression_likelihood,
    arma_objective,
    arma_optimize,
    arma_information,
    fitted_arma_information,
    regression_information,
    arma_residuals,
    interpolation_information,
    prediction_moments,
    arma_forecasts,
)
from ._diagnostics import (
    monthly_adjusted_seasonality,
    seasonal_spectral_peaks,
    native_residual_trading_days_tests,
    tramo_prepare_model,
    tramo_differencing_decision,
)
from ._diagnostics import attach_x13_td, attach_td

__all__ = ["fit_batch", "capabilities", "convolve", "core_version", "x13_automatic",
           "x13_automatic_fit", "x13_fit", "x13_estimated", "tramo_critical_value", "tramo_seasonality",
           "tramo_transform_decision", "tramo_calendar_f_test", "tramo_full_initial_calendar", "tramo_residual_trading_days", "estimate_tramo_tr1", "estimate_tramo_tr3", "estimate_tramo_trfull", "seats_extract_wk", "seats_from_tramo", "tramoseats_fit", "prepare_regression", "prepare_series", "estimate_sarima_fixed"]
__version__ = "0.1.0"

# Decoder-pinned module scalars of the qualified envelope (docs/contracts/
# x13-automatic-pipeline-contract.md on the pinned core; the JVM corpus facts
# under vendor/kalos-evidence echo the same values). The CORE promotes
# nothing: this table is the product wrapper's decoder-equivalent default,
# every entry overridable through x13_automatic(**overrides) and always sent
# explicitly to the raw entry.
_X13_AUTOMATIC_DEFAULTS = {
    "aicc_log_correction": -2.0,     # TransformSpec aicDiff
    "max_d": 2, "max_bd": 1,         # DifferencingModule clamps
    # ub1/ub2 arrive in MODULE space (the decoder hands DifferencingModule
    # the IEEE reciprocal of the spec value; the corpus spec echo is
    # 1.0309278350515465 / 1.1363636363636365 and the reciprocal doubles are
    # what the JVM oracle pinned - the division below IS the pin).
    "ub1": 1.0 / 1.0309278350515465,
    "ub2": 1.0 / 1.1363636363636365,
    "cancel": 0.1,
    "differencing_precision": 1e-7,
    "models_count": 5,               # ArmaModule panel
    "max_p": 2, "max_q": 2, "max_bp": 1, "max_bq": 1,
    "balanced": False, "mixed": True, "arma_accept_white_noise": False,
    "arma_eps": 1e-7,
    "outlier_max_round": 30, "outlier_max_outliers": 30,
    "tcrate": 0.7,                   # monthly transitory-change rate
    "precision": 1e-7,               # kernel-round eps
    "mean_precision": 1e-5,          # MeanController processor eps
    "va": 0.0,                       # 0 -> X13Utility.calcCv(n) rule
    "reduce_va": 0.14286,
    "ljung_box_limit": 0.95,
    "check_mu": True, "accept_airline": False,
    "ur_limit": 0.95,
    "mean_test_initial": 1.96, "mean_test_final": 1.0,  # 0 = no test
    "tsig": 1.0,                     # FinalEstimator cascade ratioLimit
}

_OUTLIER_TYPE_CODES = {"AO": 0, "LS": 1, "TC": 2, "SO": 3}
_MODE_NAMES = ("undefined", "additive", "multiplicative", "log_additive",
               "pseudo_additive")   # the decoder's Undefined == additive request
_SIGMA_POLICIES = ("legacy", "accurate")
_MSR_POLICIES = ("jdplus", "x11_five_year_cap")
_SEASONAL_NAMES = ("stable", "s3x1", "s3x3", "s3x5", "s3x9", "s3x15",
                   "x11default", "msr")
# The CEDM ATD machine's calendar day_clustering ordinals the pinned core
# honors (0 = td2 ... 8 = td7, vendor/kalos calendar_generation.hpp). Stage 3
# slice 2 promotes exactly this set as request data; the default 0 (td2) is the
# shape the ATD machine already ran at ec3f3a6, so the default path is unchanged.
_TD_CLUSTERING_ORDINALS = tuple(range(9))
_TD_CLUSTERING_DEFAULT = 0


def _fixed_sequence(value, field):
    if isinstance(value, (_TEXT_TYPES, set, frozenset)) or hasattr(value, "keys"):
        raise TypeError(f"x13_fit: {field} must be an ordered sequence")
    try:
        return iter(value)
    except TypeError as exc:
        raise TypeError(f"x13_fit: {field} must be an ordered sequence") from exc


def _fixed_name(value, field):
    if not isinstance(value, str):
        raise TypeError(f"x13_fit: {field} must be a string")
    return value


def x13_fit(series, *, seasonal, trend_length, variables=(), log=False, frequency=12,
            start_period=1, sigma=None, lower_sigma=1.5, upper_sigma=2.5,
            msr_policy="jdplus", mode="additive", backcast=0, forecast=0, start_year=1):
    """Fit a restricted, fixed-coefficient quarterly or monthly X-13 model.

    Supply one seasonal filter name per period and a fixed odd Henderson
    length. Each variable is a mapping with class, effect, a sequence of fixed
    coefficients and one numeric column per coefficient in model order
    (keys: class, effect, coefficient, columns). Each column spans the series.
    sigma defaults to legacy. Horizons must be zero for a completed fixed fit.

    The result echoes the request, effective decomposition mode and core status.
    Available fits include preadjustment, selection decisions, the X-11 tables
    consumed by finals, nine restored tables and finalSA/finalTrend/finalIrregular.
    This route applies supplied coefficients; it performs no parameter estimation.
    """
    fixed_variables = []
    keys = {"class", "effect", "coefficient", "columns"}
    for i, var in enumerate(_fixed_sequence(variables, "variables")):
        if not hasattr(var, "keys") or set(var.keys()) != keys:
            raise ValueError(f"x13_fit: variables[{i}] needs exactly class, effect, coefficient and columns")
        fixed_variables.append({
            "class": _fixed_name(var["class"], "variable class"),
            "effect": _fixed_name(var["effect"], "variable effect"),
            "coefficient": _request_series(var["coefficient"], "coefficient", "x13_fit", allow_boolean=False),
            "columns": [_request_series(col, "column", "x13_fit", allow_boolean=False)
                        for col in _fixed_sequence(var["columns"], "columns")],
        })
    filters = [_fixed_name(value, "seasonal filter") for value in _fixed_sequence(seasonal, "seasonal")]
    policy = "legacy" if sigma is None else _fixed_name(sigma, "sigma")
    out = _kalos._x13_fixed({
        "series": _request_series(series, "series", "x13_fit", allow_boolean=False),
        "variables": fixed_variables, "log": _request_flag(log, "log", "x13_fit"),
        "seasonal": filters, "trend_length": _fixed_integer(trend_length, "trend_length"),
        "frequency": _fixed_integer(frequency, "frequency"),
        "start_period": _fixed_integer(start_period, "start_period"), "sigma": policy,
        "lower_sigma": _request_float(lower_sigma, "lower_sigma", "x13_fit"),
        "upper_sigma": _request_float(upper_sigma, "upper_sigma", "x13_fit"),
        "msr_policy": _fixed_name(msr_policy, "msr_policy"), "mode": _fixed_name(mode, "mode"),
        "backcast": _fixed_integer(backcast, "backcast"), "forecast": _fixed_integer(forecast, "forecast"),
    })
    attach_x13_td(out, out.get("results"), start_year, out["start_period"], out["frequency"], log)
    out["sigma_policy_provenance"] = policy + (" (default)" if sigma is None else " (explicit)")
    return out


def tramo_critical_value(observations):
    """Return TRAMO's critical value for a nonnegative integer observation count."""
    n = _request_int(observations, "observations", "tramo_critical_value")
    if not 0 <= n <= 2**31 - 1:
        raise ValueError("observations must be in the range 0 to 2147483647")
    return _kalos._tramo_critical_value(n)


def _tramo_values(series, frequency, operation):
    if _request_int(frequency, "frequency", operation) != 12:
        raise ValueError(f"{operation} requires monthly data (frequency 12)")
    if getattr(series, "ndim", 1) == 1 and hasattr(series, "__len__") and len(series) > 2**31 - 1:
        raise ValueError(f"{operation}: series exceeds the core index range")
    values = _request_series(series, "series", operation, allow_boolean=False)
    if not 24 <= len(values) <= 2**31 - 1:
        raise ValueError(f"{operation} requires at least 24 monthly observations within the core index range")
    return values


def tramo_seasonality(series, *, frequency=12):
    """Test seasonality in a complete monthly series of at least 24 observations.

    Return the Qs and Friedman tests, seasonality verdict and first-differenced,
    mean-removed data. The first reported difference ends at the second input month.
    """
    return _kalos._tramo_seasonality(_tramo_values(series, frequency, "tramo_seasonality"))


def tramo_calendar_f_test(series, *, start_year, start_month, mean, significance, precision, frequency=12):
    """Fit TRAMO’s monthly working-day and trading-day candidates on the estimation scale.

    Supply complete monthly observations and the first observation's calendar date.
    The result contains the baseline and candidate residual sums of squares, degrees
    of freedom, mean squares, lower-tail probabilities and selected calendar effect.
    """
    operation = "tramo_calendar_f_test"
    arguments = _calendar_domain(series, start_year, start_month, frequency, operation)
    return _kalos._tramo_calendar_f_test(
        *arguments, _request_flag(mean, "mean", operation), _finite_number(significance, "significance", operation),
        _finite_number(precision, "precision", operation))


def _calendar_domain(series, start_year, start_month, frequency, operation):
    if _fixed_integer(frequency, "frequency", operation) != 12:
        raise ValueError(f"{operation} requires monthly data (frequency 12)")
    return (_finite_vector(series, "series", operation),
            _fixed_integer(start_year, "start_year", operation),
            _fixed_integer(start_month, "start_month", operation))


def tramo_full_initial_calendar(series, *, start_year, start_month, log, frequency=12):
    """Run stock TRfull’s initial calendar module on the original monthly observations.

    The result includes the calendar contrast comparison, t statistics and retention
    decisions for the mean, leap year and Easter. The leap-year t statistic is None
    when the candidate model has no trading-day contrast.
    """
    operation = "tramo_full_initial_calendar"
    arguments = _calendar_domain(series, start_year, start_month, frequency, operation)
    return _kalos._tramo_full_initial_calendar(*arguments, _request_flag(log, "log", operation))


def tramo_residual_trading_days(residuals, *, estimation_start_year, estimation_start_month,
                                estimation_length, significance, frequency=12):
    """Test TRfull's fitted monthly residuals for remaining trading-day variation.

    Dates describe the original estimation window. The residual vector ends on
    its last month and can start later. A rank-deficient or unestimable test returns None.
    """
    operation = "tramo_residual_trading_days"
    arguments = _calendar_domain(residuals, estimation_start_year, estimation_start_month, frequency, operation)
    return _kalos._tramo_residual_trading_days(
        *arguments, _fixed_integer(estimation_length, "estimation_length", operation),
        _finite_number(significance, "significance", operation))


@_staged_fit
def x13_estimated(series, *, template="RSA0", start_year, start_month, frequency=12,
                  forecast_error_months=None, td=None, user=None, td_test="None", control=None):
    """Estimate a monthly or quarterly X-13 model with optional controls and regressors.

    RSA0 estimates the additive airline model. RSA1 selects the log/level
    transformation and detects stock outliers. RSA2c also selects working
    days and the Easter window. The eight X-11 tables include
    the forecast interval. Final components cover the observation interval.
    Residuals include their standard error, Ljung–Box and Doornik–Hansen tests.
    Original-series forecast standard errors start immediately after the sample.
    By default the error horizon follows the point forecast horizon (one
    year for stock fits). Set forecast_error_months to override it.
    Supply named trading-day and user columns via td and user. The control
    mapping accepts zero-based half-open estimation and detection spans.
    """
    presets = {"RSA0": "RSA0", "RSA1": "RSA1", "RSA2C": "RSA2c"}
    if not isinstance(template, str) or template.upper() not in presets:
        raise ValueError("x13_estimated supports the RSA0, RSA1 and RSA2c templates")
    preset = presets[template.upper()]
    data = _finite_vector(series, "series", "x13_estimated", allow_gaps=True,
                          allow_endpoint_gaps=_endpoint_flag(control))
    year = _fixed_integer(start_year, "start_year", "x13_estimated")
    month = _fixed_integer(start_month, "start_month", "x13_estimated")
    frequency = _fixed_integer(frequency, "frequency", "x13_estimated")
    if frequency not in (4, 12) or not 1 <= month <= frequency or not 1 <= year <= 9999:
        raise ValueError("x13_estimated requires a valid monthly or quarterly date in years 1 through 9999")
    opts = _controls(control, len(data), frequency)
    design = _prepare_design(data, year, month, frequency, 0, -1, td, user, td_test, opts)
    error_months = -1 if opts else frequency
    if forecast_error_months is not None:
        error_months = _fixed_integer(forecast_error_months, "forecast_error_months", "x13_estimated")
        if error_months < 0:
            raise ValueError("x13_estimated forecast_error_months must be nonnegative")
    args = (data, year, month, preset, error_months, frequency)
    if opts:
        result = yield _kalos._x13_estimated_controlled, (*args, opts)
    else:
        result = yield _kalos._x13_estimated, args
    result["template"] = preset
    result["fitted"] = result["status"] == "available"
    if result["fitted"]:
        _save_release(result, data, opts)
        attach_x13_td(result, result["tables"], year, month, frequency, result.get("log", False))
        forecast_year, forecast_position = divmod(frequency * year + month - 1 + len(data), frequency)
        result["domain"] = dict(start_year=year, start_month=month, length=len(data))
        if "residuals" in result:
            end = opts.get("estimation", (0, len(data)))[1]
            first_residual = frequency * year + month - 1 + end - len(result["residuals"]["tsres"])
            residual_year, residual_position = divmod(first_residual, frequency)
            result["residuals"].update(start_year=residual_year, start_month=residual_position + 1)
        if "series_forecast_stdev" in result:
            result["series_forecast_stdev_domain"] = dict(start_year=forecast_year, start_month=forecast_position + 1,
                                                         length=len(result["series_forecast_stdev"]))
        result["forecast_domain"] = dict(start_year=forecast_year, start_month=forecast_position + 1,
                                         length=len(result["forecast"]["series"]))
        if design:
            design.finish(result)
    return result


def _preprocessing_domain(series, start_year, start_month, frequency, operation):
    frequency = _fixed_integer(frequency, "frequency", operation)
    year = _fixed_integer(start_year, "start_year", operation)
    period = _fixed_integer(start_month, "start_month", operation)
    if frequency not in (4, 12) or not 1 <= period <= frequency:
        raise ValueError(f"{operation}: expected frequency 4 or 12 and a start period within the year")
    return _finite_vector(series, "series", operation, allow_gaps=True), year, period, frequency


def estimate_tramo_tr1(series, *, start_year, start_month, frequency=12):
    """Fit TR1 preprocessing to monthly or quarterly observations.

    For frequency=4, start_month is the quarter number (1 through 4).
    Returns the chosen transformation, fitted SARIMA model in JVM coefficient
    convention, registered outliers with zero-based observation positions,
    likelihood statistics and dated full residuals.
    """
    operation = "estimate_tramo_tr1"
    return _kalos._estimate_tramo_tr1(*_preprocessing_domain(series, start_year, start_month, frequency, operation))


def estimate_tramo_tr3(series, *, start_year, start_month, frequency=12):
    """Fit automatic TR3. With frequency=4, start_month is the quarter number."""
    operation = "estimate_tramo_tr3"
    return _kalos._estimate_tramo_tr3(*_preprocessing_domain(series, start_year, start_month, frequency, operation))


def estimate_tramo_trfull(series, *, start_year, start_month, frequency=12):
    """Fit TRfull with automatic SARIMA, outlier and calendar selection.

    With frequency=4, start_month is the quarter number.
    """
    operation = "estimate_tramo_trfull"
    return _kalos._estimate_tramo_trfull(*_preprocessing_domain(series, start_year, start_month, frequency, operation))


def tramo_transform_decision(series, log_preference, precision, *, frequency=12, mean=True,
                             detect_seasonality=True, spec_seasonality=True, robust=False):
    """Run the TRAMO monthly log/level decision without robust AO/LS pre-correction.

    Supply a finite log-preference offset and a positive estimation precision.
    The result contains both branch readouts, the chosen transform, chronological
    remarks and a seasonality report (None when detection is disabled).
    """
    op = "tramo_transform_decision"
    if _request_flag(robust, "robust", op):
        raise ValueError(f"{op} requires an input without robust AO/LS pre-correction")
    return _kalos._tramo_transform_decision(
        _tramo_values(series, frequency, op),
        _request_float(log_preference, "log_preference", op),
        _request_float(precision, "precision", op),
        _request_flag(mean, "mean", op),
        _request_flag(detect_seasonality, "detect_seasonality", op),
        _request_flag(spec_seasonality, "spec_seasonality", op),
    )


@_staged_fit
def x13_automatic(series, *, frequency=12, start_year=1970, start_period=1,
                  mode="undefined", sigma=None, lower_sigma=1.5,
                  upper_sigma=2.5, msr_policy="jdplus", seasonal=None,
                  trend_length=0, outliers=False,
                  outlier_types=("AO", "LS", "TC", "SO"), outlier_span=None,
                  backcast=0, forecast=0,
                  use_calendar_detection=False, use_easter_detection=False,
                  automatic_trading_days=False, td_clustering=_TD_CLUSTERING_DEFAULT,
                  use_user_variables=False, td=None, user=None, td_test="None", control=None,
                  **overrides):
    """Run the automatic-spec X-13 preprocessing pipeline (stage Z, item 21-H).

    The pinned RegArimaKernel transcription over the qualified stage-Z units:
    log-level decision, differencing/ARMA auto-modelling, outlier rounds, the
    cascade, then the decoder X-11 composition. Input: a complete finite
    monthly or quarterly ``series`` (any sequence of numbers) with its calendar position.

    Product defaults applied HERE, at the wrapper layer, never in the core:

    * ``sigma=None`` (omitted) selects the maintainer 2026-11-17 product
      default ``"legacy"`` (bit-exact against the pinned JDemetra
      DefaultExtremeValuesCorrector behaviour); the raw entry
      ``x13_automatic_fit`` keeps the core's explicitness contract and
      answers ``unsupported:x13 fit requires an explicit sigma policy``.
      The result echoes the decision: ``result["sigma_policy"]`` and
      ``result["sigma_policy_provenance"]`` = ``"legacy (default)"`` /
      ``"legacy (explicit)"`` / ``"accurate (explicit)"``.
    * ``_X13_AUTOMATIC_DEFAULTS`` (module scalars, overridable via
      ``**overrides``), the decoder X-11 block (``seasonal=None`` ->
      one ``"msr"`` entry per calendar period, automatic Henderson ``trend_length=0``)
      and the ``"undefined"`` decomposition mode (the decoder's
      X11Spec default).

    Fail-closed, never a silent fallback to a restricted fit: an
    out-of-envelope *specification* (unknown mode/policy/seasonal name, bad
    type) raises ``ValueError``/``TypeError`` before the core call; an
    out-of-envelope *request* answers the contract's verbatim core status in
    ``result["status"]`` ("unsupported:<...>" / "failed:<stage>") with
    ``result["available"] = False`` and the provenance echo intact
    (unsupported frequency, infinite input, missing endpoints, missing
    policy on the raw entry, deferred calendar/user detection, selection-pass
    refusals). Interior NaNs are interpolated. The outlier detection span
    uses zero-based inclusive endpoints. Automatic
    trading-days detection (``automatic_trading_days=True``) runs the
    core's pinned ATD machine and easter detection
    (``use_easter_detection=True``) runs the core's pinned
    EasterDetectionModule battery (21-I stages 1-2). Stage 3 slice 2
    (option C) promotes exactly one ATD knob, ``td_clustering``: the
    core-honored calendar day_clustering ordinal the machine clusters on,
    an integer in ``0``..``8`` (``0`` = td2, the rsa4 shape and the
    default the machine already ran at; ``8`` = td7, the rsa5c shape);
    a value outside that range is refused with ``ValueError`` before the
    core call. Every other machine option (``td_estimation_eps`` and all
    ``easter_*`` knobs) stays at its core default and is NOT promoted
    through this entry. The X-11 horizons
    (``backcast``/``forecast``, month counts; negative meaning |h| annual
    frequencies, normalized by the driver) are IN envelope since item 21-H.4:
    they extend the downstream composition only — estimation, the decision
    chain and the landing coefficients are horizon-invariant. The four forced
    decomposition modes are additive/multiplicative/log_additive/
    pseudo_additive. Pass named regressors through ``td`` and ``user``.
    The optional ``control`` mapping overrides the template settings.
    Its estimation and detection spans are zero-based, half-open intervals.

    Boundary input policy (REVIEW-1; refusals are ``TypeError`` BEFORE the
    core call and nothing is ever truncated or coerced):

    ==========================  ==========================================
    slot                        accepted types
    ==========================  ==========================================
    integer slots               ``int``, integer scalars with ``__index__``
    (``frequency``,             (numpy integer scalars included). ``bool``
    ``start_year``,             refused; EVERY float refused, even an
    ``start_period``,           integral one (``12.9`` and ``12.0`` alike);
    ``backcast``,               text/bytes/``None`` refused.
    ``forecast``,
    ``trend_length``,
    ``td_clustering``)
    flags (``outliers``,        ``bool``, ``numpy.bool_``. Numbers and text
    ``use_calendar_detection``, refused — the string ``"False"`` would have
    ``use_easter_detection``,   meant ``True`` under truthiness.
    ``automatic_trading_days``,
    ``use_user_variables``)
    ``lower_sigma``/            ``int``/``float`` or a numpy numeric scalar;
    ``upper_sigma``             ``bool``, text and bytes refused.
    ``outlier_span``            ``None`` or EXACTLY two integer-slot values
                                (a third endpoint is an error, never a
                                silent drop; text refused).
    ``series``                  an ordered iterable or 1-D ndarray of
                                real numbers. Booleans, text, bytes,
                                bytearray, memoryview, mappings, sets,
                                0-D and >1-D arrays (multivariate) and
                                non-scalar elements refused. NaN/Inf
                                elements stay the core's documented
                                "complete finite series" status.
    ==========================  ==========================================

    Well-formed but unsupported requests (e.g. ``frequency=6``) are NOT
    refused here — they reach the core and keep its documented status
    strings. The default per-month ``seasonal`` allocation happens only
    after the frequency has passed this validation.

    The result is a plain dict: the final description (``log``/``mean``/
    ``p``/``q``/``bp``/``bq``/``d``/``bd``, ``coefficients`` as the four
    Kalos blocks), the selected outlier ``variables``, the landing
    statistics, the full pinned ``chain`` of decision records (stage, round,
    scalars, notes and each machine's projected record), and ``fit`` with
    the downstream composition provenance and the qualified tables (out,
    d11final, e11).
    """
    for name, allowed, values in (("mode", _MODE_NAMES, mode),
                                  ("msr_policy", _MSR_POLICIES, msr_policy)):
        if values not in allowed:
            raise ValueError(f"unknown {name}: {values!r}; expected one of {allowed}")
    if sigma is not None and sigma not in _SIGMA_POLICIES:
        raise ValueError(f"unknown sigma policy: {sigma!r}; expected one of {_SIGMA_POLICIES}")
    unknown = set(overrides) - set(_X13_AUTOMATIC_DEFAULTS)
    if unknown:
        raise TypeError(
            "unexpected x13_automatic specification keys: "
            + ", ".join(sorted(unknown))
            + "; pass named regressors through td or user (automatic user-variable detection is deferred)")
    # REVIEW-1: every slot is validated BEFORE any use — the per-month
    # seasonal default is allocated only for supported frequencies, and
    # no value reaches the request through int()/bool()/float() coercion.
    frequency = _request_int(frequency, "frequency")
    start_year = _request_int(start_year, "start_year")
    start_period = _request_int(start_period, "start_period")
    backcast = _request_int(backcast, "backcast")
    forecast = _request_int(forecast, "forecast")
    trend_length = _request_int(trend_length, "trend_length")
    outliers = _request_flag(outliers, "outliers")
    use_calendar_detection = _request_flag(use_calendar_detection,
                                           "use_calendar_detection")
    use_easter_detection = _request_flag(use_easter_detection,
                                         "use_easter_detection")
    automatic_trading_days = _request_flag(automatic_trading_days,
                                           "automatic_trading_days")
    # td_clustering is an integer slot (21-I stage 3 slice 2): __index__ integer
    # only (bool/float/text refused — no truncation), then a fail-closed range
    # check against the core-honored day_clustering ordinals, refused BEFORE the
    # core call in the same voice as the unknown mode/policy/seasonal names. The
    # default 0 (td2) is the shape the ATD machine already ran at, so the default
    # request the core sees is unchanged.
    td_clustering = _request_int(td_clustering, "td_clustering")
    if td_clustering not in _TD_CLUSTERING_ORDINALS:
        raise ValueError(
            f"unknown td_clustering: {td_clustering!r}; the ATD machine honors the "
            f"calendar day_clustering ordinals {_TD_CLUSTERING_ORDINALS[0]}-"
            f"{_TD_CLUSTERING_ORDINALS[-1]} (0 = td2 the rsa4 shape, 8 = td7 the "
            f"rsa5c shape); values outside that range are refused before the core call")
    use_user_variables = _request_flag(use_user_variables, "use_user_variables")
    lower_sigma = _request_float(lower_sigma, "lower_sigma")
    upper_sigma = _request_float(upper_sigma, "upper_sigma")
    outlier_span = _request_span(outlier_span, "outlier_span")
    values = _request_series(series, "series", allow_boolean=False)
    types = sorted({str(t).upper() for t in outlier_types})
    if outliers and not types:
        raise ValueError("outlier detection needs at least one outlier type")
    for t in types:
        if t not in _OUTLIER_TYPE_CODES:
            raise ValueError(f"unknown outlier type: {t!r}; expected one of {sorted(_OUTLIER_TYPE_CODES)}")
    if seasonal is None:
        seasonal = ["msr"] * frequency if frequency in (4, 12) else []
    seasonal = [str(s) for s in seasonal]
    for s in seasonal:
        if s not in _SEASONAL_NAMES:
            raise ValueError(f"unknown seasonal request: {s!r}; expected one of {_SEASONAL_NAMES}")
    policy = "legacy" if sigma is None else sigma  # maintainer 2026-11-17 default
    request = dict(_X13_AUTOMATIC_DEFAULTS)
    request.update(overrides)
    request.update({
        "input": values,
        "frequency": frequency,
        "first_year": start_year,
        "first_period": start_period,
        "outliers_used": outliers,
        "outlier_types": [_OUTLIER_TYPE_CODES[t] for t in types],
        "outlier_span": outlier_span,
        "seasonal": seasonal,
        "trend_length": trend_length,
        "sigma": policy,
        "lower_sigma": lower_sigma,
        "upper_sigma": upper_sigma,
        "msr_policy": msr_policy,
        "mode": mode,
        "backcast": backcast,
        "forecast": forecast,
        "use_calendar_detection": use_calendar_detection,
        "use_easter_detection": use_easter_detection,
        "automatic_trading_days": automatic_trading_days,
        "td_clustering": td_clustering,
        "use_user_variables": use_user_variables,
    })
    opts = _controls(control, len(values), frequency)
    design = _prepare_design(values, start_year, start_period, frequency, backcast, forecast,
                             td, user, td_test, opts, tcrate=request["tcrate"])
    if design and design.ntd:
        request.update(automatic_trading_days=False, td_clustering=0)
    if opts:
        result = yield _kalos._x13_automatic_controlled, (request, opts)
    else:
        result = yield x13_automatic_fit, (request,)
    attach_x13_td(result, result.get("results"), start_year, start_period, frequency, result["fit"]["log"])
    if result["status"] == "available":
        _save_release(result, values, opts)
        first = frequency * start_year + start_period - 1
        result["domain"] = dict(start_year=start_year, start_period=start_period, frequency=frequency, length=len(values))
        year, period = divmod(first + len(values), frequency)
        result["forecast_domain"] = dict(start_year=year, start_period=period+1, length=result["effective_forecast"])
        if "residuals" in result:
            end = opts.get("estimation", (0, len(values)))[1]
            year, period = divmod(first + end - len(result["residuals"]["tsres"]), frequency)
            result["residuals"].update(start_year=year, start_period=period+1)
        if design:
            design.finish(result)
    result["sigma_policy"] = policy
    result["sigma_policy_provenance"] = (
        "legacy (default)" if sigma is None else f"{policy} (explicit)")
    result["available"] = result["status"] == "available"
    result["fitted"] = result["available"]
    return result


def _seats_domain(series, spec, operation, *, allow_gaps=False, allow_endpoint_gaps=False):
    data = _finite_vector(series, "series", operation, allow_gaps=allow_gaps, allow_endpoint_gaps=allow_endpoint_gaps)
    for key in ("frequency", "start_year", "start_month", "forecast", "backcast"):
        spec[key] = _fixed_integer(spec[key], key, operation)
    frequency = spec["frequency"]
    if frequency not in (4, 12) or not 1 <= spec["start_month"] <= frequency:
        raise ValueError(f"{operation}: expected frequency 4 or 12 and a start period within the year")
    counts = (spec["backcast"], spec["forecast"])
    extended = len(data) + sum(count if count >= 0 else -frequency * count for count in counts)
    if extended >= 2**31:
        raise ValueError(f"{operation}: SEATS horizons exceed the native index range")
    return data


def _seats_model(series, spec, operation):
    data = _seats_domain(series, spec, operation)
    for key in ("d", "bd"):
        spec[key] = _fixed_integer(spec[key], key, operation)
    if min(spec["d"], spec["bd"]) < 0 or spec["d"] + spec["frequency"] * spec["bd"] >= len(data):
        raise ValueError(f"{operation}: differencing must leave observations")
    for key in ("phi", "bphi", "theta", "btheta"):
        spec[key] = _finite_vector(spec[key], key, operation)
    for key in ("log", "mean_correction"):
        spec[key] = _request_flag(spec[key], key, operation)
    if spec["log"] and any(x <= 0 for x in data):
        raise ValueError(f"{operation}: log transformation requires positive observations")
    return data


def seats_extract_wk(series, innovation_variance, *, frequency=12, start_year=1990, start_month=1,
                     d=0, bd=0, phi=(), theta=(), bphi=(), btheta=(), log=False,
                     mean_correction=True, forecast=-2, backcast=0, approximation="legacy",
                     method="burman", bias="legacy", xl=0.95, epsphi=2.0, rmod=0.5,
                     smod=0.8, smod_pi=0.8):
    """Extract dated initial and final WK rows for a fixed monthly or quarterly SARIMA model.

    Set innovation_variance to zero to estimate it at the supplied coefficients.
    This needs three years of complete data and positive residual degrees of
    freedom. A positive value supplies the variance directly. For quarterly
    series, start_month is the quarter number and each row starts at the
    corresponding calendar month.

    Each row carries component, information, one-based start month, start year,
    and owned values. Successful fits include diagnostics["seats_wk"] for the
    observed initial components. Negative horizons are in years. The core reports its
    named refusals for unsupported models, estimators and approximation paths.
    """
    spec = locals().copy()
    data = _seats_model(spec.pop("series"), spec, "seats_extract_wk")
    for key in ("innovation_variance", "xl", "epsphi", "rmod", "smod", "smod_pi"):
        spec[key] = _finite_number(spec[key], key, "seats_extract_wk")
    if spec["innovation_variance"] < 0:
        raise ValueError("seats_extract_wk: innovation variance must be nonnegative")
    for key, choices in (("approximation", ("none", "legacy", "noisy")),
                          ("method", ("burman", "kalman_smoother")), ("bias", ("none", "legacy"))):
        if not isinstance(spec[key], str) or spec[key] not in choices:
            raise ValueError(f"seats_extract_wk: {key} must be one of {choices}")
    return _kalos._seats_extract_wk(data, spec)


def seats_from_tramo(series, ssq, effective, estimated, *, frequency=12, start_year=1990,
                     start_month=1, d=0, bd=0, phi=(), theta=(), bphi=(), btheta=(),
                     log=False, mean_correction=True, outliers=(), forecast=-2, backcast=0):
    """Decompose an already fitted monthly or quarterly TRAMO model and restore its effects.

    Pass the interpolated original-scale observations, fitted residual sum of
    squares, effective observations and number of estimated parameters. Each
    outlier mapping contains type (AO, LS or TC), zero-based observed position
    and coefficient. A TC retains 70% of its effect per observation, once
    per quarter for quarterly series. The result includes initial, final
    WK and merged rows. Successful decompositions
    include diagnostics["seats_wk"] for the observed initial components.
    """
    spec = locals().copy()
    data = _seats_model(spec.pop("series"), spec, "seats_from_tramo")
    spec["ssq"] = _finite_number(ssq, "ssq", "seats_from_tramo")
    for key in ("estimated", "effective"):
        spec[key] = _fixed_integer(spec[key], key, "seats_from_tramo")
    if spec["ssq"] <= 0 or not 0 <= spec["estimated"] < spec["effective"] <= len(data):
        raise ValueError("seats_from_tramo: likelihood requires positive ssq and 0 <= estimated < effective <= length")
    if isinstance(outliers, (_TEXT_TYPES, set, frozenset)) or hasattr(outliers, "keys"):
        raise TypeError("seats_from_tramo: outliers must be an ordered iterable of mappings")
    spec["outliers"] = []
    for row in outliers:
        if not hasattr(row, "keys") or set(row.keys()) != {"type", "position", "coefficient"}:
            raise ValueError("seats_from_tramo: outlier fields must be type, position and coefficient")
        kind = row["type"]
        if not isinstance(kind, str) or kind not in ("AO", "LS", "TC"):
            raise ValueError("seats_from_tramo: outlier type must be AO, LS or TC")
        position = _fixed_integer(row["position"], "position", "seats_from_tramo")
        if not 0 <= position < len(data):
            raise ValueError("seats_from_tramo: outlier position is outside the observations")
        coefficient = _finite_number(row["coefficient"], "coefficient", "seats_from_tramo")
        spec["outliers"].append(dict(type=_OUTLIER_TYPE_CODES[kind], position=position, coefficient=coefficient))
    return _kalos._seats_from_tramo(data, spec)


@_staged_fit
def tramoseats_fit(series, *, template="RSA0", frequency=12, start_year=1990, start_month=1,
                   forecast=-2, backcast=0, td=None, user=None, td_test="None", control=None):
    """Fit RSA0 through RSA5 or RSAfull on monthly or quarterly observations.

    RSA0 fits the additive airline with a mean. RSA1 chooses the transformation
    and detects outliers. RSA3 also identifies the SARIMA orders. RSAfull selects
    trading days, leap-year and Easter effects. Each returns
    observed finals, dated component rows and fitted preprocessing residuals.
    The fits report residual tests and original-series forecast errors.
    Successful fits report the seasonal and irregular variance tests and
    their cross-correlation test under diagnostics["seats_wk"].
    Horizon counts are periods when nonnegative and years when negative.
    Pass named td and user columns for joint regression. The control
    mapping accepts model options and nested calendar and seats mappings.
    With frequency=4, start_month and series_forecast_domain["start_month"]
    use quarter numbers. Dated component rows use calendar months.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    presets = {prefix + suffix.upper(): "RSA" + suffix for prefix in ("TR", "RSA")
               for suffix in ("0", "1", "2", "3", "4", "5", "full")}
    if template.upper() not in presets:
        raise ValueError("tramoseats_fit: supported templates are RSA0 through RSA5 and RSAfull")
    preset = presets[template.upper()]
    spec = dict(frequency=frequency, start_year=start_year, start_month=start_month,
                forecast=forecast, backcast=backcast)
    data = _seats_domain(series, spec, "tramoseats_fit", allow_gaps=True,
                         allow_endpoint_gaps=_endpoint_flag(control))
    frequency = spec["frequency"]
    months = [count if count >= 0 else -frequency * count for count in (spec["backcast"], spec["forecast"])]
    args = (data, spec["start_year"], spec["start_month"], *months)
    opts = _controls(control, len(data), frequency, tramo=True)
    design = _prepare_design(data, spec["start_year"], spec["start_month"], frequency,
                             *months, td, user, td_test, opts, tramo=True)
    if opts:
        result = yield _kalos._tramoseats_controlled, (*args, frequency, preset, opts)
    elif preset == "RSA0":
        result = yield _kalos._tramoseats_rsa0, (*args, frequency)
    else:
        result = yield _kalos._tramoseats_automatic, (*args, frequency, preset)
    first_year, first_period = divmod(frequency * spec["start_year"] + spec["start_month"] - 1 + len(data), frequency)
    result["series_forecast_domain"] = dict(start_year=first_year, start_month=first_period + 1, length=months[1])
    mode = "multiplicative" if result.get("model", {}).get("log") else "additive"
    result.update(template=preset, method="tramoseats", mode=mode, series=data)
    if result["status"] == "ok":
        initial = {r["component"]: r for r in result["initial"] if r["information"] == "Value"}
        if "SeasonallyAdjusted" in initial and "Irregular" in initial:
            sa, irr = initial["SeasonallyAdjusted"], initial["Irregular"]
            if (sa["start_year"], sa["start_month"]) == (irr["start_year"], irr["start_month"]):
                attach_td(result, sa["values"], irr["values"], sa["start_year"], sa["start_month"], frequency)
        observed = {row["component"]: row["values"] for row in result["merged"] if row["information"] == "Value"}
        for key, component in (("finalSA", "SeasonallyAdjusted"), ("finalTrend", "Trend"),
                               ("finalSeasonal", "Seasonal"), ("finalIrregular", "Irregular")):
            result[key] = observed[component].copy()
        if design:
            design.finish(result)
    return result

def native_tramo_preprocess(series, template="TR1", **options):
    """Fit TR1, TR3 or TRfull without SEATS on monthly or quarterly data.

    Supply start_year and start_month. For frequency=4, start_month and the
    residual start_month refer to quarters. Internal NaNs mark missing values.
    """
    solvers = {"TR1": estimate_tramo_tr1, "TR3": estimate_tramo_tr3, "TRfull": estimate_tramo_trfull}
    aliases = {prefix + name[2:].upper(): name for name in solvers for prefix in ("TR", "RSA")}
    if not isinstance(template, str) or template.upper() not in aliases:
        raise ValueError("expected TR1, TR3 or TRfull")
    name = aliases[template.upper()]
    result = solvers[name](series, **options)
    result["template"] = name
    return result


native_x13_fit = x13_fit
def native_x13_fit_automatic(series, transform, automodel, outliers, ami, regression, *,
                             first_year, start_period, frequency, calendar=False, easter=False,
                             trading_days=False, user_variables=False, td_clustering=0, mode="additive", **options):
    """Fit an explicit R-style automatic specification. Outlier spans use zero-based inclusive endpoints."""
    modules = (
        (transform, ("aicc",), {"aicc": "aicc_log_correction"}),
        (automodel, ("max_d", "max_bd", "ub1", "ub2", "cancel", "precision", "models_count", "max_p",
                     "max_q", "max_bp", "max_bq", "balanced", "mixed", "accept_white_noise", "eps"),
         {"precision": "differencing_precision", "accept_white_noise": "arma_accept_white_noise", "eps": "arma_eps"}),
        (ami, ("precision", "mean_precision", "va", "reduce_va", "ljung_box_limit", "check_mu", "accept_airline",
               "ur_limit"), {}),
        (regression, ("mean_test_initial", "mean_test_final", "tsig"), {}),
    )
    scalars = {}
    for module, required, names in modules:
        if set(module) != set(required):
            raise ValueError(f"expected module fields {', '.join(required)}")
        scalars.update((names.get(key, key), module[key]) for key in required)
    required = {"used", "max_round", "max_outliers", "tcrate"}
    if not required <= outliers.keys() <= required | {"types", "span"}:
        raise ValueError("invalid outliers specification")
    return x13_automatic(series, start_year=first_year, start_period=start_period, frequency=frequency,
        use_calendar_detection=calendar, use_easter_detection=easter, automatic_trading_days=trading_days,
        use_user_variables=user_variables, td_clustering=td_clustering, mode=mode, outliers=outliers["used"],
        outlier_types=outliers.get("types", ()), outlier_span=outliers.get("span"),
        outlier_max_round=outliers["max_round"], outlier_max_outliers=outliers["max_outliers"],
        tcrate=outliers["tcrate"], **scalars, **options)

native_x13_estimated_fit = x13_estimated
native_tramoseats_fit = tramoseats_fit

__all__ += [
    "x11_filter_spec",
    "x11_musgrave_spec",
    "x11_seasonal_spec",
    "x11_filter",
    "x11_seasonal_process",
    "x11_trend_policy",
    "x11_trend_select",
    "x11_seasonal_plan",
    "x11_msr_table",
    "x11_msr_policy",
    "x11_msr_pilot",
    "x11_msr_select",
    "x11_msr_resolve",
    "x11_seasonal_normalize",
    "x11_initial_additive",
    "prepare_inputs",
    "arma_parameter_map",
    "arma_decode",
    "arma_identification",
    "arma_objective_setup",
    "fixed_likelihood",
    "regression_likelihood",
    "arma_objective",
    "arma_optimize",
    "arma_information",
    "fitted_arma_information",
    "regression_information",
    "arma_residuals",
    "interpolation_information",
    "prediction_moments",
    "arma_forecasts",
    "monthly_adjusted_seasonality",
    "seasonal_spectral_peaks",
    "native_residual_trading_days_tests",
    "tramo_prepare_model",
    "tramo_differencing_decision",
    "native_tramo_preprocess",
    "native_x13_structure",
    "native_x13_refresh",
    "native_x13_fit",
    "native_x13_fit_automatic",
    "native_x13_estimated_fit",
    "native_tramoseats_fit",
]


def capabilities():
    """Describe the installed Python workflows, presets and standalone numerical operations."""
    info = _native_capabilities()
    info["primitives"] = tuple(dict.fromkeys((*info["primitives"], *(n for n in __all__
        if n not in ("core_version", "capabilities")))))
    info["adjusted_seasonality"] = {"frequency": 12, "entry_point": "monthly_adjusted_seasonality"}
    info["td_tests"] = {"frequency": 12, "frequencies": (4, 12), "fields": ("td.ftest.sa", "td.ftest.i"),
                        "entry_point": "native_residual_trading_days_tests"}
    templates = ("TR1", "TR3", "TRfull")
    info["tramo_preprocessing"] = {
        "frequency": 12, "frequencies": (4, 12), "templates": templates, "quarterly_templates": templates,
        "minimum_observations": 24, "quarterly_minimum_observations": 22,
    }
    info["fit_controls"] = {"entry_points": ("x13_estimated", "x13_automatic", "tramoseats_fit"),
                            "keywords": ("control", "td", "user", "td_test")}
    info["x13_refresh"] = {"structure": "native_x13_structure", "entry_point": "native_x13_refresh"}
    return info
