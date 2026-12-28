import unittest

from compare import check, cross_provider_comparison, pick, seats_fields


class ProviderComparisons(unittest.TestCase):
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
