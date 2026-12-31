"""X-13 controls, dated regressors and forecast products against rkalos 0.9.1."""
import pickle
import unittest

import pykalos as k
from test_seats import EVIDENCE


AIR = list(map(float, (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv")
               .read_text().splitlines()[1:]))
START = dict(start_year=1949, start_month=1)
AIRLINE = (0, 1, 1, 0, 1, 1)


def regressors(f):
    """Two weekday contrasts and a campaign effect with deterministic noise."""
    t = range(16 * f)
    x = [((i * 5 + 21) % 37 - 18) / 10 for i in t]
    u = [((i * 17 + 2) % 41 - 20) / 10 for i in t]
    w = [((i * i * 7 + 3) % 31 - 15) / 10 for i in t]
    y = [500 + i / 10 + 3 * (i % f) + 10 * x[i] - 5 * u[i] + 3 * w[i]
         + ((i * 11 + 23) % 29 - 14) / 20 for i in t]
    td = [dict(name=name, start=(2000, 2), values=v) for name, v in (("td1", x), ("td2", u))]
    return dict(series=y, frequency=f, start_year=2000, td=td, user={"campaign": w},
                control=dict(orders=AIRLINE, transform="none", forecast=3, backcast=2))


class X13Controls(unittest.TestCase):
    def test_estimation_slice_and_extended_x11_calendar(self):
        opts = dict(orders=AIRLINE, fixed_coefficients=[-.6, -.4], transform="log",
                    detection=[], backcast=3, forecast=6, estimation=(12, 132),
                    seasonal=["s3x3"] * 12, trend_length=13, calendar_sigma="select",
                    sigma_groups=[1, 2] * 6, exclude_forecasts=True)
        fit = k.native_x13_estimated_fit(AIR, template="RSA1", control=opts, **START)
        self.assertEqual(fit["coefficients"], [[], [-.6], [], [-.4]])
        self.assertEqual(fit["likelihood"]["estimated"], 1)
        self.assertEqual(fit["likelihood"]["effective"], 107)
        residuals = fit["residuals"]
        self.assertEqual((residuals["start_year"], residuals["start_month"]), (1951, 2))
        self.assertEqual(len(fit["finalSA"]), 144)
        self.assertEqual(len(fit["tables"]["d11"]), 153)
        self.assertEqual(fit["x11"]["control"]["sigma_groups"], opts["sigma_groups"])
        self.assertEqual(fit["forecast_domain"], dict(start_year=1961, start_month=1, length=6))
        self.assertEqual(fit["series_forecast_stdev_domain"], fit["forecast_domain"])
        self.assertAlmostEqual(fit["series_forecast_stdev"][5], 30.7565433036797, places=7)
        self.assertAlmostEqual(fit["finalSA"][0], 122.160418292354, places=7)
        self.assertAlmostEqual(fit["finalSA"][-1], 489.609540221770, places=7)

    def test_pure_x11_has_no_fitted_regarima(self):
        opts = dict(preprocessing=False, mode="multiplicative", seasonal=["s3x5"] * 12)
        for fit in (k.x13_estimated(AIR, control=opts, **START),
                    k.x13_automatic(AIR, start_year=1949, control=opts)):
            self.assertFalse(fit["preprocessing"])
            self.assertNotIn("residuals", fit)
            self.assertNotIn("series_forecast_stdev", fit)
            self.assertEqual(fit["forecast_domain"]["length"], 0)
            self.assertAlmostEqual(fit["finalSA"][22], 140.136877533435, places=7)

    def test_specified_calendar_preserves_contrast_order(self):
        opts = dict(transform="log", detection=[], td_clustering=3, retain_trading_days=True,
                    fixed_td=[.01, None], fixed_lp=.25, fixed_easter=-.04, easter_duration=8)
        fit = k.x13_estimated(AIR, template="RSA1", control=opts, **START)
        calendar = fit["calendar"]
        self.assertEqual(calendar["terms"], ["td", "td", "lp", "easter"])
        self.assertEqual(calendar["fixed"], [True, False, True, True])
        self.assertAlmostEqual(calendar["coefficients"][1], -.01975597092763167, places=8)
        self.assertEqual(len(fit["regression_covariance"]), 1)
        self.assertAlmostEqual(fit["finalSA"][0], 130.159481542743, places=6)

    def test_fixed_and_free_outliers(self):
        opts = dict(tcrate=.8, detection=[], transform="none",
                    outliers=[dict(type="AO", position=102, coefficient=0),
                              dict(type="TC", position=114, coefficient=40)])
        fit = k.x13_estimated(AIR, template="RSA1", control=opts, **START)
        tc, ao = fit["variables"]
        self.assertEqual((tc["type"], ao["type"]), (2, 0))
        self.assertEqual((tc["position"], tc["coefficient"], tc["fixed"]), (114, 40, True))
        self.assertEqual((ao["position"], ao["autoout"]), (102, False))
        self.assertAlmostEqual(ao["coefficient"], 6.73122281396175, places=5)
        self.assertAlmostEqual(fit["finalSA"][0], 127.306056841484, places=5)

    def test_outlier_detection_uses_half_open_positions(self):
        y = AIR.copy()
        y[61] += 200
        for span, expected in (([], []), ((0, 61), []), ((61, 62), [(61, True)])):
            with self.subTest(span=span):
                ctrl = dict(transform="none", detection=span, outlier_types=["AO"])
                fit = k.x13_estimated(y, template="RSA1", control=ctrl, **START)
                self.assertEqual([(v["position"], v["autoout"]) for v in fit["variables"]], expected)

    def test_endpoint_gaps_require_explicit_permission_and_full_estimation_span(self):
        y = [float("nan"), *AIR[1:-1], float("nan")]
        ctrl = dict(allow_endpoint_gaps=True)
        with self.assertRaises(ValueError):
            k.x13_estimated(y, **START)
        with self.assertRaisesRegex(ValueError, "estimation span"):
            k.x13_estimated(y, control=dict(ctrl, estimation=(3, 135)), **START)
        fit = k.x13_estimated(y, control=ctrl, **START)
        self.assertEqual(fit["series"][1:-1], y[1:-1])
        self.assertAlmostEqual(fit["series"][0], 107.1614964296891, places=5)
        self.assertAlmostEqual(fit["series"][-1], 439.1197400612642, places=5)

    def test_dated_external_columns_and_joint_test(self):
        # R reference: native_x13_estimated_fit(..., td=list(td1=x, td2=u),
        # user=list(campaign=w), control=list(orders=..., forecast=3, backcast=2)).
        for f, target, se, df, value in ((4, 501.0864765686134, .460961408028814, 53, 29066.15893372),
                                         (12, 513.2054984284442, .455261842725724, 173, 71334.17375764)):
            with self.subTest(frequency=f):
                args = regressors(f)
                stock = k.x13_estimated(**args, start_month=2)
                auto = k.x13_automatic(**args, start_period=2, td_test="Add")
                self.assertEqual(stock["finalSA"], auto["finalSA"])
                self.assertAlmostEqual(stock["finalSA"][0], target, places=5)
                self.assertAlmostEqual(auto["series_forecast_stdev"][-1], se, places=6)
                self.assertTrue(auto["external_td_selection"]["selected"])
                self.assertGreater(auto["external_td_selection"]["aicc_gain"], 0)
                self.assertEqual(auto["selected_calendar"]["terms"], [])
                external = auto["external_regression"]
                self.assertEqual([r["name"] for r in external["table"]], ["td1", "td2", "campaign"])
                for row, beta in zip(external["table"], (10, -5, 3), strict=True):
                    self.assertAlmostEqual(row["value"], beta, delta=.1)
                joint = external["joint"]
                self.assertEqual((joint["df1"], joint["df2"]), (2, df))
                self.assertAlmostEqual(joint["value"], value, delta=value * 2e-6)

    def test_invalid_controls_are_not_ignored(self):
        for opts in (dict(fixed_td=[.3]), dict(fixed_lp=.1), dict(fixed_easter=.5),
                     dict(preprocessing=False, fixed_easter=.3, easter_duration=3),
                     dict(orders=AIRLINE, fixed_coefficients=[.8]),
                     dict(calendar_sigma="select"), dict(estimation=(2, 145)),
                     dict(detection=(15, 15)), dict(outliers=[dict(type="AO", position=144)])):
            with self.subTest(control=opts), self.assertRaises((ValueError, TypeError)):
                k.x13_estimated(AIR, control=opts, **START)

    def test_batch_isolates_control_errors_and_preserves_every_field(self):
        jobs = dict(estimated=dict(method="x13_estimated", series=AIR, **START,
                                   control=dict(fixed_coefficients=[-.6, None], detection=[])),
                    invalid=dict(method="x13_estimated", series=AIR, **START,
                                 control=dict(orders=(1, 0))),
                    automatic=dict(method="x13_automatic", start_period=2, **regressors(4)))
        results = k.fit_batch(jobs)
        self.assertEqual(results["invalid"]["status"], "error")
        for key in ("estimated", "automatic"):
            self.assertEqual(results[key]["status"], "success", results[key]["error"])
            args = dict(jobs[key])
            expected = getattr(k, args.pop("method"))(**args)
            self.assertEqual(pickle.dumps(results[key]["value"]), pickle.dumps(expected))
