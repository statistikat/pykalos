"""Calendar order and missing observations in TRAMO preparation and X-11."""
import importlib.util
import math
import unittest

import pykalos as p


class GappedSeriesTest(unittest.TestCase):
    def test_labelled_vector_iterates_values_while_mapping_iterates_keys(self):
        class Vector(list):
            ndim = 1

            def keys(self):
                return range(len(self))

        class Mapping(dict):
            ndim = 1

        data = Vector([15, 23, 31])
        self.assertEqual(p.tramo_prepare_model(data, "TR1")["interpolated"], data)
        with self.assertRaisesRegex(TypeError, "mapping"):
            p.tramo_prepare_model(Mapping(enumerate(data)), "TR1")

    def test_tramo_refuses_non_series_before_iterating(self):
        for data in (dict.fromkeys(range(24), 50.), set(range(24)), b"12345", bytearray(b"12345"),
                     [1, False, 3], [1, [2], 3], [1, "2", 3]):
            with self.subTest(data=data), self.assertRaisesRegex(TypeError, "tramo_prepare_model: series"):
                p.tramo_prepare_model(data, "TR1")
        for field in ("frequency", "start_month", "start_year"):
            with self.subTest(field=field), self.assertRaisesRegex(TypeError, field):
                p.tramo_prepare_model(range(24), "TR1", **{field: True})

    def test_x11_refuses_unordered_or_non_numeric_observations(self):
        valid = list(range(60))
        for call, args in (
            (p.x11_filter, ("trend",)),
            (p.x11_seasonal_process, ("s3x3",)),
            (p.x11_trend_select, ()),
            (p.x11_msr_table, (valid,)),
            (p.x11_msr_pilot, ()),
            (p.x11_msr_select, ()),
            (p.x11_seasonal_normalize, ("s3x3",)),
            (p.x11_initial_additive, ("s3x3",)),
        ):
            for data in (set(valid), [True] * 60):
                with self.subTest(call=call.__name__, kind=type(data)), self.assertRaisesRegex(TypeError, call.__name__):
                    call(data, *args)
        with self.assertRaisesRegex(TypeError, "irregular"):
            p.x11_msr_table(valid, set(valid))

    def test_none_and_nan_keep_their_calendar_positions(self):
        data = [None, 1, 2, math.nan, 4, 5, 6, 7, 8, 9, None]
        model = p.tramo_prepare_model(iter(data), "TR1", frequency=4, start_month=2)
        self.assertEqual(model["missing"], [0, 3, 10])
        self.assertEqual(model["interpolated"], [1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9])
        trend = p.x11_filter(iter(data), "trend", frequency=4)
        self.assertEqual(trend["missing"], [i not in (6, 7) for i in range(len(data))])
        self.assertEqual(trend["values"][6:8], [6., 7.])

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is optional")
    def test_numpy_preserves_masks_and_refuses_lossy_conversions(self):
        import numpy as np

        data = np.ma.array(np.arange(24), mask=[i == 9 for i in range(24)])
        self.assertEqual(p.tramo_prepare_model(data, "TR1")["missing"], [9])
        trend = p.x11_filter(data, "trend", frequency=4)
        self.assertEqual(trend["missing"][6:13], [False] + [True] * 5 + [False])
        for values in (np.arange(24) + 2j, np.ones(24, dtype=bool), np.arange(24).reshape(-1, 1)):
            for call, arg in ((p.tramo_prepare_model, "TR1"), (p.x11_filter, "trend")):
                with self.subTest(call=call.__name__, dtype=values.dtype), self.assertRaisesRegex(TypeError, call.__name__):
                    call(values, arg)
