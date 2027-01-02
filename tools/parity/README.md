# Comparing the installed R and Python bindings

From the pykalos repository root, run the following with matching builds of rkalos and pykalos. R needs the jsonlite package.

```sh
Rscript tools/parity/reference.R /tmp/rkalos-reference.json
python3 tools/parity/compare.py /tmp/rkalos-reference.json
```

The R script records the public operations in the shared manifest and checks the installed namespace for unaccounted exports. It allows `fit_batch`, `native_x13_refresh`, and `native_x13_structure`, which have separate validation. The Python script calls the corresponding operations, verifies the core commit, and checks the output fields listed in its comparison manifest. It reports mismatches with their field and array index and exits unsuccessfully on a difference.

## Exact checks

The [Linux smoke workflow](../../.github/workflows/smoke.yml) installs the
pinned rkalos checkout against the same OpenBLAS build as the Python wheel.
It regenerates the R export and checks the full comparison with `--exact`
and `--r-core-lock`. Update the rkalos checkout when the shared engine or
the public comparison fields change. Python 3.10 and 3.12 also run the
comparator unit tests.

Use the same BLAS and LAPACK provider in both builds for a zero-tolerance comparison. Regenerate the R export with the current script. It writes 17 significant digits so that binary64 values survive the JSON round trip. Exact mode also distinguishes signed zeros and checks that logical masks are booleans.

```sh
python3 tools/parity/compare.py --exact /tmp/rkalos-reference.json
```

By default the installed Kalos commits must match. When only tests or tools changed upstream, use the following command with the checkout that supplied the R package.

```sh
python3 tools/parity/compare.py --r-core-lock ../rkalos/core.lock.json /tmp/rkalos-reference.json
```

This verifies both installed commits against their locks, then compares the repository, version, source manifest and every engine file hash. Only the generated revision header and the two extra Python license files are excluded. Different commits are printed separately and excluded from the count of equal values. This option also works with `--exact`.

## Coverage

The 103 cases use AirPassengers, copies with missing observations or an outlier at the end of a detection window, quarterly totals starting in the second quarter, and UKgas. Comparisons include component series, B/C/D tables, forecasts, fitted ARMA scores and covariance, regression covariance, residuals, spectral peaks and SEATS Kalman smoothing. The adapters account for calendar masks, R's one-based indices, and differences in the bindings' table layouts.

The 12 standalone quarterly TRAMO cases test TR1, TR3 and TRfull on complete
data, a minimum sample of 22 quarters, two internal gaps and an injected
outlier. They check model selection, outlier dates, calendar terms where
applicable, and residual dates, values and diagnostics. Regenerate the R
reference with a build that supports quarterly preprocessing.

Two quarterly cases introduce gaps at the first, seventh and last observations. They check TRAMO interpolation and missing positions, and X-11 trend values and missing flags. Regenerate older reference files to include these cases.

Two cases pass zero innovation variance to `seats_extract_wk`. They compare monthly Burman and quarterly log-scale Kalman components and diagnostics. For TRAMO/SEATS fits, the R forecast series supplies the starting year, period and length for `series_forecast_domain`. Component rows retain their calendar months.

Exact mode checks both the type and the position of each missing flag in nested X-11 tables against the corresponding R observation. It checks the flags before applying them so that an underlying `NaN` cannot hide a missing observation marked as present.

The comparator requires both `td.ftest.sa` and `td.ftest.i` with their statistics and p-values on all 22 fit cases. The quarterly cases include all seven TRAMO/SEATS templates, all three estimated X-13 templates, a fixed X-13 fit and an automatic fit with three backcasts and two forecasts. Direct tests also compare the full and last spans at both frequencies. Regenerate earlier exports to include the new cases.

The comparator checks all three Wiener–Kolmogorov tests, the effective extraction model and the flags for clipping, approximation and added noise in both low-level SEATS calls, the monthly RSA5 fit and all seven quarterly templates. To replay a historical pair of builds from before fitted ARMA information and spectral peaks, pass `--legacy-arma`. For older pairs also missing the WK tests, add `--legacy-seats`. Each option rejects references that already contain the corresponding outputs.

## Cross-provider checks

Without `--exact`, floating-point comparisons use relative and absolute tolerances of 1e-10 by default.

When Python uses OpenBLAS and R reports using its configured interface with R's packaged LAPACK, R's packaged BLAS, or Accelerate, central differences can amplify provider rounding. The fixture showed differences up to 3.04e-9 in optimizer gradient diagnostics, 3.42e-10 in information gradients, and 3.34e-8 relative in affected Hessian and covariance entries. The comparator allows 5e-9 absolute for the optimizer gradient diagnostics, 5e-10 absolute for the information gradients, and 5e-8 relative for the affected Hessian and covariance fields. Point estimates, other numerical fields, and discrete fields use the default checks. Matching or unrecognized provider metadata uses the default checks for every field.

## Dated regressors, model controls and X-13 refresh

Use the same Kalos revision and numerical provider in R and Python. The
Linux smoke job runs both additional comparisons after the 91 base cases.

```sh
Rscript --vanilla tools/parity/controls.R /tmp/controls.json
python3 tools/parity/controls.py /tmp/controls.json
Rscript --vanilla tools/parity/refresh.R /tmp/refresh.json
python3 tools/parity/refresh.py /tmp/refresh.json
```

### Dated regressors and controls

The 30 controls cases span monthly and quarterly data on all three fit
routes. They exercise retained, selected and dropped trading-day blocks,
mixed fixed and free terms, estimation windows, forecasts and backcasts.
The comparison requires exact estimates, likelihoods, residuals, core
diagnostics, forecast errors, covariance, standard errors and t-statistics.
P-values must match to 1e-10 relative tolerance, including very small tails.
The joint F-statistic allows 1e-10 relative or absolute error. The tests
also check that the joint diagnostic agrees with the external regression
record.

R can use a separate BLAS for its own matrix products. The default check
allows 1e-10 relative or absolute error on adjusted inputs and restored
components. Add `--exact-effects` to `controls.py` to require exact agreement
on those fields as well. This works with the column-wise fused updates in
R’s macOS BLAS.

### Locked X-13 refresh

The 40 refresh cases compare the selected structure, dates, coefficients
and adjusted values exactly. They cover a Q2 start, all four outlier types,
trading days, Easter, an explicit module TC rate and X-11 options.

Of these cases, 24 test a monthly temporary-change (TC) rate of 0.5 or
0.9 supplied through `control`. Each estimated and automatic X-13 fit is
replayed on unchanged data, revised history and a one-year extension at
both frequencies. The automatic module specifies 0.8 to check that the
control takes precedence. The snapshot retains the monthly rate and
quarterly effects decay by its cube per quarter. In the case names,
`tc_monthly_estimated_5_revise` denotes a monthly estimated fit with
a 0.5 override and revised history. Regenerate references with a build
of rkalos that preserves the effective TC rate.

The Linux smoke workflow runs 56 cases with `--fixed` on both commands.
Eight extra cases replay and extend monthly estimated and automatic fits
with the ordinary MA coefficient fixed and the seasonal MA either fixed
or free. Eight more restrict estimation to the first 120 or last 84
observations of a 132-month release. The latter also hold the ordinary MA
coefficient fixed. The checks verify each restriction and normalize
R's one-based inclusive dates to Python's zero-based half-open intervals
before comparing all outputs. Use matching builds that retain both
the coefficient restrictions and the estimation windows.

```sh
Rscript tools/parity/refresh.R /tmp/refresh-fixed.json --fixed
python3 tools/parity/refresh.py /tmp/refresh-fixed.json --fixed
```
