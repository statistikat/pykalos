# pykalos implementation status

The [README](README.md) describes the current workflows. The
[core lock](core.lock.json) identifies the bundled Kalos revision.
Fixed, automatic and estimated X-13 and all seven TRAMO–SEATS templates
support monthly and quarterly data. Standalone TRAMO preprocessing
supports TR1, TR3 and TRfull at both frequencies. Estimated and automatic X-13 and
TRAMO/SEATS support dated external regressors and model controls. Stock
X-13 fits retain the selected model for updates to later releases. See
[paired checks](tools/parity/README.md) for the tested cases and tolerances.

The wheel includes the native engine. Source builds link LP64 OpenBLAS
and support external and bundled providers.

The entries below record earlier checkpoints. Version numbers, pending work
and test counts describe the code at each checkpoint.

## M5 checkpoint after the TRAMO preprocessing assembly (2026-11-23)

The Python snapshot advances from `f500162` to `cb5c2de193c2cd7e2035a9a99f205186a90a4dec`. This includes the completed 23-F.4 TRAMO preprocessing assembly and the subsequent standalone build, provider selection and checked X-13 horizon changes. At this initial sync, Python exposed convolution and automatic monthly X-13. The 23-F request takes kernel and seam witnesses. A product TRAMO/SEATS binding depends on the assembled decomposition and end-to-end oracle.

The integration gate checks the allowlist, builds and imports the wheel with checksum-pinned OpenBLAS and replays the existing 13 automatic and four horizon cases. Upstream manifest verification covered 187 core, 112 fixture and 331 evidence files. `tools/sync-core.py --verify` verified 143 core files and 11 evidence files before export, and 188 core files (including the generated revision header) and the same 11 evidence files afterwards. The installed wheel reports the exact revision and LP64 OpenBLAS 0.3.34 on macOS ARM64.

### Python automatic-fit capability and horizon contract

The landing and final estimates use the pinned Levenberg–Marquardt solver at this revision. The capability also identifies the differencing and initial ARMA solver and the BFGS transform and outlier requests. The two signed horizon fields now document both monthly and annual inputs. The Python boundary checks their normalized values, extended output length and the core’s refusal of annual multiplication or combined-length overflow. All 72 automatic-boundary, corpus-shape, request-validation, NumPy and smoke tests passed on the installed checkpoint wheel with Python 3.15 and NumPy 2.5.5.

### Installed-wheel provider and NumPy CI

CI reads the core tooling revision from `core.lock.json`. The minimal and NumPy jobs install the built wheel into clean environments. Both log the exact binary mapped behind the extension’s OpenBLAS configuration symbol, its SHA-256, the runtime configuration, integer width and pinned source-archive digest. The NumPy job imports NumPy explicitly and exercises input shapes, strides, dtypes and read-only buffers.

The wheel now uses the vendored core’s provider finder and link probes. A single CMake build directory accepted the qualified root, rejected a missing root and accepted the restored root. The source archive built an installed wheel against the checksum-pinned OpenBLAS 0.3.34. Its runtime configuration on this host was `OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING neoversen1 SINGLE_THREADED`, with a 32-bit integer ABI and binary SHA-256 `6227c1b96aa62ec2aa7317912cb980ee32dae9adccebc81c105f479482d505e6`. The checker also rejected an unrelated prefix. The three dependency-free smoke tests passed. The workflow YAML parsed locally. Hosted jobs and portable bundled wheels remain outside this local evidence.

### M5 checkpoint verification on macOS ARM64

The final installed wheel built from the source archive passed all **91 tests**, with NumPy installed and all 13 automatic and four horizon cases selected. The numerical replay made **4,353 automatic and 1,287 horizon checks**, with zero failures against the existing decisions and tolerances. At `multi/diff0/tmean` the relative error was **1.619e-4** against Python’s 1e-3 limit. Upstream’s Linux core record at this revision reports 3.1e-3 on that comparison under its 5e-3 limit. Full Linux Python corpus qualification remains open. [Upstream acceptance record](https://github.com/statistikat/kalos/blob/cb5c2de193c2cd7e2035a9a99f205186a90a4dec/tests/test_x13_automatic_oracle.cpp#L211)

On this same host, the old `f500162` wheel failed `ao_nodet` and all three forced-mode landing-coefficient comparisons with checksum-pinned OpenBLAS. The new pin passed all four with that provider and passed **1,324/1,324** checks in a separate Homebrew OpenBLAS 0.3.34 wheel build. The Homebrew binary SHA-256 was `07bc71aac2823e9202ea4088429a4f5d05146aded15e8aa44600e285eb700415`. These runs close the earlier macOS discrepancy for this checkpoint.

### M5 TRAMO preprocessing evidence checkpoint

At the existing core pin `cb5c2de`, the Python evidence allowlist now includes the frozen 23-B transform corpus. The export added six evidence files, bringing the offline-verified totals to 188 core files and 17 evidence files. The Python acceptance gate is a replay of all 29 captured cases, including robust pre-correction refusals, plus checks of shape, frequency, ownership and capability reporting.

### M5 Python TRAMO critical value, seasonality and transform decision

The installed wheel exports `tramo_critical_value`, `tramo_seasonality` and `tramo_transform_decision` and lists all three in `capabilities()["primitives"]`. Python owns and validates the request data before the C++ decision runs with the GIL released. The monthly seasonality and transform operations require at least 24 finite observations. Both report the captured seasonality fields. Disabling detection yields `None` for the nested report. Robust AO/LS pre-correction is refused explicitly. The unrestricted fit gate remains false.

All 29 frozen cases passed on macOS ARM64 with the installed wheel and checksum-pinned OpenBLAS 0.3.34. They cover ten critical-value grid points, five detector series, ten transform decisions and four robust refusals. The replay compares the available floating-point fields and differenced observations at binary64 precision, including signed zero, and checks NaN classification. Shape, scalar, frequency, oversize, ownership and capability checks passed. [Python replay](tests/test_tramo_transform.py)

### M6 NumPy and Kalos provider coexistence

A subprocess regression now loads NumPy before pykalos and then pykalos before NumPy in a fresh interpreter. Each library runs a numerical operation before and after the second import. NumPy solves a linear system. Kalos checks the frozen `tr_gs` transform choice and binary64 log, level and correction values. Both final outputs and the reported provider configuration must agree across orders. The hosted NumPy lane runs this regression and the TRAMO corpus. [Import-order test](tests/test_provider_import_order.py) · [Workflow](.github/workflows/smoke.yml)

On macOS ARM64, the OpenBLAS 0.3.34 wheel and NumPy 2.5.5 (Apple Accelerate) passed both import orders. All 68 NumPy-lane tests passed. In an environment without NumPy, the smoke and TRAMO tests passed and the coexistence test skipped. This verifies the external-provider wheel on this host. Bundling and hosted Linux wheel qualification remain open.

The 23-B source-archive wheel passed all 93 tests present at build time, including the 13 automatic and four horizon X-13 cases (5,640 numerical checks). A second installed wheel linked to Homebrew OpenBLAS 0.3.34 passed the entire 29-case TRAMO fixture and both NumPy import orders. The added oversize refusal also passed on the final wheel. The offline verifier confirmed the 188 core and 17 evidence files.

### M3 Python restricted-fit evidence checkpoint

At core `cb5c2de`, the export allowlist now includes the seven allocation-seam and eleven end-to-end X-13 fit cases. The gate for the public fixed-coefficient fit is the complete quarterly and monthly fixed-route corpus, the out-of-domain horizon cases, the `x13_fast` reference and the core’s exact versus transcendental table thresholds.

### M3 Python restricted fixed-coefficient X-13 fit

`pykalos.x13_fit` accepts complete quarterly or monthly series, fixed regressors and coefficients, one seasonal request per period and an explicit Henderson length. It echoes the effective mode and request provenance, returns all 27 reference tables and the three restored components on success, and preserves the core’s named refusals for MSR or default seasonal filters, automatic trend length and nonzero horizons. The default sigma policy is legacy. The dedicated `restricted_fit` capability reports the fixed-coefficient, fixed-filter and zero-horizon envelope; unrestricted `fit` remains false. [API and example](README.md) · [Core contract](https://github.com/statistikat/kalos/blob/cb5c2de193c2cd7e2035a9a99f205186a90a4dec/docs/contracts/x13-fit-contract.md)

At thread settings 1, 2 and 8 the installed wheel passed all 16 fixed runs across the allocation and fit corpora and both out-of-envelope horizon cases. Each run of the suite compared **44,712 table values** and the exact final-component triplets. Non-log outputs and `a1` were bit-exact. Log-model outputs met the pinned 1e-15 preadjustment, 1e-12 results and 1e-9 finals thresholds. The fourteen directly captured `x13_fast` tables (1,344 values) also matched. Shape, policy, field and integer-range refusals passed. Offline verification covered 188 core and 34 evidence files. [Python oracle replay](tests/test_x13_fixed.py)

Both public X-13 fits now use Python’s integer-index protocol for integer fields. An object whose `__index__` returned a fractional value was previously truncated. The regression failed on the preceding wheel and passed after the correction. All 71 targeted validation, fixed-fit, TRAMO, smoke and NumPy-provider tests passed on the updated installed wheel.

The source archive containing the fixed-fit entry built a wheel and passed **96/96** tests, including all automatic and horizon X-13 corpus cases (5,640 numerical checks), the fixed-fit and TRAMO corpora and both NumPy import orders. The separate 71-test run above covers the subsequent integer-protocol correction. Hosted results are tracked separately from these macOS ARM64 runs.

## Initial scaffold (2026-11-14)

## Implemented

- Python package structure using pybind11 and scikit-build-core.
- Pinned, offline-verifiable generated Kalos source snapshot and license notices.
- Real C++ `convolve` call, core revision/provider metadata and truthful capability reporting.
- Owned input buffers, GIL release and calling-thread signal checks.
- Small standard-library unittest smoke suite.

## Deferred deliberately

Full estimation/preparation bindings, NumPy adapters, public binary wheels,
private bundled OpenBLAS and import-order qualification. Kalos owns the numerical
roadmap; rkalos owns R boundaries. No Python seasonal-adjustment fitting is claimed.

## Local validation completed

The source distribution builds a wheel successfully with scikit-build-core 1.1.2
and pybind11 3.1.0. The installed wheel passes all **3** smoke tests, covering a
real numerical call, input validation/reuse and exact revision/provider metadata.
Snapshot verification checks **84 files**, pinned to Kalos
`4f0625cf44d9cba3c512fdd3d97e1ec4b10132da`. The local CPython 3.15/macOS ARM64
wheel links external OpenBLAS 0.3.34 and the same libomp as that provider.
It contains only the Python module, extension and package/license metadata.
It is a local validation artifact, not a portable public binary-wheel release.

A Linux source-build smoke workflow is configured and pins its core build-tool
checkout. Remote CI, portable wheels and full model APIs are not claimed.

## Linux (x86_64) baseline qualification — 2026-11-15

Qualified on Ubuntu 24.04.4 LTS x86_64, g++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2),
CMake 3.28.3 (system) with ninja 1.13.2, scikit-build-core 1.1.2 and
pybind11 3.1.0 (isolated build env). The effective interpreter was CPython
**3.12.3** (pyenv build, GCC 13.3.0), not 3.11 as originally assumed; a clean
venv with pip 26.3 / build 1.6.1 was used.

`tools/sync-core.py --verify` passed offline: 84 files verified against
`4f0625cf44d9cba3c512fdd3d97e1ec4b10132da`. `pip wheel . --no-deps` produced
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`
(sha256 `8a490f316b48ade22bfcf320d441a3128784a87a53cde7509c85f790c75dc1f7`)
with zero compiler warnings. The installed wheel passes all **3** smoke tests
(`python -m unittest discover -s tests -v`: test_core_call, test_metadata,
test_validation_and_reuse). REPL check: `core_version()` reports commit
`4f0625cf…`, provider `OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING
SkylakeX SINGLE_THREADED`, `blas_integer_bits: 32`, `openmp: True`;
`capabilities()` reports `{'fit': False, 'primitives': ('convolve',),
'status': 'minimal_binding'}`; `convolve([1,-0.4],[1,0.2])` returns
`[1.0, -0.2, -0.08000000000000002]`. `ldd` on the installed extension
resolves `libopenblas.so.0` to the externally built, pinned **0.3.34** LP64
CBLAS/LAPACKE provider (`/tmp/opencode/openblas/lib`), and `libgomp` to the
system library. The wheel does **not** vendor the provider, so it is a local
machine-bound artifact; portable public binary wheels remain undone.

Two Linux-specific defects were found and addressed honestly:

1. The first wheel **failed to import** (`undefined symbol:
   LAPACKE_dpotrf_work`). Ubuntu 24.04's `libopenblas-dev` ships an
   `openblas.pc` that leads the vendored `FindKalosOpenBLAS` pkg-config hint
   ahead of `OpenBLAS_ROOT`, so the extension silently linked the system
   0.3.26 **NO_LAPACKE** library while headers came from the pinned root.
   Qualification therefore pins the finder cache explicitly:
   `-DOpenBLAS_ROOT=… -DKalosOpenBLAS_INCLUDE_DIR=…/include
   -DKalosOpenBLAS_LIBRARY=…/lib/libopenblas.so`. The vendored finder is
   unedited; hardening it (or vendoring the provider via auditwheel) is a
   follow-up task.
2. The extension had no install RPATH, so the loader picked the system
   `libopenblas.so.0` regardless of what was linked. `CMakeLists.txt` now
   sets `INSTALL_RPATH` to `$ORIGIN` plus the resolved OpenBLAS library
   directory on Linux, and the qualified wheel was rebuilt with it.
   Caveat: this machine's `LD_LIBRARY_PATH` exports
   `/usr/lib/x86_64-linux-gnu`, which outranks `DT_RUNPATH`; baseline
   commands above ran with `LD_LIBRARY_PATH` unset. On a default
   environment no override is needed.

## M1: OpenBLAS resolution hardening — 2026-11-15

`vendor/kalos/` was not touched; its `FindKalosOpenBLAS.cmake` snapshot still
resolves pkg-config hints ahead of `OpenBLAS_ROOT`. pykalos now shadows it with
its own hardened finder, `cmake/FindKalosOpenBLAS.cmake` (pykalos-owned),
invoked by the top-level `CMakeLists.txt` via `find_package(KalosOpenBLAS
REQUIRED)` *before* `add_subdirectory(vendor/kalos)`. Because the snapshot's
`find_package` short-circuits on the cached `KalosOpenBLAS_FOUND` and reuses
the parent-scope `Kalos::OpenBLAS` target, the snapshot finder never runs in a
pykalos build. Hardening, versus the snapshot:

1. An explicit `OpenBLAS_ROOT` cache entry (or env var) is **authoritative**:
   headers/library are searched with `NO_DEFAULT_PATH` inside that root only;
   pkg-config (`/usr/.../openblas.pc`) participates only when no root is
   given. A resolved include dir or library outside an authoritative root
   (e.g. an explicit `-DKalosOpenBLAS_LIBRARY=` override) is a `FATAL_ERROR`
   naming both paths.
2. The resolved pair is always probe-linked for `LAPACKE_dpotrf_work`
   (`try_compile` over `cmake/kalos_openblas_probe.cpp`, the exact symbol that
   broke the first baseline wheel); a provider lacking LAPACKE fails configure
   with a `FATAL_ERROR` naming the mismatched header/library pair instead of
   failing later at `import pykalos`.

Verification (all under `env -u LD_LIBRARY_PATH`):

- Positive: bare `cmake` configure with **only** `-DOpenBLAS_ROOT=/tmp/opencode/openblas`
  succeeds; log shows `Found KalosOpenBLAS` plus `KalosOpenBLAS probe OK:
  LAPACKE_dpotrf_work links against /tmp/opencode/openblas/lib/libopenblas.so`.
- Hazard A (header/lib mix via cache override): `-DOpenBLAS_ROOT=/tmp/opencode/openblas
  -DKalosOpenBLAS_LIBRARY=/usr/lib/x86_64-linux-gnu/libopenblas.so` fails at
  configure with "OpenBLAS_ROOT is authoritative … but KalosOpenBLAS_LIBRARY
  points outside it", naming both paths.
- Hazard B (LAPACKE-less provider hidden inside a root): fake root with pinned
  `include/` plus a `lib/libopenblas.so` symlink to the system 0.3.26
  NO_LAPACKE library passes the path check but fails the probe: "OpenBLAS
  provider probe failed: linking LAPACKE_dpotrf_work failed", naming
  `…/include/lapacke.h` and `…/lib/libopenblas.so`. No undefined-symbol
  surprise can reach import time anymore.
- Wheel rebuilt cleanly with `pip wheel . --no-deps` and only
  `--config-settings=cmake.args="-DOpenBLAS_ROOT=/tmp/opencode/openblas"`
  (no `KALOS_*` cache overrides): `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`,
  sha256 `151b23ad87f44cd9b8d2a2abab559322f387af8b92e639b56ad3143c4d8b2a24`.
  All **3** smoke tests pass against the installed wheel; `ldd` resolves
  `libopenblas.so.0` to the pinned `/tmp/opencode/openblas/lib` and `libgomp`
  to the system library.

### Bundling spike (auditwheel 6.8.2 + patchelf, documented, not shipped)

`auditwheel show`: wheel tag `linux_x86_64`; extension's dependency graph
references versioned symbols of `libgomp` (OMP_1.0/GOMP_4.0) and
`libgfortran.so.5` (GFORTRAN_8) and glibc symbols up to GLIBC_2.38,
constraining it to manylinux_2_38. `auditwheel repair` (needs `patchelf`)
succeeded: it resolved `libopenblas.so.0` through the embedded RPATH to the
pinned 0.3.34 file **at the /tmp path**, copied it plus `libgomp` and
`libgfortran` into a top-level `pykalos.libs/`, renamed them
(`libopenblas-r0-84de4eab.3.34.so`, `libgomp-135f3c8f.so.1.0.0`,
`libgfortran-342618cc.so.5.0.0`), rewrote `NEEDED`/`RPATH`
(`$ORIGIN:$ORIGIN/../pykalos.libs`, dropping the absolute /tmp path) and
retagged to `manylinux_2_38_x86_64` (89 KB → 12.2 MB). Installed into a
pristine venv, that wheel passes all 3 smoke tests with every numeric library
resolving inside the wheel — filename/SONAME collisions with the system
`libopenblas.so.0` are avoided by auditwheel's hash renaming.

Remaining gaps before any public wheel, matching the `dependencies/README.md`
requirement of *private symbols/library names*: auditwheel renaming fixes file
names only, **not** symbol names — the vendored OpenBLAS still exports global
`LAPACKE_*`/BLAS symbols, so coexistence with NumPy's own bundled OpenBLAS in
one process remains an interposition hazard; publishable wheels need a
provider built with namespaced/suffixed symbols (plus single-threaded +
`USE_LOCKING` and a conservative CPU baseline per the README) and both NumPy
import orders validated. manylinux_2_38 is also weak portability: build inside
a manylinux container for a lower glibc baseline and reduce the
`libgfortran`/`libgomp` vendoring surface. No provider binaries are vendored
in this repository.

## M1: core snapshot refresh — 2026-11-15

The requested refresh target, kalos `8e91ee4268eadc434a92f235928f43d6e4edad1d`,
is **provably unbuildable as a snapshot and was not adopted**: upstream's own
`tools/source-files.json` core allowlist (83 entries, unchanged since
`4f0625cf…`) was never extended when `0d20d21` added `src/x11_sigma.cpp` +
`include/kalos/x11_sigma.hpp` and `8e91ee4` added `src/x11_replacement.cpp` +
`include/kalos/x11_replacement.hpp`, yet both commits list the new sources in
`CMakeLists.txt`. `sync-core.py` exports exactly the manifest, so a snapshot at
those pins misses required sources — the wheel build fails at configure with
`CMake Error at vendor/kalos/CMakeLists.txt:34 (add_library): Cannot find
source file: src/x11_replacement.cpp`. Neither the vendor snapshot nor the
lock was hand-patched to fake around it. With the orchestrator's approval the
pin was refreshed instead to the newest self-consistent commit, kalos
**`c6a1881c58968e919e0ed3d82b3f436af25ad47f`**, which carries both requested
platform-independent pieces — the binary64 underflow-guard semantics
(`0cbd012`) and the upstream `FindKalosOpenBLAS` explicit-`OpenBLAS_ROOT`
precedence fix (`c6a1881`) — while the x11_sigma/x11_replacement numerical
units remain excluded until upstream repairs its manifest (their contracts/
fixtures are not part of the python-kind export anyway).

Lock delta `4f0625cf…` → `c6a1881…`: **84 → 84 files, zero additions, zero
removals**; 11 vendor files content-refreshed (9 numerics sources with the
underflow guards, the regenerated `include/kalos/revision.hpp`, and the
updated `cmake/FindKalosOpenBLAS.cmake`). `sync-core.py --verify` passes
offline on the new pin.

Finder compatibility: the refreshed snapshot finder (upstream rewrite) uses
the same cache variables (`KalosOpenBLAS_INCLUDE_DIR`/`_LIBRARY`/`_FOUND`) and
the same `Kalos::OpenBLAS` target as pykalos's shadow module, and its new
explicit-root semantics agree with the shadow's; the shadow still runs first
and the snapshot's `find_package` short-circuits on the cached result, so the
upstream module never executes in a pykalos build (configure log shows exactly
one `Found KalosOpenBLAS` and the shadow's `KalosOpenBLAS probe OK` line). No
adaptation of the shadow module was required; it is kept because it is
strictly stronger (root-containment `FATAL_ERROR`s and the LAPACKE
`try_compile` probe versus upstream's warning-only check).

Qualified on Linux x86_64 with **only** `-DOpenBLAS_ROOT=/tmp/opencode/openblas`
under `env -u LD_LIBRARY_PATH` (no cache-pair overrides anymore): zero-warning
wheel `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`af6a53ba5323bf706a52f027202b99d0ffa65a5f7868094478fb055a596f80a6`; all **3**
smoke tests pass; installed extension links the pinned external **0.3.34**
provider (`ldd` → `/tmp/opencode/openblas/lib/libopenblas.so.0`, system
`libgomp`); `core_version()` reports commit `c6a1881c…` with unchanged
provider metadata. **No new Python surface was exposed** — the bindings
roadmap (still `core_version`, `capabilities`, `convolve`) is unchanged.

## M1 (final): pin advanced to f96603f — 2026-11-15

Upstream fixed the manifest gap proved above: kalos `f96603fac2f37ef62ebd637b455fed44ca7bad28`
extends `tools/source-files.json` to 87 core entries (adding
`src/x11_sigma.cpp`, `src/x11_replacement.cpp`, `include/kalos/x11_sigma.hpp`,
`include/kalos/x11_replacement.hpp`; the same commit also grows the R-kind
fixtures list to 132 entries) and adds `tools/check-manifest.py`, which fails
upstream CI if a `CMakeLists.txt` source is not in the manifest. That guard is
why advancing is now safe; pykalos's pin moved `c6a1881…` → `f96603f…`.

`sync-core.py --kind python` refreshed the snapshot offline-verifiably:
**84 → 88 vendor files** — exactly the four 22b.3 core files added, **zero
removals** (plus content updates to `vendor/kalos/CMakeLists.txt` and the
regenerated `revision.hpp`); the fixture entries stay out of the python-kind
export as designed. `sync-core.py --verify`: PASS (88 files, `f96603f…`).

Wheel evidence (Linux x86_64, venv, `env -u LD_LIBRARY_PATH`, **only**
`-DOpenBLAS_ROOT=/tmp/opencode/openblas`): the pykalos shadow finder still
runs first and the refreshed snapshot finder short-circuits (one
`Found KalosOpenBLAS` + shadow `probe OK` in the configure log); the new
`x11_sigma`/`x11_replacement` translation units compile into the core library;
zero-warning wheel `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`a8514c1588fe4259d5378708e5edab3114f22d24bcdc1f4d0eb148ef50edc249`; all **3**
smoke tests pass; `ldd` still resolves `libopenblas.so.0` to the pinned
external 0.3.34 provider; `core_version()['commit']` reports `f96603fac2f37…`.
No new primitives are exposed to Python — `capabilities()['primitives']` is
still `('convolve',)`; the bindings roadmap is unchanged.

## M1 (follow-up): pin advanced to cd004b0 — 2026-11-15

Kalos delivered `cd004b08bcb6cdf1e5b22b2cf34af721ccbaf06c` ("Make profiled
variances binary64 quotients for bit-identical recomputation"), the last
scratch-width divergence of the underflow-guard family, found by the rkalos
re-qualification against the `f96603f` pin: both likelihood kernels produced
the named `profiled_variance` as a once-rounded extended quotient while the
prediction kernels divide the stored binary64 sum in binary64 — 1 ULP apart
on x86-64. The pin moved `f96603f…` → `cd004b0…`; `sync-core.py --kind
python` changed exactly `vendor/kalos/src/diffuse_state_space.cpp`,
`vendor/kalos/src/regression_likelihood.cpp`, the regenerated `revision.hpp`
and `core.lock.json`; `sync-core.py --verify` PASS (88 files).

Wheel rebuilt with **only** `-DOpenBLAS_ROOT=/tmp/opencode/openblas` under
`env -u LD_LIBRARY_PATH`: zero warnings,
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`229f1fddd535d8f7e6972c80dded3c4817fe35df6c83ede643a998a927b758c8`; all
**3** smoke tests pass; `core_version()['commit']` = `cd004b08…`; under
`env -u LD_LIBRARY_PATH` the extension resolves `libopenblas.so.0` to the
pinned `/tmp/opencode/openblas/lib` (with the ambient `LD_LIBRARY_PATH` the
system 0.3.26 shadows the SONAME at load, per the known host hygiene note).
No new Python surface exposed; bindings roadmap unchanged.

## M2: NumPy interoperability qualification — 2026-11-16

**Decision (minimal surface): the boundary was kept as-is.** The acceptance
study against the pinned cd004b0 build (pybind11 3.1.0 `std::vector<double>`
type caster) showed the "list-only" assumption wrong: `convolve` *already*
accepts the full required interop set — Python sequences and iterables,
float64 NumPy arrays and views (contiguous, strided, negative-stride),
read-only buffers (`setflags(write=False)`, `memoryview` of `frombuffer`
bytes), `memoryview` and narrower dtypes via per-element conversion. It
rejects 2-D/0-D arrays, `bytes` and `str` with `TypeError`. NaN/Inf/empty
inputs raise the core's own `ValueError` ("polynomial coefficients must be
finite" / "…at least one coefficient") — the binding adds no policy, which is
exactly the promised mirror of core statuses. Masked arrays are rejected:
NumPy converts masked elements to NaN (with its own UserWarning) and the core
refuses non-finite coefficients. Because every accepted path **copies into
owned vectors before the GIL is released**, copy-in stays (zero-copy would let
GIL-holding Python threads mutate caller memory that the lock-free
computation still reads; the copy of 1M doubles costs milliseconds next to
O(n·m) convolution). A custom caster replicating this would add risk without
adding surface. The qualification therefore landed as: the boundary contract
written into the `convolve` docstring (no behavior change), the interop test
suite below, and the import-order study. `capabilities()['primitives']`
remains `('convolve',)`.

**Tests:** new `tests/test_numpy_interop.py` (9 tests, skips cleanly without
numpy): float64 arrays, non-contiguous/negative-stride/row views, read-only
buffers, dtype conversions (int64/float32/bool) and generators/tuples,
non-vector rejection, NaN/Inf/empty core-policy `ValueError`s, masked-array
rejection, copy-in non-aliasing (mutating the input after the call cannot
change results), and 1M-element contiguous + 500k strided timing sanity. Full
suite **12/12 OK** (3 smoke + 9 interop) in 0.17 s.

**Import-order qualification (feeds the public-wheel work).** Environment:
venv numpy 2.5.5 (bundles private-namespaced
`numpy.libs/libscipy_openblas64_-4b78795a.so`), pinned provider
`/tmp/opencode/openblas` (0.3.34), system `libopenblas.so.0` = Ubuntu 0.3.26
NO_LAPACKE present on this host. Under `env -u LD_LIBRARY_PATH`,
numpy-first, pykalos-first and interleaved use all pass; `/proc/self/maps`
shows both BLAS libraries coexisting; NumPy results are bit-identical before
and after loading pykalos — no interposition with PyPI NumPy. Two hazards
were proven, not assumed: (1) an already-loaded *system* `libopenblas.so.0`
(preloaded via `ctypes` with `RTLD_GLOBAL`, as a distro NumPy linking the
system BLAS would do) satisfies pykalos' `NEEDED` by SONAME **before** the
extension's RUNPATH is consulted, and import then fails with `undefined
symbol: LAPACKE_dpotrf_work`; (2) the host's ambient `LD_LIBRARY_PATH`
(system multiarch dir) likewise shadows the pinned SONAME at import. Both
confirm that publishable wheels need the auditwheel-spiked private provider
(namespaced symbols + names), as `dependencies/README.md` requires.

Wheel evidence (rebuilt after the docstring change, only
`-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u LD_LIBRARY_PATH`): zero
warnings, `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`c5df4a7d41e53fbc2f4a5cb772ed7d6f0c6390e37b92019c7419d3d3b6dac047`; installed
extension resolves `libopenblas.so.0` → `/tmp/opencode/openblas/lib` and
`libgomp` → system; `core_version()['commit']` remains `cd004b08…`.

## M2: pin advanced to 16f2785 — 2026-11-16

Routine pin advance `cd004b08…` → **`16f27859896cc2c2faae69e72e7c24e088f93153`**
("Qualify the complete fixed additive B pass", 22b.4 S1 — the S1-equivalent
upstream work including the B-pass sources, fixtures and manifest completion).
Pre-checked upstream-side before syncing: its `tools/check-manifest.py`-guarded
manifest now carries 89 core entries covering all 40 `CMakeLists.txt` sources.
`sync-core.py --kind python`: **88 → 90 vendor files** — exactly
`src/x11_b_pass.cpp` + `include/kalos/x11_b_pass.hpp` added, **zero removals**
(fixtures stay R-kind), plus content updates to `vendor/kalos/CMakeLists.txt`
and the regenerated `revision.hpp`; `--verify` PASS offline (90 files).

Wheel rebuilt with only `-DOpenBLAS_ROOT=/tmp/opencode/openblas` under
`env -u LD_LIBRARY_PATH`: zero warnings, the new `x11_b_pass.cpp` compiles
into the core, `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`df77fbfc102f672fa63a154725351fa762326ab9204ff2e1261849cc66d76936`; full
suite **12/12 OK** (3 smoke + 9 NumPy interop); `ldd` unchanged
(`libopenblas.so.0` → pinned `/tmp/opencode/openblas/lib`, system `libgomp`);
`core_version()['commit']` = `16f27859896cc…`. Surface unchanged:
`capabilities()['primitives']` remains `('convolve',)`; the B-pass unit is in
the pinned core but not exposed to Python.

## M2: batched pin advance to 2b93ab0 — 2026-11-16

Batched advance `16f2785…` → **`2b93ab00ab69708b2e5b871f313bed567a04a686`**
(spanning allocation staging, all pseudo-additive/decomposition modes and the
restricted fixed-model `x13_fit` composition + corpus); pykalos's pin is now
**realigned with rkalos at 2b93ab0**. Pre-checked upstream: the manifest
carries 101 core entries covering all 45 `CMakeLists.txt` sources; 243
fixture entries stay R-kind. `sync-core.py --kind python`: **90 → 102 vendor
files, zero removals** — 12 additions including the expected
`include/kalos/x11_decomposition.hpp`, `src/x13_allocation.cpp`/`.hpp` and
`src/x13_fit.cpp`/`.hpp` plus the intervening `x11_c_pass`, `x11_d_pass`,
`x11_selection_pass` and `detail/x11_pinned.hpp` units; `x11_b_pass.*`,
`CMakeLists.txt` and `revision.hpp` content-updated. `--verify` PASS offline
(102 files).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): zero warnings, all five new core translation units
compile, `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`9e287af9cb895f3e98f44c204b13dd72b4fa4da65a7baa2b5e5bd7754751a052`; full
suite **12/12 OK** (smoke + NumPy interop); linkage unchanged (pinned
0.3.34 provider + system `libgomp`); `core_version()['commit']` =
`2b93ab00ab697…`. **Surface unchanged**: `capabilities()['primitives']` is
still `('convolve',)` — `x13_fit` exists in the pinned core but is **not**
exposed to Python, per the bindings roadmap.

## M2: pin advanced to e490169, lock schema 2 — 2026-11-17

Pin `2b93ab0…` → **`e490169c95d287c1e66d0b930bf30ddc10a777e8`** (21-A
estimator units: pinned estimation control + Hannan–Rissanen initializer).
Upstream `tools/source-files.json` is now **three-sectioned** (`core: 105`,
`fixtures: 112`, `evidence: 139` after the evidence-root restructure).
pykalos's `tools/sync-core.py` was updated to match: exports still take the
`core` section only for the python kind, and new locks are written as
**schema 2** with per-snapshot **section provenance** (`"sections": ["core"]`
for `vendor/kalos`); `--verify` accepts schema 1 (existing pins) and 2 and
enforces provenance on new locks. Pre/post verification: schema-1 lock
verified before the export (old and new tool agree), schema-2 lock verified
after — `106 files` (`105` core + generated `revision.hpp`), **zero
fixture/evidence leakage** into `vendor/kalos` (checked by path prefix).

Lock delta `2b93ab0…` → `e490169…`: **102 → 106 vendor files, zero
removals** — added `src/estimation_control.cpp`, `include/kalos/estimation_control.hpp`,
`src/hannan_rissanen.cpp`, `include/kalos/hannan_rissanen.hpp`; ten
content-updated files (CMakeLists, backend/lapack/linear-algebra headers,
`x13_allocation.hpp`, `x13_fit.hpp`, `x11_replacement.cpp`, `x11_sigma.cpp`,
`revision.hpp`).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): zero warnings, both new estimator translation units
compile, `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`9d671e48e136e8af332fbedb878db3e00ccd67860fe660393c9b417a8c90c5e2`; suite
**12/12 OK**; linkage unchanged (pinned 0.3.34 provider, system `libgomp`);
`core_version()['commit']` = `e490169c95d28…`. **Surface unchanged**:
`('convolve',)` — the 21-A estimator units are present in the pinned core but
not exposed.

## M2: pin advanced to e19df2c — 2026-11-17

Pin `e490169…` → **`e19df2c7b7ded8fa90424a2945d48a2c43e676b9`** (21-B
log/level transformation decision + 21-C outlier scoring/forward selection,
plus three pinned-semantics fixes isolated in new R-unbound/C-unbound units
with an append-only `estimation_control` warm-start entry). All kalos reads
went through git objects at that commit (`git show/archive`), never its
working tree, which another agent was editing concurrently. Upstream manifest:
111 core entries covering all 50 `CMakeLists.txt` sources (guard-clean);
fixtures 112 / evidence 150 stay R-kind.

Delta inventory `e490169…` → `e19df2c…`: **106 → 112 vendor files, zero
removals** — added `src/transformation_decision.cpp` + `.hpp`,
`src/outlier_scoring.cpp` + `.hpp`, `src/outlier_scan_engine.cpp`,
`src/outlier_detail.hpp`; content-updated: `estimation_control.{cpp,hpp}`
(append-only), `CMakeLists.txt`, regenerated `revision.hpp`. Schema-2 lock
with provenance `sections: ["core"]`; **zero fixture/evidence leakage**
(path-prefix scan: none). `--verify` PASS pre (106 @ e490169) and post
(112 @ e19df2c).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): zero warnings, all three new translation units compile,
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`17295ddd08cd1b41df3042f309f1fb9e161397b0b48396844c6e244e761f030f`; suite
**12/12 OK**; linkage unchanged (pinned external 0.3.34 provider, system
`libgomp`); `core_version()['commit']` = full `e19df2c…` hash.
**No surface change**: `capabilities()['primitives']` remains `('convolve',)`
— the 21-B/21-C units are pinned in the core but deliberately unbound,
mirroring rkalos: R/Python-boundary qualification of intermediate estimator
units lands with the 21-G/H spec-level slices.

## M2: pin advanced to 2170435 — 2026-11-18

Pin `e19df2c…` → **`21704352cfc8c6af45e68041e42a9e7eb6d4f44d`** (item 21-D:
differencing decision + support cluster). Kalos was mid-next-slice in its
working tree; all upstream reads went through git objects at that commit
only. Manifest pre-check (git show): core **122** entries covering all 55
`CMakeLists.txt` sources; fixtures 112 / evidence 154 remain R-kind.

Delta inventory `e19df2c…` → `2170435…`: **112 → 123 vendor files, zero
removals** — added `src/differencing_decision.cpp` + `.hpp`,
`src/fdlibm.cpp` + `detail/fdlibm.hpp`, `src/ssq_levmar.cpp` +
`detail/ssq_levmar.hpp`, `src/ssq_deviances.cpp` + `detail/ssq_deviances.hpp`,
`src/sarima_stabilization.cpp` + `detail/sarima_stabilization.hpp`, and
`detail/hannan_rissanen_pipeline.hpp`; content-updated: `CMakeLists.txt`,
`estimation_control.{cpp,hpp}` (EstimationSolver seam), `hannan_rissanen.cpp`
(HR refactor with the four transcription fixes — a core **behavior change but
non-surface**: HR is not bound to Python, and the pinned smoke/interop suite
is unaffected), regenerated `revision.hpp`. Schema-2 lock, provenance
`["core"]`, **zero fixture/evidence leakage**. `--verify` PASS pre (112 @
e19df2c) and post (123 @ 2170435).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): zero warnings, all five new translation units compile,
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`f7bbeee6cd24c42c5a5b7cead17d327ef43cfb0777d533a779bd7947192d7b6e`; suite
**12/12 OK**; linkage unchanged (pinned external 0.3.34 provider, system
`libgomp`); `core_version()['commit']` = full `2170435…` hash.
**No surface change**: `capabilities()['primitives']` remains `('convolve',)`
— the 21-D units are pinned in the core but deliberately unbound until the
spec-level slices, mirroring the rkalos decision.

## M2: pin advanced to 0930c9b — 2026-11-18

Pin `2170435…` → **`0930c9b153928735b80a0f4150373216544aeca7`**, advancing
**directly past the intermediate `7200a56`** so one pin covers both item 21-E
(initial ARMA identification) and item 21-F (ARMA refinement/comparison).
Kalos reads exclusively via git objects at `0930c9b` (working tree
mid-next-slice elsewhere). Manifest: core **126** covering all 57
`CMakeLists.txt` sources; fixtures 112 / evidence 170 R-kind only.

Delta inventory `2170435…` → `0930c9b…`: **123 → 127 vendor files, zero
removals** — added `src/initial_arma_identification.cpp` + `.hpp` and
`src/arma_refinement.cpp` + `.hpp`; content-updated: `CMakeLists.txt`,
`include/kalos/differencing_decision.hpp` and regenerated `revision.hpp`.
Correction to the handoff brief: the 21-D deterministic record-initialization
fix landed in **`differencing_decision.hpp`** (verified `2170435..0930c9b`
diff: header 21+/15−; the `.cpp` is unchanged), and the HR transcription fixes
are now four slices back. Schema-2 lock, provenance `["core"]`, **zero
fixture/evidence leakage**; `--verify` PASS pre (123) and post (127).
Both behavior changes are **non-surface**: none of the 21-E/21-F/21-D units
is bound to Python; `capabilities()['primitives']` remains `('convolve',)`
(21-E/21-F pinned but deliberately unbound, mirroring rkalos until the
spec-level boundary slices).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): sha256
`e97c67065ad98def55577a791b297eb333f79dad3c0a57c90ce911716eea366b`; both new
translation units compile; suite **12/12 OK**; linkage unchanged (pinned
external 0.3.34 provider + system `libgomp`); `core_version()['commit']` =
full `0930c9b…`.

**Upstream warning flagged (not pykalos-fixable, vendor is read-only):** the
wheel build emitted **22 `-Wc++20-extensions` warnings**, all from
`vendor/kalos/src/initial_arma_identification.cpp` (lines 516–524), which
uses C++20 designated initializers in a target that declares
`cxx_std_17`; g++ 13 accepts them as GNU extensions but MSVC/`-pedantic-errors`
would reject them. Zero warnings originate from pykalos-owned code.
Recommendation: upstream should either bump the core to `cxx_std_20` or
rewrite those initializers positionally; rkalos compiles the same snapshot
and will see the same noise.

## M2: pin advanced to e7af23f — 2026-11-19

Pin `0930c9b…` → **`e7af23f222315e320ab30338ff8188e74bd444ed`** (item 21-G
regression stage tests + mean rules). Kalos read exclusively via git objects
at that commit. Manifest: core **128** covering all 58 `CMakeLists.txt`
sources; fixtures 112 / evidence 179 R-kind only. Delta: **127 → 129 vendor
files, zero removals** — added `src/regression_variable_tests.cpp` +
`include/kalos/regression_variable_tests.hpp`; content-updated
`CMakeLists.txt` and `revision.hpp`. Schema-2 lock, provenance `["core"]`,
zero fixture/evidence leakage; `--verify` PASS pre (127) and post (129).

Wheel (bare `-DOpenBLAS_ROOT=/tmp/opencode/openblas`, `env -u
LD_LIBRARY_PATH`): sha256
`e920471adf080d5e5354b40d79fb28f9164235c60b008a053a5cde543d1f02d8`; the new
translation unit compiles; suite **12/12 OK**; linkage unchanged (pinned
external 0.3.34 provider + system `libgomp`); `core_version()['commit']` =
full `e7af23f…`. The warning count is unchanged at the **22 known vendor
`-Wc++20-extensions` occurrences** from `initial_arma_identification.cpp`
(flagged upstream in the previous entry; no new warnings). **Surface
unchanged**: `capabilities()['primitives']` = `('convolve',)` — the 21-G unit
is pinned in the core but unbound like all other estimator units, mirroring
rkalos.

## Ops: scratch root relocated — 2026-11-19

The maintainer moved the scratch root: **`/tmp/opencode` is dead** (its
symlink was intentionally deleted; a stray leftover directory exists there
but holds no live provider/venv). All scratch now lives at
**`/data/home/kowa/seasonaladjustment/tmp_opencode`** ("SCRATCH") — pinned
provider `SCRATCH/openblas` (LP64 CBLAS/LAPACKE 0.3.34, unchanged build),
venv `SCRATCH/venv-pykalos` (recreated; CPython 3.12.3; its `bin/*` script
shebangs of moved origin are broken — invoke tools as
`SCRATCH/venv-pykalos/bin/python -m pip/...`). Environment note for
successors: build with
`CMAKE_ARGS=-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`
(still bare, shadow finder authoritative) under `env -u LD_LIBRARY_PATH`.

Operational repair performed (no pin change, still `e7af23f222315…`): the
previously installed wheel's embedded RUNPATH pointed at the dead
`/tmp/opencode/openblas/lib`, so import failed with the system SONAME
fallback (`undefined symbol: LAPACKE_dpotrf_work`). Rebuilt the wheel from
HEAD against the SCRATCH provider:
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`59328b286673b93e3e6a0e5e9d696fa028f109d5deb87ff315c607a3f905e08d`
(22 warnings, all the known vendor `-Wc++20-extensions` occurrences, none
new); reinstalled into SCRATCH/venv-pykalos; **12/12 suite OK**; `ldd`
resolves `libopenblas.so.0 =>
/data/home/kowa/seasonaladjustment/tmp_opencode/openblas/lib/libopenblas.so.0`
(+ system `libgomp`); `core_version()['commit']` unchanged,
`primitives` still `('convolve',)`. A repo scan for embedded `/tmp/opencode`
paths found only the historical dated entries above (deliberately unedited);
the pykalos-owned build tooling needed no change — README documents
`/path/to/openblas` generically and the CI workflow uses `runner.temp`.

## M2: pin advanced to b773d27 — 2026-11-20

Pin `e7af23f…` → **`b773d27a66ef2ee50445a6930c307111efc99ff8`** (the 21-H
slice: stage-Z decision-unit qualification, 21-H.0 final-information
producer, 21-H.1 automatic-pipeline driver, 21-H.2 JVM-oracle
qualification, plus `3a54b95` replacing the C++20 designated initializers
and `b773d27` pinning unfused FP semantics). Kalos reads exclusively via
git objects at that commit (its working tree held untracked scratch files;
tracked files equal the commit). Manifest pre-check: upstream
`check-manifest.py` PASS at b773d27 — core **140** entries covering all
add_library sources; fixtures 112 / evidence 190 stay R-kind.

Delta inventory `e7af23f…` → `b773d27…`: **129 → 141 vendor files, zero
removals** — added `src/x13_automatic.cpp` + `.hpp`,
`src/final_estimator.cpp` + `include/kalos/final_estimator.hpp`,
`src/final_information.cpp` + `.hpp`, `src/arma_diagnostics.cpp` + `.hpp`,
`src/special_functions.cpp` + `include/kalos/detail/special_functions.hpp`,
`include/kalos/detail/filter_utility.hpp`, `src/mlj_engine.hpp`;
content-updated: `CMakeLists.txt` (adds the PUBLIC
`-ffp-contract=off` block), `fdlibm.cpp`, `initial_arma_identification.cpp`
(initializer cleanup), `outlier_scan_engine.cpp` (bulk extraction into the new `mlj_engine.hpp`),
`ssq_levmar.cpp`, regenerated `revision.hpp`. Schema-2 lock, provenance
`["core"]`, zero fixture/evidence leakage; `--verify` PASS pre (129 @
e7af23f) and post (141 @ b773d27). The provider lock
(`dependencies/openblas.lock.json`) is unchanged, so the SCRATCH OpenBLAS
0.3.34 build was reused as-is — the pin machinery exports sources only.

**FP-semantics pin verified end-to-end.** b773d27 adds
`target_compile_options(kalos PUBLIC -ffp-contract=off)` (GNU/Clang;
`/fp:precise` on MSVC). In the pykalos build it propagates via the
INTERFACE of the `kalos::kalos` target consumed through
`add_subdirectory(vendor/kalos)` + `target_link_libraries(_kalos …)`;
verified `CMAKE_EXPORT_COMPILE_COMMANDS=ON` + a verbose clean rebuild:
**all 65 translation units** — 64 vendor core objects **and the pykalos
binding TU `bindings/module.cpp`** — carry `-ffp-contract=off` on their
g++ command lines (e.g. `… -O3 -DNDEBUG -fPIC -fvisibility=hidden
-flto=auto -fno-fat-lto-objects -ffp-contract=off -fopenmp …
bindings/module.cpp`). This is what the 21-H.2 JVM goldens require
(unfused `a*b+c`).

Wheel (`SCRATCH/venv-pykalos`, `env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`):
**zero compiler warnings anywhere** — the 22 known vendor
`-Wc++20-extensions` occurrences from `initial_arma_identification.cpp`
(flagged since the 0930c9b entry) are gone via upstream `3a54b95`;
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`a23593186cb71470717999c877e9672d76b39f01289d90b64f8991641994f5b6`;
installed RUNPATH `$ORIGIN:…/tmp_opencode/openblas/lib` preserved and
`ldd` (with `LD_LIBRARY_PATH` unset) resolves `libopenblas.so.0` →
SCRATCH 0.3.34 provider + system `libgomp`.

Suite: **12/12 OK** under `pytest` 9.2.0 (first pytest run — installed
into the venv; the same 12 tests as the previous `unittest discover`
checkpoints) with `LD_LIBRARY_PATH=SCRATCH/openblas/lib`;
`core_version()['commit']` = full `b773d27…`.

**Drift verdict: bit-identical.** A 7-case convolve corpus captured from
the installed e7af23f wheel (smoke, unit, Henderson-symmetric, asymmetric
linspace, 4096×257 seeded-RNG, subnormal 1e-300/3e-308, 1e150 large-scale)
was re-run after reinstall: every output's sha256-over-binary64-bit-patterns
matches exactly; `capabilities()` unchanged
(`('convolve',)` — the entire 21-H automatic-pipeline surface is pinned in
the core but deliberately unbound, mirroring rkalos). Only
`core_version()['commit']` differs, as expected. This matches upstream's
own local validation: the plain x86-64 baseline has no FMA to contract,
so the flag changes nothing on this host — it pins the semantics for FMA
machines (arm64, x86-64-v3 CI images) where the 21-H.2 goldens would
otherwise drift.

## M4: automatic preprocessing bound at the Python boundary — 2026-11-20

Pin `b773d27…` → **`b2573fc011aee37eced0e97ddfd86d88349887c2`** (item 21-H.3:
the oracle closed at thirteen cases — airline-start ODM fix, JVM-surface
AR/SAR export signs, landing-AICC adjusted log-likelihood, golden-generator
factory-index ODM translation; upstream gates at that commit: oracle
4637/0, sweep 71401/0, ctest 62/62 serial+OpenMP). Upstream
`check-manifest.py` PASS first (140 core / 112 fixture / 190 evidence).
Delta `b773d27…` → `b2573fc…`: **141 → 141 vendor core files, zero
additions/removals** — content-only updates to `CMakeLists.txt`,
`include/kalos/outlier_scoring.hpp`, `src/outlier_scoring.cpp`,
`src/x13_automatic.cpp` + regenerated `revision.hpp`; schema-2 lock, `--verify`
PASS pre (141 @ b773d27) and post (141 core + 6 evidence @ b2573fc).

**Machine extension — the evidence snapshot.** The boundary tests replay the
JVM-pinned corpus, and pykalos had no fixture convention (the convolve tests
carry their data inline), so the pin machinery grew the one auditable
mechanism the schema was designed for: for `--kind python`, the upstream
`evidence` section is now exported for a minimal directory allowlist
(`EVIDENCE_ALLOWLIST = validation/evidence/native/x13-automatic/` only) into
a **separate `vendor/kalos-evidence` snapshot with provenance `["evidence"]`**
(6 files: cases/inputs/oracle-events/oracle-facts CSVs + metadata.R +
SHA256SUMS.csv, 775 KB). Nothing leaks into `vendor/kalos` (the core snapshot
stays `["core"]`-only and the `--verify` exactness now covers both
directories); sdist packaging extended accordingly.

**The automatic capability.** `_kalos.x13_automatic_fit(request: dict) ->
dict` binds the core entry verbatim: the raw layer REQUIRES every decoder
scalar (missing key → KeyError; unknown enum name → ValueError) including the
REQUIRED sigma policy (unset → the pinned
`unsupported:x13 fit requires an explicit sigma policy`); the request dict is
fully read into owned C++ before the GIL is released, the whole result graph
(final description, coefficients, variables, landing stats, the complete
pinned decision chain with each machine's projected record — scalars/notes
kept verbatim as ordered pair lists — and the downstream composition with
the three qualified tables) converts back to plain dicts. Shape violations
map the core's `std::invalid_argument` onto ValueError. The product entry
`pykalos.x13_automatic(series, *, frequency, start_year, start_period, mode,
sigma, …, **module-scalar overrides)` applies the FAMILY decisions at this
layer only: omitted `sigma` → the maintainer 2026-11-17 default `"legacy"`,
echoed as `result["sigma_policy_provenance"]` = `"legacy (default)"` /
`"legacy (explicit)"` / `"accurate (explicit)"`; the decoder-pinned module
scalars (`_X13_AUTOMATIC_DEFAULTS`, JVM-corpus values incl. the module-space
`ub1 = 1/1.0309278350515465` reciprocal doubles) and the decoder X-11 block
(msr seasonal, automatic Henderson, `"undefined"` mode) default here and stay
explicit toward the core. `capabilities()["primitives"]` is now
`('convolve', 'x13_automatic')` plus an `automatic` block (schema 2,
`sigma_policy_default: "legacy"`, envelope, deferred list).

**Fail-closed matrix (verified in the suite, no silent fallback to the
restricted fit — no restricted surface exists here):** Python `ValueError`/
`TypeError` before the core call for unknown mode/policy/msr/seasonal/
outlier-type names and any unexpected keyword (regression inputs have NO
surface; the error says user-variable detection is deferred to 21-I); the
core's verbatim statuses otherwise — non-monthly,
non-finite input, `backcast/forecast != 0`, deferred
calendar/easter/TD/user flags, outlier span narrower than the series
(0-based endpoints), and the raw-entry missing policy; all keep
`available=False` with the provenance echo.

**Qualification.** `tests/test_x13_automatic.py` + `tests/x13auto_corpus.py`
(the corpus reader mirrors the core's golden generator: `req`-echo request
mirror with module-space reciprocal conversion, event kinds 1–5, `var`-fact
identities, three tables; `test_evidence_sha256sums` hashes the vendored
files against `SHA256SUMS.csv`). The full thirteen-case oracle ran in the
foreground: **32 passed + 7 subtests, 6m53s; 4353 checks, 0 failures; all
13 cases decision-bit-identical** — every case status `available`; final
descriptions, `mode_effective`, neff, variable identities (name/type/
position/regeffect), differencing triples, ARMA selections, panel
membership, ODM picks and incoming cv bits, cascade remarks, chain counts:
all exact (model-facts 92/92, variables 45/45, diff-decisions 39/39,
arma-decisions 52/52, odm-decisions 20/20, chain-counts 52/52). Measured
worsts vs the contract bands — **no relaxation**: tmean 7.423e-4 (1e-3,
multi/diff0), panel BIC2 8.095e-3 (1e-2, ao_nodet — upstream's 8.1e-3),
AICC display 3.418e-6 (1e-5), landing loglik/aicc/regcoef 4.482e-7 (2e-3),
ARMA landing coefficients 9.747e-3 (1e-2, ao_nodet — upstream's 9.8e-3),
tables 5.036e-7 (1e-6, multi/out[48] — upstream's 5.0e-7); the eight
outlier-free cases' tables are bit-identical, the pinned deterministic-chain
behaviour. Default `pytest tests` set = the 12 baseline tests + the corpus/
boundary tests + the eight outlier-free cases: **27 passed** (the cheap tier
upstream itself designates); detection-on cases run via
`PYKALOS_X13AUTO_CASES`.

Wheel (`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=SCRATCH/openblas`):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`3a1ff4a4f637ccdd28ebfc318f3e80f50fca438685d08a4dfa52387dec150af3`, **zero
compiler warnings**, RUNPATH `$ORIGIN:SCRATCH/openblas/lib` intact (ldd with
the ambient `LD_LIBRARY_PATH` unset resolves the pinned 0.3.34 provider +
system `libgomp`), `core_version()['commit']` = full `b2573fc…`. Clean-tree
`compile_commands.json` re-verified: **65/65 translation units carry
`-ffp-contract=off`** (64 vendor + the binding TU `bindings/module.cpp`) —
the PUBLIC propagation of the vendored CMakeLists survives the binding
growth. **Drift verdict: none at the Python boundary** — decisions
bit-identical to the JVM pins across the suite's two full 13-case
executions; the sigma-default trio (`legacy (default)`/`legacy (explicit)`/
`accurate (explicit)`) answers identically on quick, the convolve surface
unchanged (baseline 12/12 green on the final wheel).

## M5: pin advanced to f500162 — horizon envelope extended and qualified — 2026-11-21

Pin `b2573fc…` → **`f500162a3be1539803566f9bc8f071e0deb4f66b`** (item 21-H.4:
the `arima_forecasts` unit plus the nonzero-horizon `initialStep` route wired
into the automatic driver, incl. the estimation-block AR sign fix; the
intervening `7564ce7` is workflow-only). Upstream `check-manifest.py` PASS at
f500162 first (142 core / 112 fixture / 195 evidence). Vendor delta:
**141 → 143 core files** — added `include/kalos/arima_forecasts.hpp` +
`src/arima_forecasts.cpp`; content-updated `CMakeLists.txt`,
`x13_allocation.hpp/.cpp`, `x13_automatic.hpp/.cpp` + regenerated
`revision.hpp`.

**Machine extension — evidence allowlist (maintainer decision, recorded).**
The checkpoint STOP of 2026-11-20 escalated the discovery that 21-H.4
deliberately deletes the core's zero-horizon refusal; the recorded decision is
to advance the pin AND extend the horizon envelope, qualified against the
upstream JVM horizon captures. `EVIDENCE_ALLOWLIST` in `tools/sync-core.py`
grew from `x13-automatic/` only to also include
`validation/evidence/native/x13-horizon/`: the vendored `vendor/kalos-evidence`
mirror is now **11 files** (the six 21-H oracle files plus the five horizon
captures — cases/inputs/oracle-facts CSVs + metadata.R + SHA256SUMS.csv, R
4.5.1/JVM 21 double-captured on 2026-11-20, provenance `["evidence"]`, own
SHA256SUMS gate). Nothing leaks into `vendor/kalos` (still `["core"]`-only).
`--verify` PASS pre (141 core + 6 evidence @ b2573fc) and post
(143 core + 11 evidence @ f500162).

**The envelope change — horizons {0..N}, otherwise unchanged.** At b2573fc
`src/x13_automatic.cpp` refused nonzero X-11 horizons
(`unsupported:x13 fit requires zero horizons`); the driver at f500162 delivers
the route instead: horizons are month counts (negative = |h| annual
frequencies, normalized by the driver, echoed normalized in `fit`) and feed
the downstream composition ONLY — estimation, the decision chain and the
landing coefficients are horizon-invariant
(x13-automatic-pipeline-contract.md, "Horizon extension (21-H.4)"). EVERY
OTHER fail-closed pin stays verbatim: non-monthly, non-finite input, deferred
calendar/easter/TD/user flags (21-I), outlier span < series, raw-entry missing
sigma policy, unknown spec names, regression inputs. capabilities()
`automatic` block bumps to **schema 3**: `zero_horizon_only` replaced by
`horizon_envelope`; the raw-entry docstring and the wrapper docstring now say
horizons `{0..N}`.

**Re-pin and qualification.** The fail-closed matrix entries `backcast=1` and
`forecast=2` are re-pinned to the new contract (accepted: `status available`,
`available=True`, `fit` horizon echo, `out` length `n+bc+fc`). New
`tests/test_x13_automatic_horizon.py` (+ `load_horizon_corpus()` in the corpus
reader) replays the four JVM horizon captures through
`pykalos.x13_automatic`. NO relaxation: at the boundary the exposed decisions
are BIT (status, final description, `mode_effective`, variable identities,
neff, horizon echo, table lengths) and numerics ride the upstream bands
transcribed from `tests/jvm_x13_automatic_horizon.h` kCases at f500162 for the
three boundary-exposed tables (`HZ_BANDS`, copied never widened; the bit-tier
`a1`/`d18`/`d18a`/`d18b` claims live upstream — those tables do not cross the
binding); landing coefficients and stats reuse the existing zero-horizon
contract bands (1e-2/2e-3) because the horizon captures pin byte-identical
landing facts. Case selection `PYKALOS_X13HZ_CASES`, default the
detection-free `quick_h6`; `test_evidence_sha256sums` now verifies both
captures.

Wheel (`SCRATCH/venv-pykalos`, `env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=SCRATCH/openblas`):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`97ae136e9585bf3b477c4cf9989e5f9b1f9c46d83b1b995fc2a326c6128857b4`, **zero
compiler warnings**, **66/66 TUs carry `-ffp-contract=off`** (65 vendor — the
64 + `arima_forecasts.cpp` — plus the binding TU), RUNPATH
`$ORIGIN:SCRATCH/openblas/lib` intact (ldd with the ambient `LD_LIBRARY_PATH`
unset resolves the pinned 0.3.34 provider + system `libgomp`),
`core_version()['commit']` = full `f500162…`.

Suites. Default `pytest tests`: **30 passed + 7 subtests** (27 + the two
horizon shape tests + the `quick_h6` qualification; the re-pinned pair keeps
the matrix 7/7 green). Full gate (both detection sets, `-s`, 11m09s):
**38 passed + 7 subtests, 0 failures**. Zero-horizon oracle scoreboard
**4353 checks / 0 failures — every measured worst byte-identical to the M4
record** (tmean 7.423e-4, panel BIC2 8.095e-3, AICC display 3.418e-6, landing
stats 4.482e-7, landing coefficients 9.747e-3, tables 5.036e-7). New horizon
scoreboard **1287 checks / 0 failures**: all bit families exact
(decisions/echo/lengths/variables/status), worsts well inside the transcribed
bands — out 1.047e-6 (band 2e-5, so_h6), d11final 3.130e-7 (5e-6, so_h6),
e11 3.763e-7 (5e-6, multi_b3h6), hz landing coefficients 3.003e-4 (1e-2),
landing stats 3.507e-8 (2e-3). **Drift verdict: beyond the recorded contract
change, none** — the zero-horizon surface is bit-stable and the horizon
acceptance is JVM-qualified at the core's own tiers. CI note: the
`smoke.yml` core-tools checkout ref `4f0625c` needs no move —
`tools/build-openblas.py` is the identical blob (`69285ff…`) at f500162.

## REVIEW-1: request-validation hardening at the Python and raw-bindings boundary — 2026-11-23

Adopts the two P1 sections of `adaption_in_the_implemetation_needed.md`
(external review dated 2026-11-23 at `808e01c`, tracked at the repo root,
referenced never edited): **"Validate the Python automatic-fit request
before coercion"** and **"Reject unknown raw keys and negative budgets"**.
Core pin unchanged (`f500162…`); no `vendor/` file touched; the raw
entry's explicit-sigma contract and the convenience entry's legacy
default are verbatim unchanged (pinned by
`test_explicit_sigma_contract_unchanged`).

**Python boundary (`src/pykalos/__init__.py`).** New private validators
(`_request_int/_request_flag/_request_float/_request_span/_request_series`)
run before any use of a request value; the function body contains no
`int()`/`bool()`/`float()` coercion left. Documented policy table lives on
the `x13_automatic` docstring (pointer from the module docstring),
mirrored in C++ comments. Decisions: integer slots accept `int` and
`__index__` integer scalars (numpy integers) — the review's RECOMMENDED
strict set — and refuse `bool` and EVERY float including an integral one;
flags accept `bool` and `numpy.bool_` only (duck-typed, no numpy import;
the type-name check covers numpy 1 `bool_` and numpy 2 `bool` spellings);
`outlier_span` takes exactly two integer endpoints; the series refuses
`str`/`bytes`/bytearray/memoryview, mappings, sets, 0-D/>1-D arrays and
text/non-scalar elements, keeps ordered iterables, 1-D arrays and numeric
scalars, and leaves NaN/Inf elements to the core's documented
"complete finite series" status (M2 convolve doctrine). The per-month
seasonal default is allocated only from the validated frequency.
Well-formed-but-unsupported requests are NOT pre-empted: `frequency=4`
still reaches the core and keeps `unsupported:x13 automatic fit monthly
series only`; deliberately NO range rules were added at the boundary
(negative `backcast`/`forecast` are legal 21-H.4 semantics; any range
check would pre-empt core statuses).

**Raw boundary (`bindings/module.cpp`).** `validate_request_keys` checks
every dict key against the 44-required/6-optional raw schema and raises
`TypeError` naming all unknown keys — the `use_calender_detection` typo
can no longer silently vanish (the review's observation that the same
status came back is pinned fixed). Both budgets are sign-checked BEFORE
the `size_t` conversion (negative → `ValueError` naming field and value;
the old `-1 → SIZE_MAX` wraparound is pinned fixed). Every field is read
through explicit typed getters (`req_int/req_bool/req_double/req_str/
req_series` + manual `outlier_types`/span parsing): integers must
implement `__index__` (`bool` refused; note EVERY ndarray satisfies
`PyIndex_Check` because numpy fills the slot, so the conversion itself is
the scalar test in `req_series`), flags must be real Python `bool`s (the
raw entry refuses `numpy.bool_` — documented asymmetry versus the product
entry), text/binary containers and per-element text are refused, and all
failure messages name the field and the offending type (replacing
pybind11's anonymous `Unable to cast … type '?'` `RuntimeError`s with
`TypeError`s). One deliberate widening: a **generator** `input` now
reaches the core (the old vector caster rejected it with the anonymous
RuntimeError while the wrapper's `float()` path had always accepted
generators; the raw entry now matches the documented iterable policy).

**Coercion before/after (probe list; `tmp_opencode/review1/pre-probe*.log`
BEFORE on the pre-change wheel — extracted from `dist/` — and
`post/final-probe*.log` AFTER on the final wheel).**

| input (entry) | BEFORE | AFTER |
|---|---|---|
| `frequency=12.9` (wrapper) | sent `frequency=12` | `TypeError: … 'frequency must be an integer, got the float 12.9; fractional values are refused (no truncation) …'` |
| `start_period=1.9` (wrapper) | sent `first_period=1` | `TypeError` naming `start_period` |
| `forecast=0.9` (wrapper) | sent `forecast=0` (horizon silently removed) | `TypeError` naming `forecast` |
| `backcast=float('nan')` (wrapper) | `ValueError` from `int()` | `TypeError` (consistent class) |
| `frequency='12'` / `frequency=True` (wrapper) | sent 12 / sent **1** (`["msr"]*1` allocated) | `TypeError` both |
| `start_year=1970.5`, `trend_length=0.9` (wrapper) | sent 1970 / 0 | `TypeError` both |
| `outlier_span=(0,5,9)` (wrapper) | sent `(0, 5)` (third dropped) | `TypeError: … needs exactly two integer endpoints, got 3 values …` |
| `outlier_span=(0.9,5.9)` (wrapper) | sent `(0, 5)` | `TypeError` naming `outlier_span[0]` |
| `outlier_span='12'` (wrapper) | sent `(1, 2)` (string indexing!) | `TypeError` (text refused) |
| `use_calendar_detection='False'`, `outliers='False'` (wrapper) | sent **True** | `TypeError: … 'False' would have meant True` |
| `use_user_variables=1` (wrapper) | coerced True by truthiness | `TypeError` |
| digit-string / bytes series (wrapper) | reached the core as `[1.0,2.0,…]` | `TypeError` (text/binary refused) |
| multivariate list / 2-D ndarray / np scalar / **dict** / `['1.5',…]` series (wrapper) | confusing `TypeError` / **dict iterated its keys silently** / strings float()-parsed | clear `TypeError`s, all refused |
| `frequency=np.int64(12)`, `np.bool_` flags, np-int span, int64/float64 1-D arrays (wrapper) | accepted | **still accepted** (pinned) |
| unknown key `use_calender_detection` (raw) | **silently ignored, same status** | `TypeError: … unknown key(s): use_calender_detection …` |
| `outlier_max_round=-1` / `outlier_max_outliers=-2` (raw) | status `available` (SIZE_MAX budget) | `ValueError: … must be non-negative, got -1` |
| budgets negative via `**overrides` (wrapper) | same wraparound | same `ValueError` (raw parser, pinned) |
| flag `'False'`/`1`/`np.True_` (raw) | str → anonymous `RuntimeError`; **int/np.True_ coerced to True** | `TypeError` naming field, all three |
| digit-string/bytes/memoryview `input` (raw) | anonymous `RuntimeError` | `TypeError` naming `'input'` |
| `input=['101.0',…]` (raw) | `RuntimeError` (whole list rejected) | `TypeError` ("text elements are refused") |
| 2-D ndarray `input` (raw) | anonymous `RuntimeError` | `TypeError` ("non-scalar element of type ndarray") |
| `sigma=b'legacy'` (raw) | **accepted** (string caster took bytes) | `TypeError` |
| `frequency=12.9`/`True`, `backcast=0.9`, `outlier_span=(0.9,5.9)`/3-tuple (raw) | anonymous `RuntimeError` | `TypeError`s naming fields |
| input generator (raw) | `RuntimeError` (rejected) | **accepted** (documented widening) |
| valid monthly request (both entries), quarterly `frequency=4`, NaN series, narrow span, deferred flags | core statuses | **identical** core statuses (pinned rows) |

**Tests.** New `tests/test_request_validation.py`: **52 tests + 51
subtests** — every malformed probe-list input through the entry that
accepted it (wrapper slots/flags/span/series; raw keys/budgets/flags/
input/span incl. the mapping/set raw-input regression), the
typo/negative/valid trio through **both** entries, accepted-interop pins
(numpy int scalars, `np.bool_` on the product entry only), and status
rows pinning the existing core responses unchanged: monthly valid
`available`, quarterly valid `…monthly series only`, deferred-flag,
NaN-series finite, narrow-span refusal, missing `mode` `KeyError`
message, explicit-sigma contract.

**Gates (all under `env -u LD_LIBRARY_PATH`, provider
`SCRATCH/openblas`, wheel `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`
sha256 `5d08fdd5f03d84a583e1f2d9e0650a3e29f520fcb0b6b494c4c60da7da1876e8`,
zero compiler warnings, `ldd` → pinned 0.3.34 + system `libgomp`).**
Default `pytest tests`: **30 passed + 7 subtests → 82 passed + 58
subtests** (30 + the 52 new), 0 failures, 3m01s; smoke stays 3/3,
discovery baseline 30 confirmed (`unittest discover` runs the new file
identically to pytest). **Bit-unchanged verdict: proven** — the M4 and
horizon scoreboard blocks (worst relative deviations per family, `-s`
capture `pre-default-suite.log` vs `final-default-suite.log`) are
**byte-identical pre/post** apart from the pytest summary line: landing
coefficients keep worst `9.747e-03` at `ao_nodet/arma1` (the four
review-named landing cases live in the default tier), landing stats
`4.482e-07` at `ao_nodet/aicc`, tables `5.385e-16` at
`mode_logadd/e11[64]`, hz quick tier `1.845e-07` at `quick_h6/out[101]`
— identical in both captures. The detection tier was re-verified on the
final wheel separately: `ao,ls,multi,so` → 11 passed + 7 subtests, 1375
checks 0 failures (tmean `7.423e-04` multi/diff0, tables `5.036e-07`
multi/out[48]); horizon `ao_b3,multi_b3h6,so_h6` → 5 passed, 974 checks
0 failures (out `1.047e-06` so_h6, d11final `3.130e-07`, e11
`3.763e-07`) — every worst reproduces the M4/M5 records verbatim.

**Review-check diagnostic ("four landing-coefficient failures on
macOS/Homebrew — repeat with the qualification provider BEFORE changing
tolerances").** On Linux x86-64 with the **qualified OpenBLAS 0.3.34
provider** the four cases (`ao_nodet`, `mode_logadd`, `mode_mult`,
`mode_pseudo`) **PASS both before and after this change** — they live in
the default (outlier-free/forced-mode) tier, so the pre/post default
suite replays above already carry them (byte-identical landing
coefficient worst `9.747e-03` at `ao_nodet/arma1`); a dedicated
four-case run added the isolated evidence: pre-change wheel 11 passed +
7 subtests, 1324 checks 0 failures (167.75s), post-change wheel 11
passed + 7 subtests, same 1324 checks 0 failures, worsts reproducing the
M4 record (landing coefficients `9.747e-03` at `ao_nodet/arma1`, panel
BIC2 `8.095e-03` at `ao_nodet/arma0/panel2/bic`, tmean `4.841e-04` at
`ao_nodet/diff0/tmean`). No tolerance was touched and none is needed on
this provider; the divergence is a property of the reviewer's Homebrew
provider build, not of the pinned-qualification path.

**Adjudication (where the review over-states or under-states).**
(1) The `'False' → True` flag coercion is a WRAPPER behavior only — the
raw entry already refused strings, albeit with an anonymous
`RuntimeError` (`flag='False'` BEFORE rows above); the fix still had to
land in both places because the raw entry accepted `1`/`np.True_` as
True. (2) "digit string and bytes reached the core as series input" is
confirmed via the wrapper's `float()` path and a raw request dict
carrying them; the raw container cast itself rejected them. (3) "check
scalar integer fields for exact values **and range**" was implemented as
exactness+type only: boundary range rules would pre-empt documented core
statuses (monthly-only, negative-horizon envelope) — recorded deviation,
tests pin the core statuses instead. (4) Undocumented siblings found and
fixed while at it: dict series iterated keys silently; `frequency=True`
became 1 and `["msr"]*1` allocated from it; `sigma=b'legacy'` accepted
raw. (5) Reviewer's `__init__.py#L119`/`module.cpp#L63/#L473/#L424` line
refs verified against the pre-change tree (drift < 10 lines).

**Deferred (dated, deliberate — nothing silently dropped).**
All remain gated on the **next core pin advance**, per slice
instruction "both ride the pin advance":
- P2 "solver and horizon metadata agree with the pinned core"
  (`capabilities()["automatic"]["estimation_solver"] = "bfgs_default"`
  vs the pinned header's `PinnedLevenbergMarquardt`; `horizon_envelope`
  wording vs negative = annual-frequency semantics; capability-test
  extension): the alignment must quote the NEW core's contract, so it
  lands with the pin advance, not against the old header.
- P2 "Exercise NumPy and make provider qualification reproducible"
  (dedicated NumPy CI lane in `smoke.yml`, provider
  version/config/fingerprint logging from the wheel test env,
  `smoke.yml` core-tools tooling-pin `4f0625c` bump): the workflow's
  provider-tooling ref and the capability-dict edits belong to the same
  pin-advance batch so CI and the lock move atomically.
- NumPy test lane stays skip-clean today (numpy IS installed in the
  qualification venv; the 9 interop tests + this slice's numpy cases
  ran here, not skipped).
Datable hygiene: no dated external data involved — nothing to pin.


### M5 fitted-model and ordinary RSA0 checkpoint

The export advances to core `fa7edeae3c68862e163633c7debce3d102248223`, which includes typed WK component rows, the fitted TRAMO deterministic-effects merge, and the ordinary monthly TR0 estimator and RSA0 product pipeline. The SEATS extraction and bridge evidence now ship alongside the preceding Python corpora, including the direct raw-series RSA0 oracle. Offline verification covered all 194 core files and 46 evidence files. Python binding and installed-wheel qualification for these contracts follow this integration commit.

### M5 fixed-model WK extraction and fitted TRAMO decomposition

Python now exposes `seats_extract_wk` for fixed monthly models and `seats_from_tramo` for fitted likelihoods and deterministic AO/LS effects. Both return owned, dated rows and preserve the core’s status and refusal reasons. The installed wheel replayed all 36 WK cases (1,055 rows, 55,812 values). The fitted bridge replayed all six requests, including four successful merges (8,160 values) and both approximation refusals. Dates, ordering, lengths and binary64 values, including signed zeros, matched the frozen oracles. [Installed-wheel replay](tests/test_seats.py)

### M5 ordinary monthly RSA0 product fit

`tramoseats_fit` estimates the TR0 mean and airline coefficients directly from original monthly observations, then returns the RSA0 WK and merged components and the four observed final series. Capability metadata specifies the RSA0 template, complete monthly input, additive mode and the approximation boundary. Broader TRAMO templates and approximation retries remain outside this fit. [API](README.md) · [Raw series replay](tests/test_tramoseats_fit.py)

All six original-series JVM fits agreed bit-for-bit on the two MA coefficients, mean coefficient, log likelihood, residual sum of squares, 60 merged component rows and 3,960 values. The installed macOS ARM64 wheel also passed alternate calendar, horizon and request refusal checks. All 76 WK, RSA0, fixed X-13, preprocessing, smoke, NumPy, import-order and input validation tests passed at one thread with pinned OpenBLAS 0.3.34.

### M6 private OpenBLAS wheels and repair gates

The opt-in POSIX wheel build links the checksum-pinned single-threaded LP64 archive into the module. The linker hides the archive symbols. The installed module reports the provider linkage, version, integer ABI and runtime configuration. The bundled-wheel gate rejects exported BLAS/LAPACKE/configuration symbols and any dynamic OpenBLAS dependency. Hosted jobs build inside manylinux_2_28 x86-64 and on macOS, repair the Fortran/OpenMP dependencies, verify a clean install, and run both NumPy import orders. [Workflow](.github/workflows/portable.yml) · [Provider check](tools/check-wheel-provider.py)

On macOS ARM64 a repaired 2.98 MB wheel passed all 76 targeted tests, including the WK/bridge/RSA0 corpora and both NumPy import orders. Its sole exported symbol was the Python initializer. The repaired dependency list contained the system C/C++ runtime and wheel-private GCC, Fortran, quadmath and OpenMP libraries. The private extension’s SHA-256 was `d168133737bb1ae58aab5f872a464ffc63b090baf14c4d2024d613856d53ae8e`. The local compiler runtime requires macOS 27.2 even though wheel tags encode 27.0; the hosted macOS job enforces the minimum deployment target represented by its wheel tag. Hosted deployment-target and manylinux qualification are pending. No package release was made.

### M5 RSA0 forecast uncertainty checkpoint

The core pin advances to `2fe3d8e8c8b6bfeae9fa4224517e9e0c12228fe8`. It supplies independent original-series forecast errors from the fitted preprocessing model and the existing WK forecast uncertainty. Offline verification covers 194 core and 47 evidence files. The binding gate checks six forecast domains against 144 original-series standard errors at the core’s covariance threshold and 144 WK values bit-for-bit, plus signed and zero horizons.

### M5 Python forecast uncertainty on the original series

`tramoseats_fit` now returns the preprocessing model’s `series_forecast_stdev`, its own status and the dated forecast domain. The WK Series/StdevForecast row remains available for component uncertainty. Python normalizes the signed horizon once for both projections. The repaired private-provider wheel passed all 77 targeted tests. For all six fits, 144 original-series standard errors passed the frozen covariance budget (2e−8 × (1 + |reference|)); all 144 paired WK standard errors were bit-exact. Alternate and zero horizons passed. [Prediction tests](tests/test_tramoseats_fit.py)

### Python real-valued input qualification

NumPy complex scalars previously reached real-valued series, parameter and convolution slots through scalar conversion, which discarded their imaginary parts. The product and raw automatic-fit boundaries now reject complex scalars explicitly, and convolution checks each coefficient while copying it into the owned vector. The regression reproduced the loss on the preceding wheel. All 78 targeted tests passed on the repaired private wheel with NumPy, including the complex64, complex128 and extended-precision cases, strided/memoryview inputs and large-array timing checks. [Boundary tests](tests/test_numpy_interop.py)

### M6 Windows wheel qualification job

The Windows lane builds the same private LP64 archive under UCRT64, links against the native CPython ABI, gathers compiler-runtime notices and repairs dependent DLLs with delvewheel. A separate PowerShell step installs the wheel outside the build shell, checks the PE import table, replays the component fixtures and exercises both NumPy import orders. The macOS private build and checker still pass. Local PE parsing accepted a control executable and rejected an OpenBLAS DLL import. The Windows runner must complete the actual build, clean install and tests before Windows portability can be claimed. [Windows job](.github/workflows/portable.yml)

The clean source-archive wheel at Python `eb15c8f` and core `fa7edea` passed the full 102-test suite in 761.5 seconds on macOS ARM64. Its 13 automatic X-13 and four horizon oracle cases made 4,353 and 1,287 checks respectively with zero failures, alongside the restricted X-13, TRAMO preprocessing, WK, bridge, RSA0 and import-order tests.

### M6 hosted provider build reuse

The source-wheel and portable-wheel workflows now reuse a provider build keyed by the core’s OpenBLAS archive lock, build script, runner OS, architecture, profile and toolchain. The manylinux profile uses the exact container image digest for both provider and wheel. UCRT64 keys its installed toolchain packages; native builds key their compilers and runner image. A successful provider build is cached before the independent wheel tests, and each installed wheel still runs its provider and numerical checks. The workflow YAML and Bash/MSYS scripts parsed locally and the native toolchain fingerprint executed on macOS. [Provider action](.github/actions/openblas/action.yml)

The import-order regression also overlaps two concurrent RSA0 workers with two NumPy linear-solve workers. Each import order checks all six seasonal adjustments against the frozen binary64 oracle and twelve NumPy solves against their known solutions. The external provider passed at a Kalos thread limit of two. The private-provider wheel passed at limits one, two and eight with OpenBLAS limited to one thread.

### M6 installed Python wheel and JDemetra+ RSA0 timings

On an eight-core Apple M2 running macOS 27.0.1, native ARM64 CPython 3.15.2 and Temurin 21.0.11+10 ran the same two ordinary monthly fits with one Kalos/OpenMP/OpenBLAS thread and one JVM active processor. The private wheel used core `2fe3d8e`, Clang 23.1.5 and OpenBLAS 0.3.34 built with GNU Fortran 16.2.0. The six JD+ 3.9.0 jars were checked against the frozen bridge reference. Each engine started four fresh processes, with engine order alternating between rounds. Each process warmed each workload with 20 fits, then measured seven batches of five fits. Startup, file loading, JAR checks and oracle comparisons were outside the timings.

| Ordinary RSA0 workload | Observations | Python median ms (interquartile range) | JDemetra+ median ms (interquartile range) | Python / JVM |
|---|---:|---:|---:|---:|
| Airline (`fit_tr0_air`) | 144 | 45.422 (44.230–48.675) | 4.039 (3.732–4.379) | 11.25× |
| Multiple-outlier input (`fit_multi`) | 96 | 34.473 (33.416–36.202) | 6.237 (5.624–6.633) | 5.53× |

Both public routes materialized all 50 initial, final and merged rows, with 3,912 and 2,808 values respectively. They also returned the observed seasonal adjustment and 24 original-series forecast standard errors. All 240 observed adjustments matched the oracle bit-for-bit in both engines. The largest Python forecast-error differences were 2.42e−13 and 1.25e−14. The native ARM64 JVM matched the captured x86-64 public errors exactly on these two cases. Both timed RSA0 fits use the airline SARIMA structure. The older mixed-factor estimation benchmark uses a free ordinary AR, fixed ordinary MA and free seasonal MA; that core performance gate remains open alongside the observed RSA0 latency gap. [Raw samples and build identity](tools/benchmark/results/2026-11-23-macos-arm64.json) · [Benchmark driver](tools/benchmark/rsa0.py)

To repeat, install the wheel for this checkout and run `python tools/benchmark/rsa0.py --jdk <native-Java-21.0.11-home> --jar-dir <toolkit-and-sa-jars> --jar-dir <tramoseats-jars>`. The driver reports all sample times in milliseconds per fit and checks the returned values before emitting the report.

### M5 RSA0 residual checkpoint

The binding snapshot advances from `2fe3d8e` to `5c95dc1`, including the raw TR0 residual projection and its six JVM captures. The integration gate verifies the export, then compares all public residual dates, lengths, values and standard errors at the installed wheel. The prior private-provider snapshot passed all 104 tests, including 5,640 X-13 automatic and horizon checks, in 379.2 seconds. Hosted macOS also passed the private wheel repair, deployment target, numerical and NumPy checks at `cc1e239`. [Hosted macOS job](https://github.com/statistikat/pykalos/actions/runs/45272946518/job/138037208162)

### M5 dated RSA0 preprocessing residuals

`tramoseats_fit` returns the dated preprocessing residuals (`residuals.tsres`) and their public standard error (`residuals.ser`) in its residuals dictionary, and advertises the projection in the restricted RSA0 capability. The repaired installed wheel matched all six residual start dates, all 570 residuals and all six standard errors bit-for-bit. All 78 targeted tests passed, including the forecast-error, full component, NumPy import-order and concurrent-fit regressions. Offline verification covered 194 core and 48 evidence files. [Oracle replay](tests/test_tramoseats_fit.py)

### Java-free installed-wheel numerical gate

A fresh process now starts with an empty executable search directory, missing JDK/JRE homes and an empty classpath. It rejects process creation during the fits and checks the process image list for a JVM before and after running the fixed X-13 corpus, the automatic X-13 quick case and all six original-series RSA0 oracles. The installed private-provider wheel passed on macOS ARM64 without NumPy. The portable Linux, macOS and Windows jobs run the same test before installing NumPy. [Java-free wheel test](tests/test_java_free.py)

### M6 RSA0 forecast covariance performance checkpoint

The source snapshot advances to `9e3afba`, which computes the RSA0 forecast covariance from the fitted monthly model using the specialized projection. The wheel gate repeats the 144 preprocessing and 144 WK uncertainty comparisons, raw fits, import-order and Java-free checks, then repeats the same warmed Python/JVM benchmark on the original two series. The portable workflow still verifies the private provider and checks the installed wheel.

### M2 Python preparation of dated regressors and transformed series

The Python binding now composes the frozen window, regressor alignment and mean/drift preparation units. It returns the extended and observed column vectors, source and observation offsets, ordered coefficient names and fixed/free states. The response preparation entry exposes native transformations and masked log-Jacobian contributions. Shared request checks cover both entries and the existing product fits. On an installed wheel, all 60 preparation, TRAMO boundary, X-13 request validation and Java-free tests passed. The preparation cases covered both frequencies, all eight nonzero regular/seasonal differencing combinations, a window crossing year zero, out-of-window missing values, fixed coefficients, masked Jacobian rows and named refusals. [Tests](tests/test_preparation.py)

### M2 fixed-order estimation evidence checkpoint

The Python export at core `9e3afba` now includes both fixed-order estimation-control corpora. The binding gate replays the frozen Zero, Default, Hannan–Rissanen and Multiple cases with the core's applicable decision, likelihood and parameter budgets, plus fixed-coordinate and rejection checks. The solver and starting policy remain explicit client inputs.

### M6 repeated installed-wheel and JVM timings after the RSA0 covariance change

The `9e3afba` wheel passed all 79 targeted tests, including the complete raw-RSA0, WK, bridge, residual and forecast-error corpora and the Java-free subprocess. The matched Apple M2 benchmark repeated the same four-process warmup, batch size, JVM flags, toolchains and 24-month forecasts. The observed adjustment vectors again agreed bit-for-bit, with identical 50-row payloads. The largest original-series standard-error difference on the timed cases was 7.11e−14.

| Ordinary RSA0 workload | Python median ms (interquartile range) | JDemetra+ median ms (interquartile range) | Python / JVM | Earlier Python median ms |
|---|---:|---:|---:|---:|
| Airline | 2.880 (2.681–3.145) | 5.638 (4.906–6.250) | 0.511× | 45.422 |
| Multiple-outlier input | 3.672 (3.471–3.868) | 8.227 (6.903–9.909) | 0.446× | 34.473 |

The specialized covariance reduced the measured Python medians by factors of 15.8 and 9.4 respectively. On this host both Python medians were below the contemporary JVM medians. Each JVM measurement was repeated; the earlier medians of 4.039 and 6.237 ms document run-to-run variation. [Raw samples](tools/benchmark/results/2026-11-23-macos-arm64-specialized.json)

### M2 explicit fixed-order SARIMA estimation

The installed Python wheel exposes the frozen four starting policies, fixed and free coefficient masks, dated prepared regression designs, both qualified solvers and chronological initialization/optimization/unit-root decisions. It passed all 27 JVM control cases at the core's existing bounds (24 estimated models and three likelihood-only guards), the fully free pinned LM reference, the fixed-coordinate BFGS check and the corresponding solver refusal. All 84 targeted tests passed, including Java-free and NumPy coexistence. Portable wheel CI runs the preparation and estimation checks on each platform. [Estimator tests](tests/test_estimation.py)

### M5 qualified monthly SEATS approximation and residual independence checkpoint

The binding snapshot advances to core `c5bcf97`. The exported source includes the two monthly fitted-model retry policies, their terminal failure handling and the public RSA0 residual independence test. Offline verification covered 194 core files and 57 evidence files. The binding gates replay the fixed-model WK and fitted-model bridge captures, the ordinary RSA0 diagnostic and the short-residual threshold.

### M5 monthly Legacy approximation at the Python boundary

The installed fixed-model WK operation now reproduces the classical airline retry and the degenerate model's JVM matrix-error status. Across the 36 captured WK requests it matched all 1,095 component rows and 58,020 values bit-for-bit, preserving the four named refusal cases. All six fitted-TRAMO bridge fixtures passed, including both mixed AO/LS horizons, with 11,343 values bit-for-bit across the final and merged rows. All 21 targeted wheel tests passed, including NumPy coexistence, Java-free execution and raw RSA0. [Installed-wheel oracle replay](tests/test_seats.py)

### M5 public RSA0 residual independence

The ordinary monthly fit now returns `residuals["lb"]` with the public statistic, upper-tail probability, 22 reference degrees of freedom and 24 lags. The installed wheel matched all six full-series JVM statistics and probabilities bit-for-bit. AirPassengers prefixes of 36, 37 and 38 observations returned the expected undefined, undefined and finite tests, respectively. All 22 targeted wheel tests passed, including fixed-model WK, fitted-model and raw RSA0 components, Java-free imports and NumPy coexistence. [Diagnostic replay](tests/test_tramoseats_fit.py)

### M2 Python signal delivery and module reuse

An installed-wheel subprocess now interrupts a long convolution and a separate fixed-order estimation from a Python timer thread. Both operations delivered `KeyboardInterrupt` to the calling thread, joined the timer and then completed another native operation successfully. The two-process check passed locally in 0.75 seconds. The portable and NumPy jobs run it on their installed wheels. [Signal tests](tests/test_interrupt.py)

### M6 historical monthly fixed-order estimator timings

The prepared Python estimator and both pinned JVM frontend calls were compared on the original monthly airline and mixed-factor cases. Each model covers level/log responses with complete observations or five gaps. Both estimate drift and an external regressor, with a second regressor fixed at 0.2. The mixed model has a free regular AR, fixed regular MA of 0.2, free seasonal MA and one seasonal difference. The original R 4.5.2 oracle manifest verifies the JDemetra+ 3.9.0 packages, JAR hashes and Eclipse Adoptium 27.0.1.0.2 on ARM64.

| Prepared fit | Python ms | JD+ RG0 ms | JD+ TR0 ms |
|---|---:|---:|---:|
| Monthly airline | 3,489.2 | 18.1 | 17.0 |
| Monthly mixed factors | 1,623.7 | 16.8 | 17.0 |

Each number is the arithmetic mean of four case medians after three warmup rounds and five timed batches of three fits per case. Both frontends received prebuilt requests. Python returned its fit record, while each R/JVM frontend returned its public preprocessing result. The shared Apple M2 was running other builds and tests. The raw samples record that variability. All 16 method/case comparisons passed the original coefficient, adjusted likelihood and Jacobian budgets, with maximum absolute differences of 4.96e−7, 1.17e−11 and zero, respectively. Fixed coordinates remained exact. [Reproduction script](tools/benchmark/fixed_order.py) and [samples, versions and thread settings](tools/benchmark/results/2026-11-23-macos-arm64-fixed-order.json)

The generic fixed-order estimator still needs performance work. In a separate direct-C++ probe of the level airline input, one evaluation of `sarima_innovations` with saved gains took 20.8 ms on complete data and 25.0 ms with gaps. The full physical objective measured 21.6 and 25.0 ms respectively, and the optimizer recorded 86 and 85 evaluations. The monthly RSA0 forecast-covariance optimization addresses a separate call path.

### M6 full installed-wheel regression matrix

The bundled Linux, macOS and Windows jobs run the Java-free checks before installing NumPy, then discover the complete wheel suite with all 13 automatic X-13 and four horizon cases. The shared corpus selector accepts `all` and retains the quick default and explicit case lists. Local discovery selected every expected case and the workflow parsed with both full-corpus settings. The earlier initial bundled jobs at `cc1e239` passed on [manylinux](https://github.com/statistikat/pykalos/actions/runs/45272946518/job/138037208627) and [macOS](https://github.com/statistikat/pykalos/actions/runs/45272946518/job/138037208162). The expanded hosted replay and Windows results remain pending.

### M5 monthly calendar F-test checkpoint

The Python snapshot advances to core `854703c`, including the monthly working-day and trading-day candidate fits with explicit significance and numerical precision. Offline verification covered 196 core files and 59 evidence files. The binding gate compares every candidate fit and exact threshold decision across the four dated monthly input series.

### M5 monthly working-day and trading-day selection

`tramo_calendar_f_test` fits both calendar candidate models to dated complete monthly observations with explicit mean, significance and numerical precision. Across the four JVM input regimes and 14 comparisons, all candidate sums of squares, mean squares and lower-tail probabilities matched bit-for-bit. The degrees of freedom, three possible selections and strict/inclusive threshold decisions matched exactly. Negative tests covered calendar domains, input types, residual count and invalid numerical controls. All 88 targeted installed-wheel tests passed. [Calendar qualification](tests/test_tramo_calendar.py)

### Full numerical replay after monthly SEATS retry integration

The repaired macOS ARM64 wheel at core `c5bcf97` passed the complete 111-test discovery run with NumPy. All 4,353 automatic X-13 checks and all 1,287 extended-horizon checks passed. The 849.1-second run also covered the 27 fixed-order estimation controls, fitted and ordinary TRAMO/SEATS, public residual independence, wheel-provider coexistence and Java-free adjustment.

### M5 normality and stock TRfull calendar checkpoint

Core `2bf7cc3` adds the public RSA0 residual normality test and the stock initial TRfull calendar module on monthly original observations. The qualification gates compare the diagnostic structure and binary64 values on the nine RSA0 fits and the calendar decisions, t statistics and candidate fits on the 20 stock level/log cases. The wheel retains its restricted raw-series fit templates until the corresponding final component fixtures pass.

### M5 public RSA0 residual normality

The installed wheel exposes `residuals["doornikhansen"]` and advertises it on the RSA0 template. It reproduced the six full-series and three short-series public JVM statistics and probabilities bit-for-bit, with two degrees of freedom. Seven fitted residuals returned an absent test. All 23 related installed-wheel tests passed. [Residual diagnostics replay](tests/test_tramoseats_fit.py)

### M5 stock TRfull initial calendar decisions

`tramo_full_initial_calendar` accepts dated original monthly observations and the level/log decision. It exposes the stock TRfull working-day/trading-day comparison and the rule's mean, leap-year and Easter t statistics, retention flags and module-change decision. All 20 level/log JVM fits agreed bit-for-bit on the captured numerical outputs and exactly on the optional leap-year test and all decisions. All 86 targeted installed-wheel tests passed. [Stock calendar replay](tests/test_tramo_calendar.py)

### M6 Windows checkout of the locked source and evidence

A fresh checkout with `core.autocrlf=true` modified the locked source and fixture bytes and failed offline verification on this host. Git now preserves the committed bytes under both vendor trees. A second fresh CRLF-configured checkout verified every hash for all 196 core files and 63 evidence files at `2bf7cc3`. Both portable jobs verify this immediately after checkout and before building the provider.

### M5 raw TR1 and M6 finite state prediction checkpoint

Core `5350e96` contains the public fixed-airline TR1 preprocessor from original observations and the optimized finite state predictor. The Python integration checks the six public TR1 preprocessing records, reruns fixed-order oracle agreement, and repeats the original eight-case fixed-order timing matrix with the same JVM, wheel toolchain and thread settings.

### M5 raw monthly TR1 preprocessing

`estimate_tramo_tr1` fits the stock TR1 preprocessing specification from dated complete observations and returns its transformation, model, registered outliers, likelihood and dated full residuals. The repaired wheel matched reference dates, orders, zero-based outlier positions, parameter and regression coefficients, likelihood fields and all 570 residuals across the six public JVM fits. All 92 targeted installed-wheel tests passed, including the 27 fixed-order controls, stock calendar decisions, residual diagnostics and existing adjustment routes. [TR1 replay](tests/test_tramo_automatic.py)

### M6 installed-wheel fixed-order timing after sparse prediction

At core `5350e96`, the eight historical monthly cases returned exactly the same coefficient, adjusted likelihood and Jacobian differences against all 16 JVM method/case references as before. The independent repeat used the same checked R and JVM pins, wheels' compiler and provider profile, processor, single-thread settings, warmups and batches.

| Prepared fit | Previous Python ms | Current Python ms | Current JD+ RG0 ms | Current JD+ TR0 ms |
|---|---:|---:|---:|---:|
| Monthly airline | 3,489.2 | 1,226.1 | 16.1 | 14.3 |
| Monthly mixed factors | 1,623.7 | 552.7 | 18.3 | 16.2 |

The installed Python elapsed-time medians improved 2.85× and 2.94× on the shared host. The separate interleaved direct-C++ experiment measured 2.20× and 2.27× lower CPU time for the same fits. The remaining elapsed-time ratios range from 30.1× to 85.5× across the two JVM frontends and model families. [Repeated samples and numerical agreement](tools/benchmark/results/2026-11-23-macos-arm64-fixed-order-sparse.json)

### M5 raw RSA1 seasonal-adjustment checkpoint

The Python binding snapshot advances to core `0e0f272`, containing the monthly public RSA1 pipeline from dated observations. The binding gate checks all six JVM models and likelihoods, dated residuals, product model-change decisions, observed and forecast components and the Java-free wheel route.

### M5 public monthly RSA1 seasonal adjustment

`tramoseats_fit(..., template="RSA1")` now selects the level/log transformation, detects outliers, estimates the TR1 model and returns the dated SEATS and merged rows. Each of the six public original-series fixtures matched the model, regression effects, likelihood, residual dates and all 570 residuals, product change flag and all 3,960 component values across 60 observed/forecast rows. The `TR1` alias also passed a three-month backcast/six-month forecast calendar check. Capabilities list the available residual and forecast-error fields for RSA0 and RSA1 separately. All 92 targeted tests passed, including the four Java-free adjustment routes. [Installed RSA1 replay](tests/test_tramo_automatic.py)

### M5 residual trading-day significance

`tramo_residual_trading_days` evaluates dated monthly residuals against the fitted estimation domain. The installed wheel reproduced all 32 JVM decisions across eight inputs, including binary64 probabilities and statistic values, decisions on both sides of equality and absent tests for degenerate fits. All 34 targeted wheel tests passed. [Residual trading-day replay](tests/test_tramo_calendar.py)

### M5 RSA1 outlier-restoration scope and full regression

The per-template capabilities expose restored outlier types for additive and multiplicative RSA1 fits. At core `0e0f272`, a shifted historical input selected a level-model AO. Standalone TR1 returned its fitted coefficient and full RSA1 reported the unsupported restoration. All 13 installed-wheel product tests passed. The full RSA1 wheel replay at this pin passed 120 tests in 199.527 seconds, including all 4,353 automatic X-13 and 1,287 extended-horizon comparisons. [Public product tests](tests/test_tramo_automatic.py)

### M5 additive and multiplicative outlier restoration checkpoint

The Python snapshot advances to core `bf5c08f`. It includes six additional raw RSA1 JVM fixtures covering level-model AO and LS and stock monthly TC in both modes. The binding gate compares every raw and fitted merged component, original-series model and residual against this evidence.

### M5 AO, LS and stock TC restoration on both scales

`tramoseats_fit` and `seats_from_tramo` restore AO, LS and monthly TC effects on additive and multiplicative fits. The fitted-model input accepts `TC` with the stock decay of 0.7. On six public RSA1 fixtures, the raw route reproduced the fitted parameters, regression coefficients, likelihood and all 498 residuals. Both public routes independently reproduced the same 3,600 observed and forecast values bit-for-bit. All 20 targeted installed-wheel tests passed, including the fixed-model, fixed-order estimation and Java-free product replays. [Installed outlier-restoration replay](tests/test_tramo_automatic.py)

### Full installed-wheel replay after outlier restoration

The repaired macOS ARM64 wheel at core `bf5c08f` passed all 122 tests in 119.003 seconds with NumPy and one execution thread. All 4,353 automatic X-13 comparisons and all 1,287 extended-horizon comparisons passed, alongside the new level/log raw and fitted TC product gates.

### M5 public RSA1 residual diagnostics checkpoint

Core `d17a7a5` qualifies the stock RSA1 residual standard error, monthly airline independence test and Doornik–Hansen normality test on eight original-series JVM fits. The binding gate replays these values through standalone TR1 preprocessing and raw seasonal adjustment.

### M5 public RSA1 residual standard error, independence and normality

Raw `tramoseats_fit(..., template="RSA1")` and standalone `estimate_tramo_tr1` both return `ser`, `lb` and `doornikhansen` with dated residuals. Both routes reproduced all 24 public JVM results on eight fitted series, including two additive outlier fits. The scales, test statistics and probabilities matched bit-for-bit and both tests reported the reference degrees of freedom. All 21 targeted installed-wheel tests passed, including the prior short-series RSA0 diagnostics. [Diagnostic replay](tests/test_tramo_automatic.py)

### M5 TC residual diagnostics and M6 QR integration checkpoint

The Python snapshot advances to `b736a70` with four additional public TC residual diagnostic fits and the shared finite state QR workspace. The integration gate replays the 12 RSA1 fits through both Python entry points and repeats the original matched eight-case fixed-order timing and accuracy matrix.

### M5 residual diagnostics with transitory changes

The expanded RSA1 wheel gate covers 12 monthly series, including log and level TC fits. Both `estimate_tramo_tr1` and raw `tramoseats_fit` reproduced all 36 public residual scale, Ljung–Box and Doornik–Hansen results bit-for-bit. All 21 targeted installed-wheel tests passed at `b736a70`. [Expanded residual diagnostics replay](tests/test_tramo_automatic.py)

### M6 first hosted Windows wheel result

The first CPython 3.12 Windows x64 job at `af8ceea` built and repaired the wheel, imported it in a clean environment, verified its private LP64 OpenBLAS and passed all WK, fitted TRAMO, raw RSA0 and smoke checks. Its three failures were checksum mismatches on `cases.csv` in the fixed X-13 and TRAMO transform suites, before numerical comparisons. The later `122fb3b` checkout fix preserves the original fixture bytes. A fresh `core.autocrlf=true` checkout at `a67bf39` verified every hash at pin `b736a70` and the three formerly failing tests passed with the local repaired wheel. A hosted run of the corrected Windows checkout remains pending. [Windows job log](https://github.com/statistikat/pykalos/actions/runs/45274458419/job/138042509415)

### M6 fixed-order QR accuracy and installed-wheel timing

On Apple M2 with one thread, the repaired wheel at `b736a70` retained the exact accuracy results of the two earlier benchmark runs across all eight matched fixed-order cases against both public JVM frontends. In five rounds alternating two installed wheels on the same host, mean per-case median CPU time fell from 1054.439 to 908.332 ms for airline fits and from 606.569 to 512.495 ms for mixed factors. Elapsed times fell from 2187.679 to 1865.175 ms and from 1569.064 to 1357.243 ms respectively. Both extensions used Homebrew Clang 23.1.5 and checksum-pinned OpenBLAS. Each worker warmed one fit and verified the timed result against both frontends. [Paired results](tools/benchmark/results/2026-11-24-macos-arm64-fixed-order-qr-paired.json) · [Reproducer](tools/benchmark/paired_wheels.py)

The independent JVM benchmark measured Python at 1627.418 and 961.084 ms for the same two model families, X-13 RG0 at 18.500 and 20.750 ms and TRAMO TR0 at 18.833 and 15.917 ms. These Python wall times exceed the separately scheduled pre-QR runs (1226.070 and 552.730 ms), and the generic fixed-order estimator remains substantially slower than either JVM route. The result file records the full model inputs' comparison metrics, runtime configuration, compiler, thread settings and sample distributions. [Matched comparison](tools/benchmark/results/2026-11-24-macos-arm64-fixed-order-qr.json)

### M5 raw RSA3 and public RSA1 forecast integration checkpoint

The Python snapshot advances to Kalos `5a72228`, containing the TR3 automatic identification route, monthly RSA3 decomposition and the original-scale RSA1 forecast covariance. Offline verification checked 201 source and 74 evidence files. The forecast binding gate covers 12 public JVM fits and the RSA3 gate covers the six inputs supported at this pin. Three additional RSA3 fixtures are present for the subsequent restart implementation.

### M5 original-series RSA1 forecast errors

The repaired macOS ARM64 wheel returns the public preprocessing forecast standard errors on both original scales, accounting for estimated drift and stock AO, LS and TC effects. Twelve public RSA1 fits passed all 288 24-month comparisons at the core’s 2e-8 scaled tolerance. The separate WK forecast errors reproduced all 288 reference values bit-for-bit. All 12 zero- and seven-month checks returned the expected dated domains, statuses and lengths. All 22 targeted tests passed, including the raw and fixed routes, calendar module, estimation and Java-free checks. [Forecast replay](tests/test_tramo_automatic.py)

### M5 seasonality restart integration checkpoint

At `095f3ed` the raw TR3 route reconsiders the selected model after a seasonality change. The RSA3 Python integration gate now includes the three additional public fits with a restart and multiple outliers as well as the six original cases.

### M5 Python raw RSA3 and standalone TR3

The installed wheel exposes `estimate_tramo_tr3` and `tramoseats_fit(..., template="RSA3")`. Both reproduced the JVM-selected orders, every fitted coefficient, likelihood and all 824 dated residuals across nine monthly series. The raw fit also reproduced all 5,760 values across 90 observed and forecast rows bit-for-bit, including the seasonality restart and multiple-outlier models. Custom and zero horizons and all five Java-free product routes passed. Residual tests and original-series forecast errors for RSA3 are tracked separately. [Installed-wheel replay](tests/test_tramo_automatic.py)

The repaired macOS ARM64 wheel at core `095f3ed` passed all 126 tests in 195.439 seconds with NumPy and one execution thread. The 4,353 automatic X-13 and 1,287 extended-horizon comparisons passed, along with the earlier RSA0/RSA1 diagnostics, public forecast errors, estimation and provider import-order checks.

### M5 TR3 fourth-pass and selected-model diagnostics integration checkpoint

The Python snapshot advances to `a4dc93f` for the four additional raw RSA3 fast-mean fits and public residual diagnostics on all 13 models. The two independent JVM diagnostic panels contain 65 scales, statistics and probabilities in addition to the degrees of freedom.

### M5 Python RSA3 fourth-pass fits

The repaired wheel at `a4dc93f` reproduced the four public fourth-pass models, including 372 residuals and 2,580 observed and forecast values. Together the standalone and raw TR3 routes now match all 1,196 residuals from 13 fits, with 8,340 bit-exact raw component values across 130 rows. All 18 targeted tests passed, including the Java-free raw fit. [Reproducer](tests/test_tramo_automatic.py)

### M5 public selected-model RSA3 residual diagnostics

Standalone TR3 preprocessing and raw RSA3 now both return the residual scale, 24-lag Ljung–Box and Doornik–Hansen tests. Across 13 public fits both routes reproduced all 65 numerical values bit-for-bit and the model-specific degrees of freedom (21, 22 or 23 for independence; 2 for normality). All 25 targeted installed-wheel tests passed. [Both public routes](tests/test_tramo_automatic.py)

### M5 raw RSA3 forecast integration checkpoint

Kalos `5547b34` adds conditional forecast covariance and the reference observations for 13 raw RSA3 fits. The Python gate compares the public original-series uncertainties, their dates and the separate WK uncertainties at the default and custom horizons.

### M5 selected-model RSA3 original-series forecast uncertainty

The installed wheel returns RSA3 original-series standard errors from the selected fitted model, including estimated drift and outliers. All 312 reference errors passed the 2e-8 scaled threshold on 13 original monthly series, and the 312 separate WK errors matched bit-for-bit. All zero- and seven-month checks returned the reference start dates, lengths and statuses. The repaired macOS ARM64 wheel at `5547b34` passed all 128 tests in 446.896 seconds with NumPy and a single execution thread, including all 4,353 automatic X-13 and 1,287 extended-horizon comparisons. [Installed forecast replay](tests/test_tramo_automatic.py)

### M5 TR3 reference retries and nonseasonal components checkpoint

At `da398f8` the public TR3 preprocessing module supports the seven reference-retry inputs in addition to the preceding 13 models. The Python gate checks their standalone diagnostics and the six newly qualified raw seasonal-adjustment products. The seasonal-only AR retry still has an open WK extraction comparison.

### M5 Python reference-retry preprocessing and products

The installed wheel at `da398f8` reproduced the 909 additional TR3 residuals and all 35 public diagnostic values on seven reference-retry models, bringing standalone coverage to 20 fits. Six newly qualified RSA3 products reproduced their 4,560 component values, all 144 original-scale forecast uncertainties within the reference tolerance, and the separate WK values bit-for-bit. The public raw product gate now covers 19 fits. The remaining seasonal-only AR model is qualified through preprocessing. All 28 targeted tests passed, including the five Java-free routes. [Reference-retry checks](tests/test_tramo_automatic.py)

### M5 final seven-case RSA3 product integration checkpoint

At `dd95f13` the seasonal-only AR retry reproduces the public WK components. The Python gate now replays the full seven-case input panel as raw products as well as standalone fits.

### M5 all twenty public RSA3 products

The repaired macOS ARM64 wheel at `dd95f13` reproduced the remaining seasonal-only AR retry. All 20 fits now match the public 13,980 observed and forecast component values and 2,105 fitted residuals bit-for-bit. The 480 original-series forecast standard errors passed their published tolerance and all 480 separate WK errors matched bit-for-bit. All 28 targeted installed-wheel tests passed in 19.875 seconds. [Full retry panel](tests/test_tramo_automatic.py)

### Raw stock RSAfull source checkpoint

The Python source and JVM evidence snapshots now pin Kalos `73115f7f4e8f419a6ddd2a0abbaeffa648a86a0e`. It provides automatic monthly TRfull preprocessing and RSAfull decomposition on 29 independent raw series. The offline verifier checked all 202 source files and 90 evidence files.

### Stock monthly TRfull and RSAfull Python entry points

`estimate_tramo_trfull` and `tramoseats_fit(template="RSAfull")` now fit original monthly observations. The standalone and full-product entries return the selected calendar, ordered coefficients and outliers, SARIMA parameters, likelihood and dated residual diagnostics. The full fit also returns the merged components and preprocessing original-series forecast uncertainty.

On an installed arm64 wheel all 29 independently captured public fits matched the model, regression estimates, likelihood, 4,165 residuals and 26,160 observed or forecast component values bit-for-bit. The original 26 models also matched all 130 residual diagnostic fields and 624 WK forecast errors exactly. All 624 independent original-series forecast errors passed their existing scaled tolerance of 2e-8. The three additional late-calendar models have separate supplemental diagnostic and error panels under upstream qualification. The 22 TRAMO preprocessing, full-product and WK tests passed in 10.038 seconds. [Installed-wheel tests](tests/test_tramo_automatic.py)

The complete RSAfull wheel replay passed all 131 tests in 94.766 seconds, including 4,353 automatic X-13 comparisons and 1,287 horizon comparisons. The public capability inventory includes the standalone TRfull estimator.

### Complete RSAfull calendar and diagnostic evidence checkpoint

The Python lock now pins Kalos `45e78cff6a2daa573f59cc9301451341cbf5265f`. Offline verification checked 202 source and 94 evidence files, including original-scale calendar effects, forecasts and residual diagnostics from the three late-controller models.

### M5 stock RSAfull calendar effects and forecast uncertainty

The raw monthly RSAfull product returns observed and forecast calendar effects on the original scale, including a zero-length projection when no forecast is requested. Against all 29 stock public fits, the wheel reproduced 5,232 calendar-effect values, 696 conditional WK forecast errors and all 145 residual diagnostics bit-for-bit. The 696 independent original-series forecast errors passed their scaled limit of 2e-8; the zero-, one- and seven-month requests also passed. The full installed-wheel replay passed all 131 tests in 159.507 seconds, including the 4,353 automatic X-13 comparisons and 1,287 horizon comparisons. [RSAfull public oracle replay](tests/test_tramo_automatic.py)

### Stock estimated-template X-13 core checkpoint

The source lock now pins Kalos `1ff084f3e561fd4b16fce520f8e255a234ec5209`, including the stock monthly estimated RSA0 and public dated X-13 product references. Offline verification checked 204 source and 99 evidence files.

### M5b stock estimated X-13 RSA0

`x13_estimated` fits the stock monthly RSA0 template with estimated airline coefficients, X-11 selection, dated observed products and one year of forecasts. On the installed arm64 wheel, all three public models had exact parameters and selection decisions; all 42 dated rows from the public X-11, observed final, original-series forecast and adjusted-component forecast surfaces passed their 1e-8 tolerance. The legacy fixed-coefficient qualification and capability-inventory tests passed alongside the new stock product and request checks. The native stock result at this checkpoint publishes likelihood and effective sample size; the raw fitted residual vector is tracked separately. [Stock fit replay](tests/test_x13_estimated.py)

### M5b estimated RSA1 and M6 combined seasonality source checkpoint

Python vendors Kalos `ae0ba26949c8e1cf0232a177ac58c324457608c2` with stock estimated RSA1 and the public combined SI products. The offline verifier checked 208 sources and 105 evidence files. The evidence includes decoder-equivalent automatic X-13 fits and the non-log pseudo-additive mode captures.

### M6 public combined SI diagnostics in installed Python fits

Raw TRAMO/SEATS, restricted fixed X-13, estimated stock X-13 and decoder-equivalent automatic X-13 expose the `combined_seasonality` dashboard result under `diagnostics`. Its public verdict and three statistic/probability pairs follow the pinned Kalos diagnostic. The installed wheel reproduced all 30 public fixtures for raw RSA0/RSA1/RSA3, fixed X-13 across four modes, and automatic X-13 across six mode/horizon combinations, including the two WK fits with an irregular component alone. All 180 statistics and probabilities satisfied the 1e-12 scaled envelope. A refused fixed X-13 fit correctly returns Python `None` for this diagnostic. The combined-seasonality, fixed/stock X-13, automatic TRAMO and raw TRAMO product suites passed 26 tests in 29.376 seconds. [Installed-wheel product replay](tests/test_combined_seasonality.py)

### M5b fitted-likelihood and automatic-diagnostic source checkpoint

The Python source lock now pins Kalos `2ac8f17e63ee2869370975e12ba4137a87a1c08d`, including the complete RSA0/RSA1 fitted likelihood, dated residuals and final automatic-X-13 dashboard replay. Offline verification covered 208 source and 106 evidence files.

### M5b stock estimated X-13 RSA1

`x13_estimated(template="RSA1")` uses the stock transformation and AO/LS/TC detection settings. Its three installed-wheel public fits matched the transformation, coefficient blocks and X-11 decisions exactly, including the detected AO position and coefficient. The six stock RSA0/RSA1 fits together reproduced 84 dated X-11, final and forecast rows (8,184 values) at the existing 1e-8 table tolerance. The stock model, product and refusal tests passed in 4.673 seconds. [Stock template tests](tests/test_x13_estimated.py)

### M5b complete RSA0/RSA1 fitted likelihood and dated residuals

The six stock X-13 RSA0/RSA1 fits return complete fitted likelihood dimensions, residual sums of squares and full residual vectors with their monthly start dates. All six likelihoods, all 594 dated fitted residuals, and the selected AO coefficient matched the JVM bit-for-bit. The complete installed-wheel suite passed 137 tests in 156.354 seconds, including the existing automatic and horizon cases and the dashboard diagnostics. [Stock X-13 replay](tests/test_x13_estimated.py)

### M5b estimated RSA2c source checkpoint

The wheel now vendors Kalos `a32dce69296148d22421c1157272ec4fa08451ca` with the stock monthly working-day/Easter candidate selection, calendar-adjusted transformation, outlier detection and final X-11 products. Offline verification passed on 208 sources and 106 evidence files.

### M5b stock estimated X-13 RSA2c

`x13_estimated(template="RSA2c")` returns the selected working-day flag, Easter duration and named calendar coefficients. On the AirPassengers reference it selected working days and a one-day Easter window, with one AO. The AO-only reference selected its AO and no calendar effects, and the seasonal reference selected neither. All nine raw stock RSA0/RSA1/RSA2c fits reproduce 891 dated residuals, the complete fitted likelihoods, all regression and SARIMA coefficients and the selected filters. The 126 dated observed, extended and forecast rows (12,276 values) passed the 1e-8 product tolerance. All four stock tests passed in 8.908 seconds on an installed wheel with no R, Rscript or Java executable visible and no R/JVM shared library loaded among 411 process images. [Stock X-13 replay](tests/test_x13_estimated.py)

The portable wheel subprocess qualification now runs all three stock X-13 templates and all four raw TRAMO/SEATS templates with R and Java executables removed from the search path. It checks the loaded R and JVM libraries on macOS, Linux and Windows and rejects attempts by a fit to spawn another process. This expanded numerical test passed on the installed macOS arm64 wheel. [Portable runtime check](tests/test_java_free.py)

### M6 complete stock combined SI checkpoint

Python now vendors Kalos `3f6b798663d9ea2a6276bd781388675a3e765219`, including the public combined SI verdicts and component tests on all 29 RSAfull fits and the nine stock estimated X-13 products. The offline lock verifier checked 208 source files and 108 evidence files.

### M6 complete published stock combined SI dashboard

All 29 raw RSAfull models and nine stock estimated X-13 RSA0/RSA1/RSA2c models produced the public combined SI verdict and six statistical fields from their ordinary Python entry points. Across these 38 additional fits and the earlier 30, all 68 dashboard verdicts matched, and all 408 statistical fields passed the scaled 1e-12 tolerance. The full installed-wheel run passed 139 tests in 221.089 seconds, including the R/Java-independent subprocess checks and both complete automatic X-13 corpora. [Installed product replay](tests/test_combined_seasonality.py)

### M6 stock diagnostic source checkpoint

The wheel vendors published Kalos `a21f0f75ce3346b1ff91a827450b26af15c9af79`, which implements stock X-13 preprocessing forecast uncertainty and residual diagnostics and the monthly adjusted-series Qs and seasonal F dashboard tests. The offline lock verifier checked 208 source files and 110 evidence files.

## M6: pin advanced to b4f2e1d — completed WK factorizer chain — 2026-11-24

Pin `a21f0f75…` → **`b4f2e1d1f5eeac4b819a0a2a7a615aa3732f9a19`** (upstream
`e59063f` froze the SEATS WK factorizer tiers and refused-profile finals from
the pinned JVM; `b4f2e1d` completed the `SymmetricFilter.factorize()` chain
with the fast `SymmetricFrequencyResponseDecomposer` and the robust
`RobustSymmetricFrequencyResponseDecomposer` tiers — ev2 → ev1 → fast →
robust). Manifest pre-check: the upstream `tools/source-files.json` **core**
section is unchanged (207 entries; the vendor snapshot carries 208 including
the generated `revision.hpp`); the **evidence** section gained six entries
(`seats-wk-factorizer-tiers/` ×5 and `x13-automatic-diagnostics/public-x86_64.txt`),
all outside the pykalos evidence allowlist, so the vendored evidence snapshot
stays at 110 files. The lock `version` tracks the upstream manifest
(`0.1.0` unchanged); like every prior sync this commit bumps no package
version.

**Vendor churn `a21f0f75c…` → `b4f2e1d…`: three tracked files, zero vendor
additions or removals** — `core.lock.json` (commit, manifest sha256 and two
file hashes), the regenerated `include/kalos/revision.hpp` and
`include/kalos/detail/seats_ucarima_model.hpp` (+929/−9): the `ur_solver_run`
start-degree overload, the jdplus scaled complex division,
`BackFilter.normalize`, `Polynomial.of(range)` and the full
`Polynomials.divide` kernels, the symmetric-frequency-response helpers, the
FAST tier (`SfrDecomp`), the ROBUST tier (`RobustSfrDecomp`) and the
four-tier `factorize_sf` chain. Upstream-pinned corpus scope: 150 distinct
symmetric filters — 124 EV2 / 5 EV1 / 1 fast / 20 none; the single fast case
lives in the validator-refused model `v_airline r c1`, and the
total-error-variance filter of an RSA3 fit is the first chain member that
resolves on ROBUST. `--verify` PASS on both sides: 208 source and 110
evidence files at `a21f0f75c` and at `b4f2e1d`.

**The WK seam is behaviour-unchanged on every gate.** The tiers only extend
factorizations that previously fell through EV2 → EV1; kalos's own corpus
replay at this commit is bit-exact (`verify_seats_wk_extraction` 132/132,
94/94 CTests, upstream record) and every Python WK, RSA0/RSA1/RSA3/RSAfull,
bridge and X-13 replay passed bit-identically at the existing tolerances with
no fixture, test or tolerance change. The WK corpus refusals in the Python
suite are the pinned upstream fail-closed paths, unrelated to this change.

**Fresh venv and provider.** Fresh venv `SCRATCH/m6-pykalos/venv` (CPython
3.12.3, pip 25.0.1, pytest 9.2.0, numpy 2.5.5). Wheel built per the README
(`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`414f57e54743346cabd6d246cbb4f2a016694caaa0a9b3904b24352735e4b383`, zero
compiler warnings. `tools/check-wheel-provider.py SCRATCH/openblas`:
`commit` = full `b4f2e1d…`, `blas_integer_bits` = 32, external linkage,
`OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX
SINGLE_THREADED`, library `SCRATCH/openblas/lib/libopenblas-r0.3.34.so`
(sha256 `84de4eab95a0f3e056b6efee2e7fd7c3731a9bec2f4552401f2b1fdf90420ae3`),
source archive `cd7e129868320cc2d033afa920e31202dfe0b8066a5b66661900ccc0f197dfed`;
`ldd` with the ambient `LD_LIBRARY_PATH` unset resolves `libopenblas.so.0` →
the SCRATCH provider plus system `libgomp`.

**Installed-wheel suite: 132 passed, 748 subtests passed, none skipped, in
245.03s** (`LD_LIBRARY_PATH=SCRATCH/openblas/lib`, first run of the full
`tests/` tree in this venv). The sensitive files ran first: `test_seats.py`,
`test_provider_import_order.py` and `test_numpy_interop.py` gave 14 passed
plus 79 subtests in 1.17s. Per-file passes: combined_seasonality 4,
estimation 2, interrupt 1, java_free 1, numpy_interop 10, preparation 3,
provider_import_order 1, request_validation 54, seats 3, smoke 3,
tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5, tramo_transform 2,
x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2.

## M6: pin advanced to a7d4b12 — Complex.cart-normalized factorizer chain — 2026-11-24

Pin `b4f2e1d1…` → **`a7d4b12a7b7f7e1aa335d4e2bcd849b52df10e5a`** (upstream
`970a857` routes every ported `api.math.Complex` arithmetic mirror through
the `Complex.cart` singleton normalization — `cart(-2.0, -0.0)` answers
`NEG_TWO`, `(-2.0, +0.0)` — so a leaked `-0.0` imaginary part no longer
flips the square-root branch of the parabola root inside the robust
factorizer's symmetric Muller-Newton solver, and the `c_inv`, `c_div` and
`c_sqrt` branch tests were corrected to the bytecode `dcmpl`/`dcmpg` jump
flavors; `c1d7f36` froze the two adversarial corpus filters (144 and 304)
from four independent JVM runs and `a7d4b12` records the gate — both now
match the JVM bit-for-bit, upstream 94/94 CTests and the full JVM corpus
replay bit-exact). Manifest pre-check: the upstream `tools/source-files.json`
**core** section is unchanged (207 entries; the vendor snapshot carries 208
including the generated `revision.hpp`); the **evidence** section gained one
entry (`seats-wk-factorizer-tiers/muller-adversarial-x86_64.txt`), outside
the pykalos evidence allowlist, so the vendored evidence snapshot stays at
110 files. The lock `version` tracks the upstream manifest (`0.1.0`
unchanged); like every prior sync this commit bumps no package version.

**Vendor churn `b4f2e1d…` → `a7d4b12…`: four tracked files, zero vendor
additions or removals** — `core.lock.json` (commit, manifest sha256 and
three file hashes), the regenerated `include/kalos/revision.hpp`, and the
two upstream-changed headers: `include/kalos/detail/seats_ucarima_model.hpp`
(+29/−24: `c_add` and the solver-local `compute_*` helpers and
`ComplexMath.sqrt` now apply the `@0-77` singleton decision tree, with the
NaN comparison flavors corrected) and `include/kalos/detail/ucarima_engine.hpp`
(+41/−31: `c_cart` moved above first use and applied to `c_conj`, `c_neg`,
`c_minus`, `c_times`, `c_scale`, `c_div_d` and `c_inv`). Both vendored
headers are byte-identical to their upstream blobs at `a7d4b12`. `--verify`
PASS on both sides: 208 source and 110 evidence files at `b4f2e1d` and at
`a7d4b12`.

**The Python seam is behaviour-unchanged at this pin.** The cart fix only
renormalizes components that round to a signed zero, observable so far in
the robust-tier factorizations the fuzz campaign's filters 144 and 304 hit
natively, not in any vendored Python corpus. Every WK, RSA0/RSA1/RSA3/
RSAfull, bridge and X-13 replay passed at the existing tolerances with no
fixture, test or tolerance change.

**Fresh venv and provider.** Fresh venv `SCRATCH/m6-pykalos/venv2` (CPython
3.12 from pyenv `3.12.12`, pip 25.0.1, pytest 9.2.0, numpy 2.5.5). Wheel
built per the README (`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`69f45a2973e1c0a6795c08b2b6e16bf3c85089eac1c718108a9f780f31c98111`, zero
compiler warnings. `tools/check-wheel-provider.py SCRATCH/openblas`:
`commit` = full `a7d4b12…`, `blas_integer_bits` = 32, external linkage,
`OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX
SINGLE_THREADED`, library `SCRATCH/openblas/lib/libopenblas-r0.3.34.so`
(sha256 `84de4eab95a0f3e056b6efee2e7fd7c3731a9bec2f4552401f2b1fdf90420ae3`,
unchanged), source archive `cd7e129868320cc2d033afa920e31202dfe0b8066a5b66661900ccc0f197dfed`.

**Installed-wheel suite: 132 passed, 748 subtests passed, 0 failed, none
skipped, in 245.49s** (`LD_LIBRARY_PATH=SCRATCH/openblas/lib`, first run of
the full `tests/` tree in this venv) — totals and per-file counts identical
to the `b4f2e1d` baseline. The sensitive files ran first: `test_seats.py`,
`test_provider_import_order.py` and `test_numpy_interop.py` gave 14 passed
plus 79 subtests in 1.28s. Per-file passes: combined_seasonality 4,
estimation 2, interrupt 1, java_free 1, numpy_interop 10, preparation 3,
provider_import_order 1, request_validation 54, seats 3, smoke 3,
tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5, tramo_transform 2,
x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2.

## M10: pin advanced to 7c3eefd — fixed-coefficient sum-of-squares eligibility widening — 2026-11-26

Pin `a7d4b12…` → **`7c3eefd9652fa13d53e798f14bb8e2fe8fe4828a`** (upstream
`a1e62ec`/`7c3eefd` land 21-D.2: the pinned sum-of-squares
Levenberg-Marquardt route of `estimate_sarima_fixed` accepts per-entry
fixed coefficient blocks and runs the SAME qualified pinned machine over
the reduced free-coordinate seam (`detail::SsqFixedSeam`, the pinned
`SarimaFixedMapping` semantics) instead of meeting the retired eligibility
rejection; the range also carries the item 27 residual trading-day F-tests
(`kalos::residual_trading_days_tests`, no Python surface) and the ledgers
and roadmap entries around them. This discharges the recorded follow-up
"pykalos core re-pin at next surface change" — the surface change is the
widening itself, which moves exactly one downstream expectation, below).

Manifest pre-check: the upstream `tools/source-files.json` **core** section
gained two entries (`include/kalos/residual_trading_days_tests.hpp`,
`src/residual_trading_days_tests.cpp`): 207 → 209, the **fixtures** section
is unchanged (112) and the **evidence** section gained exactly the six
`lm-fixed-block/` files (410 → 416). This commit admits `lm-fixed-block/`
to the `tools/sync-core.py` evidence allowlist (the JVM-pinned fixed-
coefficient corpus the migrated assertion now replays, per the established
advance-with-qualification precedent), so the vendored evidence snapshot
grows 110 → **116** files; every other upstream evidence entry stays
outside the allowlist. The lock `version` tracks the upstream manifest
(`0.1.0` unchanged); like every prior sync this commit bumps no package
version.

**Vendor churn `a7d4b12…` → `7c3eefd…`: thirteen vendor files (eleven
updates plus two new core sources) plus six new evidence files** —
`core.lock.json` (commit, manifest sha256 and the
file hashes), the regenerated `include/kalos/revision.hpp`, the nine
upstream-changed core files (`CMakeLists.txt`,
`detail/calendar_airline_likelihood.hpp`, `detail/ssq_levmar.hpp`,
`estimation_control.hpp`, `x13_automatic.hpp`, `estimation_control.cpp`,
`ssq_levmar.cpp`, `tramo_calendar_f_test.cpp`, `x13_automatic.cpp`) and the
two new `residual_trading_days_tests` files. `--verify` PASS on both sides:
208 source and 110 evidence files at `a7d4b12` before the export, 210
source and 116 evidence files at `7c3eefd` after.

**One expectation moves: the `fully free blocks` refusal is now a landing.**
`tests/test_estimation.py::test_fixed_coordinate_and_refusals` asserted
`ValueError("fully free blocks")` for `pinned_levenberg_marquardt` on the
`zero_r11` request with the MA slot fixed at 0.25. That request now lands:
status `converged`, the fixed slot returns `[.25]` bit-exactly, the
constrained likelihood stays under the free reference at this suite's 5e-4
budget and the route agrees with the BFGS fit at 5.1e-11 inside the
existing 1e-9 log-likelihood budget. The landing then replays the vendored
`lm-fixed-block` corpus through the Python surface — the four pinned
mixed-factor requests against the JVM destinations of `pins.txt` (both
frontends, adjustedll `2e-8·(1+|pin|)`, coefficients `1e-4·(1+|pin|)`, the
qualification budgets) with the LM estimate-pass eval counts pinned at
15/15/16/16 under `KALOS_NUM_THREADS=1` (restored afterwards), the BFGS
route as cross-route witness strictly above those counts (66/66/75/75),
and the fixed MA slot returned bit-exactly (0.2). The observed adjustedll
deltas to the x13 pins are 8.55e-12/8.67e-12/1.71e-12/1.59e-12 — the
upstream M10 record (8.555e-12/8.669e-12/1.705e-12/1.592e-12) — four to
six orders inside the budgets. No subtests are added: the migrated block
keeps the estimation file at 2 tests / 35 subtests.

**Every other seam is behaviour-unchanged at this pin.** The item 27 and
calendar-F-test core changes sit behind entries no Python surface calls
and the widened branch is unreachable for fully free requests; every WK,
RSA0/RSA1/RSA3/RSAfull, bridge and X-13 replay passed at the existing
tolerances with no fixture, test or tolerance change.

**Fresh venv and provider.** Fresh venvs `SCRATCH/m10-d-pykalos/venv` and
`SCRATCH/m10-d-pykalos/venv-nonumpy` (CPython 3.12.3, pip 25.0.1, pytest
9.2.0; numpy 2.5.5 in the first only). Wheel built per the README
(`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`9328135f72f6878e7e7f7072825c23b9feb0ab0bd9a166539bd4fa615afe799b`, zero
compiler warnings. `tools/check-wheel-provider.py SCRATCH/openblas`:
`commit` = full `7c3eefd…`, `blas_integer_bits` = 32, external linkage,
`OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX
SINGLE_THREADED`, library `SCRATCH/openblas/lib/libopenblas-r0.3.34.so`
(sha256 `84de4eab95a0f3e056b6efee2e7fd7c3731a9bec2f4552401f2b1fdf90420ae3`,
unchanged), source archive `cd7e129868320cc2d033afa920e31202dfe0b8066a5b66
661900ccc0f197dfed`, unchanged; `ldd` with the ambient `LD_LIBRARY_PATH`
unset resolves `libopenblas.so.0` → the SCRATCH provider plus system
`libgomp`.

**Installed-wheel suite: 132 passed, 748 subtests passed, 0 failed, none
skipped, in 284.12s, repeated in 275.81s** (`LD_LIBRARY_PATH=SCRATCH/
openblas/lib`; fresh venv, cache provider off). The sensitive files ran
first: `test_seats.py`, `test_provider_import_order.py` and
`test_numpy_interop.py` gave 14 passed plus 79 subtests in 1.46s. Per-file
passes: combined_seasonality 4, estimation 2, interrupt 1, java_free 1,
numpy_interop 10, preparation 3, provider_import_order 1,
request_validation 54, seats 3, smoke 3, tramo_automatic 14, tramo_calendar
4, tramoseats_fit 5, tramo_transform 2, x13_automatic 15,
x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2 — identical to the
`a7d4b12` baseline, 18 collected files, with the one migrated assertion
passing. The NumPy-free wheel run gave 111 passed, 21 skipped, 720
subtests passed, 0 failed in 269.87s: the skips are exactly the documented
`HAS_NUMPY` gates (10 NumPy-interop, 10 NumPy-typed request-validation and
1 import-order test).

## M11: pin advanced to ec17543 — SLICOT SB03MD stationary initialization from state order 8 — 2026-11-26

Pin `7c3eefd…` → **`ec175430643caa293e5db24ad3f2ca62e3afc44d`** (upstream
`de09063`/`ec17543` land the M9-C2 seam: `stationary_initialization` now
solves the discrete-time Lyapunov equation for state orders **m ≥ 8** with
the vendored SLICOT `SB03MD` closure (`DICO='D'`, `JOB='B'`) on the Schur
form `stationary_arma` already computed; m < 8 keeps the qualified QR/
Kronecker route bit-identical. `KALOS_WITH_SLICOT` defaults ON wherever a
GNU/Clang Fortran is usable — ON under MSVC is an upstream `FATAL_ERROR` —
and OFF is a build-time exclusion with QR everywhere, no silent runtime
fallback. The seam carries the M9-C2 ADOPT-WITH-CONDITIONS qualification
and passed the M9-C3 R-boundary gate (0 failures in 6 × 1517 fit-matrix
checks and 4 × 310k tinytest assertions, no pinned decision flipped); the
same core change re-certified zero-movement at the R boundary (rkalos
`cd268a9`: tinytest suites byte-identical 310,308 and 310,312 assertions,
0 failures). Upstream's one shipped test accommodation — the reference-BFGS
knife-edge status at the `fixed-ar-nearlimit` C++ geometry, maintainer-
ratified 2026-11-26 — does not surface through the Python boundary: no
pykalos test asserts a reference-BFGS termination status, so this commit
makes **no expectation change to the suite at all**, exactly as the
upstream ledger directs.

Manifest pre-check: the upstream `tools/source-files.json` **core** section
gained exactly the ten `vendor/slicot/` entries (209 → 219); the
**fixtures** (112) and **evidence** (416) sections are unchanged, so the
vendored evidence snapshot stays at 116 files and the evidence allowlist is
untouched. The lock `version` tracks the upstream manifest (`0.1.0`
unchanged); like every prior sync this commit bumps no package version.

**Vendor churn `7c3eefd…` → `ec17543…`: four tracked files plus ten vendor
additions, zero removals** — `core.lock.json` (commit, manifest sha256 and
the file hashes), the regenerated `include/kalos/revision.hpp`,
`vendor/kalos/CMakeLists.txt` (+61/−0: the `KALOS_WITH_SLICOT` gate, the
`enable_language(Fortran)` attach and the PRIVATE define) and
`vendor/kalos/src/state_space.cpp` (+163/−19: the m ≥ 8 SB03MD dispatch with
the QR body kept verbatim below) — both byte-identical to their upstream
blobs — plus the new `vendor/kalos/vendor/slicot/` tree: the link-map-
computed minimal closure `SB03MD`, `SB03MV`, `SB03MW`, `SB03MX`, `SB03MY`,
`SB04PX`, `MB01RD`, `select` byte-unmodified from SLICOT 5.9.1-dev @
`5eeb845d84f5a60f6069754b7819dad468951933` (BSD-3-Clause) with
`UPSTREAM.md` and the sha256 `MANIFEST.json`, whose ten digests were
re-checked against the vendored files. No `src/pykalos` or `tests` file
changed anywhere. `--verify` PASS on both sides: **210** source and **116**
evidence files at `7c3eefd` before the export, **220** source and **116**
evidence files at `ec17543` after.

**Fresh venv and provider.** Fresh venvs `SCRATCH/m10-s3/venv` and
`SCRATCH/m10-s3/venv-nonumpy` (CPython 3.12.3, pip 25.0.1, pytest 9.2.0;
numpy 2.5.5 in the first only). Wheel built per the README
(`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`,
plus `-DCMAKE_VERBOSE_MAKEFILE=ON` purely to record the compile lines in
the audited build log): `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`,
sha256 `e6cd926dbe7f67c983e334625e0d6247be6abe4cac0055ae5957e74dcdf2d36c`,
zero compiler warnings. The build log enables the Fortran compiler (GNU
13.3.0), reports `KALOS_WITH_SLICOT=ON: stationary initialization uses the
vendored SLICOT SB03MD closure for state order >= 8`, and shows all **8**
vendored Fortran compiles carrying `-ffp-contract=off` (with the upstream
per-source warning-suppression list); warning-clean. A first, non-verbose
build of the same tree (`258cc80c…`) is retained: identical member list,
same flags. `ldd`-level audit of the installed extension: the eight closure
symbols `sb03md_`, `sb03mv_`, `sb03mw_`, `sb03mx_`, `sb03my_`, `sb04px_`,
`mb01rd_` and `select_` are `T`-defined; the `.so` carries exactly **21**
Fortran-named undefined symbols (the closure's BLAS/LAPACK externals) and
all 21 are defined by the pinned OpenBLAS 0.3.34 provider (set difference
empty), matching the upstream pre-vendoring verification. `DT_NEEDED` is
`libopenblas.so.0`, `libgcc_s`, `libm`, `libc`, `ld`, `libgomp`,
`libstdc++` — with **no direct libgfortran entry**: the eight vendored
objects compile to zero `_gfortran`-runtime references (verified per object),
so the toolchain's `--as-needed` drops the FLIBS entry, and
`libgfortran.so.5` still resolves at runtime as a DT_NEEDED of the pinned
provider itself. The extension `.so` grew 3,156,824 → 3,197,856 bytes; the
wheel member list otherwise equals the `c5bacf8` wheel.
`tools/check-wheel-provider.py SCRATCH/openblas`: the JSON is **byte-
identical to the `c5bacf8` lane except the `commit` field**
(`7c3eefd9…` → `ec175430…`): `blas_integer_bits` 32, external linkage,
`OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX
SINGLE_THREADED`, library `SCRATCH/openblas/lib/libopenblas-r0.3.34.so`
(sha256 `84de4eab95a0f3e056b6efee2e7fd7c3731a9bec2f4552401f2b1fdf90420ae3`,
unchanged), source archive `cd7e129868320cc2d033afa920e31202dfe0b8066a5b66
661900ccc0f197dfed`, unchanged; the NumPy-free wheel reports the identical
gate.

**Installed-wheel suite: zero movement.** 132 passed, 748 subtests passed,
0 failed, none skipped in 169.51s, repeated in 163.04s (`LD_LIBRARY_PATH=
SCRATCH/openblas/lib`; fresh venv, cache provider off) — totals, the 18-file
collection and every per-file pass count identical to the `7c3eefd`
baseline: combined_seasonality 4, estimation 2, interrupt 1, java_free 1,
numpy_interop 10, preparation 3, provider_import_order 1, request_validation
54, seats 3, smoke 3, tramo_automatic 14, tramo_calendar 4, tramoseats_fit
5, tramo_transform 2, x13_automatic 15, x13_automatic_horizon 3,
x13_estimated 5, x13_fixed 2. The sensitive files ran first: `test_seats.py`,
`test_provider_import_order.py` and `test_numpy_interop.py` gave 14 passed
plus 79 subtests in 0.98s. The NumPy-free run gave 111 passed, 21 skipped,
720 subtests passed, 0 failed in 165.39s — the same documented `HAS_NUMPY`
skips. (The wall time sits well under the 284.12s/275.81s `7c3eefd`
baseline; that is consistent with the SB03MD init win on the m ≥ 8 pinned
fits and carries no numerical content — statuses and evaluation counts are
route-invariant per the upstream qualification and every pinned replay and
budget above held unchanged.)

**Spot witness through the installed wheel vs the retained `c5bacf8`
wheel** (same pinned provider, `SCRATCH/m10-s3/spotfit.py`): the monthly
airline-class `(0,1,1)(0,1,1)₁₂` fit of log airpass (144 observations,
period 12, d = D = 1, BFGS, multiple starts) runs the SB03MD route at state
order m = 14 (`m = max(deg AR, |MA|)` over the expanded polynomials — the
qualified m = 14 band of the seam dossier), and agrees at the landing: both
wheels return `converged` with the identical printed log-likelihood `244.69648683286078`
(binary64 delta 0.0 — observed, not assumed), route-invariant pass
evaluations 67/9/9, and coefficient movement θ −0.4018231281066091 →
−0.4018231281033069 (3.3e-12) and seasonal Θ −0.5569365008377055 →
−0.5569365008397561 (2.1e-12) — some five orders inside the dossier's
recorded maximum coefficient movement 3.8e-07 and eight inside its 1e-4
budget. The small-m control (stationary
ARMA(2,1), m = 2, QR route) is **bit-identical** across the two wheels:
every printed status, evaluation count, likelihood and coefficient matches
on the round-trippable repr.

**Hosted cibuildwheel obligations inherited from the upstream ledger.**
Every wheel-matrix image needs a usable Fortran compiler: the Linux images
must install gfortran (and keep it available at repair time, since
libgfortran is a runtime dependency of the ON state through the provider on
this host and directly on platforms whose provider is Fortran-free), and
the macOS lane must bundle and relocate the libgfortran runtime via
delocate. The Windows lane documents the upstream MSVC clause: ON under
MSVC is a build-time `FATAL_ERROR` (the COFF mixed gfortran ABI is
unqualified), so a Windows wheel built without Fortran legitimately runs
the QR route for **every** state order — per the upstream ledger that is
the qualified OFF state, not a degradation. Hosted results remain tracked
separately from these Linux x86_64 runs; the wheel stays a local machine-
bound artifact linking the external pinned provider.

## M12: pin advanced to 6fee68c — certified post-pivot diffuse filter (item 29 D4) — 2026-11-27

Pin `ec17543…` → **`6fee68c0a8d1fbe6816f26c06d7a00dbba0a5b8c`** (code
`9f8e906` ships the certified post-pivot diffuse filter — at pivot exhaustion
the exact diffuse filter certifies the `P^+Z = 0` nullity through the
square-root factor and continues the recursion on the r-wide Householder-
reduced factor, eligibility being the canonical zero-observation-variance
SARIMA route only: exact-history certificate, stable-history frames,
square-root factor, k > 0, h = 0, fully-observed window; everything else —
gaps, k = 0, non-canonical routes — keeps the exact full-m path
bit-identically; the ledger tip `6fee68c` adopts item 29 at the measured
shape with the contract-floor reading). This lane re-certifies under the
maintainer ruling of 2026-11-26, quoted verbatim:

> 1. Re-pin: hex fixtures moved by the D4 drift (class ≤3.135e-08 coef /
> ≤4.35e-12 estimate, Δll ≤1.28e-12; gapped/k=0 byte-identical) regenerated
> from the newly qualified wheel; each regenerated value MUST be within the
> drift class vs the old fixture (larger = STOP-AND-REPORT: unclassified
> deviation). Regeneration procedure recorded in the status entry.
> 2. Tolerance raise, self-consistency only: tests/test_estimation.py
> coefficient budget `<1e-8` → **1e-7** with a dated in-test comment citing
> the ruling + the 3.135e-08 class; log-likelihood budget `<1e-9` STAYS
> (measured Δll 1.28e-12, ~780× margin); jacobian `<1e-9` — measure actual
> max first, raise ONLY if exceeded, to the smallest clean bound with ≥3×
> headroom (report the number even if unchanged).
> 3. FORBIDDEN: touching JVM-parity budgets (the widened-assertion replay
> budgets at 2e-8·(1+|pin|) adjll / 1e-4·(1+|pin|) coefficients vs JVM pins),
> anything silent, anything without a measured number.

Manifest pre-check: the upstream `tools/source-files.json` **core** section is
set-unchanged (**219 → 219**, four content rewrites —
`include/kalos/diffuse_state_space.hpp`, `include/kalos/finite_state_factor.hpp`,
`src/diffuse_state_space.cpp`, `src/finite_state_factor.cpp`), **fixtures**
(112) unchanged, **evidence** 416 → 472: all 56 additions are the frozen
item-29 `diffuse-steady-state-probe/` probe corpus, which is not on the
python-kind evidence allowlist, so the vendored evidence snapshot stays at
116 files. `--verify` PASS on both sides: **220** source and **116** evidence
files at `ec17543` before the export, **220** source and **116** evidence
files at `6fee68c` after (`Verified 6fee68c0a8d1fbe6816f26c06d7a00dbba0a5b8c:
220 files in vendor/kalos, 116 files in vendor/kalos-evidence`) — the vendor
delta is **220 → 220**: a 222 expectation would have required two new
core-section entries, and the manifest shows the core set unchanged.

**Vendor churn `ec17543…` → `6fee68c…`: six tracked files, zero additions or
removals** — `core.lock.json` (commit, manifest sha256 and the five file
hashes), the regenerated `include/kalos/revision.hpp`, and the four core
files above (+378/−15 lines in total) — all four **byte-identical to their
upstream blobs** (verified with `cmp` against `git show 6fee68c:…`). No
`src/pykalos`, `bindings` or evidence file changed; the single `tests` change
is the ruling-mandated budget in `tests/test_estimation.py` recorded below.

**Fresh venv and provider.** Fresh venvs `SCRATCH/m12-pykalos/venv` and
`SCRATCH/m12-pykalos/venv-nonumpy` (CPython 3.12.3, pip 25.0.1, pytest 9.2.0;
numpy 2.5.5 in the first only), plus a measurement venv holding the retained
`ec17543` wheel (`e6cd926d…`) as the old-delta witness. Wheel built per the
m10-s3 README recipe (`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`,
`-DCMAKE_VERBOSE_MAKEFILE=ON` to record the compile lines, `nice -n 10` at
`-j4` against the sibling rkalos build):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`48bf1bc7c99ab719d0fa6a6738ae8cc5047f237b1215dd36df0c37ca2c2180ea` (an
earlier silent build of the identical tree, `5b69b3a8…`, is retained; the two
shas differ only by archive timestamps). Zero compiler warnings (`warning:`
count 0 in the audited log). The build log enables the Fortran compiler (GNU
13.3.0), reports `KALOS_WITH_SLICOT=ON: stationary initialization uses the
vendored SLICOT SB03MD closure for state order >= 8`, and shows all **8**
vendored Fortran compiles (preprocess `-E` plus `-fpreprocessed -c` per
source) carrying `-ffp-contract=off` with the upstream per-source
warning-suppression list. `.so` audit of the installed extension: the eight
closure symbols `sb03md_`, `sb03mv_`, `sb03mw_`, `sb03mx_`, `sb03my_`,
`sb04px_`, `mb01rd_` and `select_` are `T`-defined; exactly **21**
Fortran-named undefined symbols (the closure's BLAS/LAPACK externals; the
C-runtime `__gmon_start__` filtered out of the Fortran-name scan) with an
empty set difference against the pinned provider's exports; `DT_NEEDED`
unchanged (`libopenblas.so.0`, `libgcc_s`, `libm`, `libc`, `ld`, `libgomp`,
`libstdc++`, no direct libgfortran). The extension grew 3,197,856 →
3,214,272 bytes; the wheel member list is identical to the `ec17543` wheel.
`tools/check-wheel-provider.py SCRATCH/openblas`: the JSON is **byte-identical
to the `ec17543` lane except the `commit` field** (`ec175430…` →
`6fee68c0…`): `blas_integer_bits` 32, external linkage, `OpenBLAS 0.3.34
DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX SINGLE_THREADED`, library
sha256 `84de4eab…420ae3` and source archive `cd7e1298…7dfed` unchanged; the
NumPy-free wheel reports the identical gate.

**STOP GATE first — JVM-parity-bearing assertions on the new wheel with the
OLD fixtures** (`test_estimation.py` + the JVM witnesses `test_x13_automatic.py`,
`test_x13_automatic_horizon.py`, `test_x13_fixed.py`), run twice through an
instrumented `assertLess` recorder, old wheel then new wheel: **22 passed,
82 subtests, 0 failed, identical counts, exit 0 both times**; 292 paired
budget records, all holding. The widened-assertion replay budgets (untouched,
`2e-8·(1+|pin|)` adjll / `1e-4·(1+|pin|)` coefficients vs the jdplus 3.9.0
x13/tramo pins) per case — max pin-delta per case across BFGS and pinned-LM
routes and both JVM frontends, old wheel → new wheel:

| case (lm-fixed-block) | adjll budget | max old Δadjll | max new Δadjll | min new margin |
|---|---|---|---|---|
| 12-mixed_factors-complete-log | 3.619e-06 | 1.103e-11 | 1.103e-11 | 3.28e+05× |
| 12-mixed_factors-complete-none | 2.565e-06 | 1.094e-11 | 1.094e-11 | 2.34e+05× |
| 12-mixed_factors-gaps-log | 3.528e-06 | 3.581e-12 | 3.581e-12 | 9.85e+05× |
| 12-mixed_factors-gaps-none | 2.441e-06 | 3.681e-12 | 3.681e-12 | 6.63e+05× |

| case | coef budgets | max old Δcoef | max new Δcoef | min new margin |
|---|---|---|---|---|
| complete-log / complete-none | 1.2e-04 (fixed slot, both 0.0) · 1.285e-04 · 1.480e-04 | 2.529e-07 | 2.795e-07 | 4.60e+02× |
| gaps-log | 1.2e-04 (0.0) · 1.233e-04 · 1.451e-04 | 1.032e-07 | 1.032e-07 | 1.19e+03× |
| gaps-none | 1.2e-04 (0.0) · 1.233e-04 · 1.451e-04 | 8.063e-08 | 8.063e-08 | 1.53e+03× |

Both gapped cases hold **bit-identically old → new** (the gap guard keeps
them on the full path, matching the ruling's gapped/k = 0 clause). The
`test_x13_fixed` JVM tier budgets are unchanged to the bit (max delta
2.097e-16 at the 1e-15 tier; 4.491e-16 at 1e-12 and 1e-9); the
`test_x13_automatic` decision bits and transcribed bands replay with
identical subtests on both wheels. **No exceedance anywhere — gate PASS.**

**Drift-class witness (wheel vs wheel, same fixtures).** `SCRATCH/m12-pykalos/
ab_witness.py` + the retained m10-s3 `spotfit.py`, run through both wheels:
the three probed RSA0 bridge fits (`fit_ao`, `fit_ls`, `fit_multi` — model
coefficients, likelihood, ssq, `ser` and the final-component heads) are
**bit-identical across the wheels**, as is the small-m ARMA(2,1) control;
only the canonical `estimate_sarima_fixed` landings move, exactly where the
D4 eligibility says they may: spot airpass θ −0.4018231281033069 →
−0.4018231281052367 (1.93e-12) and Θ −0.5569365008397561 →
−0.5569365008385264 (1.23e-12) at a bit-identical landing
`244.69648683286078`; the `complete-log` LM replay pin-deltas move by
≤2.66e-08 (coefficients) and 1.28e-12 (adjll) — inside the ratified
3.135e-08 / 4.35e-12 / 1.28e-12 classes, and the gapped replays move by
0.0.

**Re-pin inventory: EMPTY — no hex fixture moved.** Identification per the
ruling was run against the newly qualified wheel before any expectation
change: the byte-exact corpora suites (`test_tramoseats_fit.py`,
`test_tramo_automatic.py`, `test_x13_estimated.py`, `test_tramo_calendar.py`,
`test_tramo_transform.py`, `test_combined_seasonality.py`, `test_seats.py`)
gave **37 passed, 567 subtests, 0 failed** with the OLD fixtures, and the
complete 18-file installed-wheel suite (below) passed with them; the direct
byte-level A/B above confirms the mechanism — every pykalos capture is
produced on routes that keep the exact full-m path (the TR0/TR1/TR3/RSAfull
estimators inside the bridge, the gapped and k = 0 shapes), so the corpus
`bits()`-compared bytes — model, likelihood, residuals, merged components,
diagnostics, calendar F-test and forecast-error fields — reproduce exactly.
The regeneration procedure (rewriting hex tokens per corpus from the qualified
wheel's outputs with per-token class verification and lock/`SHA256SUMS.csv`
digest updates) was therefore **not exercised**: zero fixture bytes
regenerated, zero digests re-pinned in `SHA256SUMS.csv` or `core.lock.json`,
zero assertion-count changes.

**Tolerance edit per ruling §2 (self-consistency only).** The fixed-
coefficient budget in `tests/test_estimation.py` moves `<1e-8` → **1e-7** with
the dated in-test comment citing this ruling and the 3.135e-08 class; its
measured delta on `zero_r11` (a QR-route geometry) is **0.0 on both wheels**,
so the raised bound is headroom the current corpus never uses — it absorbs
the ratified class with >3× margin for any future canonical-route landing in
this budget. The three `<1e-9` log-likelihood budgets **STAY** (measured
deltas: `zero_r11` pinned-LM vs JVM pin 0.0; widened-vs-BFGS cross-route
5.134e-11; `guard_` cases 1.421e-14; the class Δll 1.28e-12 sits at ~780×
margin as the ruling records). The jacobian `<1e-9` budget: measured actual
max **1.137e-13** across the four `lm-fixed-block` replays (margin 8.8e+03×) —
**not exceeded, budget unchanged**. The JVM-parity budgets of §3 were not
touched (measured tables above).

**Installed-wheel suite: zero movement.** 132 passed, 748 subtests passed,
0 failed, none skipped in 91.66s, repeated in 97.24s (`LD_LIBRARY_PATH=
SCRATCH/openblas/lib`; fresh venv) — totals, the 18-file collection and every
per-file count identical to the `ec17543` baseline: combined_seasonality 4,
estimation 2, interrupt 1, java_free 1, numpy_interop 10, preparation 3,
provider_import_order 1, request_validation 54, seats 3, smoke 3,
tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5, tramo_transform 2,
x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2. The
sensitive files ran first: `test_seats.py`, `test_provider_import_order.py`
and `test_numpy_interop.py` gave 14 passed plus 79 subtests in 1.10s. The
NumPy-free run gave 111 passed, 21 skipped, 720 subtests passed, 0 failed in
97.07s — the same documented `HAS_NUMPY` skips. (Wall time continues the
SB03MD-era speed level, 91.66s/97.24s vs the `ec17543` 169.51s/163.04s —
consistent with the r-wide post-pivot recursion on the qualifying pinned
fits; statuses and evaluation counts are route-invariant and every budget
above held unchanged, so the speed carries no numerical content.) Final
`tools/sync-core.py --verify`: PASS at `6fee68c`, 220 + 116 files.

## M13: pin advanced to 69f83be — batched stale-likelihood fix + additive forecast-errors API — 2026-11-27

Pin `6fee68c…` → **`69f83bed575d578467c2d6ce1449d11b854246c0`** (code
`33c6c8a` closes the stale-likelihood leak — an estimation result that retains
no candidate, the `initial_unavailable` chain, now reports the missing
likelihood explicitly in `estimate_sarima_fixed` and `optimize_sarima_from`
instead of leaving the field unwritten and carrying whatever the reused slot
last held, the M13 repro where a failed chain echoed the process's last-computed
likelihood bit-for-bit; upstream pins both entry points in
`tests/test_estimation_failure_likelihood.cpp`. `69f83be` adds the public entry
`kalos::x13_automatic_forecast_errors` — JVM `RegArimaForecasts.calcForecast`
semantics on the final-model likelihood, the M13-P5 dual-capture engine, the
nine-case y_ef panel replaying within 1.9e-14 — purely additively: a new
struct field, a new entry, no existing signature touched). The two commits are
re-pinned as one batch because neither touches the Python binding surface: the
fix writes a previously-unwritten field on a core failure path, and the new
API has no binding (the bindings reference only the pre-existing
`x13_stock_forecast_errors`). A zero-movement re-certification was expected;
that is what was measured.

Manifest pre-check: the upstream `tools/source-files.json` **core** section
gained exactly the two entries `src/sarima_forecast_uncertainty.{cpp,hpp}`
(**219 → 221**); **fixtures** (112) and **evidence** (472) are unchanged, so
the vendored evidence snapshot stays at 116 files and the allowlist is
untouched. `--verify` PASS on both sides: **220** source and **116** evidence
files at `6fee68c` before the export, **222** source and **116** evidence
files at `69f83be` after (`Verified 69f83bed…: 222 files in vendor/kalos,
116 files in vendor/kalos-evidence`) — the vendor delta is **220 → 222**, the
two new core-section sources exported as expected.

**Vendor churn `6fee68c…` → `69f83be…`: six tracked files, two vendor
additions, zero removals** — `core.lock.json` (commit, manifest sha256 and
five file digests rewritten, two entries added), the regenerated
`include/kalos/revision.hpp`, `CMakeLists.txt` (+2: the two new core sources),
`include/kalos/x13_automatic.hpp` (+18: the additive `coefficients` field and
the new entry), `src/estimation_control.cpp` (+11/−2: the two explicit
`unavailable()` failure writes with their dated comments) and
`src/x13_automatic.cpp` (+79/−1: the new engine) — every one **byte-identical
to its upstream blob at `69f83be`** (verified with `cmp`) — plus the new
`src/sarima_forecast_uncertainty.{cpp,hpp}` (306 + 46 lines). No `src/pykalos`,
`bindings`, `tests` or evidence file changed; zero fixtures, tests or
tolerances were touched in this lane.

**Fresh venvs and provider.** Fresh venvs `SCRATCH/m13-pykalos/venv` and
`SCRATCH/m13-pykalos/venv-nonumpy` (CPython 3.12.3, pip 25.0.1, pytest 9.2.0;
numpy 2.5.5 in the first only), plus a throwaway venv holding the retained
`6fee68c` wheel (`48bf1bc7…`) as the witness negative control. Wheel built per
the m10-s3 README recipe (`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`,
`-DCMAKE_VERBOSE_MAKEFILE=ON`, `nice -n 10` at `-j4` against the heavier
sibling rkalos lane): `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`e41013cde15077f1b5edfcc71ab31f0a661aecc7557ee7e289cfd7d99d94bb6a` (the
earlier silent build of the identical tree, `69254007…`, is retained; the two
shas differ only by archive timestamps). Zero compiler warnings
(`warning:` count 0 in the audited log). The build log enables the Fortran
compiler (GNU 13.3.0), reports `KALOS_WITH_SLICOT=ON: stationary initialization
uses the vendored SLICOT SB03MD closure for state order >= 8`, and shows all
**8** vendored Fortran compiles (8 preprocesses plus 8 `-fpreprocessed -c`
passes) carrying `-ffp-contract=off`; the new source compiles as an ordinary
core TU (targets 118 → 119). `.so` audit of the installed extension: the eight
closure symbols `sb03md_`, `sb03mv_`, `sb03mw_`, `sb03mx_`, `sb03my_`,
`sb04px_`, `mb01rd_` and `select_` are `T`-defined; exactly **21**
Fortran-named undefined symbols — a byte-identical list to the `6fee68c` lane —
with an empty set difference against the pinned provider's exports;
`DT_NEEDED` unchanged (`libopenblas.so.0`, `libgcc_s`, `libm`, `libc`, `ld`,
`libgomp`, `libstdc++`, no direct libgfortran). The extension grew 3,214,272 →
3,238,888 bytes; the wheel member list is identical to the `6fee68c` wheel.
`tools/check-wheel-provider.py SCRATCH/openblas`: the JSON is **byte-identical
to the `6fee68c` lane except the `commit` field** (`6fee68c0…` → `69f83bed…`):
`blas_integer_bits` 32, external linkage, `OpenBLAS 0.3.34 DYNAMIC_ARCH
NO_AFFINITY USE_LOCKING SkylakeX SINGLE_THREADED`, library sha256
`84de4eab…420ae3` and source archive `cd7e1298…7dfed` unchanged; the
NumPy-free wheel reports the identical gate.

**Installed-wheel suite: zero movement.** 132 passed, 748 subtests passed,
0 failed, none skipped in 95.22s, repeated in 101.83s (`LD_LIBRARY_PATH=
SCRATCH/openblas/lib`; fresh venv) — totals, the 18-file collection and every
per-file pass count identical to the `6fee68c` baseline: combined_seasonality
4, estimation 2, interrupt 1, java_free 1, numpy_interop 10, preparation 3,
provider_import_order 1, request_validation 54, seats 3, smoke 3,
tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5, tramo_transform 2,
x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2. The
sensitive files ran first: `test_seats.py`, `test_provider_import_order.py`
and `test_numpy_interop.py` gave 14 passed plus 79 subtests in 1.07s. The
NumPy-free run gave 111 passed, 21 skipped, 720 subtests passed, 0 failed in
97.80s — the same documented `HAS_NUMPY` skips. The zero-movement expectation
held exactly, so no per-test diff and no fixture regeneration was exercised.

**Stale-likelihood witness through the Python surface.** The core pin's
geometry IS constructible through the public Python boundary
(`SCRATCH/m13-pykalos/stalell_witness.py`): two observations under 12-step
seasonal differencing leave every diffuse state unresolved, so
`pykalos.estimate_sarima_fixed` answers `initial_unavailable` — and the
witness mirrors upstream `test_estimation_failure_likelihood.cpp` in running
the zero_r11 success corpus FIRST (the pinned `-100.76884498726261` is what a
stale slot could carry), then the failing estimation. On the qualified wheel
the result reports `initial_unavailable`, `converged=False`, one rejected
start pass (`stage=estimate`, `evaluations=1`) and a **missing (NaN)**
log-likelihood at both the result and the pass. On the retained `6fee68c`
wheel the same call returns the indeterminate `5.44567930453034e-310` — the
witness discriminates fix from defect through the Python boundary (which
exact indeterminate value the pre-fix slot holds is process-layout dependent;
the defect is reporting anything other than the missing marker). The
warm-start twin `optimize_sarima_from` has no Python entry point; that half
of the core pin stays core-side. Final `tools/sync-core.py --verify`: PASS at
`69f83be`, 222 + 116 files.

## M14: pin advanced to ec3f3a6 — X-11 battery + `i_f` pair + k = 0 restructure + 21-I stage 1, with the narrowed refusal gate adopted — 2026-11-28

Pin `69f83be…` → **`ec3f3a64dc2678661f0b2fd899472faa1a0fab8e`** (four core
commits, batched: `c3706ea` publishes the X-11 diagnostic battery
`kalos::x13_mstats` (m1..m11, q, qm2) over a finished `X13FitResult`, a
twelve-case JVM replay, adding `src/x11_mstats.{cpp,hpp}` to the core section;
`1e2e3c8` publishes `kalos::x13_automatic_irregular_forecast`, the X-13
irregular-component forecast pair on both envelopes, twelve cases bit-exact;
`4b06d78` restructures the k = 0 dense-difference steps behind the witness gate
with the frozen 24-arm panel accepted BYTE-IDENTICAL and the corpus-worst JVM
ratio cut to 4.2x; `ec3f3a6` lands 21-I stage 1 — the CEDM ATD machine wired
into the automatic driver, bit-for-bit against the frozen JVM TD-only battery —
and NARROWS the refusal gate: the calendar, easter and user flags refuse
verbatim (string unchanged) while `automatic_trading_days` runs the machine).
`64c5804` and `2306b1e` between them are measurement dossiers touching only
`docs/` and probe corpora outside this snapshot's allowlists — no core source,
no manifest core section.

**Feature-carry scope (battery + `i_f`): lock and certification only.** The
two feature commits are additive C++ entries with no binding surface here: the
bindings reference neither `x13_mstats` nor `x13_automatic_irregular_forecast`
(grep of `bindings/` is empty) and the automatic result dict is a curated
projection (probe: no `x11_mstats`/`irregular_forecast` keys; `diagnostics`
carries only `combined_seasonality` on this entry). No pykalos ledger entry
owes a mirror — the upstream rkalos ledger records at each of its carries
"pykalos carries the same core propagation separately" (rkalos
`IMPLEMENTATION_STATUS.md:94,215,308,405`). The propagation carried here IS the
vendor sync plus the build/link witnesses: `src/x11_mstats.cpp` compiles as an
ordinary core TU (build target 119 → 120, `-ffp-contract=off` carried) and
archives into `libkalos.a`, and `kalos::x13_automatic_irregular_forecast` is
`T`-defined in the installed extension (it lives in `x13_automatic.cpp`, an
already-linked TU, while `x11_mstats.o` is an unreferenced archive member the
linker does not pull in — there is no Python-boundary surface to expose
either entry through).

**Manifest and vendor churn `69f83be…` → `ec3f3a6…`: eight upstream blobs, two
vendor additions, zero removals.** The upstream `tools/source-files.json` core
section gained exactly `include/kalos/x11_mstats.hpp` + `src/x11_mstats.cpp`
(**221 → 223**); fixtures (112) unchanged; evidence grew 472 → 624 but ONLY in
directories outside the pykalos allowlist (`x11-mstats/`, `calendar-detection/`,
`k0-routing-probe/`, `k0-structural-goldens/`, `x13-automatic-iforecast/`), so
`vendor/kalos-evidence` stays at **116 files** with the allowlist untouched —
verified by `diff -r` over the two trees' vendored evidence (identical).
`--verify` PASS on both sides: **222** source + 116 evidence at `69f83be`
before the export, **224** source + 116 evidence at `ec3f3a6` after (`Verified
ec3f3a64…: 224 files in vendor/kalos, 116 files in vendor/kalos-evidence`).
Churn: `core.lock.json` (commit, manifest sha256, seven file digests rewritten,
two entries added), the regenerated `include/kalos/revision.hpp`, and the
seven upstream blobs — `CMakeLists.txt` (+50, the battery registration and the
k0/ATD build edits), `include/kalos/transformation_decision.hpp` (+16),
`include/kalos/x13_automatic.hpp` (+73, the td/easter request fields and the
`i_f` declaration), `src/diffuse_state_space.cpp` (+190, the witness-gated k0
route), `src/transformation_decision.cpp` (+77, the calendar-aware log-level
test), `src/x11_mstats.{hpp,cpp}` (new) and `src/x13_automatic.cpp` (+395, the
ATD machine) — every one **byte-identical to its upstream blob at `ec3f3a6`**
(verified with `cmp`). Zero fixture re-pins, zero tolerance moves.

**21-I stage 1 refusal-gate adoption (authorized contract change).** pykalos
pinned the pre-narrowing refusal at four live sites in exactly the mirrored
table pattern the upstream t01 and the rkalos consumer use: the capabilities
tuple `bindings/module.cpp:787`, the fail-closed matrix row
`tests/test_x13_automatic.py:211`, the core-status flag loop
`tests/test_request_validation.py:448` and the numpy-bool loop
`tests/test_request_validation.py:148`, with prose at `bindings/module.cpp:862`,
`src/pykalos/__init__.py:328` and `src/pykalos/_validation.py:15`. The adoption
mirrors the core's own `t01_status_matrix` update (upstream
`tests/test_x13_automatic.cpp:641-678`) and the rkalos consumer adoption
(rkalos `7371ec9`, version `0.1.0.9036`: capabilities string, passthrough docs
and pin loop in one commit): every loop now covers the three still-deferred
flags verbatim, and the TD row moves to positive pins — the full-span TD
request answers `available` with ATD records on the chain, and the
partial-span TD request answers through the span gate, not the deferred gate
(`tests/test_request_validation.py` grows exactly one test,
`test_trading_days_flag_runs_the_atd_machine`). Flag TYPE validation is
untouched (all four flags still refuse text and numbers before the core call)
and no td_* option is promoted through the Python boundary — the machine runs
at the core defaults (`td_clustering = 0` = td2, `td_estimation_eps = 1e-5`,
`include/kalos/x13_automatic.hpp:124-126`), the same shape the rkalos wrapper
adopts. Live probes on the installed wheel: `core_version()` reports
`ec3f3a64dc2678661f0b2fd899472faa1a0fab8e` with the pinned provider line;
`capabilities().automatic.deferred = ('calendar', 'easter_detection',
'user_variables')`; the calendar, easter and user refusals answer the verbatim
unchanged string; the full-span TD fit answers `available`.

**Fresh venvs and provider.** Fresh venvs `SCRATCH/m19-pykalos/venv` and
`SCRATCH/m19-pykalos/venv-nonumpy` (CPython 3.12.3, pip 25.0.1, pytest 9.2.0,
pytest-subtests; numpy 2.5.5 in the first only) plus a third witness venv
`venv-old` for the `69f83be` rebuild. Wheel built per the retained README
recipe (`env -u LD_LIBRARY_PATH`, bare
`-DOpenBLAS_ROOT=/data/home/kowa/seasonaladjustment/tmp_opencode/openblas`,
`-DCMAKE_VERBOSE_MAKEFILE=ON`, `nice -n 10` at `-j4` alongside the sibling
kalos ASan lane, loadavg-bracketed):
`pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`, sha256
`80aa7daed964e7808dc48ca19ed2fec6e1206bf25301f04633f6051454fbe913`. Zero
compiler warnings (`warning:` count 0 in the audited log). The log enables the
Fortran compiler (GNU 13.3.0), reports `KALOS_WITH_SLICOT=ON: stationary
initialization uses the vendored SLICOT SB03MD closure for state order >= 8`,
and shows all **8** vendored Fortran compiles (8 preprocesses plus 8
`-fpreprocessed -c` passes) carrying `-ffp-contract=off`. `.so` audit of the
installed extension: the eight closure symbols `sb03md_`, `sb03mv_`, `sb03mw_`,
`sb03mx_`, `sb03my_`, `sb04px_`, `mb01rd_` and `select_` are `T`-defined;
exactly **21** Fortran-named undefined symbols — the `69f83be`-era count — with
an empty set difference against the pinned provider's exports; `DT_NEEDED`
unchanged (`libopenblas.so.0`, `libgcc_s`, `libm`, `libc`, `ld`, `libgomp`,
`libstdc++`, no direct libgfortran). The extension grew 3,238,888 → 3,267,560
bytes (the battery and the ATD machine). `tools/check-wheel-provider.py
SCRATCH/openblas`: the JSON is **byte-identical to the `69f83be` lane except
the `commit` field** (`69f83bed…` → `ec3f3a64…`): `blas_integer_bits` 32,
external linkage, `OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING
SkylakeX SINGLE_THREADED`, library sha256 `84de4eab…420ae3` and source archive
`cd7e1298…7dfed` unchanged. The package version stays `0.1.0` (like every
prior sync this commit bumps no package version); CI needs no core-ref edit —
both workflows read the revision from `core.lock.json` at run time.

**Installed-wheel suite: movement exactly equal to the TD adoption.** 133
passed, 748 subtests passed, 0 failed, none skipped in 91.63s, repeated in
87.78s (`LD_LIBRARY_PATH=SCRATCH/openblas/lib`; fresh venv; loadavg-bracketed
6.17 → 6.50 → 4.67 against the live sibling ASan lane) versus the `69f83be`
baseline 132/748. The 18-file collection and every per-file pass count are
identical to the `69f83be` ledger except `test_request_validation.py`:
combined_seasonality 4, estimation 2, interrupt 1, java_free 1, numpy_interop
10, preparation 3, provider_import_order 1, request_validation **54 → 55**,
seats 3, smoke 3, tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5,
tramo_transform 2, x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5,
x13_fixed 2. The single +1 is the adoption's new
`test_trading_days_flag_runs_the_atd_machine`; the TD subtests moved
one-for-one out of the three loops (fail-closed matrix 5 → 4 rows with two
positive subtests added, core-status loop 4 → 3, numpy-bool loop 4 → 3 with one
positive subtest added), so the SUBTEST total holds exactly at 748. The
sensitive files ran first: `test_seats.py`, `test_provider_import_order.py` and
`test_numpy_interop.py` gave 14 passed plus 79 subtests in 0.88s (the `69f83be`
record: 14 plus 79 in 1.07s). The NumPy-free run gave 112 passed, 21 skipped,
720 subtests passed, 0 failed in 83.23s — the same documented `HAS_NUMPY`
skips and the same single +1 attribution. Commit-by-commit attribution of the
movement: `c3706ea` 0 tests, `1e2e3c8` 0 tests (no binding surface, the
curated-dict probe above), `4b06d78` 0 tests (the byte-identity witness below),
`64c5804`/`2306b1e` 0 (docs), `ec3f3a6` +1 test and the three re-pinned loops.
Every pinned JVM-oracle corpus replay — the automatic, horizon, allocation,
fit, estimated-template and TRAMO/SEATS corpora — passed at its recorded
tolerances with zero band moves, so the 21-H-era JVM parity anchors hold
unchanged at the Python boundary.

**Byte-identity spot certification of the k = 0 carry (consumer side).** The
core accepted `4b06d78` by byte-identity of all outputs over the frozen 24-arm
panel; the witness here is the same claim through the Python boundary:
`SCRATCH/m19-pykalos/byte_identity_capture.py` runs the repo's OWN pinned
request grammar (`tests/test_x13_automatic.py::_run_case` for corpus cases
`ao_nodet`, `d2`, `mode_logadd`, plus a horizon-extended `forecast=2` variant;
`tests/test_estimation.py::request` for estimation-control cases `default_full`
and `default_missing`) and dumps every numeric leaf as exact binary64 hex.
Rebuilt in-lane — the `69f83be` witness wheel
`a47875e07324e5f4e236ef08ca713894c690026752eb29fc6aa6479ed882e58d` (built from
a clean copy of the `f4f4a01` tree, provenance-probed at `69f83bed…` through
`core_version()`) versus the `ec3f3a6` wheel above, provider and vendored
corpora byte-identical (`diff -r`) — the two captures are IDENTICAL: 174 KB of
hex across the six fits, sha256
`15ba332770df2bd25de7d380528f29e826eca155f4917040b8ec5937f77327aa` on both
sides (the only differing bytes anywhere are the capture's own
`pykalos_file` provenance line). The k = 0 restructure and the 21-I landing
carries move ZERO bits on every pre-existing route. Disclosures: the sibling
kalos ASan test ran concurrently all lane (ps-checked, loadavg-bracketed, nice
10 at -j4); the Papierkorb'd m13/m12 lane scripts were no longer on disk when
this lane opened, so the recipe was reconstructed from the M13 entry above;
the `x13_mstats` battery entry is compiled and archived but not linked into
the extension (unreferenced archive member) — flipping it to a Python surface
is a future binding decision, not this re-pin's scope. Final
`tools/sync-core.py --verify`: PASS at `ec3f3a6`, 224 + 116 files.

## M15: pin advanced to f038e0e — 21-I stage 2 Easter battery, with the easter contract adopted at the refusal gate — all pre-existing routes certified byte-identical — 2026-11-28

Pin `ec3f3a6…` → **`f038e0e5d2307fa0b9182bc634c1e46c7f3ad5b3`** (one core
commit: 21-I stage 2 — the EasterDetectionModule battery wired into the
automatic driver, replayed bit-for-bit against the frozen JVM Easter battery;
upstream `tests/test_x13_automatic.cpp:639-677` narrows the t01 deferred loop
from {calendar, easter, user} to {calendar, user} and pins the easter flag as
passing the gate exactly like the stage-1 TD flag: full span runs the battery,
partial span answers through the span gate). Carried core diff at lane start:
`x13_automatic.{cpp,hpp}` + `CMakeLists.txt` + t01 + the JVM easter evidence
— no diffuse-path changes.

**Attribution matrix (fixed BEFORE the lane, per the maintainer ruling of
2026-11-28 — this slice is re-vendor + contract adoption only: no wrapper or
template admission, no new feature mirrors, no td_clustering surface).**
(a) suite movement = exactly the easter contract adoption, mirroring upstream
t01 verbatim (pattern precedents: pykalos `ebaf983` TD adoption, rkalos
`7371ec9`); (b) zero numeric movement expected — the EAS battery is
unreachable through the curated result dict without template admission, and
every JVM-oracle replay must hold at its recorded tolerances; (c) vendor blob
movement = the upstream stage-2 diff only, every changed blob cmp-verified
byte-identical upstream. All three claims HOLD, each witnessed below.

**Manifest and vendor churn `ec3f3a6…` → `f038e0e…`: three upstream blobs,
zero additions, zero removals.** The upstream manifest is unchanged in all
three sections (core 223, fixtures 112, evidence 624); the stage-2 evidence
growth lives entirely in `native/calendar-detection/` — outside the pykalos
evidence allowlist — so `vendor/kalos-evidence` stays at **116 files** with
the allowlist untouched (`git status` shows no evidence-tree entries).
`tools/sync-core.py --core ../kalos --revision f038e0e --kind python`
rewrote exactly `core.lock.json` (commit + four digests), the regenerated
`include/kalos/revision.hpp`, and the three upstream blobs —
`CMakeLists.txt` (+8, the battery registration), `include/kalos/x13_automatic.hpp`
(+62: the `easter_durations{1, 8, 15}`/`easter_estimation_eps` request fields
and the `AutoEasRecord`, upstream `x13_automatic.hpp:140`-region) and
`src/x13_automatic.cpp` (+265, the battery wiring) — every one
**byte-identical to its upstream blob at `f038e0e`** (verified with `cmp`
against `git show f038e0e:…`). `--verify` PASS on both sides: **224** source
+ 116 evidence at `ec3f3a6` before the export, **224** source + 116 evidence
at `f038e0e` after (`Verified f038e0e5…: 224 files in vendor/kalos, 116
files in vendor/kalos-evidence`).

**Easter contract adoption (authorized, slice-scoped).** Live-site inventory
from `grep easter` over the non-vendor tree, edited exactly where easter
deferral was asserted: the capabilities tuple `bindings/module.cpp:793`
(now `('calendar', 'user_variables')`) with its comment at :787-792, the raw
entry docstring `bindings/module.cpp:869-873`, the Python docstring
`src/pykalos/__init__.py:328`-region and the flag policy prose
`src/pykalos/_validation.py:15-19` ("three 21-I deferred detections" → "two
… plus use_easter_detection, which since core f038e0e runs the
EasterDetectionModule battery; all four validate identically"). In
`tests/test_request_validation.py` the core-status loop (:464) and the
numpy-bool loop (:154) drop the easter row and gain the positive easter
subtest in the numpy loop, and a new
`test_easter_flag_runs_the_battery` (:481) mirrors the stage-1 TD test —
full-span easter answers `available`, partial-span easter answers through the
span gate. In `tests/test_x13_automatic.py` the fail-closed matrix gains two
positive easter subtests (:238-247) alongside the TD pins and its comment is
updated. The calendar and user refusal pins stay VERBATIM (they already read
`{calendar, user}` after stage 1); the deferred-gate refusal STRING is
unchanged in the core (`defers calendar/easter/TD/user detection (21-I)`) and
every pin of it stays verbatim; flag TYPE validation is untouched (all four
flags still refuse text and numbers before the core call, `FLAGS` at
`tests/test_request_validation.py:134` unchanged); no easter option
(`easter_durations`, `easter_estimation_eps`) is promoted through the Python
boundary — the battery runs at core defaults, the same shape as the stage-1
TD adoption.

**Fresh wheel and provider.** Wheel built with the retained recipe (`env -u
LD_LIBRARY_PATH`, `CMAKE_ARGS="-DOpenBLAS_ROOT=tmp_opencode/openblas
-DCMAKE_VERBOSE_MAKEFILE=ON"`, `CMAKE_BUILD_PARALLEL_LEVEL=4`, `nice -n 10`,
loadavg-bracketed 2.94 → 8.39): `pykalos-0.1.0-cp312-cp312-linux_x86_64.whl`,
sha256 `67c89458b1ac5ce31371d3480bb6122bf97cb3e2d597e44e78b1def337133599`.
Zero compiler warnings (`warning:` count 0), `KALOS_WITH_SLICOT=ON` line
present, all **8** vendored Fortran compiles carry `-ffp-contract=off`
(also set as a PUBLIC target property at `vendor/kalos/CMakeLists.txt:145`,
so it never hinged on the log verbosity), 120/120 targets — same target count
as the `ec3f3a6` era (stage 2 adds no core TU). `.so` audit: the eight SLICOT
closure symbols are `T`-defined, the undefined Fortran-named set is
**byte-identical to the frozen 21-symbol list** (empty diff against the
`69f83be`-era `undef-fortran.txt`, empty set difference against the pinned
provider's exports), `DT_NEEDED` unchanged. The extension grew 3,267,560 →
3,279,880 bytes (the battery). Provider JSON through the installed wheel:
**byte-identical to the `ebaf983`-era payload except the `commit` field**
(`ec3f3a64…` → `f038e0e5…`); `blas_integer_bits` 32, external linkage,
`OpenBLAS 0.3.34 DYNAMIC_ARCH NO_AFFINITY USE_LOCKING SkylakeX
SINGLE_THREADED`, library sha256 `84de4eab…420ae3` and source archive
`cd7e1298…7dfed` unchanged; `tools/check-wheel-provider.py` PASS against the
new lock. Venvs reused read-mostly from the M19 stack (CPython 3.12.3, pytest
9.2.0, pytest-subtests; numpy 2.5.5 in the first only), wheel installed with
`--force-reinstall --no-deps`. Live probes on the installed wheel:
`core_version()` = `f038e0e5d2307fa0b9182bc634c1e46c7f3ad5b3`;
`capabilities().automatic.deferred = ('calendar', 'user_variables')` exactly;
calendar and user refusals verbatim; a direct programmatic
`use_easter_detection=True` request on the quick case answers
**`available`** with an `eas` decision record on the chain (upstream stage-2
behavior at the core gate), the partial-span easter request answers
`unsupported:x13 automatic fit spans the full series only`, and the curated
result dict keys are UNCHANGED (no `eas` or easter-option key leaks —
matrix claim (b) at the surface level).

**Installed-wheel suite: movement exactly equal to the easter adoption.**
numpy venv: **134 passed, 749 subtests passed**, 0 failed, none skipped in
98.38s, repeated 134/749 in 93.63s (`LD_LIBRARY_PATH=SCRATCH/openblas/lib`,
loadavg-bracketed 8.04 → 7.37 → 4.96 → 4.96 → 4.40 → 3.48 across the four
runs) versus the `ec3f3a6` baseline 133/748. NumPy-free run: **113 passed, 21
skipped, 721 subtests passed**, 0 failed in 83.34s, repeated 113/21/721 in
84.87s — versus the baseline 112/21/720; the documented 21 `HAS_NUMPY` skips
are unchanged. The 18-file collection matches the M14 table exactly except
`test_request_validation.py` **55 → 56**: combined_seasonality 4, estimation
2, interrupt 1, java_free 1, numpy_interop 10, preparation 3,
provider_import_order 1, request_validation 56, seats 3, smoke 3,
tramo_automatic 14, tramo_calendar 4, tramoseats_fit 5, tramo_transform 2,
x13_automatic 15, x13_automatic_horizon 3, x13_estimated 5, x13_fixed 2.
Subtest attribution: matrix +2 positive easter subtests, core-status loop
3 → 2, numpy-bool loop 3 → 2 with the positive easter subtest added (net 0),
new test +1 — numpy net **+1 subtest, +1 test**; the numpy-free run carries
the same +1/+1 (the numpy-bool test is skipped there). Nothing else moved.
The sensitive files ran first: `test_seats.py`,
`test_provider_import_order.py` and `test_numpy_interop.py` gave 14 passed
plus 79 subtests in 0.98s (the `ec3f3a6` record: 14 plus 79 in 1.07s). Every
pinned JVM-oracle corpus replay — automatic, horizon, allocation, fit,
estimated-template and TRAMO/SEATS — passed at its recorded tolerances with
zero band moves (matrix claim (b) at the oracle level).

**Byte-identity spot certification of the stage-2 carry (consumer side).**
The frozen m19 capture driver (`SCRATCH/m19-pykalos/byte_identity_capture.py`,
read-only reuse: corpus cases `ao_nodet`, `d2`, `mode_logadd` plus the
`forecast=2` variant, estimation cases `default_full` and
`default_missing`; every numeric leaf as exact binary64 hex) rerun on the new
wheel produced 174,468 bytes **byte-identical to the frozen
`capture-new.json`** of the `ec3f3a6` witness (raw `diff` rc=0 — same venv,
so not even the provenance line moved); the filtered witness hash
(`grep -v pykalos_file | sha256sum`) is
`15ba332770df2bd25de7d380528f29e826eca155f4917040b8ec5937f77327aa` — the same
value as the `69f83be`/`ec3f3a6` pair. The Easter battery landing moves ZERO
bits on every pre-existing route (matrix claim (c)'s numeric counterpart).

**Disclosures.** (1) The sibling rkalos 9037 lane was ps-checked at every
heavy phase: no concurrent kalos/rkalos build or test processes were present
during this lane; all heavy phases ran `nice -n 10` at `-j4` with the
loadavg brackets above. (2) The m13-era lane scripts are still gone; the
recipe was reconstructed from the M14 ledger entry as before. One first build
attempt passed `CMAKE_VERBOSE_MAKEFILE=ON` as a stray environment variable
instead of inside `CMAKE_ARGS` (yielding a non-verbose log); it was discarded
and the lane's wheel is the correctly-quoted rebuild, whose log matches the
M14 audit shape (172 lines, 0 warnings, the 8 flagged Fortran compiles).
(3) At lane open the working tree's `ebaf983` was 1 commit ahead of
`origin/main` (`f4f4a01`), i.e. the prior lane's commit was NOT actually
pushed; this lane pushed nothing, per its orders. (4) The venvs and the
capture driver are reused from `SCRATCH/m19-pykalos` (wheel installs with
`--force-reinstall --no-deps` only; the driver ran read-only with output into
`SCRATCH/m21-pykalos`). (5) No `td_*` or easter option is exposed at the
Python boundary; wrapper/template admission of the easter template and the
td_clustering surface are later slices of the 21-I staged ruling. Final
`tools/sync-core.py --verify`: PASS at `f038e0e`, 224 + 116 files.

## M16: `td_clustering` promoted at the automatic-fit boundary — 21-I stage 3 slice 2 (option C) — 2026-11-28

**Scope and ruling (verbatim anchor).** Maintainer ruling of 2026-11-28 —
user "(c)" — admits BOTH pinned automatic templates `rsa4`/`rsa5c`, per
`kalos/docs/item21-stage3-admission-package-2026-11-28.md` option (C). The
package's §2 proves the delta rsa4→rsa5c is ONLY `TD2→TD7`, and §7(C)/§8.3
amend the envelope to promote exactly `td_clustering` (and only it) from a
pinned default to request data, because rsa5c's td7 shape is otherwise
inexpressible at the boundary — the package recorded the live gap as
`x13_automatic(..., td_clustering=8)` → *"TypeError: unexpected x13_automatic
specification keys: td_clustering"*. This lane is **slice 2** of that ruling:
it exposes the `td_clustering` pass-through and nothing else. **Wrapper/template
admission (the rsa4/rsa5c decode tables, the refusal-table polarity flip, the
M4-gap admission oracles and the §4 borderline-AO disclosure) is slice 3 — no
template is admitted here and no `rsa4`/`rsa5c` name is un-refused.** The core
is NOT re-vendored: HEAD stays `5395439` (vendored core `f038e0e`), `core.lock.json`,
`vendor/kalos`, `vendor/kalos-evidence`, the toolchain and every fixture are
untouched (the two prior unpushed commits `ebaf983`/`5395439` are built on,
not edited).

**What moved (pykalos-owned only, five files).** `bindings/module.cpp`:
`td_clustering` added to `kOptionalRequestKeys`, a new `req_opt_int` helper
(absent/None → header default; bool/float refused with no truncation; range is
the core's, not the parser's), and `build_request` forwarding
`r.td_clustering = req_opt_int(d, "td_clustering", 0)` next to the four
detection flags; the capabilities comment (`automatic["deferred"]` block) and the
raw-entry `x13_automatic_fit` docstring honestly restated (they had asserted
"no td_* options are promoted"). `src/pykalos/__init__.py`: `x13_automatic`
gains a keyword-only `td_clustering=0` (`_TD_CLUSTERING_DEFAULT`), an
integer-slot `_request_int` validation and a fail-closed membership check
against `_TD_CLUSTERING_ORDINALS = tuple(range(9))` (the exact
`ValueError` voice of the unknown-mode/policy/seasonal names), and the value is
sent in the request dict; the fail-closed paragraph and the boundary-input
table of the docstring are synced. `src/pykalos/_validation.py`: the integer-slot
prose list gains `td_clustering`. No core, vendor, lock, evidence or test
fixture outside the two files below.

**Accepted set = exactly the core-honored ordinals (live, both directions).**
Chosen from probes THROUGH the built extension (`SCRATCH/m22-pykalos-env/
probe_td_clustering.py`, `probe-td.out`), not from reading the header. Through
the RAW entry (which forwards the ordinal to the core's own gate at
`vendor/kalos/src/x13_automatic.cpp:2780`):
`td_clustering ∈ {0,1,2,3,4,5,6,7,8}` with `automatic_trading_days=True` answer
`status='available'`; `-1` and `9` raise the core's own
`ValueError: x13 automatic fit td machine requests an unsupported
clustering/eps` — the throw on 9/-1 and silence on 8 is itself the proof the
value reaches `r.td_clustering` (a dropped value would leave the header 0 and
never fire the guard). Through the PRODUCT entry: 0..8 → `available` each with
an ATD record on the chain (`stage` prefix `atd`); `-1`/`9` → the wrapper's
fail-closed `ValueError` BEFORE the core; `7.0`/`True`/`"7"`/`None` → the
integer-slot `TypeError`. So the wrapper's accepted set is exactly the core's
`[0,8]`, the product layer fails closed outside it, and the raw layer defers
the range to the core — the established two-layer split. The pass-through is
REAL, not inert: `default (td 0)` and `td_clustering=8` fits on the quick case
differ (canonically), so the ordinal actually drives the machine.

**Default-witness (byte-identity).** The omitted default rides to the raw entry
as `td_clustering=0` (mock introspection: the request dict's key is `0`); the
`automatic_trading_days=True` default fit is canonically identical to an
explicit `td_clustering=0` fit AND to a repeat (determinism twin) — the earlier
`False` was only `NaN != NaN` in a raw dict compare, not a behavioural diff.
Decisively, the frozen m19 capture driver (`SCRATCH/m19-pykalos/
byte_identity_capture.py`, read-only reuse: corpus `ao_nodet`/`d2`/`mode_logadd`
+ `forecast=2`, estimation `default_full`/`default_missing`, every numeric leaf
as exact binary64 hex) run on the candidate wheel reproduces the filtered hash
`15ba332770df2bd25de7d380528f29e826eca155f4917040b8ec5937f77327aa` — identical
to the `69f83be`/`ec3f3a6`/`f038e0e` witnesses — and `diff` of the raw captures
against this lane's own baseline capture returned **rc=0** (same venv, so not
even the provenance line moved). The default request path moves ZERO bits; the
core is untouched.

**Fresh venvs, provider and builds (baseline FIRST, then candidate).** Fresh
isolated venvs `SCRATCH/m22-pykalos-env/venv` (CPython 3.12.3, numpy 2.5.5,
pytest 9.2.0, pytest-subtests 0.15.0) and `venv-nonumpy` (no numpy) — created
here rather than reused, so the read-only m19/m21 stack was NOT modified. Wheels
per the retained recipe (`env -u LD_LIBRARY_PATH`,
`CMAKE_ARGS="-DOpenBLAS_ROOT=…/tmp_opencode/openblas -DCMAKE_VERBOSE_MAKEFILE=ON"`,
`CMAKE_BUILD_PARALLEL_LEVEL=4`, `nice -n 10`, loadavg-bracketed): **baseline**
(built from the pristine HEAD `5395439` tree) `pykalos-…whl` sha256
`c50a1a76e27e711159f3b04d6932a7a30e39c7262c8760fd45a355afaebb250b`;
**candidate** sha256 `6f4704ff5a9f0473cc411efc6eb8a40c3a940d175b7e1a4ea72ff207e53abe30`.
Both: zero compiler warnings, `KALOS_WITH_SLICOT=ON`, 120/120 targets — the
candidate adds NO core TU (a binding-only recompile, `module.cpp` among the 117
`-ffp-contract=off` translation units). Provenance through the candidate wheel:
`core_version() = f038e0e5d2307fa0b9182bc634c1e46c7f3ad5b3`,
`capabilities().automatic.deferred = ('calendar', 'user_variables')` unchanged,
`__version__ = 0.1.0`.

**Installed-wheel suite: movement exactly the two edited files (pre-registered
totals hit to the number).**

| venv    | baseline (HEAD 5395439) | candidate | pre-registered | delta |
|---------|-------------------------|-----------|----------------|-------|
| numpy   | 134 / 749 subtests      | **136 / 761** | 136 / 761    | +2 tests, +12 subtests |
| nonumpy | 113 / 21 skip / 721     | **114 / 22 / 733** | 114 / 22 / 733 | +1 passed, +1 skip, +12 subtests |

Candidate numpy run1 (98.94s) = run2 (97.93s) = **136 passed, 761 subtests** —
determinism double-run identical. Per-file: `test_x13_automatic.py`
15 tests / 13→15 subtests (the fail-closed matrix gains the two positive
`td_clustering` 7 and 8 rows, each `available` + ATD chain record — A);
`test_request_validation.py` 56→58 tests / 49→59 subtests (the new always-run
`test_td_clustering_passes_through_to_the_atd_machine` +1 test +10 subtests, and
the numpy-guarded `test_td_clustering_numpy_integer_slot` +1 test 0 subtests,
skipped in the nonumpy venv — B/C). All other 16 files match the M15 collection
table exactly; the sensitive trio (`test_seats.py`,
`test_provider_import_order.py`, `test_numpy_interop.py`) gave 14 passed + 79
subtests in 0.94s, unchanged. The calendar/user/easter refusal rows stayed
VERBATIM (a `git diff` over the tests touches no `calendar`/`user_variables`/
`easter`/`deferred` line) and passed.

**Version decision.** The pykalos package version stays **`0.1.0`** — every
commit since the initial repository split (`09858c8`) has kept `0.1.0`; pykalos
does not encode releases in its version (the real pin is `core.lock.json`,
which CI reads at run time), and the M4 precedent landed the entire
`x13_automatic` surface at `0.1.0`. A binding-surface keyword with the core
pin unchanged bumps nothing. `pyproject.toml` and `CHANGELOG.md` are untouched
(the `Unreleased` section already tracks the current wheel).

**Slice-3 pointer.** This pass-through is the pykalos prerequisite the slice-3
rsa5c decode table consumes: with `td_clustering` admitted at the boundary, the
td7 shape is now expressible, so wrapper admission can map rsa5c → `td7`
(ordinal 8) and rsa4 → `td2` (ordinal 0) — the wrapper tables, refusal-table
polarity flip and M4-gap admission oracles, plus the td7 margin-floor
qualification corpus the package §8.3 asks to ratify, all land in slice 3.
No `td_estimation_eps` or `easter_*` option is promoted; `deferred` remains
`('calendar', 'user_variables')`.

**Disclosures.** (1) The sibling rkalos slice-2 lane (`SCRATCH/m22-rkalos-env`,
`R CMD INSTALL` of `rkalos 0.1.0.9038`) was ps-checked at every heavy phase and
was live for parts of the candidate build/suite; all heavy phases ran `nice -n
10` at `-j4` with loadavg brackets ~3–8 on 8 cores. (2) venvs created fresh in
this lane; the m19 capture driver ran read-only with output into
`SCRATCH/m22-pykalos-env`, and wheels installed with `--force-reinstall
--no-deps` only into the fresh venvs (m19/m21 untouched). (3) No push: the
branch remains ahead of `origin/main` by the two prior unpushed commits plus
this one; no checkout/reset/clean; `rm -rf` not used.

