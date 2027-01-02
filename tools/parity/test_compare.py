import unittest

from compare import (check, cross_provider_comparison, paired_fields, pick, seats_fields,
                     variant_fields, verify_core_sources)


class ProviderComparisons(unittest.TestCase):
    def test_different_pins_require_matching_engine_and_installed_revisions(self):
        def lock(directory, revision, **extra):
            header = "include/kalos/revision.hpp"
            files = {header: revision, "src/engine.cpp": "same", **extra}
            return dict(commit=revision, generated_files=[header], repository="kalos",
                        source_manifest_sha256="manifest", version="1",
                        snapshots=[dict(directory=directory, files=files)])

        r = lock("src/kalos", "first")
        py = lock("vendor/kalos", "second", LICENSE="license")
        self.assertEqual(verify_core_sources(r, py, "first", "second"), 1)
        with self.assertRaisesRegex(ValueError, "installed core"):
            verify_core_sources(r, py, "other", "second")
        for change in ({"src/engine.cpp": "changed"}, {"src/extra.cpp": "new"}):
            changed = lock("vendor/kalos", "second", **change)
            with self.assertRaisesRegex(ValueError, "sources differ"):
                verify_core_sources(r, changed, "first", "second")

    def test_exact_mode_rejects_one_ulp_and_wrong_mask_types(self):
        a = {"score": [1.0], "covariance": [[0.5]]}
        b = {"score": [1.0000000000000002], "covariance": [[0.5]]}
        self.assertEqual(check(a, b, "arma"), 2)
        with self.assertRaisesRegex(ValueError, "arma.score"):
            check(a, b, "arma", exact=True, cross_provider=True)
        with self.assertRaisesRegex(ValueError, "missing"):
            check([False], [0], "missing", exact=True)
        with self.assertRaisesRegex(ValueError, "initial_coordinates"):
            check([-0.0], [0.0], "initial_coordinates", exact=True)

    def test_exact_mode_checks_nested_masks_before_applying_them(self):
        reference = {"B1": [2.0, None]}
        table = {"values": [2.0, 99.0], "missing": [False, True]}
        self.assertEqual(check(reference, {"B1": table}, "tables", exact=True), 2)
        for i, bad in ((0, 0), (1, 1), (0, None), (1, "true")):
            mask = table["missing"].copy()
            mask[i] = bad
            altered = {"B1": dict(table, missing=mask)}
            with self.subTest(bad=bad), self.assertRaisesRegex(
                    ValueError, rf"tables\.B1\.missing\[{i}\]"):
                check(reference, altered, "tables", exact=True, cross_provider=True)
            with self.assertRaisesRegex(ValueError, rf"transformed\.missing\[{i}\]"):
                check(reference["B1"], pick(altered["B1"], "@transformed"), "transformed", exact=True)

    def test_exact_mode_compares_mask_positions_even_with_nan_placeholders(self):
        for missing in (None, "NA", "NaN"):
            table = {"values": [float("nan")], "missing": [True]}
            with self.subTest(missing=missing):
                self.assertEqual(check([missing], table, "tables", exact=True), 1)
                self.assertEqual(check(missing, table, "scalar", exact=True), 1)
                table["missing"][0] = False
                with self.assertRaisesRegex(ValueError, r"tables\.missing\[0\]"):
                    check([missing], table, "tables", exact=True)
        with self.assertRaisesRegex(ValueError, r"tables\.missing\[0\]"):
            check([2.0], {"values": [2.0], "missing": [True]}, "tables", exact=True)

    def test_legacy_arma_requires_an_old_reference(self):
        old = {"native_tramo_preprocess": {"likelihood": {"ssq": 2}}}
        for current in ({"seasonal_spectral_peaks": None}, {"fitted_arma_information": {}},
                        {"native_tramo_preprocess": {"likelihood": {"arma": {}}}}):
            with self.assertRaisesRegex(ValueError, "predating fitted"):
                paired_fields(current, archived=True)
        self.assertNotIn("fitted_arma_information", paired_fields(old, archived=True))
        manifest = paired_fields(old, archived=False)
        self.assertIn("fitted_arma_information", manifest)
        self.assertIn("seasonal_spectral_peaks", manifest)
        self.assertIn("regression_covariance", manifest["native_tramoseats_fit"])
        self.assertIn("likelihood", manifest["native_x13_fit_automatic"])

    def test_quarterly_tramo_compares_dates_diagnostics_and_selected_calendar(self):
        manifest = paired_fields({}, archived=False)
        cases = ("tramo_minimum_TR1", "tramo_outlier_TR3", "tramo_gaps_TRfull")
        extra = variant_fields(manifest, cases, archived=False)
        for case in cases:
            fields = extra[case].split()
            for field in ("residuals.start_year", "residuals.start_month", "residuals.tsres",
                          "residuals.lb.lags", "residuals.lb.pvalue", "residuals.doornikhansen.pvalue",
                          "model.outliers=@outliers", "model.orders=@model_orders", "likelihood"):
                self.assertIn(field, fields)
            self.assertEqual("model.calendar=@calendar" in fields, case.endswith("TRfull"))

    def test_seats_diagnostics_are_required_except_for_archives(self):
        old = {"diagnostics": {"combined_seasonality": {}}}
        current = {"diagnostics": {"seats_wk": {"cross_correlation": {"p_value": 0.1}}}}
        field = seats_fields(old, archived=False).strip()
        with self.assertRaises(KeyError):
            pick(old, field)
        self.assertEqual(seats_fields(old, archived=True), "")
        with self.assertRaises(ValueError):
            seats_fields(current, archived=True)
        with self.assertRaisesRegex(ValueError, "cross_correlation.p_value"):
            check(pick(current, field), {"cross_correlation": {"p_value": 0.100000003}},
                  f"seats_RSA3.{field}", cross_provider=True)

    def test_seats_effective_models_required_for_all_current_routes(self):
        routes = ("seats_extract_wk", "seats_from_tramo", "native_tramoseats_fit")
        variants = ("seats_RSA0", "seats_RSA5", "seats_kalman", "seats_gaps")
        for archived in (False, True):
            manifest = paired_fields({}, archived=archived)
            combined = manifest | variant_fields(manifest, variants, archived=archived)
            for case in routes + variants:
                for field in ("parameters_cut_off", "model_approximated", "noisy_model_used",
                              "model_changed", "effective_model"):
                    self.assertEqual(field in combined[case].split(), not archived, (case, field))

    def test_trading_day_records_are_required_on_both_components(self):
        manifest = paired_fields({}, archived=False)
        variants = ("seats_RSA3", "x13_RSA2c", "automatic_quarterly", "fixed_quarterly")
        extra = variant_fields(manifest, variants, archived=False)
        for route in ("native_x13_fit", "native_x13_estimated_fit", "native_x13_fit_automatic",
                      "native_tramoseats_fit", *variants):
            for component in ("sa", "i"):
                name = "td.ftest." + component
                field = "diagnostics." + name
                self.assertIn(field, (manifest | extra)[route].split())
                with self.assertRaises(KeyError):
                    pick({"diagnostics": {}}, field)
                record = {"value": 1.5, "pvalue": 0.2}
                selected = pick({"diagnostics": {name: record}}, field)
                with self.assertRaisesRegex(ValueError, "pvalue"):
                    check(selected, dict(record, pvalue=0.201), route + "." + field, cross_provider=True)

    def test_only_known_distinct_providers_enable_exception(self):
        openblas = {"provider": "OpenBLAS"}
        r = {"provider": "R-configured BLAS/LAPACK"}
        r_accelerate = {**r, "BLAS": "/System/Library/Frameworks/Accelerate.framework/Versions/A/libBLAS.dylib"}
        r_reference = {**r, "LAPACK": {"library": "/usr/lib/R/lib/libRlapack.so"}}
        r_openblas = {**r, "BLAS": "/usr/lib/libopenblas.so", "LAPACK": {"library": "/usr/lib/libopenblas.so"}}
        self.assertTrue(cross_provider_comparison(r_accelerate, openblas))
        self.assertTrue(cross_provider_comparison(r_reference, openblas))
        self.assertFalse(cross_provider_comparison(r_openblas, openblas))
        self.assertFalse(cross_provider_comparison(r, openblas))
        self.assertFalse(cross_provider_comparison(r_accelerate, r_reference))
        self.assertFalse(cross_provider_comparison(openblas, openblas))
        self.assertFalse(cross_provider_comparison({}, openblas))

    def test_derivative_and_uncertainty_bounds_are_provider_specific(self):
        cases = (
            ("arma_optimize.gradient[0]", 0.0, 3e-9, 6e-9),
            ("arma_information.gradient[0]", 0.0, 4e-10, 6e-10),
            ("arma_information.hessian[0][0]", 100.0, 100.000003, 100.000006),
            ("forecasts_delta.original_moments.covariance[0][0]", 0.01, 0.0100000004, 0.0100000006),
        )
        for path, left, within_bound, outside_bound in cases:
            with self.subTest(path=path):
                self.assertEqual(check(left, within_bound, path, cross_provider=True), 1)
                with self.assertRaises(ValueError):
                    check(left, within_bound, path)
                with self.assertRaises(ValueError):
                    check(left, outside_bound, path, cross_provider=True)

    def test_trace_counts_and_other_fields_stay_strict(self):
        for column in (3, 4, 8):
            self.assertEqual(check(0.0, 3e-9, f"arma_optimize.trace[0][{column}]", cross_provider=True), 1)
        for path in ("arma_optimize.trace[0][0]", "arma_optimize.trace[0][1]", "arma_optimize.trace[0][5]",
                     "forecasts_delta.points_transformed.forecast[0]", "native_x13_fit.finalSA[0]",
                     "forecasts_delta.conditional_covariance[0][0]", "arma_information.coefficients[0]"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                check(0.0, 3e-9, path, cross_provider=True)
        with self.assertRaises(ValueError):
            check("available", "unavailable", "arma_information.status", cross_provider=True)
        with self.assertRaises(ValueError):
            check([0.0, 1.0], [0.0], "info_df.gradient", cross_provider=True)


if __name__ == "__main__":
    unittest.main()
