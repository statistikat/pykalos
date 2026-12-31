"""Normalize model controls before either a scalar or a batched native fit."""
from collections.abc import Mapping
from ._validation import (_finite_number, _finite_vector, _fixed_integer,
                          _ordered_vector, _request_flag)

_COMMON = set("""orders transform mean outliers estimation detection outlier_types
    tcrate critical_value precision robust_transform allow_endpoint_gaps
    fixed_mean user_coefficients user_effects easter""".split())
_X13 = set("""fixed_td fixed_lp fixed_easter fixed_coefficients preprocessing
    aicc trading_days retain_trading_days julian_easter td_length_of_period
    period_adjustment calendar_test stock_day td_clustering td_leap_year
    td_auto_adjust easter_duration easter_test_duration seasonal seasonal_component
    exclude_forecasts calendar_sigma bias sigma_groups mode trend_length lower_sigma
    upper_sigma forecast backcast max_round""".split())
_TRAMO = set("""calendar seats unit_root_limit fct ml_outliers fixed_parameters
    initial_parameters ami_compare accept_airline pcr tsig reduce_va cancel ub1 ub2
    regressors unallocated unallocated_effect fixed_effect fixed_drift""".split())
_FLAGS = set("""mean preprocessing allow_endpoint_gaps robust_transform ml_outliers
    ami_compare accept_airline fixed_drift easter trading_days retain_trading_days julian_easter
    td_length_of_period td_leap_year td_auto_adjust seasonal_component exclude_forecasts
    easter_test julian automatic auto_adjust""".split())
_INTS = set("""stock_day tested_td duration period_adjustment td_clustering easter_duration
    easter_test_duration trend_length forecast backcast max_round""".split())
_CHOICES = {
    "transform": ("auto", "none", "log"),
    "calendar_test": ("Aic", "Bic", "WaldTest"),
    "mode": ("undefined", "additive", "multiplicative", "log_additive", "pseudo_additive"),
    "calendar_sigma": ("none", "all", "select", "signif"),
    "bias": ("legacy", "ratio", "smooth"),
    "td": ("None", "WorkingDays", "TradingDays", "TD2c", "TD3", "TD3c", "TD4"),
    "lp": ("None", "LeapYear", "LengthOfPeriod"),
    "adjust": ("None", "LeapYear", "LengthOfPeriod"),
    "criterion": ("FTest", "Aic", "Bic"),
    "test": ("None", "Joint_F", "Separate_T"),
    "algorithm": ("Burman", "KalmanSmoother"),
    "approximation": ("None", "Legacy", "Noisy"),
}
_CALENDAR = set("""td lp adjust criterion test easter easter_test julian automatic
    auto_adjust duration ptest tested_td stock_day fixed_td fixed_lp fixed_easter""".split())
_SEATS = set("""ma_boundary trend_boundary seas_boundary seas_boundary_unique bias
    seas_tolerance approximation algorithm""".split())
_UNIT = set("""ma_boundary trend_boundary seas_boundary seas_boundary_unique unit_root_limit
    pcr reduce_va cancel ub1 ub2 ptest""".split())
_OUTLIERS = ("AO", "LS", "TC", "SO")


def _block(obj, keys, label):
    if not isinstance(obj, Mapping):
        raise TypeError(f"{label} must be a mapping")
    for key in obj:
        if key not in keys:
            raise ValueError(f"unknown {label} option {key!r}")
    return dict(obj)


def _choice(value, choices, field):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{field} must be one of {', '.join(choices)}")
    return value


def _scalar(k, x, group):
    if k == "easter" and group == "calendar":
        return _choice(x, ("Unused", "Standard", "IncludeEaster", "IncludeEasterMonday"), k)
    if k in _FLAGS or (k == "bias" and group == "seats"):
        return _request_flag(x, k, group)
    if k in _CHOICES:
        return _choice(x, _CHOICES[k], k)
    if k in _INTS:
        v = _fixed_integer(x, k, group)
        if k not in ("forecast", "backcast") and v < 0:
            raise ValueError(f"{k} must not be negative")
        if k == "duration" and not 1 <= v <= 25:
            raise ValueError("duration must be from 1 to 25")
        if k == "stock_day" and not (int(group == "calendar") <= v <= 31):
            raise ValueError("invalid stock_day")
        if k in ("tested_td", "easter_test_duration", "max_round") and v == 0:
            raise ValueError(f"{k} must be positive")
        if (k == "period_adjustment" and v > 2) or (k == "td_clustering" and v > 8):
            raise ValueError(f"invalid {k}")
        return v
    if k in ("fixed_parameters", "fixed_coefficients", "fixed_td"):
        if k == "fixed_td" and not hasattr(x, "__iter__"):
            x = [x]
        result = [None if v is None else _finite_number(v, k, group)
                  for v in _ordered_vector(x, k, group)]
        if k == "fixed_td" and not result:
            raise ValueError("fixed_td must not be empty")
        return result
    v = _finite_number(x, k, group)
    if k in _UNIT and not 0 <= v <= 1:
        raise ValueError(f"{k} must be in [0, 1]")
    if k == "seas_tolerance" and not 0 <= v <= 10:
        raise ValueError("seas_tolerance must be in [0, 10]")
    if k == "tcrate" and not 0 < v < 1:
        raise ValueError("tcrate must be strictly between zero and one")
    if (k == "precision" and v <= 0) or (k in ("critical_value", "fct", "tsig") and v < 0):
        raise ValueError(f"invalid {k}")
    return v


def _terms(terms, n):
    result, seen = [], set()
    for entry in _ordered_vector(terms, "outliers", "control"):
        term = _block(entry, {"type", "position", "coefficient"}, "outlier")
        typ = _choice(term.get("type"), _OUTLIERS, "type")
        pos = _fixed_integer(term.get("position"), "position", "outlier")
        if not 0 <= pos < n or (typ, pos) in seen:
            raise ValueError("outliers require unique types and positions within the series")
        seen.add((typ, pos))
        term["position"] = pos
        if "coefficient" in term:
            term["coefficient"] = _finite_number(term["coefficient"], "coefficient", "outlier")
        result.append(term)
    return result


def controls(options, n, frequency, *, tramo=False):
    """Return a new native request. Input spans follow Python slice conventions."""
    if options is None:
        return {}
    out = _block(options, _COMMON | (_TRAMO if tramo else _X13), "control")
    for k, x in out.items():
        if k in ("calendar", "seats"):
            block = _block(x, _CALENDAR if k == "calendar" else _SEATS, k)
            out[k] = {field: _scalar(field, val, k) for field, val in block.items()}
        elif k in ("estimation", "detection", "orders", "sigma_groups"):
            v = [_fixed_integer(a, k, "control") for a in _ordered_vector(x, k, "control")]
            if k == "orders":
                if len(v) != 6 or not all(0 <= a < n for a in v):
                    raise ValueError("orders must contain six nonnegative orders below the sample length")
            elif k == "sigma_groups":
                if len(v) != frequency or not all(a in (1, 2) for a in v):
                    raise ValueError("sigma_groups needs one group, either 1 or 2, per period")
            elif k == "estimation" or v:
                if len(v) != 2 or not 0 <= v[0] < v[1] <= n:
                    raise ValueError(f"{k} must be a nonempty [begin, end) span within the series")
                if tramo and k == "estimation" and v[1] - v[0] < (22 if frequency == 4 else 24):
                    raise ValueError("TRAMO estimation span is too short")
            out[k] = v
        elif k == "outliers":
            out[k] = _terms(x, n)
        elif k in ("outlier_types", "user_effects", "seasonal"):
            v = _ordered_vector(x, k, "control")
            if not all(isinstance(a, str) for a in v):
                raise TypeError(f"{k} must contain strings")
            if k == "outlier_types" and (len(v) != len(set(v)) or not set(v) <= set(_OUTLIERS)):
                raise ValueError("outlier_types must contain unique AO, LS, TC or SO codes")
            if k == "seasonal" and len(v) != frequency:
                raise ValueError("seasonal must contain one filter name per period")
            out[k] = v
        elif k == "unallocated":
            out[k] = [_request_flag(v, k, "control") for v in _ordered_vector(x, k, "control")]
        elif k == "regressors":
            out[k] = [_finite_vector(col, k, "control") for col in _ordered_vector(x, k, "control")]
            if not out[k]:
                raise ValueError("regressors requires at least one column")
        elif k in ("fixed_effect", "unallocated_effect", "initial_parameters", "user_coefficients"):
            out[k] = _finite_vector(x, k, "control")
            if k.endswith("_effect") and len(out[k]) != n:
                raise ValueError(f"{k} must have one value per observation")
        else:
            out[k] = _scalar(k, x, "control")
    if ("sigma_groups" in out) != (out.get("calendar_sigma") == "select"):
        raise ValueError("calendar_sigma='select' and sigma_groups must be supplied together")
    params = "fixed_parameters" if tramo else "fixed_coefficients"
    if params in out:
        p, _, q, bp, _, bq = out.get("orders", (0, 1, 1, 0, 1, 1))
        if len(out[params]) != p + q + bp + bq:
            raise ValueError(f"{params} must have one entry per ARMA coefficient")
    if "initial_parameters" in out:
        fixed = out.get(params, [])
        if len(fixed) != len(out["initial_parameters"]) or all(v is None for v in fixed):
            raise ValueError("initial_parameters require matching fixed_parameters")
    return out


def endpoint_flag(options):
    if not isinstance(options, Mapping):
        return False
    return _request_flag(options.get("allow_endpoint_gaps", False), "allow_endpoint_gaps", "control")
