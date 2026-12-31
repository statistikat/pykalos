"""Controlled TRAMO/SEATS fits against rkalos and JDemetra+ 3.9.0."""
import math
import pickle
import unittest

import pykalos
from test_seats import EVIDENCE


AIR = list(map(float, (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()[1:]))
QUARTERS = [sum(AIR[i:i + 3]) for i in range(0, len(AIR), 3)]
AIRLINE = (0, 1, 1, 0, 1, 1)


def fit(template, *, series=AIR, **kwargs):
    return pykalos.tramoseats_fit(series, template=template, start_year=1949, **kwargs)


class TramoControls(unittest.TestCase):
    def close(self, actual, expected, tolerance=1e-8):
        for value, reference in zip(actual, expected, strict=True):
            self.assertAlmostEqual(value, reference, delta=tolerance)

    def test_manual_terms_and_detection_span_in_batch(self):
        air = AIR.copy()
        air[50], air[140] = 550, 1000
        control = dict(orders=AIRLINE, detection=(132, 144), outliers=[dict(type="AO", position=50)])
        recent = fit("RSA4", series=air, control=control)
        terms = recent["model"]["outliers"]
        self.assertEqual([(t["position"], t["autoout"]) for t in terms], [(50, False), (140, True)])
        self.assertFalse(recent["model"]["mean_correction"])
        self.close(recent["model"]["parameters"], [-0.408698531315739, -0.560309739295388])
        self.close([t["coefficient"] for t in terms], [0.863930971349607, 0.663603255079406])
        self.close([recent["finalSA"][i] for i in (0, 42, 50, 143)],
                   [123.809638728074, 193.481453094255, 532.23992109376, 490.862736729889])
        manual = dict(detection=[], outliers=[dict(type="AO", position=i) for i in (140, 50)])
        jobs = {k: dict(method="tramoseats", series=air, template="RSA4", start_year=1949, control=opts)
                for k, opts in (("recent", control), ("manual", manual))}
        batch = pykalos.fit_batch(jobs)
        self.assertEqual(pickle.dumps(batch["recent"]["value"]), pickle.dumps(recent))
        locked = batch["manual"]["value"]["model"]
        self.assertEqual([(t["position"], t["autoout"]) for t in locked["outliers"]],
                         [(50, False), (140, False)])
        self.close(locked["parameters"], [-0.22781964614862, -0.546009606347226])

    def test_estimation_span_dates_and_full_decomposition(self):
        selected = fit("RSA3", forecast=12, control=dict(estimation=(12, 132)))
        self.assertEqual(len(selected["finalSA"]), 144)
        self.assertEqual(selected["model"]["outliers"][0]["position"], 28)
        residuals = selected["residuals"]
        self.assertEqual((residuals["start_year"], residuals["start_month"], len(residuals["tsres"])),
                         (1951, 2, 107))
        self.close(selected["model"]["parameters"], [-0.312700602132073, -0.442748881834328])
        self.close(selected["series_forecast_stdev"][:3], [16.2502987988332, 18.5935849675782, 23.8350974757825])
        gaps = AIR.copy()
        gaps[0] = gaps[-1] = math.nan
        endpoint = fit("RSA1", series=gaps, control=dict(allow_endpoint_gaps=True))
        self.assertTrue(all(map(math.isfinite, endpoint["finalSA"])))
        with self.assertRaises(ValueError):
            fit("RSA1", series=gaps, control=dict(allow_endpoint_gaps=True, estimation=(1, 143)))

    def test_partially_fixed_arma_and_calendar(self):
        result = fit("RSA1", control=dict(orders=AIRLINE, fixed_parameters=[-0.42, None]))
        self.close(result["model"]["parameters"], [-0.42, -0.555303437284215])
        self.assertEqual(result["residuals"]["lb"]["df"], 23)
        self.assertEqual(result["likelihood"]["estimated"], 2)
        cal = dict(td="TD3", test="None", fixed_td=[None, -0.01])
        partial = fit("RSA3", control=dict(calendar=cal))
        self.assertEqual(partial["model"]["calendar"]["fixed"], [False, True])
        self.assertEqual(len(partial["regression_covariance"]), 1)
        self.close(partial["model"]["calendar"]["coefficients"].values(), [-0.00110736000353234, -0.01])
        self.close(partial["series_forecast_stdev"][:3], [17.4925305242448, 18.8205077783897, 23.386636524897])
        selected = fit("RSA4", control=dict(calendar=dict(td="TD3c")))["model"]["calendar"]
        self.assertEqual(selected["trading_days"], "td3c")
        self.close(selected["coefficients"].values(), [-0.00392718340663582, 0.00378788069099397,
                                                        0.0382952867692225, 0.0160205291945254])

    def test_retained_calendar_and_unconstrained_selection(self):
        fixed = dict(td="WorkingDays", lp="LeapYear", automatic=False, test="None",
                     easter="Standard", easter_test=False, fixed_td=0.02, fixed_lp=0.04, fixed_easter=0.1)
        result = fit("RSAfull", control=dict(calendar=fixed))
        calendar = result["model"]["calendar"]
        self.assertEqual(calendar["coefficients"], dict(td=0.02, lp=0.04, easter=0.1))
        self.assertEqual(calendar["fixed"], [True] * 3)
        self.assertEqual(result["regression_covariance"], [])
        self.close(result["finalSA"][:3], [131.4932550030872, 126.9508367884698, 124.0804587970110])
        common = fit("RSA3", control=dict(calendar=dict(td="TD3", test="None", fixed_td=0.01)))
        self.assertEqual(list(common["model"]["calendar"]["coefficients"].values()), [0.01, 0.01])
        # A None in every slot leaves both contrasts free for joint selection.
        joint = dict(td="TD3", test="Joint_F")
        free = fit("RSA3", control=dict(calendar=dict(joint, fixed_td=[None, None])))
        self.assertEqual(free["finalSA"], fit("RSA3", control=dict(calendar=joint))["finalSA"])
        self.assertNotIn("fixed", free["model"]["calendar"])

    def test_disabled_or_selected_calendar_cannot_take_fixed_coefficients(self):
        cases = [
            ("RSA0", dict(fixed_td=0.1)),
            ("RSA0", dict(fixed_lp=0.1)),
            ("RSA0", dict(fixed_easter=0.1)),
            ("RSA4", dict(fixed_td=0.1)),  # Template tests weekdays by default.
            ("RSA4", dict(fixed_lp=0.1)),
            ("RSA4", dict(fixed_easter=0.1)),
            ("RSA3", dict(td="TD3", test="Joint_F", fixed_td=[None, 0.1])),
            ("RSA3", dict(td="WorkingDays", test="Separate_T", fixed_td=0.1)),
            ("RSAfull", dict(test="None", fixed_td=0.1)),  # Automatic selection is still on.
            ("RSA3", dict(td="TD3", test="None", criterion="Bic", fixed_td=0.1)),
            ("RSA3", dict(stock_day=31, lp="LeapYear", test="None", fixed_lp=0.1)),
        ]
        for template, calendar in cases:
            with self.subTest(template=template, calendar=calendar), self.assertRaisesRegex(ValueError, "fixed_"):
                fit(template, control=dict(calendar=calendar))

    def test_seats_controls_and_fixed_drift(self):
        cases = [
            ("RSA0", dict(seats=dict(algorithm="KalmanSmoother")),
             [125.041381385253, 196.890547173525, 224.245124769869, 488.754932469809]),
            ("RSA1", dict(seats=dict(bias=False)),
             [122.714286049028, 191.878530429917, 225.506660001403, 486.19869876609]),
            ("RSA1", dict(orders=(1, 0, 0, 0, 0, 1), fixed_mean=0.2),
             [125.880588473786, 210.574767118489, 219.556612524479, 484.027128114819]),
        ]
        for template, control, reference in cases:
            with self.subTest(control=control):
                result = fit(template, control=control)
                self.close([result["finalSA"][i] for i in (0, 42, 50, 143)], reference)

    def test_raw_regressors_are_columns_over_the_full_domain(self):
        x = [[math.sin(i * 1.14) for i in range(1, 181)], [math.cos(i * 1.27) for i in range(1, 181)]]
        result = fit("RSA4", backcast=12, forecast=24, control=dict(regressors=x))
        self.close(result["model"]["regressor_coefficients"], [-0.00327975389195565, 0.00166184371888142])
        self.close([row[i] for i, row in enumerate(result["regression_covariance"])],
                   [8.64914560848116e-06, 5.38704081919346e-06, 2.2778894291065e-07, 0.000136866202571803,
                    4.5220479562384e-05, 0.00036281201069157, 0.000356890481817167], 1e-10)
        with self.assertRaises(ValueError):
            fit("RSA4", backcast=12, forecast=24, control=dict(regressors=[x[0][1:], x[1]]))

    def test_named_regression_order_and_removal_of_weak_td(self):
        td = [dict(name="td1", start=(1949, 1), values=[int(i % 11 < 3) for i in range(1, 145)])]
        options = dict(td=td, user=dict(promo=[int(i % 17 == 1) for i in range(1, 145)]),
                       backcast=3, forecast=2, control=dict(user_effects=["Trend"]))
        result = fit("RSA0", **options)
        record = result["external_regression"]
        self.assertEqual([r["name"] for r in record["table"]], ["td1", "promo"])
        self.close([r["value"] for r in record["table"]], [1.9273069562923726, 0.6166572936652103])
        self.close(record["covariance"][0], [3.878340647844101, 0.332268968098723])
        self.assertAlmostEqual(record["joint"]["pvalue"], 0.3296426472165019, delta=1e-9)
        self.assertEqual(result["calendar_effect_forecast"], [0.0, 0.0])
        self.close(result["finalSA"][:3], [124.5492156656826, 123.0266788448908, 123.6361883217995])
        with self.assertWarnsRegex(UserWarning, "trading-day"):
            reduced = fit("RSA0", td_test="Joint_F", **options)["external_regression"]
        self.assertEqual([r["name"] for r in reduced["table"]], ["promo"])
        self.assertAlmostEqual(reduced["table"][0]["value"], 0.4587006359289688, delta=1e-8)
        self.assertIsNone(reduced["joint"])

    def test_all_fixed_unallocated_user_effect(self):
        ramp = [max(-1.0, min(0.0, (i - 39) / 17 - 1)) for i in range(1, 169)]
        result = fit("RSA3", user=dict(rise=ramp),
                     control=dict(user_coefficients=[0.03], user_effects=["Undefined"]))
        self.assertTrue(result["model"]["log"])
        self.close(result["model"]["parameters"], [-0.400470895794271, -0.555984313848519])
        self.assertAlmostEqual(result["likelihood"]["ssq"], 0.176655642126408, delta=1e-8)
        self.assertEqual(result["external_regression"]["covariance"], [[None]])
        self.assertIsNone(result["external_regression"]["table"][0]["stde"])

    def test_quarterly_tc_decay_and_initial_component_diagnostics(self):
        # A fixed transitory change decays once per quarter in TRAMO.
        term = dict(type="TC", position=17, coefficient=30)
        result = fit("RSA0", series=QUARTERS, frequency=4, control=dict(outliers=[term], tcrate=0.5))
        self.close(result["finalSA"][17:20], [687.9021213907812, 674.7633236172400, 678.4817243303946])
        promo = [int(i % 9 == 1) for i in range(1, 48)]
        y = [v * math.exp(0.2 * u) for v, u in zip(QUARTERS[1:], promo, strict=True)]
        logfit = fit("RSA0", series=y, frequency=4, start_month=2, user=dict(promo=promo),
                     control=dict(transform="log", orders=AIRLINE))
        self.close(logfit["finalSA"][:3], [461.3151179167482, 379.1693966709069, 391.5498598935390])
        self.assertAlmostEqual(logfit["diagnostics"]["td.ftest.sa"]["value"], 2.890658642075751, delta=1e-8)
        self.assertTrue(all(math.isfinite(d["p_value"]) for d in logfit["diagnostics"]["seats_wk"].values()))

    def test_bad_controls_rejected(self):
        for control in (dict(orders=[1, 0, 1]), dict(detection=[80, 2]), dict(estimation=[0, 23]),
                        dict(tcrate=1), dict(mean=1), dict(fixed_mean=math.inf), dict(fixed_parameters=[1]),
                        dict(seats=dict(ma_boundary=1.1)), dict(calendar=dict(duration=0)),
                        dict(calendar=dict(tested_td=2), regressors=[[1] * 168]),
                        dict(outlier_types=["UNKNOWN"]), dict(critical_value=-2),
                        dict(outliers=[dict(type="TC", position=144)]),
                        dict(outliers=[dict(type="AO", position=3)] * 2)):
            with self.subTest(control=control), self.assertRaises((ValueError, TypeError)):
                fit("RSA3", control=control)
