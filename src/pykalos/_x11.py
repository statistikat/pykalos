"""Individual X-11 filters and selection steps for monthly and quarterly observations."""
from . import _kalos
from ._validation import _request_series

_FILTERS = {"stable": 0, "s3x1": 1, "s3x3": 3, "s3x5": 5, "s3x9": 9, "s3x15": 15}
_STAGES = ("b_initial", "b_final", "c_initial", "c_final", "d_initial", "d_final")


_FILTER_NAMES = {code: name for name, code in _FILTERS.items()}


def _series(values, operation, field="series"):
    return _request_series(values, field, operation, allow_boolean=False, allow_missing=True)


def _requests(filters, frequency):
    if frequency not in (4, 12):
        raise ValueError("frequency must be 4 or 12")
    if isinstance(filters, dict) and set(filters) == set(range(1, frequency+1)):
        return [filters[i] for i in range(1, frequency+1)]
    if isinstance(filters, dict):
        if filters.get("frequency") != frequency or filters.get("status") != "available":
            raise ValueError("provide a resolved seasonal plan of matching frequency")
        filters = filters["resolved_filters"]
    items = [filters] if isinstance(filters, str) else list(filters)
    if len(items) == 1:
        return items * frequency
    if len(items) != frequency:
        raise ValueError("provide one seasonal request or one per calendar period")
    return items


def _fixed_filters(filters, frequency):
    filters = _requests(filters, frequency)
    try:
        return [_FILTERS[name] for name in filters]
    except KeyError as exc:
        raise ValueError(f"unknown fixed seasonal filter {exc.args[0]}") from exc


def _filter(type, length):
    if type == "henderson" and length is not None:
        return _kalos._FilterKind.henderson, length
    if length is None and type == "trend":
        return _kalos._FilterKind.trend, 0
    if length is None and type in _FILTERS and type != "stable":
        return _kalos._FilterKind.seasonal, _FILTERS[type]
    raise ValueError("expected trend, a seasonal filter, or henderson with a length")


def _left(side):
    if side not in ("left", "right"):
        raise ValueError("side must be left or right")
    return side == "left"


def _relative(mode):
    if mode not in ("additive", "log_additive", "multiplicative", "pseudo_additive"):
        raise ValueError("unknown X-11 mode")
    return mode in ("multiplicative", "pseudo_additive")


def x11_filter_spec(type, frequency, length=None):
    kind, size = _filter(type, length)
    return _kalos._filter_spec(kind, frequency, size)


def x11_musgrave_spec(frequency, length, available, ic_ratio, side="right"):
    return _kalos._musgrave_spec(frequency, length, available, _left(side), ic_ratio)


def x11_seasonal_spec(type, frequency, available, side="right"):
    filters = _fixed_filters([type], frequency)
    return _kalos._seasonal_spec(frequency, filters[0], available, _left(side))


def x11_filter(series, type, length=None, *, frequency=12, endpoints="none", ic_ratio=None):
    kind, size = _filter(type, length)
    result = _kalos._filter_spec(kind, frequency, size)
    series = _series(series, "x11_filter")
    if endpoints != "musgrave" and ic_ratio is not None:
        raise ValueError("ic_ratio applies only to Musgrave endpoints")
    if endpoints == "none":
        values = _kalos._symmetric(series, kind, frequency, size)
    elif endpoints == "musgrave" and type == "henderson":
        values = _kalos._musgrave(series, frequency, size, ic_ratio)
    elif endpoints == "mean" and type == "trend":
        padded = _kalos._mean_endpoints(series, frequency)
        values = padded.pop("values")
        result.update(padded)
    elif endpoints == "seasonal" and kind == _kalos._FilterKind.seasonal:
        values = _kalos._seasonal_endpoints(series, frequency, size)
    else:
        raise ValueError("invalid endpoint policy for this filter")
    return dict(result, **values)


def x11_seasonal_process(series, filters, *, frequency=12, start_period=1, short_series="x11"):
    if short_series not in ("x11", "reject"):
        raise ValueError("short_series must be x11 or reject")
    return _kalos._seasonal_process(_series(series, "x11_seasonal_process"), frequency, start_period,
                                    _fixed_filters(filters, frequency), short_series == "reject")


def x11_trend_policy(frequency, ic_ratio=None, length=None):
    if (ic_ratio is None) == (length is None):
        raise ValueError("supply either ic_ratio or length")
    if length is None:
        length = _kalos._henderson_select(frequency, ic_ratio)
    return dict(selected_length=length, frequency=frequency, pilot_length=frequency+1,
                comparison_ic_ratio=ic_ratio, selection="fixed_length" if ic_ratio is None else "automatic_ic",
                endpoint_ic_ratio=_kalos._henderson_ratio(frequency, length))


def x11_trend_select(series, *, frequency=12, mode="additive", backcasts=0, forecasts=0):
    return _kalos._trend_select(_series(series, "x11_trend_select"), frequency, _relative(mode), backcasts, forecasts)


def x11_seasonal_plan(frequency, filters, stage):
    filters = _requests(filters, frequency)
    result = _kalos._seasonal_plan(frequency, filters, _STAGES.index(stage.lower()))
    base = [_FILTER_NAMES[code] for code in result["base_filters"]]
    pending = result["requires_msr"]
    return dict(result, frequency=frequency, requested_filters=filters, stage=stage,
                base_filters=base, resolved_filters=[None] * frequency if pending else base.copy(),
                resolution_reasons=result.pop("resolutions"), status="requires_msr" if pending else "available")


def _msr_relative(mode):
    _relative(mode)
    return mode == "multiplicative"


def x11_msr_table(seasonal, irregular, *, frequency=12, start_period=1, mode="additive"):
    return _kalos._msr_table(_series(seasonal, "x11_msr_table", "seasonal"),
                             _series(irregular, "x11_msr_table", "irregular"),
                             frequency, start_period, _msr_relative(mode))


def x11_msr_policy(ratio):
    band = _kalos._msr_policy(ratio)
    return dict(band=band, ratio=ratio, status="available" if band in _FILTERS else "ambiguous",
                selected_filter=band if band in _FILTERS else None)


def x11_msr_pilot(series, *, frequency=12, mode="additive"):
    return _kalos._msr_pilot(_series(series, "x11_msr_pilot"), frequency, _msr_relative(mode))


def x11_msr_select(series, *, frequency=12, start_period=1, mode="additive",
                   iteration_policy="jdplus", backcasts=0, forecasts=0, max_iterations=1000):
    result = _kalos._msr_select(_series(series, "x11_msr_select"), frequency, start_period,
                                _msr_relative(mode), iteration_policy, backcasts, forecasts, max_iterations)
    return dict(result, frequency=frequency, iteration_policy=iteration_policy,
                selected_filter=_FILTER_NAMES[result["selected_filter"]] if result["status"] == "available" else None)


def x11_msr_resolve(plan, selection):
    if not plan["requires_msr"] or plan["frequency"] != selection["frequency"]:
        raise ValueError("a pending plan and selection of the same frequency are required")
    result = dict(plan, msr_status=selection["status"], msr_selection=selection)
    if selection["status"] == "available":
        if selection["selected_filter"] not in ("s3x3", "s3x5", "s3x9"):
            raise ValueError("invalid MSR selection")
        reason = "msr_default" if selection["using_default"] else "msr_selected"
        result.update(requires_msr=False, status="available", resolution_reasons=[reason] * plan["frequency"],
                      resolved_filters=[selection["selected_filter"]] * plan["frequency"])
    return result


def x11_seasonal_normalize(series, filters, *, frequency=12, start_period=1, extend=0, mode="additive"):
    if mode != "additive":
        raise ValueError("seasonal normalization requires additive mode")
    return _kalos._seasonal_normalize(_series(series, "x11_seasonal_normalize"), frequency, start_period,
                                      _fixed_filters(filters, frequency), extend)


def x11_initial_additive(series, filters, *, frequency=12, start_period=1, mode="additive"):
    if mode != "additive":
        raise ValueError("initial tables require additive mode")
    result = _kalos._initial_additive(_series(series, "x11_initial_additive"), frequency, start_period,
                                      _fixed_filters(filters, frequency))
    result["tables"] = {key: result.pop(field) for key, field in
                        (("B1", "input"), ("B2", "trend"), ("B3", "seasonal_irregular"), ("B4d", "irregular"))}
    result["tables"]["B4a"] = result["seasonal"]["values"]
    result["tables"]["B4anorm"] = result["normalization"]["values"]
    result["status"] = ("available" if any(not missing for missing in result["tables"]["B4d"]["missing"])
                        else "no_available_outputs")
    return result
