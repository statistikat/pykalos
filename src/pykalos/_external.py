"""Named regressors and fixed effects shared by the X-13 and TRAMO fits."""
from collections.abc import Mapping
from dataclasses import dataclass
from math import exp, isfinite, sqrt
from warnings import warn

from . import _kalos
from ._preparation import _date
from ._validation import _finite_number, _finite_vector, _ordered_vector

_EFFECTS = ("Undefined", "Series", "Trend", "Seasonal", "SeasonallyAdjusted",
            "Irregular", "CalendarEffect")
_OUTLIER_EFFECT = {"AO": "Irregular", "LS": "Trend", "TC": "Irregular", "SO": "Seasonal"}


def _columns(arg, label, start, frequency):
    if arg is None:
        return []
    if isinstance(arg, Mapping):
        if "name" in arg and "values" in arg and isinstance(arg["name"], str):
            arg = [arg]
        else:
            rows = []
            for name, column in arg.items():
                if isinstance(column, Mapping):
                    if set(column) - {"values", "start"}:
                        raise ValueError(f"{label} columns accept only start and values")
                    rows.append(dict(column, name=name))
                else:
                    rows.append(dict(name=name, values=column))
            arg = rows
    result = []
    for row in _ordered_vector(arg, label, "regression"):
        if (not isinstance(row, Mapping) or not {"name", "values"} <= row.keys()
                or set(row) - {"name", "start", "values"}):
            raise ValueError(f"{label} expects named columns with values and an optional start")
        name = row["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("regressor names must be nonempty strings")
        date = _date(row.get("start", start), name)
        if not 1 <= date[1] <= frequency:
            raise ValueError(f"{name} must start within the calendar year")
        values = _finite_vector(row["values"], name, "regression")
        result.append(dict(name=name, start=date, values=values))
    if not result:
        raise ValueError(f"{label} requires at least one named column")
    return result


def _extend(col, year, period, f, n, nb, nf):
    y, p = col["start"]
    offset = (year-y)*f + period-p
    values = col["values"]
    if offset < 0 or offset+n > len(values):
        raise ValueError(f"{col['name']} must cover every observation")
    left, right = offset-nb, offset+n+nf
    return ([0.] * max(0, -left) + values[max(0, left):right]
            + [0.] * max(0, right-len(values)))


def _decay(rate, exponent):
    # R evaluates small integral powers by successive multiplication.
    # Cubing the monthly rate also sets X-13's quarterly rate.
    if exponent < 0:
        return 0.
    if exponent == 3:
        return rate * rate * rate
    if exponent == 4:
        return rate * rate * rate * rate
    return rate ** exponent


def _outlier(term, n, nb, nf, f, rate):
    kind = term["type"]
    k = range(-nb-term["position"], n+nf-term["position"])
    if kind == "AO":
        return [float(j == 0) for j in k]
    if kind == "LS":
        return [-float(j < 0) for j in k]
    if kind == "SO":
        return [0. if j >= 0 else (1. if j % f == 0 else -1./(f-1)) for j in k]
    return [v if v >= 1e-15 else 0. for v in (_decay(rate, j) for j in k)]


def _drift(orders, n, nb, nf, f):
    _, d, _, _, bd, _ = orders
    degree = d + f*bd
    if n <= degree:
        raise ValueError("fixed_mean differencing must leave observations")
    if not degree:
        return [1.] * (nb+n+nf)
    values = [1.] * (n+nf-degree)
    for lag in [1]*d + [f]*bd:
        values = [0.]*lag + values
        for i in range(lag, len(values)):
            values[i] += values[i-lag]
    return [0.]*nb + values


def _td_options(ntd, test, opts, tramo):
    tests = [test] if isinstance(test, str) else _ordered_vector(test, "td_test", "regression")
    allowed = ("None", "Joint_F", "Separate_T") if tramo else ("None", "Joint_F", "Add", "Remove")
    if (not all(isinstance(t, str) and t in allowed for t in tests) or len(tests) != len(set(tests))
            or (len(tests) != 1 if tramo else sum(t != "Joint_F" for t in tests) != 1)):
        raise ValueError(f"invalid td_test, expected a selection from {allowed}")
    if not ntd:
        if tests != ["None"]:
            raise ValueError("td_test requires td columns")
        return
    if tramo:
        calendar = opts.setdefault("calendar", {})
        if any(k in calendar for k in ("tested_td", "stock_day", "fixed_td", "fixed_lp", "criterion")):
            raise ValueError("external td columns conflict with calendar trading-day settings")
        calendar.update(td="None", lp="None", automatic=False)
        if tests != ["None"]:
            calendar.update(tested_td=ntd, test=tests[0])
    else:
        opts.update(trading_days="None" not in tests, retain_trading_days="None" in tests,
                    td_leap_year=False, td_auto_adjust=False)


def prepare_design(data, year, period, frequency, backcast, forecast, td, user, td_test,
                   opts, *, tramo=False, tcrate=0.7):
    """Populate an owned native request and retain the information needed for its result."""
    if not opts and td is None and user is None and isinstance(td_test, str) and td_test == "None":
        return None
    if opts.get("preprocessing") is False and not all(map(isfinite, data)):
        raise ValueError("X-11 without preprocessing requires complete observations")
    if frequency not in (4, 12) or not 1 <= period <= frequency:
        raise ValueError("controlled fits need monthly or quarterly data and a valid start period")
    f, n = frequency, len(data)
    nb, nf = (v if v >= 0 else -v*f for v in (opts.get("backcast", backcast), opts.get("forecast", forecast)))
    if nb+n+nf >= 2**31:
        raise ValueError("extended design exceeds the native index range")
    if tramo and "easter" in opts:
        opts.setdefault("calendar", {})["easter"] = "Standard" if opts.pop("easter") else "Unused"
    start = year, period
    td = _columns(td, "td", start, f)
    user = _columns(user, "user", start, f)
    columns = td + user
    if len({c["name"] for c in columns}) != len(columns):
        raise ValueError("regressor names must be unique across td and user")
    _td_options(len(td), td_test, opts, tramo)
    user_beta = opts.pop("user_coefficients", [0.]*len(user))
    effects = opts.pop("user_effects", ["Irregular"]*len(user))
    if len(user_beta) != len(user) or len(effects) != len(user) or any(x not in _EFFECTS for x in effects):
        raise ValueError("supply one coefficient and valid effect per user column")

    begin, end = opts.get("estimation", (0, n))
    fixed, free = [], []
    for term in opts.get("outliers", []):
        if term.get("coefficient", 0):
            fixed.append(term)
        elif not tramo or begin <= term["position"] < end:
            free.append(dict(type=term["type"], position=term["position"]))
    if "outliers" in opts:
        opts["outliers"] = free
    drift = opts.pop("fixed_mean", None)
    if not columns and not fixed and drift is None:
        if "regressors" in opts:
            _kalos._check_design([v[nb:nb+n] for v in opts["regressors"]])
        return None
    if {"regressors", "unallocated", "fixed_effect", "unallocated_effect"} & opts.keys():
        raise ValueError("supply regressors and fixed effects only once")
    if tramo and columns and not all(map(isfinite, data)):
        raise ValueError("external TRAMO regressors require finite observations")
    design = [_extend(c, year, period, f, n, nb, nf) for c in columns]
    beta = [0.]*len(td) + user_beta
    effects = ["CalendarEffect"]*len(td) + effects
    classes = [1]*len(td) + [3]*len(user)
    if fixed:
        rate = _finite_number(opts.get("tcrate", tcrate), "tcrate", "regression")
        if not 0 < rate < 1:
            raise ValueError("tcrate must be strictly between zero and one")
        rate = _decay(rate, 1 if tramo else 12//f)
        if not tramo:
            opts["fixed_outliers"] = [dict(type=t["type"], position=t["position"]) for t in fixed]
        for t in fixed:
            design.append(_outlier(t, n, nb, nf, f, rate))
            beta.append(t["coefficient"])
            effects.append(_OUTLIER_EFFECT[t["type"]])
            classes.append(0)
    if drift is not None:
        design.append(_drift(opts.get("orders", (0, 1, 1, 0, 1, 1)), n-begin, nb+begin, nf, f))
        beta.append(drift)
        effects.append("Undefined")
        classes.append(3)
        opts.update(fixed_drift=True, mean=False)

    # The kernel estimates free user columns before weekdays, except when
    # TRAMO tests an explicit block of weekday columns at the front.
    indices = [i for i in range(len(columns)) if beta[i] == 0]
    if not tramo or not opts.get("calendar", {}).get("tested_td"):
        indices.sort(key=lambda i: i < len(td))
    _kalos._check_design([design[i][nb:nb+n] for i in indices])
    fit = _Design(data=data, first=year*f+period-1, f=f, nb=nb, columns=columns, ntd=len(td),
                  fixed=fixed, drift=drift, design=design, effects=effects,
                  beta=beta, indices=indices, tramo=tramo)
    if tramo:
        if indices:
            opts["regressors"] = [design[i] for i in indices]
            opts["unallocated"] = [effects[i] == "Undefined" for i in indices]
        if len(indices) < len(beta):
            opts["fixed_effect"] = fit.effect(nb, n)
            if any(e == "Undefined" and i not in indices for i, e in enumerate(effects)):
                opts["unallocated_effect"] = fit.effect(nb, n, ("Undefined",))
    else:
        opts["regressors"] = []
        for i, values in enumerate(design):
            reg = {"values": values, "class": classes[i], "effect": _EFFECTS.index(effects[i])}
            if i not in indices:
                reg["fixed"] = beta[i]
            opts["regressors"].append(reg)
    return fit


@dataclass
class _Design:
    """Map native estimates back to the requested column order and dated effects."""

    data: list[float]
    first: int
    f: int
    nb: int
    columns: list[dict]
    ntd: int
    fixed: list[dict]
    drift: float | None
    design: list[list[float]]
    effects: list[str]
    beta: list[float]
    indices: list[int]
    tramo: bool

    def effect(self, start, length, include=None):
        terms = [(v, b) for v, b, e in zip(self.design, self.beta, self.effects)
                 if b and (include is None or e in include)]
        if not terms:
            return [0.] * length
        if start < 0 or start+length > len(terms[0][0]):
            raise ValueError("component dates exceed the regression design")
        return _kalos._regression_effect([v[start:start+length] for v, _ in terms], [b for _, b in terms])

    def finish(self, result):
        model = result["model"] if self.tramo else result
        coefficients = model.get("regressor_coefficients", [])
        td = result.get("external_td_coefficients", [])
        dropped = (len(coefficients) == len(self.indices)-self.ntd if self.tramo else not td)
        if self.ntd and dropped:
            warn("None of the requested trading-day regressors survived the estimation.",
                 UserWarning, stacklevel=4)
            for v in (self.columns, self.effects, self.design, self.beta):
                del v[:self.ntd]
            self.indices = [i-self.ntd for i in self.indices if i >= self.ntd]
            self.ntd = 0
            if not self.design:
                return
        if self.tramo:
            if len(coefficients) != len(self.indices):
                raise ValueError("incomplete TRAMO regression estimates")
            for i, b in zip(self.indices, coefficients):
                self.beta[i] = b
        else:
            if len(td) != self.ntd or len(td)+len(coefficients) != len(self.design):
                raise ValueError("incomplete X-13 regression estimates")
            self.beta = td + coefficients
        use_log = model["log"]
        if self.tramo:
            self._restore(result, use_log)
        if self.drift is not None:
            model["fixed_mean"] = self.drift
        if self.fixed:
            self._outliers(model)
        result["scope"] = "external_regarima"
        if self.columns:
            offset = int(model["mean_correction" if self.tramo else "mean"])
            external = self._record(result, offset, use_log)
            result["external_regression"] = external
            if self.tramo:
                model["external_regression"] = external["table"]
            result["diagnostics"]["td_regression"] = external["joint"]

    def _outliers(self, model):
        field = "outliers" if self.tramo else "variables"
        rows = model.get(field, [])
        for row in rows:
            row["fixed"] = False
        specified = []
        for i, t in enumerate(self.fixed, len(self.columns)):
            year, period = divmod(self.first+t["position"], self.f)
            month = 1+period*(12//self.f)
            name = f"{t['type']} ({year:04d}-{month:02d}-01)"
            row = dict(t, name=name, autoout=False, fixed=True)
            if not self.tramo:
                row.update(type=tuple(_OUTLIER_EFFECT).index(t["type"]),
                           regeffect=self.effects[i], column=self.design[i][self.nb:self.nb+len(self.data)])
            specified.append(row)
        model[field] = specified + rows

    def _record(self, result, offset, use_log):
        covariance = result["regression_covariance"]
        mapping = {original: i for i, original in enumerate(self.indices, offset)}
        keep = [i for i in range(len(covariance)) if i not in mapping.values()]
        result["regression_covariance"] = [[covariance[i][j] for j in keep] for i in keep]
        block = [[None]*len(self.columns) for _ in self.columns]
        for i, row in mapping.items():
            for j, col in mapping.items():
                block[i][j] = covariance[row][col]
        likelihood = result["likelihood"]
        df = likelihood["effective"]-likelihood["estimated"]
        table = []
        for i, col in enumerate(self.columns):
            b = self.beta[i]
            se = sqrt(block[i][i]) if i in mapping and block[i][i] >= 0 else None
            t = b/se if se else None
            p = None if t is None else _kalos._regression_probability(t*t, 1, df)
            table.append(dict(name=col["name"], type="TD" if i < self.ntd else "USER",
                              value=b, stde=se, t=t, pvalue=p))
        joint = None
        if self.ntd:
            value = _kalos._td_wald(self.beta[:self.ntd], [r[:self.ntd] for r in block[:self.ntd]])
            joint = dict(group="Trading days", value=value, df1=self.ntd, df2=df,
                         pvalue=_kalos._regression_probability(value, self.ntd, df))
        effect = self.effect(self.nb, len(self.data))
        adjusted = [x/exp(e) if use_log else x-e for x, e in zip(self.data, effect)]
        return dict(table=table, joint=joint, df=df, covariance=block, columns=self.columns,
                    effects=self.effects[:len(self.columns)], log=use_log, adjusted_input=adjusted)

    def _restore(self, result, use_log):
        # WK rows and their diagnostics describe the preadjusted series.
        # Only the merged estimates and calendar effects are restored.
        allocation = {
            "Series": _EFFECTS[1:],
            "Seasonal": ("Seasonal", "CalendarEffect"),
            "SeasonallyAdjusted": ("Trend", "Irregular", "SeasonallyAdjusted"),
            "Trend": ("Trend",), "Irregular": ("Irregular",), "Calendar": ("CalendarEffect",),
        }

        def restore(values, component, start):
            effects = self.effect(start, len(values), allocation[component])
            return [x*exp(e) if use_log else x+e for x, e in zip(values, effects)]

        def calendar(name, start, n):
            values = result.get(name) or [float(use_log)]*n
            result[name] = restore(values, "Calendar", start)

        calendar("calendar_effect", self.nb, len(self.data))
        finals = {"SeasonallyAdjusted": "finalSA", "Trend": "finalTrend",
                  "Seasonal": "finalSeasonal", "Irregular": "finalIrregular"}
        for row in result["merged"]:
            component, info = row["component"], row["information"]
            if info not in ("Value", "Forecast", "Backcast"):
                continue
            start = row["start_year"]*self.f + (row["start_month"]-1)//(12//self.f) - self.first + self.nb
            if component == "Series" and info == "Value":
                row["values"] = self.data.copy()
            else:
                row["values"] = restore(row["values"], component, start)
            if info == "Value" and component in finals:
                result[finals[component]] = row["values"].copy()
            if component == "Series" and info == "Forecast":
                calendar("calendar_effect_forecast", start, len(row["values"]))
