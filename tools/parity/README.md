# Comparing the installed R and Python bindings

From the pykalos repository root, run the following with matching builds of rkalos and pykalos. R needs the jsonlite package.

```sh
Rscript tools/parity/reference.R /tmp/rkalos-reference.json
python3 tools/parity/compare.py /tmp/rkalos-reference.json
```

The R script calls every function exported by its installed namespace and records results and shared inputs. The Python script calls the corresponding public operations, verifies the core commit, and checks the output fields listed in its comparison manifest. It reports mismatches with their field and array index and exits unsuccessfully on a difference.

The cases use AirPassengers, a copy with two missing observations, and quarterly totals starting in the second quarter. Comparisons include full component series, B/C/D tables, forecasts, covariance matrices, residuals, and diagnostic statistics. Floating-point comparisons use relative and absolute tolerances of 1e-10. The adapters account for calendar masks, R's one-based indices and differences in the bindings' table layouts. Build-specific runtime metadata is outside the numerical comparison.
