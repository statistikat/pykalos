"""Public validation, coefficient inference and batch ownership for all three fits."""
from copy import deepcopy
import math
import unittest

import pykalos as k
from test_x13_controls import AIR, START


ROUTES = {
    "x13_estimated": (k.x13_estimated, START),
    "x13_automatic": (k.x13_automatic, dict(start_year=1949)),
    "tramoseats": (k.tramoseats_fit, START),
}
PROMO = [float(i % 11 < 2) for i in range(len(AIR))]


class ExternalRegression(unittest.TestCase):
    def test_invalid_inputs_are_rejected_without_fitting(self):
        for fit, date in ROUTES.values():
            for wrong in (
                dict(user={"": PROMO}),
                dict(user={"x": PROMO}, td={"x": PROMO}),
                dict(user={"a": PROMO, "b": [2*x for x in PROMO]}),
                dict(user={"x": PROMO[1:]}),
                dict(user={"x": dict(start=(1949, 2), values=PROMO)}),
                dict(user={"x": dict(start=(1948, 13), values=PROMO)}),
                dict(user={"x": [True] + PROMO[1:]}),
                dict(user={"x": PROMO[:-1] + [math.nan]}),
                dict(user={"x": PROMO}, control=dict(user_effects=["Weekly"])),
                dict(user={"x": PROMO}, control=dict(user_coefficients=[0, 0])),
                dict(td={"x": PROMO}, td_test=["None", "None"]),
                dict(td={"x": PROMO}, td_test="Unknown"),
                dict(control=dict(orders={1, 2})),
                dict(control=dict(unrecognized=True)),
            ):
                with self.subTest(fit=fit.__name__, wrong=wrong), self.assertRaises((ValueError, TypeError)):
                    fit(AIR, **date, **wrong)

    def test_all_fixed_user_terms_have_no_inference(self):
        for fit, date in ROUTES.values():
            with self.subTest(fit=fit.__name__):
                # The leading observation belongs to December of the previous year.
                user = dict(campaign=dict(start=(1948, 12), values=iter([10.] + PROMO)))
                result = fit(iter(AIR), **date, user=user,
                             control=dict(user_coefficients=[0.25], transform="none"))
                ext = result["external_regression"]
                self.assertEqual(ext["table"], [dict(name="campaign", type="USER", value=.25,
                                                    stde=None, t=None, pvalue=None)])
                self.assertEqual(ext["covariance"], [[None]])
                self.assertEqual(ext["adjusted_input"], [x-.25*u for x, u in zip(AIR, PROMO, strict=True)])
                self.assertIsNone(ext["joint"])

    def test_fixed_tc_power_order(self):
        # R 4.6 uses successive multiplication for powers 3 and 4.
        for rate in (.6, .7):
            control = dict(outliers=[dict(type="TC", position=48, coefficient=1.)], tcrate=rate)
            fit = k.x13_estimated(AIR, **START, control=control)
            term = fit["variables"][0]
            self.assertEqual(term["column"][51:53], [rate*rate*rate, rate*rate*rate*rate])

    def test_mixed_batch_owns_inputs_and_keeps_fixed_terms_out_of_covariance(self):
        control = dict(user_coefficients=[2., 0.], user_effects=["Trend", "Irregular"],
                       transform="none", orders=[0, 1, 1, 0, 1, 1])
        user = dict(promo=PROMO.copy(), event=[float(i % 7 == 2) for i in range(len(AIR))])
        requests = {method: dict(series=AIR, method=method, user=user, control=control, **date)
                    for method, (_, date) in ROUTES.items()}
        requests["bad"] = dict(requests["tramoseats"], user={"x": PROMO[1:]})
        saved = deepcopy(requests)
        batch = k.fit_batch(requests)
        self.assertEqual(requests, saved)
        self.assertEqual(batch["bad"]["status"], "error")
        for method, (fit, date) in ROUTES.items():
            with self.subTest(method=method):
                self.assertEqual(batch[method]["status"], "success", batch[method]["error"])
                value = batch[method]["value"]
                scalar = fit(AIR, user=user, control=control, **date)
                self.assertEqual(value["finalSA"], scalar["finalSA"])
                ext = value["external_regression"]
                self.assertEqual(ext, scalar["external_regression"])
                self.assertEqual(ext["covariance"][0], [None, None])
                self.assertGreater(ext["covariance"][1][1], 0)
                self.assertIsNone(ext["table"][0]["pvalue"])
                self.assertIsNotNone(ext["table"][1]["pvalue"])
        user["promo"][1] = -1.
        for method in ROUTES:
            self.assertEqual(batch[method]["value"]["external_regression"]["columns"][0]["values"], PROMO)

    def test_pure_x11_requires_complete_inputs(self):
        for fit, date in (ROUTES["x13_estimated"], ROUTES["x13_automatic"]):
            with self.assertRaisesRegex(ValueError, "complete"):
                fit(AIR[:12] + [math.nan] + AIR[13:], **date, control=dict(preprocessing=False))
