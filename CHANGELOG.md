# Changelog

## Unreleased

- Added quarterly TR1, TR3 and TRfull preprocessing, including internal
  missing values and dated residuals. Set `frequency=4` and pass a quarter
  number as `start_month`. Monthly input remains the default.
- Updated Kalos to `2f22d41`. Fixed-order SARIMA fits skip structural
  zeros in whitening and factor prediction. Each fit recomputes its results.
- Updated Kalos to `aacaffd`. Monthly regressions with sparse seasonal
  AR terms can skip zero lags during Kalman whitening. Wide designs use
  less padding by rounding the last QR block to an even column count.
  Each fit recomputes its estimates from the supplied data.
- Fixed X-13 refresh for restricted estimation windows. Estimated and
  automatic fits now retain the original endpoints while adjusting the
  entire release. Full-sample fits continue to use all available data.
- SEATS results now report the effective extraction model and distinguish
  coefficient clipping, legacy approximation and added noise.
- Fixed X-13 refresh for estimated and automatic models with partially
  or fully fixed SARIMA coefficients. Refresh retains the original
  restrictions and requires a refit if an older saved model lost them.
- Estimated and automatic X-13 and TRAMO/SEATS now accept named trading-day
  and user regressors, model controls and fixed effects in scalar and
  batched fits. Results include inference for retained external columns.
- Added `native_x13_structure` and `native_x13_refresh` for revisions and
  extensions of stock X-13 releases. New fits retain calendar and filter
  settings and the effective monthly TC decay rate.

- ARMA coefficient blocks and starting values now reject mappings, sets
  and binary input before interpreting values by lag. Automatic X-13
  rejects Boolean observations in both product and raw requests.
- TRAMO model preparation and X-11 stages now reject unordered or
  non-real observations before fitting or filtering. Missing entries retain
  their calendar positions.
- Updated the bundled Kalos core to `75d7b8b`. Setting
  `innovation_variance=0` in `seats_extract_wk` estimates the variance
  at the supplied SARIMA coefficients for monthly and quarterly data.
- Exact R/Python checks now reject non-boolean missing flags inside
  X-11 tables and check TRAMO/SEATS forecast dates.

- Quarterly X-13 and TRAMO/SEATS fits now report residual trading-day F-tests
  for the adjusted and irregular components. The standalone test also accepts
  `frequency=4`. R/Python comparisons check both tests at both frequencies.

- Updated the bundled Kalos core to `a003145`. Added `fitted_arma_information()`
  and `seasonal_spectral_peaks()`, fitted ARMA data and regression covariance
  for TRAMO and X-13. X-13 now reports `series` and `fitted` on stock estimates.
- Added support for interior gaps in estimated models, inclusive outlier
  detection windows in automatic X-13, and Kalman smoothing in SEATS.
  Residuals are dated from the end of the observation window.
- Interpolated log-scale points now use Kalos's inverse transformation.
  X-11 missing masks contain booleans. The R comparator supports exact
  checks using round-trip precision.

- Monthly and quarterly SEATS results now include native Wiener–Kolmogorov
  diagnostics for seasonal variance, irregular variance and cross-correlation.
- Fit capabilities now list monthly and quarterly frequencies and distinguish
  the calendar tests for all seven TRAMO–SEATS templates. Automatic X-13
  frequency errors identify both supported frequencies.
- The optimizer can certify convergence near a stationary AR(1) boundary
  using the analytic score when finite differences fail.

- Updated the bundled Kalos core to `34405b7`. Automatic X-13 fits with
  many regressors now use packed QR and grouped outlier scans. The core
  also schedules independent optimizer probes across workers and speeds
  up the calculation of SARIMA forecast standard errors.

- Updated the bundled Kalos core to `d64423d`. Automatic X-13 fits with
  many regressors now apply QR reflectors to four columns at a time,
  preserving the order of arithmetic within each column.

- Fixed non-log pseudo-additive X-13 fits that returned zero components
  when their deterministic offsets were zero. The quick and noout cases
  now preserve the observed X-11 components across forecast horizons.

- `fit_batch()` accepts independent X-13 and TRAMO-SEATS requests keyed by
  series ID and returns each result or error in input order.

- Synced Kalos at `70826de`, including workspace reuse and OpenMP fitting and
  outlier-scoring improvements.

- Forecasts and interpolation now report the requested delta-method covariance and its conditional baseline. Prepared log-Jacobian terms preserve missing observations, and residual diagnostics expose vectors aligned to the observation calendar.

- Matched the Kalos pin in rkalos 0.1.0.9052. Added monthly RSA2, RSA4 and RSA5, all quarterly stock presets, SARIMA inference and prediction, individual X-11 stages, and seasonal-adjustment diagnostics.

- Added the fixed-coefficient quarterly/monthly `x13_fit` route with fixed X-11 filters and zero horizons.

- Added `tramo_critical_value`, `tramo_seasonality` and `tramo_transform_decision` for the qualified monthly TRAMO preprocessing stages.

## 0.1.0 — initial repository split

Preserved the delivered Kalos numerical scope through 22b.2.
See IMPLEMENTATION_STATUS.md for repository-specific work and qualification.
