"""Model coefficients are ordered by lag, including fixed and free terms."""
import unittest
from collections import UserDict

import pykalos

try:
    import numpy as np
except ImportError:
    np = None


SERIES = [20 + (i % 7) * (i % 5) + i / 4 for i in range(1, 73)]


class CoefficientBlocks(unittest.TestCase):
    def test_refuse_keys_unordered_and_binary_coefficients(self):
        invalid = ({0: .7}, UserDict({0: .7}), {0: .7}.keys(), {.7}, frozenset({.7}),
                   "0", b"\x00", bytearray([0]), memoryview(b"\x00"))
        for field in ("ar", "ma", "seasonal_ar", "seasonal_ma"):
            for block in invalid:
                options = {field: block}
                for fn in (pykalos.arma_parameter_map, pykalos.arma_objective_setup,
                           pykalos.fixed_likelihood, pykalos.regression_likelihood):
                    with self.subTest(field=field, block=type(block), fn=fn.__name__):
                        args = () if fn is pykalos.arma_parameter_map else (SERIES,)
                        with self.assertRaisesRegex(TypeError, field):
                            fn(*args, **options)
                with self.subTest(initial=field, block=type(block)):
                    with self.assertRaisesRegex(TypeError, field):
                        pykalos.arma_parameter_map(**{field: [None]}, initial=options)

    def test_order_and_free_parameters_survive_single_pass_inputs(self):
        for make in (tuple, iter, lambda x: (v for v in x)):
            with self.subTest(make=make):
                params = pykalos.arma_parameter_map(ma=make([.1, None]), initial={"ma": make([.1, -.2])})
                self.assertEqual(params["initial"][1], [.1, -.2])
                self.assertEqual(params["fixed"][1], [True, False])
                for fn in (pykalos.fixed_likelihood, pykalos.regression_likelihood):
                    actual = fn(SERIES, ma=make([.1, -.2]))
                    expected = fn(SERIES, ma=[.1, -.2])
                    self.assertEqual(actual["profiled_log_likelihood"], expected["profiled_log_likelihood"])

    @unittest.skipIf(np is None, "numpy not installed")
    def test_numpy_blocks_are_one_dimensional(self):
        values = np.array([-.2, .1])[::-1]
        values.setflags(write=False)
        params = pykalos.arma_objective_setup(SERIES, ma=values)
        self.assertEqual(params["initial"][1], [.1, -.2])
        for block in (np.array(.1), np.array([[.1]]), np.empty((0, 1))):
            with self.subTest(shape=block.shape):
                with self.assertRaisesRegex(TypeError, "ma"):
                    pykalos.fixed_likelihood(SERIES, ma=block)
                with self.assertRaisesRegex(TypeError, "ma"):
                    pykalos.arma_parameter_map(ma=block)
