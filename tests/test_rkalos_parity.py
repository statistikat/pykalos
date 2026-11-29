"""Reference values from rkalos 0.1.0.9051 at the shared Kalos pin."""
import math
import unittest

import pykalos as kalos
from test_seats import EVIDENCE


class PublicWorkflows(unittest.TestCase):
    def test_missing_data_likelihood_optimization_and_prediction(self):
        values = [20 + (i % 7) * (i % 5) + i / 4 for i in range(1, 73)]
        values[10] = None
        options = dict(d=1, transformation="log", start=(2000, 1))
        likelihood = kalos.fixed_likelihood(values, ma=[-.35], **options)
        self.assertAlmostEqual(likelihood["adjusted_fixed"], -313.9558880948656)
        self.assertAlmostEqual(likelihood["adjusted_profiled"], -241.2083391384137)
        objective = kalos.arma_objective_setup(values, ma=[None], forecast_horizon=3, **options)
        fit = kalos.arma_optimize(objective)
        coordinates = fit["coordinates"]
        self.assertAlmostEqual(coordinates[0], 1.247503973897827, places=5)
        self.assertAlmostEqual(kalos.arma_objective(objective, coordinates)["value"], 233.2981568391739)
        gaps = kalos.interpolation_information(objective, coordinates)
        self.assertEqual(gaps["rows"], [10])
        self.assertGreater(gaps["original"][10], 0)
        future = kalos.arma_forecasts(objective, coordinates)["original_moments"]
        for median in future["medians"]:
            self.assertAlmostEqual(median, 42.25411195067538, places=5)
        for error, reference in zip(future["standard_errors"], [8.4853303017, 8.5890363749, 8.6917692114], strict=True):
            self.assertAlmostEqual(error, reference, places=5)

    def test_delta_uncertainty_and_missing_observation_alignment(self):
        _, *lines = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        data = list(map(float, lines))
        data[10] = data[59] = None
        obj = kalos.arma_objective_setup(data, start=(1949, 1), transformation="log", d=1,
                                         include_drift=True, ma=[None], forecast_horizon=4, backcast_horizon=2)
        self.assertTrue(math.isnan(obj["log_jacobian_terms"][10]))
        self.assertEqual(obj["adjustment_terms"][10], 0)
        self.assertAlmostEqual(obj["log_jacobian_terms"][0], -math.log(data[0]))
        z = kalos.arma_optimize(obj)["coordinates"]
        res = kalos.arma_residuals(obj, z)
        self.assertEqual(len(res["complete"]["unit_residuals"]), len(data))
        self.assertTrue(math.isnan(res["complete"]["unit_residuals"][0]))
        self.assertTrue(math.isnan(res["observed"]["unit_innovations"][10]))
        for operation, reference in ((kalos.arma_forecasts, .0279444670468172),
                                     (kalos.interpolation_information, .00379485902734454)):
            with self.subTest(operation=operation.__name__):
                delta = operation(obj, z, method="delta_profile_ml")
                self.assertAlmostEqual(delta["covariance"][0][0], reference, places=9)
                self.assertAlmostEqual(delta["standard_errors"][0], math.sqrt(reference), places=9)
                conditional = operation(obj, z)
                self.assertEqual(delta["conditional_covariance"], conditional["covariance"])
                self.assertGreater(delta["arma_increment"][0][0], 0)

    def test_calendar_templates(self):
        first, *data = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        year, month = map(int, first.split(","))
        for template, sa, se, lb in (
            ("RSA2", 122.65929818443, 13.584381628635, 31.389497658139),
            ("RSA4", 122.67133296573, 13.415109017506, 30.957018354318),
            ("RSA5", 123.82259663831, 16.748009108942, 23.861669202378),
        ):
            with self.subTest(template=template):
                fit = kalos.native_tramoseats_fit(list(map(float, data)), template=template,
                    start_year=year, start_month=month, forecast=4)
                self.assertEqual(len(fit["finalSA"]), len(data))
                self.assertAlmostEqual(fit["finalSA"][0], sa, places=6)
                self.assertAlmostEqual(fit["series_forecast_stdev"][0], se, places=6)
                self.assertAlmostEqual(fit["residuals"]["lb"]["value"], lb, places=5)
                self.assertIn("td.ftest.sa", fit["diagnostics"])

    def test_quarterly_stock_presets(self):
        _, *data = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        months = list(map(float, data))
        series = [sum(months[i:i+3]) for i in range(0, len(months), 3)]
        for solver, presets, sa, se in (
            (kalos.x13_estimated, ("RSA0",), 374.72884253682, 38.33667977384),
            (kalos.x13_estimated, ("RSA1", "RSA2c"), 371.74717928168, 51.08709773357),
            (kalos.tramoseats_fit, ("RSA0",), 373.59376001760, 39.20037822668),
            (kalos.tramoseats_fit, ("RSA1", "RSA2"), 372.63926755997, 52.40989484506),
            (kalos.tramoseats_fit, ("RSA3", "RSA4", "RSA5", "RSAfull"), 372.42004638562, 49.31674150783),
        ):
            for preset in presets:
                with self.subTest(method=solver.__name__, template=preset):
                    options = {"forecast": 4} if solver is kalos.tramoseats_fit else {}
                    fit = solver(series, template=preset, start_year=1949, start_month=1, frequency=4, **options)
                    self.assertEqual(len(fit["finalSA"]), len(series))
                    self.assertEqual(len(fit["series_forecast_stdev"]), 4)
                    self.assertEqual(fit["residuals"]["lb"]["lags"], 16)
                    self.assertAlmostEqual(fit["finalSA"][0], sa, places=6)
                    self.assertAlmostEqual(fit["series_forecast_stdev"][0], se, places=6)

    def test_quarterly_filters_and_selection(self):
        data = [20 + (i % 7) * (i % 5) + i / 4 for i in range(1, 145)]
        fit = kalos.x13_automatic(data, frequency=4)
        self.assertEqual(fit["status"], "available")
        self.assertEqual(len(fit["selection"]["d"]["tables"]["D11"]["values"]), len(data))
        plan = kalos.x11_seasonal_plan(4, "msr", "d_final")
        selected = kalos.x11_msr_select(data, frequency=4)
        resolved = kalos.x11_msr_resolve(plan, selected)
        self.assertEqual(resolved["status"], "available")
        result = kalos.x11_initial_additive(data, resolved, frequency=4)
        self.assertEqual(set(result["tables"]), {"B1", "B2", "B3", "B4a", "B4anorm", "B4d"})
        self.assertEqual(kalos.x11_filter_spec("trend", 4)["weights"], [.125, .25, .25, .25, .125])
