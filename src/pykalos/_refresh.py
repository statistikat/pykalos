"""Re-estimate an X-13 release with the original selected model."""
from collections.abc import Mapping
from copy import deepcopy
from math import isnan

from . import _kalos
from ._validation import _finite_number, _finite_vector, _fixed_integer, _ordered_vector, _request_flag


_STRUCTURE = "native_x13_structure"
_REFRESH = "native_x13_refresh"


def _integer(value, name):
    return _fixed_integer(value, name, _STRUCTURE)


def _save_release(result, data, options):
    """Keep the original estimation choices before replacing gaps with fitted levels."""
    if "fixed_coefficients" in options:
        result["fixed_coefficients"] = options["fixed_coefficients"]
    if "estimation" in options and options["estimation"] != [0, len(data)]:
        result["estimation"] = options["estimation"]
    missing = sum(map(isnan, data))
    if missing:
        result["n_missing"] = missing
    result["series"] = result["preadjustment"]["a1"].copy() if missing else data


def _estimation_span(previous, orders):
    n = len(previous["series"])
    span = [_integer(i, "estimation") for i in
            _ordered_vector(previous.get("estimation", [0, n]), "estimation", _STRUCTURE)]
    if len(span) != 2 or not 0 <= span[0] < span[1] <= n:
        raise ValueError("Invalid saved estimation span.")
    # Older fits discarded restricted windows and the count of interpolated
    # gaps. A reduced sample size alone cannot identify the original dates.
    missing = _integer(previous.get("n_missing", 0), "n_missing")
    effective = _integer(previous["likelihood"]["effective"], "effective")
    lost = orders["d"] + previous["frequency"] * orders["bd"] + missing
    if missing < 0 or span[1] - span[0] != effective + lost:
        raise ValueError("Refit the original release to verify its estimation span.")
    return span if span != [0, n] else None


def _calendar(previous):
    selected = previous.get("selected_calendar")
    if not isinstance(selected, Mapping):
        if previous.get("calendar", {}).get("fixed"):
            raise ValueError("Refresh requires a selected stock calendar without specified coefficients.")
        raise ValueError("Refit the original release to obtain its selected calendar.")
    if any(selected.get(k) for k in ("stock_day", "julian_easter", "length_of_period")):
        raise ValueError("Refresh requires a stock trading-day, leap-year and Gregorian Easter calendar.")
    terms = _ordered_vector(selected["terms"], "calendar terms", _STRUCTURE)
    clustering = _integer(selected["clustering"], "clustering") if "td" in terms else -1
    easter = _integer(selected["easter_duration"], "easter_duration")
    if not -1 <= clustering <= 8 or not 0 <= easter <= 25:
        raise ValueError("Invalid selected calendar.")
    # Each retained day grouping contributes one contrast per non-reference group.
    contrasts = (1, 1, 1, 2, 2, 3, 3, 5, 6)[clustering] if clustering >= 0 else 0
    leap = "lp" in terms
    if terms != ["td"] * contrasts + ["lp"] * leap + ["easter"] * bool(easter):
        raise ValueError("The selected calendar terms do not match the stock calendar.")
    return dict(terms=terms, clustering=clustering, leap_column=leap,
                leap_adjust=_request_flag(selected["leap_adjust"], "leap_adjust", _STRUCTURE),
                easter_duration=easter)


def _filters(previous, log):
    if not isinstance(previous.get("x11"), Mapping):
        raise ValueError("Refit the original release to obtain its requested X-11 filters.")
    source = previous["x11"]
    keys = ("seasonal", "trend_length", "sigma", "msr_policy", "lower_sigma", "upper_sigma",
            "forecast", "backcast")
    x11 = {k: deepcopy(source[k]) for k in keys}
    mode = source["mode"]
    expected = "multiplicative" if log else "additive"
    allowed = (expected, "pseudo_additive", "log_additive") if log else (expected, "pseudo_additive")
    fit = previous.get("fit", {})
    if (mode not in allowed or previous.get("mode", mode) != mode or
            not isinstance(fit, Mapping) or fit.get("mode_effective", mode) != mode):
        raise ValueError("The effective X-11 mode disagrees with the fitted transformation.")
    if mode != expected:
        x11["mode"] = mode
    if source.get("control"):
        x11["control"] = deepcopy(dict(source["control"]))
    x11["seasonal"] = _ordered_vector(x11["seasonal"], "seasonal", _STRUCTURE)
    if len(x11["seasonal"]) != previous["frequency"]:
        raise ValueError("Expected one seasonal filter per calendar period.")
    for key in ("backcast", "forecast", "trend_length"):
        if _integer(x11[key], key) < 0:
            raise ValueError(f"Invalid locked X-11 {key}.")
    for key in ("backcast", "forecast"):
        if x11[key] != previous["effective_" + key]:
            raise ValueError(f"Inconsistent X-11 {key} horizon.")
    return x11


def _fixed_coefficients(previous, orders):
    # Older saved fits contain the number of free parameters but not their
    # positions. Never guess which estimates were supplied by the caller.
    n = sum(orders[key] for key in ("p", "q", "bp", "bq"))
    estimated = _integer(previous["likelihood"]["estimated"], "estimated")
    nfixed = n + 1 + len(previous["regression_covariance"]) - estimated
    if "fixed_coefficients" not in previous:
        if nfixed:
            raise ValueError("Refit the original release to recover its fixed SARIMA coefficients.")
        return []
    values = _ordered_vector(previous["fixed_coefficients"], "fixed_coefficients", _STRUCTURE)
    if len(values) != n or sum(v is not None for v in values) != nfixed:
        raise ValueError("Inconsistent fixed SARIMA coefficient count.")
    fitted = [v for block in previous["coefficients"] for v in block]
    for i, value in enumerate(values):
        if value is not None:
            values[i] = _finite_number(value, "fixed_coefficients", _STRUCTURE)
            if len(fitted) != n or fitted[i] != values[i]:
                raise ValueError("The fixed SARIMA coefficients disagree with the fitted model.")
    return values if nfixed else []


def native_x13_structure(previous):
    """Extract the structure and constraints of a successful stock X-13 fit.

    The snapshot retains SARIMA orders, transformation, drift decision,
    selected calendar, dated outliers and requested X-11 settings. When
    constrained, fixed_coefficients lists AR, MA, seasonal AR and seasonal
    MA values in order, with None for each free coefficient. Outlier
    positions are zero-based. A restricted estimation window appears as
    estimation=[begin, end], with an exclusive end. Automatic filters can select new lengths
    during a refresh. Fits with external regressors, fixed calendar terms
    or non-stock calendar effects are outside the supported scope.
    """
    if not isinstance(previous, Mapping) or previous.get("status") != "available":
        raise ValueError("Supply an available native X-13 fit.")
    if (previous.get("scope") not in ("stock_estimated_x13_fit", "automatic_spec_x13_fit_only")
            or previous.get("external_regression") is not None or not previous.get("preprocessing", True)):
        raise ValueError("Refresh requires a stock native X-13 decomposition.")
    try:
        calendar = _calendar(previous)
        log = _request_flag(previous["log"], "log", _STRUCTURE)
        mean = _request_flag(previous["mean"], "mean", _STRUCTURE)
        orders = {k: _integer(previous[k], k) for k in ("p", "d", "q", "bp", "bd", "bq")}
        if any(not 0 <= v <= (2 if k in ("d", "bd") else 16) for k, v in orders.items()):
            raise ValueError("Invalid locked SARIMA orders.")
        variables = _ordered_vector(previous["variables"], "variables", _STRUCTURE)
        names = [v["name"] for v in variables]
        types = [_integer(v["type"], "type") for v in variables]
        positions = [_integer(v["position"], "position") for v in variables]
        if (any(not isinstance(name, str) or not name for name in names) or
                any(t not in range(4) for t in types) or
                any(not 0 <= i < len(previous["series"]) for i in positions)):
            raise ValueError("Invalid locked outlier type or position.")
        structure = dict(orders=orders, log=log, mean=mean, calendar=calendar, outliers=names,
                         types=types, positions=positions,
                         tcrate=_finite_number(previous["tcrate"], "tcrate", _STRUCTURE),
                         x11=_filters(previous, log))
        fixed = _fixed_coefficients(previous, orders)
        if fixed:
            structure["fixed_coefficients"] = fixed
        span = _estimation_span(previous, orders)
        if span:
            structure["estimation"] = span
        return structure
    except KeyError as exc:
        raise ValueError(f"Incomplete X-13 fit, missing {exc.args[0]}.") from exc


def _regression_names(structure):
    counts = {}
    terms = (["mean"] if structure["mean"] else []) + structure["calendar"]["terms"] + structure["outliers"]
    for term in terms:
        count = counts.get(term, 0)
        yield f"{term}.{count}" if count else term
        counts[term] = count + 1


def native_x13_refresh(series, previous, *, start_year=None, start_period=None, start_month=None, frequency=None):
    """Re-estimate a selected stock X-13 model on a revised or extended series.

    Pass a previous successful x13_estimated or x13_automatic fit. The
    complete series must cover the original span. Omitted dates and frequency
    inherit the previous fit's calendar. Specify either start_period or its
    alias start_month, using the quarter number for quarterly observations.

    A restricted estimation window keeps both original endpoints. A full
    window grows with the release. X-11 always uses the complete series.
    Only free coefficients are re-estimated. Keep the selected fit as
    previous for each update until the next model selection.
    Return adjusted levels, their domain, constrained ARIMA coefficients
    in the all-plus polynomial convention, named regression coefficients
    and the retained structure. Re-estimation uses a fixed design, so replay
    on unchanged data can differ slightly from initial model selection.
    """
    structure = native_x13_structure(previous)
    data = _finite_vector(series, "series", _REFRESH)
    domain = previous.get("domain")
    if not isinstance(domain, Mapping) or "series" not in previous:
        raise ValueError("Supply an X-13 fit with its original dated series.")
    if start_period is not None and start_month is not None:
        raise ValueError("Specify only one of start_period and start_month.")
    old_year = _fixed_integer(domain.get("start_year"), "start_year", _REFRESH)
    old_period = _fixed_integer(domain.get("start_period", domain.get("start_month")), "start_period", _REFRESH)
    old_frequency = _fixed_integer(previous["frequency"], "frequency", _REFRESH)
    given = (start_year, start_period if start_period is not None else start_month, frequency)
    original = (old_year, old_period, old_frequency)
    if (len(data) < len(previous["series"]) or domain.get("length") != len(previous["series"]) or
            domain.get("frequency", old_frequency) != old_frequency or
            any(v is not None and _fixed_integer(v, name, _REFRESH) != old
                for v, old, name in zip(given, original, ("start_year", "start_period", "frequency")))):
        raise ValueError("Refresh requires the same start and frequency, covering the original series.")
    result = _kalos._x13_refresh(data, old_frequency, old_year, old_period, structure)
    result["regression"] = dict(zip(_regression_names(structure), result["regression"], strict=True))
    result["structure"] = structure
    result["domain"] = dict(start_year=old_year, start_period=old_period, frequency=old_frequency, length=len(data))
    return result
