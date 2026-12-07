"""Public batch records and scalar fits share every returned field."""
import math
import pickle
import unittest

import pykalos


class FitBatch(unittest.TestCase):
    def test_mixed_requests_keep_order_and_isolate_errors(self):
        data = [250 + i * .18 + 8 * math.sin(i * .54) + 2 * math.cos(i * 1.94)
                for i in range(120)]
        jobs = {
            "quarterly": dict(method="x13_estimated", series=data[:60], frequency=4,
                              start_year=2000, start_month=2),
            "invalid": dict(method="tramoseats", series=data, frequency=0),
            "automatic": dict(method="x13_automatic", series=data),
            "refused": dict(method="x13_automatic", series=data, use_user_variables=True),
            "seats": dict(method="tramoseats", series=data, template="RSA3"),
            "unknown": dict(method="something_else", series=data),
        }
        scalar = dict(x13_estimated=pykalos.x13_estimated, x13_automatic=pykalos.x13_automatic,
                      tramoseats=pykalos.tramoseats_fit)
        outcomes = pykalos.fit_batch(jobs)
        self.assertEqual(list(outcomes), list(jobs))
        for name, request in jobs.items():
            with self.subTest(name=name):
                row = outcomes[name]
                if name in ("unknown", "invalid"):
                    self.assertEqual(row["status"], "error")
                    self.assertIsNone(row["value"])
                    self.assertTrue(row["error"])
                    continue
                args = dict(request)
                result = scalar[args.pop("method")](**args)
                self.assertEqual(row["status"], "refused" if name == "refused" else "success")
                self.assertIsNone(row["error"])
                # Pickle retains NaN words and signed zeros in the native records.
                self.assertEqual(pickle.dumps(row["value"]), pickle.dumps(result))

    def test_empty_and_invalid_containers(self):
        self.assertEqual(pykalos.fit_batch({}), {})
        with self.assertRaises(TypeError):
            pykalos.fit_batch([])
