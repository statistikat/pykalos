"""Seasonal and trading-day diagnostics and TRAMO preprocessing decisions."""
import math
from . import _kalos
from ._validation import _finite_vector, _fixed_integer, _request_flag, _request_series


def seasonal_spectral_peaks(series, *, frequency=12):
    """Test monthly or quarterly observations without further differencing.

    Each dot-separated pair marks the autoregressive (a/A) and Tukey (t/T)
    peaks at the 90%/99% levels. A dash means no peak. Return None if either
    test is unavailable, including below 80 monthly or 45 quarterly values.
    """
    op = "seasonal_spectral_peaks"
    return _kalos._seasonal_spectral_peaks(_finite_vector(series, "series", op),
                                            _fixed_integer(frequency, "frequency", op))


def monthly_adjusted_seasonality(series, differencing_order, mean=True):
    """Test observed, model-scale adjusted values for residual seasonality."""
    data = _finite_vector(series, "series", "monthly_adjusted_seasonality")
    order = _fixed_integer(differencing_order, "differencing_order", "monthly_adjusted_seasonality")
    return _kalos._adjusted_seasonality(data, order, _request_flag(mean, "mean", "monthly_adjusted_seasonality"))


def native_residual_trading_days_tests(sa, irregular, start_year, start_month, frequency=12):
    """Return full-span and last-span trading-day F tests on the model scale.

    Both components start in the same calendar month. For quarterly data
    pass frequency=4 and the first month of the quarter (1, 4, 7 or 10).
    """
    op = "native_residual_trading_days_tests"
    return _kalos._residual_trading_days_tests(_finite_vector(sa, "sa", op), _finite_vector(irregular, "irregular", op),
                                              _fixed_integer(start_year, "start_year", op),
                                              _fixed_integer(start_month, "start_month", op),
                                              _fixed_integer(frequency, "frequency", op))


def attach_td(result, sa, irregular, year, month, frequency, log=False):
    if min(len(sa), len(irregular)) <= 8:
        return
    try:
        if log:
            sa = list(map(math.log, sa))
            irregular = list(map(math.log, irregular))
        tests = native_residual_trading_days_tests(sa, irregular, year, month, frequency)
    except (ValueError, RuntimeError, OverflowError):
        return
    result["diagnostics"].update({"td.ftest.sa": tests["td-sa-all"], "td.ftest.i": tests["td-i-all"]})


def attach_x13_td(result, tables, year, period, frequency, log):
    if not tables or "finalSA" not in result or year is None:
        return
    # X-13 uses a one-based period. SEATS rows already use calendar months.
    month = 1 + (period - 1) * (12 // frequency)
    n = len(result["finalSA"])
    def observed(values):
        start = 0 if len(values) == n else result.get("effective_backcast", 0)
        return values[start:start+n]
    attach_td(result, observed(tables["d11"]), observed(tables["d13"]), year, month, frequency, log)


def tramo_prepare_model(series, template, *, start_year=1990, start_month=1, frequency=12):
    """Prepare TRAMO from ordered real observations. None and NaN mark gaps.

    Missing positions are zero-based. With frequency=4, start_month is the
    one-based quarter number.
    """
    op = "tramo_prepare_model"
    values = _request_series(series, "series", op, allow_boolean=False, allow_missing=True)
    return _kalos._tramo_prepare_model(values, template, _fixed_integer(start_year, "start_year", op),
                                       _fixed_integer(start_month, "start_month", op),
                                       _fixed_integer(frequency, "frequency", op))


def tramo_differencing_decision(series, orders=None, *, frequency=12, mean=True, log=False, seasonal=True, initial_round=True):
    keys = ("p", "d", "q", "bp", "bd", "bq")
    orders = dict.fromkeys(keys, 0) if orders is None else orders
    if set(orders) != set(keys):
        raise ValueError("orders must specify p, d, q, bp, bd and bq")
    op = "tramo_differencing_decision"
    values = [_fixed_integer(orders[key], key, op) for key in keys]
    if any(not 0 <= v <= limit for v,limit in zip(values, (2,2,2,1,1,1))):
        raise ValueError("orders exceed the supported TRAMO range")
    return _kalos._tramo_differencing(_finite_vector(series, "series", op), frequency, values,
                                      *[_request_flag(v,k,op) for k,v in (("mean",mean),("log",log),
                                                                           ("seasonal",seasonal),("initial_round",initial_round))])
