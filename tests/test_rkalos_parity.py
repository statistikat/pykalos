"""Reference values from rkalos 0.1.0.9051 at the shared Kalos pin."""
import math
import unittest

import pykalos as kalos
from test_seats import EVIDENCE


class PublicWorkflows(unittest.TestCase):
    def test_inverse_log_uses_the_same_rounding_as_rkalos(self):
        # The second AirPassengers gap is one ULP off with the system exp.
        self.assertEqual(kalos._kalos._inverse_log([5.256736969668069]), [191.8544419496963])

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
                if operation is kalos.interpolation_information:
                    self.assertEqual(delta["points_original"], [delta["original"][i] for i in (10, 59)])
                    self.assertEqual(delta["points_original"], kalos._kalos._inverse_log(delta["points"]))

    def test_regression_and_arma_covariances(self):
        _, *values = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        air = list(map(float, values))
        pre = kalos.native_tramo_preprocess(air, "TRfull", start_year=1949, start_month=1)
        self.assertIsNone(pre["model"]["mean_coefficient"])
        self.assertEqual(pre["model"]["parameters"], pre["model"]["btheta"])
        self.assertEqual([len(row) for row in pre["regression_covariance"]], [5] * 5)
        self.assertAlmostEqual(pre["regression_covariance"][0][1], -2.976761954722237e-7, delta=1e-14)
        self.assertAlmostEqual(pre["likelihood"]["arma"]["score"][0], 0.021783221089730475, delta=1e-6)
        self.assertAlmostEqual(pre["likelihood"]["arma"]["covariance"][0], 0.005087363812754827, delta=1e-8)
        fit = kalos.tramoseats_fit(air, template="RSA5", start_year=1949)
        self.assertEqual(fit["regression_covariance"], [])
        self.assertEqual(len(fit["likelihood"]["arma"]["covariance"]), 4)
        quarterly = [sum(air[i:i + 3]) for i in range(15, len(air), 3)]
        tr0 = kalos.tramoseats_fit(quarterly, frequency=4, start_year=1950, start_month=2)
        self.assertAlmostEqual(tr0["regression_covariance"][0][0], 49.853116764353025, delta=1e-6)
        arma = kalos.fitted_arma_information(tr0)
        self.assertAlmostEqual(arma["score"][1], 0.018012403592510332, delta=1e-6)
        self.assertAlmostEqual(arma["covariance"][0][1], 0.007837563231056187, delta=1e-8)

    def test_x11_filter_exposes_logical_mask(self):
        result = kalos.x11_filter(list(range(48)), "trend")
        self.assertIs(result["missing"][0], True)
        self.assertIs(result["missing"][12], False)

    def test_internal_gaps_and_residual_dates(self):
        # JDemetra+ 3.9 airline case from the rkalos missing-data suite.
        _, *values = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        air = list(map(float, values))
        for i in (12, 15, 18, 19, 29):
            air[i] = math.nan
        date = dict(start_year=1949, start_month=1)
        stock = kalos.x13_estimated(air, **date)
        self.assertTrue(stock["fitted"])
        self.assertEqual(stock["series"], stock["preadjustment"]["a1"])
        self.assertTrue(all(map(math.isfinite, stock["series"])))
        self.assertAlmostEqual(stock["finalSA"][12], 134.13234747304, places=6)
        self.assertIsNone(kalos.fitted_arma_information(stock))
        tr0 = kalos.tramoseats_fit(air, **date)
        self.assertTrue(math.isnan(tr0["series"][12]))
        self.assertAlmostEqual(tr0["finalSA"][12], 131.05522059977, places=6)
        for fit, count, month in ((stock, 126, 7), (tr0, 131, 2)):
            self.assertEqual(fit["likelihood"]["effective"], 126)
            residuals = fit["residuals"]
            self.assertEqual(len(residuals["tsres"]), count)
            self.assertEqual((residuals["start_year"], residuals["start_month"]), (1950, month))
        pre = kalos.native_tramo_preprocess(air, "TR1", **date)
        self.assertEqual(pre["residuals"], kalos.tramoseats_fit(air, template="RSA1", **date)["residuals"])
        for route in (kalos.x13_estimated, kalos.tramoseats_fit, kalos.native_tramo_preprocess):
            for idx, value in ((0, math.nan), (-1, math.nan), (24, math.inf)):
                broken = air.copy()
                broken[idx] = value
                with self.subTest(route=route.__name__, idx=idx), self.assertRaisesRegex(ValueError, "finite"):
                    route(broken, **date)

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

    def test_near_unit_root_ar1(self):
        values = [100 + math.sin(i / 3) for i in range(1, 121)]
        objective = kalos.arma_objective_setup(
            values, start=(2000, 1), frequency=12, ar=[None], initial={"ar": [.2]})
        fit = kalos.arma_optimize(objective)
        self.assertEqual(fit["status"], "converged_gradient")
        self.assertTrue(fit["converged"] and fit["success"])
        self.assertAlmostEqual(fit["final"]["parameters"]["coefficients"][0][0],
                               .9999973335004856, delta=1e-12)
        self.assertEqual(fit["difference_schemes"], ["analytic_ar1"])
        self.assertLessEqual(abs(fit["gradient"][0]) + fit["gradient_error"][0], 1e-5)
        self.assertLess(fit["final"]["value"], fit["initial"]["value"])

    def test_stock_capabilities(self):
        caps = kalos.capabilities()
        for key in ("restricted_fit", "automatic", "estimated_x13", "tramo_seats_fit"):
            self.assertEqual(caps[key]["qualified_frequencies"], (4, 12))
        for key in ("estimated_x13", "tramo_seats_fit"):
            self.assertEqual(caps[key]["quarterly_templates"], caps[key]["templates"])
        specs = caps["tramo_seats_fit"]["by_template"]
        self.assertEqual(tuple(specs), caps["tramo_seats_fit"]["templates"])
        self.assertNotIn("calendar", specs["RSA1"])
        self.assertNotIn("calendar", specs["RSA3"])
        for template in ("RSA2", "RSA4", "RSA5", "RSAfull"):
            days = {"RSA5": ("trading_days",), "RSAfull": ("working_days", "trading_days")}
            self.assertEqual(specs[template]["calendar"],
                             days.get(template, ("working_days",)) + ("leap_year", "easter"))
            self.assertEqual(specs[template].get("automatic_identification", False), template != "RSA2")

    def test_quarterly_fixed_fit(self):
        data = [20 + (i % 7) * (i % 5) + i / 4 for i in range(1, 145)]
        fit = kalos.x13_fit(data, frequency=4, start_period=2, seasonal=["s3x9"] * 4, trend_length=5)
        self.assertEqual(fit["status"], "available")
        self.assertEqual((fit["frequency"], fit["start_period"]), (4, 2))
        self.assertEqual(len(fit["finalSA"]), len(data))
        self.assertAlmostEqual(fit["finalSA"][0], 19.411610700366374, places=10)
        self.assertAlmostEqual(fit["finalSA"][-1], 70.08923639814753, places=10)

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
