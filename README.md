# pykalos

Python bindings for the [Kalos](https://github.com/statistikat/kalos)
seasonal-adjustment engine. The wheel includes the native engine. Its
[core lock](core.lock.json) records the source revision. Check the installed
revision with `pykalos.core_version()["commit"]`. R is needed only to
regenerate R reference values.

## Public workflows

| Workflow | Python entry points |
| --- | --- |
| X-13 adjustment | `x13_fit` for fixed monthly or quarterly fits, `x13_estimated` for stock monthly or quarterly fits, `x13_automatic` for monthly or quarterly automatic fits. `native_x13_fit_automatic` accepts the five explicit R-style specification blocks. |
| Regressors and fit controls | Supply `td`, `user`, `td_test` and `control` to estimated X-13, automatic X-13 or TRAMO/SEATS. |
| X-13 release updates | `native_x13_structure` extracts the selected model. `native_x13_refresh` re-estimates it for a revised or longer series. |
| Independent series | `fit_batch` accepts named requests for `x13_estimated`, `x13_automatic` and `tramoseats`. Each outcome carries its fit, status and any error. |
| TRAMO/SEATS adjustment | `tramoseats_fit` supports monthly and quarterly RSA0 through RSA5 and RSAfull. Use `native_tramo_preprocess` for standalone TR1, TR3 and TRfull at either frequency. |
| SARIMA inference | `prepare_inputs`, fixed and regression likelihoods, ARMA parameter mapping, optimization, identification, information matrices, residuals, interpolation, forecasts and original-scale prediction moments. |
| X-11 stages | Filter weights and endpoints, seasonal processing, Henderson trend selection, moving seasonality ratio (MSR) selection and resolution, normalization and initial additive B tables. |
| Diagnostics | `fitted_arma_information`, `seasonal_spectral_peaks`, `monthly_adjusted_seasonality` and `native_residual_trading_days_tests`. Successful estimated X-13 fits also return the M-statistics and irregular forecast. |

The fit descriptors in `pykalos.capabilities()` list supported periods per
year in `qualified_frequencies`. Where present, the legacy `frequency` field
retains the monthly value of 12. Use `frequency=4` for quarterly fits.

Monthly and quarterly X-13 and TRAMO/SEATS fits report residual trading-day
F-tests in `fit["diagnostics"]["td.ftest.sa"]` and `fit["diagnostics"]["td.ftest.i"]`
when both components support the test. Each record contains `value` and
`pvalue`. For a fit starting in Q2, pass period 2 to the fit. When testing
model-scale components directly, use the quarter's first calendar month,
for example `native_residual_trading_days_tests(sa, irregular, 1950, 4, frequency=4)`.

For quarterly TRAMO/SEATS fits, the `start_month` argument and the forecast
domain's `start_month` field use quarter numbers 1 to 4. In the `initial`,
`final` and `merged` component rows, `start_month` gives the first calendar
month of that quarter. A forecast starting in Q2 therefore has 2 in
`series_forecast_domain` and 4 in the corresponding component row.

Pass real observations in calendar order. Boolean observations are invalid.
For ARMA coefficient blocks and starting values, supply one-dimensional arrays
or ordered iterables in lag order. For example, use `ma=[0.7]` for one fixed
moving-average coefficient. Mappings, sets and binary data are rejected.
Supply the calendar explicitly with one-based months
or quarters. Row positions in the returned dictionaries are zero-based. A filtered
series can carry separate `values` and `missing` arrays.

For `tramo_prepare_model` and the X-11 stages, pass an ordered sequence of
real observations. Mark gaps with `None` or `float("nan")`. NumPy masked
entries also mark gaps. TRAMO preparation returns the interpolated series
and the original positions of the gaps. X-11 filters mark outputs whose
windows contain gaps. Both reject mappings, sets, binary data, booleans
and complex observations.

The following example estimates an integrated MA(1) model with missing
observations and forecasts on the original scale.

```python
import pykalos

objective = pykalos.arma_objective_setup(
    series, start=(2000, 1), frequency=12, ma=[None], d=1,
    transformation="log", forecast_horizon=12,
)
fit = pykalos.arma_optimize(objective)
prediction = pykalos.arma_forecasts(objective, fit["coordinates"])
original_means = prediction["original_moments"]["means"]
```

For a fitted model, use the saved likelihood to obtain the ARMA score and
covariance. Pass the fitted residuals to test for seasonal spectral peaks.

```python
fit = pykalos.x13_estimated(series, template="RSA0", start_year=2000, start_month=1)
if fit["fitted"]:
    info = pykalos.fitted_arma_information(fit)
    peaks = pykalos.seasonal_spectral_peaks(fit["residuals"]["tsres"], frequency=12)
```

`info` contains a score vector and covariance matrix in regular AR, seasonal
AR, regular MA, seasonal MA order. It is `None` if inference is unavailable,
including for older saved fits. TRAMO stores the score and flat row-major
covariance in `fit["likelihood"]["arma"]`. X-13 stores the adjusted response
and level data and computes the derivatives on request. The separate
`fit["regression_covariance"]` matrix covers the regression coefficients.

Each pair in `peaks` describes one seasonal harmonic. The first character
reports the autoregressive test and the second the Tukey test. Lowercase
letters indicate 90% significance, uppercase 99%, and a dash indicates no
peak. The result is `None` when either test is unavailable, including for
fewer than 80 monthly or 45 quarterly observations.

Stock X-13, automatic X-13, TRAMO preprocessing and TRAMO/SEATS accept
interior gaps marked with `float("nan")`. Keep both endpoints finite by
default. For the three adjustment routes, `control={"allow_endpoint_gaps": True}`
allows interpolation at the ends. Direct X-11 and TRAMO/SEATS with named
regressors require complete observations.
For X-13, `fit["series"]` contains the interpolated observations. TRAMO/SEATS
preserves the original gaps in `fit["series"]`. Automatic X-13 accepts an
`outlier_span=(first, last)` with inclusive, zero-based indices.

For a panel, set `KALOS_NUM_THREADS` to the desired worker count and
`OPENBLAS_NUM_THREADS=1` before starting Python. OpenMP-enabled builds run
independent fits concurrently, including fits with custom controls. Each request uses its scalar function's
keyword arguments. A refused fit retains the engine status in its result.

```python
requests = {
    "sales": dict(method="x13_estimated", series=sales, start_year=2000, start_month=1),
    "prices": dict(method="tramoseats", series=prices, template="RSA3"),
}
outcomes = pykalos.fit_batch(requests)
pending = [key for key, row in outcomes.items() if row["status"] != "success"]
# After correcting the inputs, retry the affected requests.
outcomes.update(pykalos.fit_batch({key: requests[key] for key in pending}))
```

The TRAMO preprocessing functions use the frozen 23-B contract.
`tramo_critical_value(n)` returns the critical value for an observation count.
`tramo_seasonality(series)` reports Qs, Friedman tests and the differenced series.
`tramo_transform_decision(series, log_preference, precision)` reports the log/level
choice, both branch readouts and the effective seasonal model. The series must
contain at least 24 finite monthly observations. Robust AO/LS pre-correction and
a full TRAMO/SEATS fit remain outside these operations.

For the monthly trading-day F-test, pass the dated observations on their
estimation scale to `tramo_calendar_f_test(series, start_year=1990,
start_month=1, mean=True, significance=0.01, precision=1e-3)`. The result
names the selected effect and reports both candidates' residual sums of
squares, degrees of freedom, mean squares and lower-tail probabilities.
Use `tramo_full_initial_calendar(series, start_year=1990, start_month=1, log=True)`
for the stock initial TRfull rule on original observations. It returns the contrast
comparison and the mean, leap-year and Easter t statistics and retention decisions.
`tramo_residual_trading_days` takes the fitted residuals, the original estimation
start year, start month, length and significance. It returns the late controller's
F statistic, upper-tail probability and decision to refit.

Use `native_tramo_preprocess` to fit TR1, TR3 or TRfull independently of
SEATS. Supply at least 24 monthly or 22 quarterly observations. The first
and last values must be finite. Mark internal gaps with `float("nan")`.
For example, to fit a quarterly series starting in the second quarter of
1990, use

```python
fit = pykalos.native_tramo_preprocess(
    series, "TR3", start_year=1990, start_month=2, frequency=4
)
```

The direct calls `estimate_tramo_tr1`, `estimate_tramo_tr3` and
`estimate_tramo_trfull` accept the same date and frequency arguments.
With `frequency=4`, `start_month` specifies the quarter from 1 through 4
for both the input series and the residuals. The fitted record includes
the model, regression variables in model order, zero-based outlier positions,
likelihood statistics and dated residuals.

For monthly or quarterly observations, `tramoseats_fit(series, start_year=1990,
start_month=1)` estimates the RSA0 template from the original series. It
returns the fitted airline MA coefficients, mean, likelihood and dated WK
and merged components. Use `fit["finalSA"]`, `fit["finalTrend"]`,
`fit["finalSeasonal"]` and `fit["finalIrregular"]` for the observed period.
`fit["series_forecast_stdev"]` contains the preprocessing model’s original-series
standard errors on `fit["series_forecast_domain"]`; `Series/StdevForecast`
rows contain the independently estimated WK errors.

Successful fits for all seven templates, `seats_extract_wk` and
`seats_from_tramo` expose three Wiener–Kolmogorov tests under
`fit["diagnostics"]["seats_wk"]`. The keys are `seasonal_variance`,
`irregular_variance` and `cross_correlation`. The tests use the observed
initial components on the model scale, excluding forecasts and backcasts.
Each test reports `status`, the sample size `n`, `estimate`, `theory`,
`standard_error` and `p_value`. Check for `status == "available"` before
using a p-value. Undefined numbers are `None`. For example, a missing
seasonal component leaves the irregular variance test available on its own.

On the same routes, `fit["effective_model"]` describes the model SEATS
actually used for extraction. It contains `period`, orders `p, d, q, bp, bd, bq`,
coefficient lists `phi, theta, bphi, btheta`, `mean_correction`, `log` and
`innovation_variance`. The `noise_variance` field gives the added white
noise per unit of innovation variance. The effective model is `None` if
extraction fails. A full fit keeps the original TRAMO model in `fit["model"]`.

The top-level flag `parameters_cut_off` records coefficient clipping during
validation. `model_approximated` records a replacement by the legacy
approximation and `noisy_model_used` records added noise. The existing
`model_changed` flag is true for either replacement or added noise.
Clipping alone leaves it false.

The preprocessing residuals are in `fit["residuals"]`, with their start year
and period, the residual vector (`tsres`), its standard error (`ser`) and
the Ljung–Box test (`lb`). This test uses 24 monthly or 16 quarterly lags.
It returns `value`, `pvalue`, `df` and `lags`. The statistic and probability are
undefined when the number of residuals does not exceed the lag count.
The Doornik–Hansen normality test is returned as `doornikhansen` and is
`None` when there are at most seven fitted residuals.
Use `tramoseats_fit(series, template="RSA1", ...)` for the stock transformation
and outlier detection followed by SEATS. The result includes the TR1
preprocessing record, product model-change flag, dated components and
forecasts. `series_forecast_stdev` gives the original-series forecast errors
with fitted drift and outlier uncertainty, including the lognormal scale
conversion on multiplicative fits. Raw RSA1 and standalone TR1 both return the fitted residual scale,
Ljung–Box test and Doornik–Hansen test. `capabilities()["tramo_seats_fit"]["by_template"]` lists the
qualified uncertainty and residual fields for each template. For RSA1,
`restored_outliers_by_mode` lists the outliers supported by each decomposition
mode. An unsupported fitted outlier raises `ValueError`. `estimate_tramo_tr1`
returns the preprocessing fit independently.

Use `estimate_tramo_tr3(series, start_year=..., start_month=...)` for automatic
TR3 SARIMA identification, or `tramoseats_fit(series, template="RSA3", ...)`
for its SEATS decomposition. Both return the chosen orders, coefficients,
registered effects, likelihood and dated full residuals, including their standard
error, Ljung–Box test and Doornik–Hansen normality test. The
independence test uses the fitted ARMA orders for the degrees of freedom.
RSA3 reports original-series forecast standard errors from the automatically
selected model and its estimated regression effects. The log-mode uncertainty
uses the lognormal transformation back to the observation scale.
Model selection outside the supported controller rounds raises `ValueError`.

RSA2 adds working-day, leap-year and Easter tests to RSA1. RSA4 adds these
tests to RSA3. RSA5 uses trading days in place of working days. RSAfull
considers both day groupings. The `calendar` field in each template descriptor
lists candidate effects. The fitted model reports the selected terms.

`estimate_tramo_trfull(series, start_year=..., start_month=...)` fits the stock
TRfull preprocessing model. `tramoseats_fit(series, template="RSAfull", ...)`
also returns SEATS components, original-series forecast errors and the
original-scale `calendar_effect` and `calendar_effect_forecast` for the
observation and forecast domains.
Both report the selected trading-day, leap-year and Easter terms in
`model["calendar"]`, with coefficients named in JVM order.

For a fixed monthly or quarterly SEATS model, `seats_extract_wk(series, innovation_variance, ...)`
takes the fitted SARIMA coefficients and returns ordered `initial` and `final`
component rows. Provide a positive innovation variance or set
`innovation_variance=0` to estimate it with the supplied coefficients.
Estimation requires at least three years of complete observations and
positive residual degrees of freedom after differencing and accounting
for the AR and MA orders. A log model requires positive observations.
An exact fit can have zero standard errors and unavailable variance tests.

Use `method="kalman_smoother"` for Kalman smoothing or
keep the default `method="burman"`. Each row includes a component, information type, start year,
one-based start month and values. `seats_from_tramo(series, ssq, effective,
estimated, ...)` also restores fitted deterministic effects into `merged`
rows. Supply AO, LS and TC effects as mappings with `type`, zero-based
observation `position` and `coefficient`. In TRAMO, a TC retains 70% of
its effect on the model scale at each observation, including forecasts.
For quarterly data, a TC of 10 therefore contributes 10, 7 and 4.9 in
successive quarters. X-13 uses a monthly rate, so its default quarterly
factor is `0.7 ** 3`. Both SEATS operations use negative horizons for years
and positive horizons for periods. The default forecast is two years.
Legacy approximation covers the monthly airline retry and the mean-free
(2,1,0)(1,1,0) seasonal re-estimation used in the mixed AO/LS fitted models.

For stock estimated monthly or quarterly X-13, call `x13_estimated(series,
template="RSA0", start_year=1949, start_month=1)`. Use `template="RSA1"`
for automatic transformation and outlier detection, or `template="RSA2c"` to
select working days and the Easter window. The RSA2c `calendar` field gives
the selection and named coefficients before the outlier terms. The result includes
estimated airline coefficients, the fitted likelihood and dated full residuals, selected Henderson lengths and
MSR filter, eight extended X-11 tables, observation-domain final components,
and one year of original-series, adjusted and trend forecasts.

### Fit controls and dated regressors

The same arguments work in `x13_estimated`, `x13_automatic`,
`tramoseats_fit`, their `native_*` equivalents and `fit_batch`.
For example, to estimate the effect of a campaign on monthly sales, pass
one indicator per month. A named vector starts with the first observation.

```python
import pykalos

fit = pykalos.x13_estimated(
    sales, start_year=2000, start_month=1,
    user={"campaign": campaign},
    control={"transform": "none", "user_effects": ["Trend"], "forecast": 6},
)
if fit["fitted"]:
    print(fit["external_regression"]["table"])
```

A column with its own start date takes the form
`{"name": "work", "start": (1999, 12), "values": work}`. Pass a list of
these records as `td` or `user`. Dates use a year and a one-based month or
quarter. Each column must cover every observation. Backcasts and forecasts
use the supplied extension where available and zero elsewhere. Column
names must be unique and the free columns must be linearly independent.

- `td_test="None"` retains the trading-day columns. To test them, use
  `"Add"` or `"Remove"` for X-13 and `"Joint_F"` or `"Separate_T"`
  for TRAMO/SEATS. A warning reports when selection drops the whole block.
- The `external_regression` record lists retained trading-day columns
  followed by user columns in input order. It includes the coefficient
  table, covariance, joint test, degrees of freedom and adjusted input.
  A fixed coefficient has `None` for its standard error and tests.
- `control["user_coefficients"]` takes one value per user column. Zero
  requests estimation. A nonzero value fixes the coefficient on the
  modelling scale. `user_effects` defaults to `"Irregular"` per column.
  Other allocations are `"Trend"`, `"Seasonal"`, `"SeasonallyAdjusted"`,
  `"Series"`, `"CalendarEffect"` and `"Undefined"`. TRAMO/SEATS restores
  these effects in the merged components after computing diagnostics.
- The `control` mapping accepts `orders=(p, d, q, bp, bd, bq)`,
  `transform` (`"auto"`, `"none"`, `"log"`), `mean`, `fixed_mean`
  and zero-based, half-open `estimation` and `detection` spans. Set
  `detection=[]` to disable detection. Predefined `outliers` are records
  such as `{"type": "TC", "position": 30, "coefficient": 3.0}`. Positions
  start at zero. Omit the coefficient or use zero to estimate an AO, LS,
  TC or SO. The TC decay rate `tcrate` is monthly for X-13 and per
  observation for TRAMO. Quarterly X-13 cubes the monthly rate.
- Supply X-13 `fixed_coefficients` or TRAMO `fixed_parameters` in AR, MA,
  seasonal AR, seasonal MA order. Use `None` for each free coefficient.
  X-13 accepts `forecast`, `backcast`, `mode`, `seasonal`, `trend_length`,
  `calendar_sigma`, `sigma_groups` and `bias` in `control`. Set
  `preprocessing=False` for X-11 alone. TRAMO/SEATS accepts nested
  `calendar` and `seats` dictionaries, for example
  `control={"calendar": {"td": "TD3"}, "seats": {"algorithm": "KalmanSmoother"}}`.
  Specify TRAMO/SEATS horizons as direct arguments.

### Refresh a selected X-13 model

```python
previous = pykalos.x13_estimated(
    sales[:-12], template="RSA2c", start_year=2000, start_month=1,
)
structure = pykalos.native_x13_structure(previous)
updated = pykalos.native_x13_refresh(sales, previous)
adjusted = updated["adjusted"]
```

Supply the full revised series. The start and frequency must match, the
observations must be finite and the new release must include the original
span. Refresh keeps the selected orders, transformation, mean decision,
calendar, dated outliers, fixed SARIMA coefficients and requested X-11
settings. It re-estimates the free coefficients and returns `adjusted`,
`arima`, `regression`, `structure` and `domain`. Automatic filter lengths
can change. Save the original fit and pass it as `previous` on each update
until the next model selection. Neither the extracted structure nor a
refresh result can serve as `previous`.

When `control["estimation"]` restricts the initial fit, the structure
records both zero-based endpoints. For example, `[12, 132]` keeps
observations 12 through 131 for estimation on every release, even if the
first release ended there. X-11 still adjusts the complete series. An
omitted window or one covering the full original sample grows with the
release. Refit older restricted or interpolated fits if they lack the
window or the original number of missing observations.

For example, fix the ordinary MA coefficient and let the seasonal MA
coefficient change as observations arrive.

```python
initial = pykalos.x13_estimated(
    sales[:-12], template="RSA0", start_year=2000, start_month=1,
    control={"orders": (0, 1, 1, 0, 1, 1), "fixed_coefficients": [-0.5, None]},
)
midyear = pykalos.native_x13_refresh(sales[:-6], initial)
yearend = pykalos.native_x13_refresh(sales, initial)
assert midyear["arima"]["ma"] == yearend["arima"]["ma"] == [-0.5]
assert yearend["structure"]["fixed_coefficients"] == [-0.5, None]
```

The structure includes `fixed_coefficients` only when at least one
coefficient is fixed. Zero fixes a coefficient at zero. Older constrained
fits that lack the original restrictions require a new fit.

Use a successful stock estimated or automatic X-13 fit. Older fits missing
the selected calendar or requested filters need a fresh fit. Refresh
excludes external designs, fixed calendar terms, stock-day and Julian
calendars, length-of-period adjustments and X-11-only inputs.

### Fixed X-13 fits

For a fixed quarterly or monthly model, call `x13_fit` with explicit seasonal
filters (one per period), a fixed Henderson length and zero horizons. The result includes the captured preadjustment
tables, the X-11 tables consumed by the restore, all nine finals and the
seasonally adjusted, trend and irregular components. Supply fixed regression
coefficients and their model-ordered columns when needed.

```python
fit = pykalos.x13_fit(series, frequency=12, start_period=1,
                      seasonal=["s3x9"] * 12, trend_length=13)
adjusted = fit["finalSA"] if fit["available"] else None
```

`capabilities()["restricted_fit"]` describes this route. Unrestricted fitting
remains gated.

```python
import pykalos
pykalos.core_version()
pykalos.convolve([1, -0.4], [1, 0.2])
result = pykalos.x13_automatic(series, start_year=1990, start_period=1)
result["status"]  # "available" or the verbatim fail-closed core status
```

## Local build

Install an LP64 OpenBLAS with CBLAS/LAPACKE development headers (baseline 0.3.34),
a C++17 compiler, CMake and Python 3.10+. Then run `python -m pip install .`.
Set `CMAKE_ARGS="-DOpenBLAS_ROOT=/path/to/openblas"` if discovery needs help.
Core sources are bundled and never fetched during installation. The current
source-built wheel links external OpenBLAS by default. An opt-in POSIX or Windows UCRT64 build
(`-DPYKALOS_BUNDLE_OPENBLAS=ON -DOpenBLAS_ROOT=<pinned-provider>`) links the
LP64 static archive privately into the extension. The portable workflow repairs
Fortran and OpenMP runtime dependencies, installs the wheel in isolation, checks
provider visibility, and exercises both NumPy import orders. Hosted Linux, macOS and Windows qualification is tracked in IMPLEMENTATION_STATUS.md.

Inputs are copied into owned vectors. Computation releases the GIL, and signal
checks reacquire it only on the calling thread. Optional OpenMP is owned by Kalos.
`KALOS_NUM_THREADS` takes precedence over `PERSEPHONE_NUM_THREADS`.

```sh
python tools/sync-core.py --core ../kalos --kind python --revision <commit>
python tools/sync-core.py --verify
python -m unittest discover -s tests
```

Refresh the pinned snapshot with the sync tool. See
[implementation status](IMPLEMENTATION_STATUS.md) for this repository's scope
and [R comparisons](tools/parity/README.md) for exact numerical checks.

`prepare_regression(length, start=(year, period), frequency=..., ...)` aligns
named, dated columns to a selected estimation window and its optional backcast
and forecast extensions. Its `design` contains observed columns, coefficients
and fixed flags. `prepare_series(series, transformation="log", degree=...)`
returns the transformed data, an explicit missing mask and the source and local
rows contributing to the likelihood Jacobian. Periods are one-based and row
offsets are zero-based.

`estimate_sarima_fixed(series, period=..., d=..., seasonal_d=..., blocks=...,
control=...)` estimates a fixed SARIMA order. Each supplied `ar`, `ma`,
`seasonal_ar` or `seasonal_ma` block contains `initial` and `fixed` vectors.
Omitted blocks have order zero. The returned coefficient dictionary uses
Kalos AR signs, with polynomial 1−φB, and MA signs with polynomial 1+θB.
Optional `design` accepts the observed design from `prepare_regression`.

Supply all eight control fields. For example, a Zero start with the BFGS
solver uses the following explicit values.

```python
control = dict(eps=1e-7, feps=1e-4, maximum_likelihood=True,
               unit_root_search=False, corrected_degrees_of_freedom=True,
               fast_derivatives=True, starting_point="zero", solver="bfgs")
fit = pykalos.estimate_sarima_fixed(
    values, period=12, d=1, seasonal_d=1, control=control,
    blocks={"ma": {"initial": [0.0], "fixed": [False]},
            "seasonal_ma": {"initial": [0.0], "fixed": [False]}})
```

The other start names are `default`, `hannan_rissanen` and `multiple`.
The `pinned_levenberg_marquardt` solver accepts free and partially fixed
coefficient blocks. Kalos selects specialized Kalman whitening and QR
updates automatically for eligible regression designs. These operations
preserve the arithmetic order within each column and do not cache fit
results. Control decisions, pass likelihoods, evaluation counts and the
retained coefficients are available even when the optimizer reports a
non-converged point.

The raw TRAMO/SEATS fit and fixed and automatic X-13 fits return the public
all-years combined SI seasonality test under
`result["diagnostics"]["combined_seasonality"]`. Its `summary` is `Present`,
`ProbablyNone` or `None`; `stable`, `moving` and `kruskal_wallis` each
include `value` and `pvalue`. A missing public test is represented by Python
`None`.
