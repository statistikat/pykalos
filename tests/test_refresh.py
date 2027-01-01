"""Reproduce the locked-model comparisons in the rkalos X-13 refresh suite."""
import copy
import pickle
import unittest

import pykalos as p
from test_seats import EVIDENCE


AIR = list(map(float, (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()[1:]))
START = dict(start_year=1949, start_month=1)


class Refresh(unittest.TestCase):
    def test_fixed_airline_replay_and_extension_after_serialization(self):
        for fn, options in ((p.x13_estimated, START), (p.x13_automatic, dict(start_year=1949))):
            for fixed in ([-.5, -.5], [-.5, None], [None, -.5]):
                with self.subTest(route=fn.__name__, fixed=fixed):
                    control = dict(orders=(0, 1, 1, 0, 1, 1), fixed_coefficients=fixed)
                    full = fn(AIR, control=control, **options)
                    initial = fn(AIR[:132], control=control, **options)
                    for fit in (full, initial):
                        saved = pickle.loads(pickle.dumps(fit))
                        snapshot = p.native_x13_structure(saved)
                        self.assertEqual(snapshot["fixed_coefficients"], fixed)
                        snapshot["fixed_coefficients"].clear()
                        update = p.native_x13_refresh(AIR, saved)
                        self.assertEqual(update["structure"]["fixed_coefficients"], fixed)
                        for i, key in enumerate(("ma", "sma")):
                            value = update["arima"][key][0]
                            if fixed[i] is not None:
                                self.assertEqual(value, fixed[i])
                            else:
                                self.assertNotEqual(value, initial["coefficients"][2*i+1][0])
                                self.assertAlmostEqual(value, full["coefficients"][2*i+1][0], delta=1e-5)
                        diff = [abs(a-b) for a, b in zip(update["adjusted"], full["finalSA"], strict=True)]
                        self.assertLess(max(diff), 1e-5)

    def test_fixed_ar_signs_zero_and_free_regressors(self):
        control = dict(orders=(1, 1, 1, 1, 1, 1), fixed_coefficients=[-.1, .1, .2, 0.],
                       mean=True, outliers=[dict(type="TC", position=19)])
        request = dict(method="x13_estimated", series=AIR[:132], control=control, **START)
        fit = p.fit_batch({"air": request})["air"]["value"]
        replay = p.native_x13_refresh(AIR[:132], fit)
        control["fixed_coefficients"].clear()
        extension = p.native_x13_refresh(AIR, fit)
        expected = dict(ar=[-.1], ma=[.1], sar=[.2], sma=[0.])
        self.assertEqual(replay["arima"], expected)
        self.assertEqual(extension["arima"], expected)
        self.assertEqual(list(replay["regression"]), ["mean", "TC (1950-08-01)"])
        self.assertNotEqual(extension["regression"], replay["regression"])

    def test_missing_or_damaged_restrictions_fail_closed(self):
        fit = p.x13_estimated(AIR, control=dict(fixed_coefficients=[-.5, None]), **START)
        del fit["fixed_coefficients"]  # An older serialized fit lost the restriction.
        with self.assertRaisesRegex(ValueError, "Refit"):
            p.native_x13_refresh(AIR, fit)
        for values in ([-.5], [None, None], [-.1, None], [float("nan"), None]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                p.native_x13_structure(dict(fit, fixed_coefficients=values))
        free = p.x13_estimated(AIR, control=dict(fixed_coefficients=[None, None]), **START)
        self.assertNotIn("fixed_coefficients", p.native_x13_structure(free))

    def test_locked_monthly_model_and_calendar_position(self):
        fit = p.x13_estimated(AIR[:132], template="RSA2c", **START)
        structure = p.native_x13_structure(fit)
        self.assertTrue(structure["log"])
        self.assertEqual(structure["calendar"]["terms"], ["td"])
        self.assertEqual(structure["positions"], [28])
        self.assertEqual(structure["outliers"], ["AO (1951-05-01)"])
        self.assertEqual(structure["x11"]["trend_length"], 0)
        replay = p.native_x13_refresh(AIR[:132], fit)
        self.assertLess(max(abs(a - b) for a, b in zip(replay["adjusted"], fit["finalSA"], strict=True)), 1e-5)
        updated = p.native_x13_refresh(iter(AIR), pickle.loads(pickle.dumps(fit)), **START)
        self.assertEqual(updated["structure"], structure)
        self.assertEqual(updated["domain"], dict(start_year=1949, start_period=1, frequency=12, length=144))
        self.assertNotEqual(updated["arima"], replay["arima"])
        self.assertEqual(list(updated["regression"]), ["td", "AO (1951-05-01)"])
        self.assertAlmostEqual(updated["adjusted"][-1], 491.0974561067319, places=5)
        full = p.x13_estimated(AIR, template="RSA2c", **START)
        self.assertIn("easter", p.native_x13_structure(full)["calendar"]["terms"])
        difference = max(abs(a - b) for a, b in zip(full["finalSA"], updated["adjusted"], strict=True))
        self.assertAlmostEqual(difference, 7.580205069882709, places=5)

    def test_quarterly_revisions_and_non_january_start(self):
        series = [sum(AIR[i:i + 3]) for i in range(3, len(AIR), 3)]
        date = dict(start_year=1949, start_month=2, frequency=4)
        fit = p.x13_estimated(series[:-4], template="RSA0", **date)
        series[10] += 5
        updated = p.native_x13_refresh(series, fit, start_year=1949, start_period=2, frequency=4)
        full = p.x13_estimated(series, template="RSA0", **date)
        self.assertEqual(updated["domain"]["start_period"], 2)
        self.assertEqual(updated["structure"]["x11"]["forecast"], 4)
        self.assertEqual(updated["regression"], {})
        self.assertLess(max(abs(a - b) for a, b in zip(updated["adjusted"], full["finalSA"], strict=True)), 1e-5)

    def test_automatic_calendar_and_unique_regression_names(self):
        fit = p.x13_automatic(AIR, start_year=1949, automatic_trading_days=True, td_clustering=8,
                              use_easter_detection=True, outliers=True, outlier_types=("AO", "LS", "TC"))
        snapshot = p.native_x13_structure(fit)
        self.assertEqual(snapshot["calendar"]["clustering"], 8)
        self.assertEqual(snapshot["calendar"]["terms"], ["td"] * 6 + ["easter"])
        self.assertNotIn("coefficients", snapshot["calendar"])
        updated = p.native_x13_refresh(AIR, fit)
        self.assertEqual(list(updated["regression"])[:7], ["td", "td.1", "td.2", "td.3", "td.4", "td.5", "easter"])
        self.assertAlmostEqual(updated["adjusted"][-1], 492.07695669624104, places=5)
        snapshot["calendar"]["terms"].clear()
        snapshot["x11"]["seasonal"].clear()
        self.assertEqual(p.native_x13_structure(fit), updated["structure"])
        del fit["selected_calendar"]
        with self.assertRaisesRegex(ValueError, "selected calendar"):
            p.native_x13_refresh(AIR, fit)

    def test_preserve_requested_x11_settings(self):
        for control in (dict(calendar_sigma="select", sigma_groups=[1, 2] * 6),
                        dict(exclude_forecasts=True), dict(seasonal_component=False)):
            with self.subTest(control=control):
                fit = p.x13_estimated(AIR, template="RSA0", control=control, **START)
                updated = p.native_x13_refresh(AIR, fit)
                self.assertEqual(updated["structure"]["x11"]["control"], control)
                self.assertLess(max(abs(a - b) for a, b in zip(updated["adjusted"], fit["finalSA"], strict=True)), 1e-5)

    def test_explicit_tc_control_survives_refresh(self):
        quarterly = [sum(AIR[i:i + 3]) for i in range(0, len(AIR), 3)]
        for frequency, series in ((12, AIR), (4, quarterly)):
            initial = series[:-frequency]
            revised = initial.copy()
            revised[14] += 4
            for fn, options in ((p.x13_estimated, START),
                                (p.x13_automatic, dict(start_year=1949, start_period=1, tcrate=.8))):
                for rate in (.5, .9):
                    with self.subTest(frequency=frequency, route=fn.__name__, rate=rate):
                        control = dict(outliers=[dict(type="TC", position=19)], tcrate=rate)
                        fit = fn(initial, frequency=frequency, control=control, **options)
                        snapshot = p.native_x13_structure(fit)
                        self.assertEqual(snapshot["tcrate"], rate)
                        self.assertEqual(snapshot["positions"], [19])
                        self.assertEqual(snapshot["types"], [2])
                        replay, revision, extension = [p.native_x13_refresh(x, fit)
                                                       for x in (initial, revised, series)]
                        for result in (replay, revision, extension):
                            self.assertEqual(result["structure"], snapshot)
                        # The fixed-design optimizer can differ slightly from the original selection.
                        differences = [abs(a - b) for a, b in zip(replay["adjusted"], fit["finalSA"], strict=True)]
                        self.assertLess(max(differences), 1e-5)
                        self.assertNotEqual(revision["adjusted"], replay["adjusted"])
                        self.assertEqual(len(extension["adjusted"]), len(series))

    def test_refuse_incompatible_release_or_fit(self):
        fit = p.x13_estimated(AIR[:132], template="RSA2c", **START)
        for args in (dict(frequency=4), dict(start_year=1948), dict(start_month=2), dict(start_period=2)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "same start"):
                p.native_x13_refresh(AIR, fit, **args)
        for values in (AIR[:120], AIR[:-1] + [float("nan")], AIR[:-1] + [0]):
            with self.assertRaises(ValueError):
                p.native_x13_refresh(values, fit)
        for update in (dict(status="failed"), dict(scope="external_regarima"),
                       dict(external_regression={}), dict(preprocessing=False), dict(mode="additive")):
            with self.subTest(update=update), self.assertRaises(ValueError):
                p.native_x13_structure(dict(fit, **update))
        invalid = copy.deepcopy(fit)
        invalid["variables"][0]["position"] = 132
        with self.assertRaisesRegex(ValueError, "outlier"):
            p.native_x13_refresh(AIR, invalid)

    def test_refuse_incomplete_saved_metadata(self):
        fit = p.x13_estimated(AIR[:132], template="RSA2c", **START)
        for path in (("x11",), ("x11", "sigma"), ("x11", "trend_length"),
                     ("selected_calendar", "terms"), ("q",), ("tcrate",), ("variables",)):
            with self.subTest(path=path):
                invalid = copy.deepcopy(fit)
                target = invalid if len(path) == 1 else invalid[path[0]]
                del target[path[-1]]
                with self.assertRaises(ValueError):
                    p.native_x13_structure(invalid)
        invalid = copy.deepcopy(fit)
        invalid["x11"]["forecast"] = 0
        with self.assertRaisesRegex(ValueError, "horizon"):
            p.native_x13_refresh(AIR, invalid)
        with self.assertRaisesRegex(ValueError, "dated series"):
            p.native_x13_refresh(AIR, {k: v for k, v in fit.items() if k != "domain"})

    def test_refuse_external_and_fixed_designs(self):
        campaign = [float(i % 7) for i in range(len(AIR) + 12)]
        for kwargs in (dict(user={"campaign": campaign}), dict(control={"preprocessing": False}),
                       dict(control={"outliers": [dict(type="TC", position=40, coefficient=5)]}),
                       dict(control=dict(transform="log", td_clustering=3, retain_trading_days=True,
                                         fixed_td=[.01, None], fixed_lp=.25, fixed_easter=-.04,
                                         easter_duration=8))):
            with self.subTest(request=kwargs.keys()):
                fit = p.x13_estimated(AIR, template="RSA1", **START, **kwargs)
                self.assertEqual(fit["status"], "available")
                with self.assertRaisesRegex(ValueError, "stock"):
                    p.native_x13_refresh(AIR, fit)
