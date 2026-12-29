"""Seasonal peaks and fitted ARMA inference against the rkalos reference."""
import math
import pickle
import unittest

import pykalos
from test_seats import EVIDENCE


class FittedDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, *values = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        cls.air = list(map(float, values))
        cls.quarterly = [sum(cls.air[i:i + 3]) for i in range(0, len(cls.air), 3)]

    def test_spectral_peaks_on_original_and_residual_scales(self):
        peaks = pykalos.seasonal_spectral_peaks
        fit = pykalos.x13_estimated(self.air, start_year=1949, start_month=1)
        self.assertEqual(peaks(fit["residuals"]["tsres"]), "At.At.--.--.--.--")
        self.assertEqual(peaks(self.air), "At.At.AT.AT.A-.--")
        self.assertEqual(peaks(self.air[:80]), "At.At.At.At.At.--")
        self.assertEqual(peaks(self.quarterly[:45], frequency=4), "at.-t")
        self.assertIsNone(peaks(self.air[:79]))
        self.assertIsNone(peaks(self.quarterly[:44], frequency=4))

    def test_spectral_peaks_validate_short_series_too(self):
        for series in ([1, math.nan], [math.inf], [[1]], [True], ["1"]):
            with self.subTest(series=series), self.assertRaises((ValueError, TypeError)):
                pykalos.seasonal_spectral_peaks(series)
        with self.assertRaisesRegex(ValueError, "frequency"):
            pykalos.seasonal_spectral_peaks(self.air, frequency=6)
        with self.assertRaisesRegex(TypeError, "frequency"):
            pykalos.seasonal_spectral_peaks(self.air, frequency=4.5)

    def test_x13_derivatives_after_serialization(self):
        # JDemetra+ 3.9.0 RSA0 reference, also used by rkalos.
        fit = pykalos.x13_estimated(self.air, start_year=1949, start_month=1)
        info = pykalos.fitted_arma_information(fit)
        self.assertEqual(pykalos.fitted_arma_information(pickle.loads(pickle.dumps(fit))), info)
        self.assertEqual(set(info), {"score", "covariance"})
        for actual, expected in zip(info["score"], (-0.00314800025035825, -0.0154272390541058), strict=True):
            self.assertAlmostEqual(actual, expected, delta=1e-6)
        expected = [[0.00803468735126424, -0.000948945496708313],
                    [-0.000948945496708313, 0.00696580456705531]]
        for row, reference in zip(info["covariance"], expected, strict=True):
            for value, target in zip(row, reference, strict=True):
                self.assertAlmostEqual(value, target, delta=1e-7)
        fit["likelihood"]["arma"]["response"][0] = math.nan
        with self.assertRaisesRegex(ValueError, "ARMA response"):
            pykalos.fitted_arma_information(fit)
        del fit["likelihood"]["arma"]
        self.assertIsNone(pykalos.fitted_arma_information(fit))

    def test_adjusted_response_and_automatic_model(self):
        fit = pykalos.x13_estimated(self.air, template="RSA2c", start_year=1949, start_month=1)
        arma = fit["likelihood"]["arma"]
        self.assertAlmostEqual(arma["response"][0], 0.0288399384719594)
        self.assertAlmostEqual(arma["level"][0], 4.706699914785726)
        self.assertAlmostEqual(fit["regression_covariance"][0][2], -1.29154636138179e-6, delta=1e-12)
        self.assertAlmostEqual(pykalos.fitted_arma_information(fit)["score"][1], 0.0096708681512787, delta=1e-6)
        auto = pykalos.x13_automatic(self.air, start_year=1949, forecast=4)
        self.assertAlmostEqual(pykalos.fitted_arma_information(auto)["score"][0], -0.00224840478141556, delta=1e-6)
        quarterly = pykalos.x13_estimated(self.quarterly, frequency=4, start_year=1949, start_month=1)
        self.assertAlmostEqual(pykalos.fitted_arma_information(quarterly)["score"][0], 0.002183084736962, delta=1e-6)

    def test_tramo_retains_last_estimation(self):
        for alias, template in (("rsa1", "TR1"), ("TR3", "TR3"), ("RSAFULL", "TRfull")):
            with self.subTest(template=template):
                fit = pykalos.native_tramo_preprocess(self.air, alias, start_year=1949, start_month=1)
                self.assertEqual(fit["template"], template)
                raw = fit["likelihood"]["arma"]
                info = pykalos.fitted_arma_information(fit)
                self.assertEqual(info["score"], raw["score"])
                self.assertEqual([x for row in info["covariance"] for x in row], raw["covariance"])
        fit = pykalos.tramoseats_fit(self.air, template="RSA4", start_year=1949)
        info = pykalos.fitted_arma_information(fit)
        self.assertAlmostEqual(info["covariance"][0][0], 0.00796593918643373, delta=1e-6)

    def test_unavailable_information(self):
        self.assertIsNone(pykalos.fitted_arma_information({}))
        for score, covariance in (([], []), ([1], []), ([math.inf], [1]), ([1], [math.nan])):
            fit = {"likelihood": {"arma": {"score": score, "covariance": covariance}}}
            self.assertIsNone(pykalos.fitted_arma_information(fit))
