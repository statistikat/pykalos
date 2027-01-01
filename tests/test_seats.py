"""Replay the pinned JVM WK and fitted TRAMO component corpora."""
import csv
from collections import defaultdict
from pathlib import Path
import struct
import unittest

import pykalos


EVIDENCE = Path(__file__).resolve().parents[1] / "vendor" / "kalos-evidence" / "native"
WK = EVIDENCE / "seats-wk-extraction"
BRIDGE = EVIDENCE / "tramo-seats-bridge"


def csv_records(name):
    with (WK / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def grouped_records(name):
    records = []
    for line in (BRIDGE / name).read_text().splitlines():
        tokens = line.split()
        if tokens[0] == "case":
            current = []
            records.append((tokens[1], current))
        current.append(tokens)
    return records


def from_hex(token):
    return struct.unpack(">d", bytes.fromhex(token))[0]


def bits(values):
    return struct.pack(f">{len(values)}d", *values)


def fitted_arguments(records):
    fields = {row[0]: row for row in records}
    domain, model, likelihood = fields["interpolated"], fields["model"], fields["likelihood"]
    year, month = map(int, domain[1:3])
    options = dict(series=[from_hex(v) for v in domain[4:]], start_year=year,
                   start_month=month, d=int(model[8]), bd=int(model[10]),
                   log=model[2] == "true", mean_correction=model[4] == "true",
                   effective=int(likelihood[4]), estimated=int(likelihood[6]),
                   ssq=from_hex(likelihood[2]), outliers=[])
    for key in ("phi", "bphi", "theta", "btheta"):
        options[key] = [from_hex(x.removesuffix("/Fixed")) for x in fields[key][2:]]
    for row in records:
        if row[0] == "variable" and row[1] in ("AO", "LS"):
            y, m, day = map(int, row[2].strip("()").split("-"))
            if day != 1:
                raise ValueError("expected the start of an observation month")
            options["outliers"].append(dict(type=row[1], position=12*(y-year)+m-month,
                                            coefficient=from_hex(row[-1])))
    return options


class SeatsOracle(unittest.TestCase):
    def test_wk(self):
        inputs, facts = defaultdict(list), defaultdict(list)
        for row in csv_records("inputs.csv"):
            inputs[row["id"]].append(row["line"])
        for row in csv_records("model-facts.csv"):
            facts[row["id"], row["key"]].append(row["value"])
        cases = csv_records("cases.csv")
        rows = points = kalman_rows = kalman_points = 0
        for case in cases:
            cid = case["id"]
            with self.subTest(case=cid):
                def fields(key):
                    value, = (line[len(key)+1:] for line in inputs[cid] if line.startswith(key + " "))
                    return value.split()

                orders, flags, knobs = fields("req spec"), fields("req log"), fields("req knobs")
                year, month = map(int, case["start"].split())
                options = dict(series=list(map(float, fields("values"))), innovation_variance=float(flags[4]),
                               d=int(orders[1]), bd=int(orders[4]), log=flags[0] == "1",
                               mean_correction=flags[2] == "1", frequency=int(case["freq"]),
                               start_year=year, start_month=month, approximation=knobs[5].lower(),
                               forecast=int(knobs[6]), backcast=int(knobs[7]), bias=knobs[9].lower(),
                               method="burman" if knobs[8] == "Burman" else "kalman_smoother")
                options.update(zip(("xl", "epsphi", "rmod", "smod", "smod_pi"), map(float, knobs[:5])))
                for name in ("phi", "theta", "bphi", "btheta"):
                    options[name] = list(map(float, fields("req " + name)))
                result = pykalos.seats_extract_wk(**options)
                self.assertEqual([result["status"]], facts[cid, "status"])
                self.assertEqual("diagnostics" in result, result["status"] == "ok")
                self.assertEqual(result["effective_model"] is not None, result["status"] == "ok")
                self.assertEqual(result["model_changed"], result["model_approximated"] or result["noisy_model_used"])
                if result["status"] == "ok":
                    self.assertIn("seats_wk", result["diagnostics"])
                    model = result["effective_model"]
                    self.assertEqual(model["period"], options["frequency"])
                    for order, coefficients in (("p", "phi"), ("bp", "bphi"), ("q", "theta"), ("bq", "btheta")):
                        self.assertEqual(model[order], len(model[coefficients]))
                for phase, key in (("initial", "init"), ("final", "final")):
                    expected = facts[cid, key] if result["status"] == "ok" else []
                    self.assertEqual(len(result[phase]), len(expected))
                    for row, line in zip(result[phase], expected):
                        tokens = line.split()
                        self.assertEqual((row["component"], row["information"]), tuple(tokens[:2]))
                        self.assertEqual((row["start_year"], row["start_month"]),
                                         (int(tokens[5]), int(tokens[6]) * (12 // options["frequency"]) + 1))
                        self.assertEqual(len(row["values"]), int(tokens[3]))
                        values = list(map(float, tokens[8:]))
                        if options["method"] == "kalman_smoother":
                            # Same JDemetra+ bound as Kalos and rkalos for the diffuse smoother.
                            for actual, target in zip(row["values"], values, strict=True):
                                self.assertLess(abs(actual - target), 1e-8, (phase, tokens[:2]))
                            kalman_rows += 1
                            kalman_points += len(values)
                        else:
                            self.assertEqual(bits(row["values"]), bits(values))
                            rows += 1
                            points += len(values)
        self.assertEqual((len(cases), rows, points), (36, 1164, 61204))
        self.assertEqual((kalman_rows, kalman_points), (66, 3744))

    def test_estimated_variance_matches_supplied_jdemetra_scale(self):
        # JDemetra+ 3.9.0 SeatsWkExtractionProbe on the 96-point E series.
        values, = (r["line"] for r in csv_records("inputs.csv")
                   if r["id"] == "x_srcE" and r["line"].startswith("values "))
        series = list(map(float, values.split()[1:]))
        for frequency, method, log, variance in (
                (12, "burman", False, 51.136886145078100),
                (4, "kalman_smoother", True, 0.024665442382255850)):
            with self.subTest(frequency=frequency, method=method):
                options = dict(frequency=frequency, method=method, log=log,
                               d=1, bd=1, theta=[-.45], btheta=[-.35])
                actual = pykalos.seats_extract_wk(series, 0, **options)
                self.assertEqual(actual["status"], "ok")
                self.assertEqual(actual, pykalos.seats_extract_wk(series, variance, **options))

    def test_variance_estimation_requires_a_valid_sample(self):
        for frequency in (4, 12):
            with self.subTest(frequency=frequency), self.assertRaisesRegex(ValueError, "three years"):
                pykalos.seats_extract_wk([1.] * (3 * frequency - 1), 0, frequency=frequency)
        with self.assertRaisesRegex(ValueError, "positive residual degrees of freedom"):
            pykalos.seats_extract_wk([1.] * 12, 0, frequency=4, d=2, bd=2,
                                     theta=[-.45], btheta=[-.35])
        for variance in (0, 1):
            with self.subTest(variance=variance), self.assertRaisesRegex(ValueError, "positive"):
                pykalos.seats_extract_wk([10.] * 95 + [0.], variance, log=True)
            with self.subTest(variance=variance), self.assertRaisesRegex(ValueError, "finite"):
                pykalos.seats_extract_wk([10.] * 95 + [float("inf")], variance)

    def test_fitted_tramo(self):
        fitted = dict(grouped_records("bridge.txt"))
        accepted = approximated = points = 0
        for cid, records in grouped_records("merge-x86_64.txt"):
            with self.subTest(case=cid):
                options = fitted_arguments(fitted[cid])
                header = records[0]
                options.update(backcast=int(header[4]), forecast=int(header[6]))
                approximated += header[10] == "true"
                result = pykalos.seats_from_tramo(**options)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["model_approximated"], header[10] == "true")
                self.assertIsNotNone(result["effective_model"])
                for key, phase in (("wk", "final"), ("merged", "merged")):
                    rows = [row for row in records if row[0] == key]
                    points += check_hex_rows(self, result[phase], rows)
                accepted += 1
        self.assertEqual((accepted, approximated, points), (6, 2, 11343))

    def test_quarterly_tc_removal_and_restoration(self):
        baseline = [100 + i + i % 7 for i in range(72)]
        options = dict(ssq=240, effective=67, estimated=2, d=1, bd=1, theta=[-.5], btheta=[-.4],
                       frequency=4, start_month=2, forecast=4, backcast=3)
        clean = pykalos.seats_from_tramo(baseline, **options)
        # TRAMO applies 0.7 once per quarter, including after the sample.
        observed = [10., 7., 4.9]
        series = baseline.copy()
        series[-3:] = [x + effect for x, effect in zip(series[-3:], observed, strict=True)]
        fit = pykalos.seats_from_tramo(series, outliers=[dict(type="TC", position=69, coefficient=10.)], **options)
        self.assertEqual(fit["status"], "ok")
        self.assertEqual(fit["final"], clean["final"])
        for component in ("Irregular", "SeasonallyAdjusted", "Series"):
            for kind, expected in (("Backcast", [0.] * 3), ("Value", [0.] * 69 + observed),
                                   ("Forecast", [3.43, 2.401, 1.6807, 1.17649])):
                with self.subTest(component=component, kind=kind):
                    rows = [next(row["values"] for row in result["merged"]
                                 if row["component"] == component and row["information"] == kind)
                            for result in (fit, clean)]
                    for actual, original, effect in zip(*rows, expected, strict=True):
                        self.assertAlmostEqual(actual - original, effect, delta=1e-12)

    def test_request_boundary(self):
        data = [1.] * 96
        for arguments in (dict(d=False), dict(d=1.0), dict(forecast=-(2**30)), dict(start_month=13),
                          dict(log="false"), dict(phi=[float("nan")]), dict(rmod=float("inf")),
                          dict(approximation="unknown")):
            with self.subTest(arguments=arguments), self.assertRaises((ValueError, TypeError)):
                pykalos.seats_extract_wk(data, 1, **arguments)
        with self.assertRaisesRegex(ValueError, "positive"):
            pykalos.seats_extract_wk([-1.]*96, 1, log=True)
        options = fitted_arguments(grouped_records("bridge.txt")[0][1])
        for changes, reason in ((dict(ssq=0), "likelihood"), (dict(effective=1), "likelihood"),
                                (dict(outliers=[dict(type="SO", position=0, coefficient=1.)]), "AO, LS or TC"),
                                (dict(outliers=[dict(type="TC", position=0, coefficient=1., decay=0.8)]), "fields"),
                                (dict(outliers=[dict(type="AO", position=-1, coefficient=1.)]), "position")):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, reason):
                pykalos.seats_from_tramo(**(options | changes))


class SeatsDiagnostics(unittest.TestCase):
    """JDemetra+ 3.9.0 SeatsTests.wkDiagnostics on AirPassengers."""

    @classmethod
    def setUpClass(cls):
        _, *data = (EVIDENCE / "x13-refusal-jvm-profiles" / "air.csv").read_text().splitlines()
        cls.air = list(map(float, data))

    def test_validation_retry_and_noise_report_the_extraction_model(self):
        opts = dict(d=1, bd=1, theta=[-.99])
        clipped = pykalos.seats_extract_wk(self.air, 1, btheta=[-.4], **opts)
        self.assertTrue(clipped["parameters_cut_off"])
        self.assertFalse(clipped["model_changed"])
        self.assertEqual(clipped["effective_model"], dict(
            period=12, p=0, d=1, q=1, bp=0, bd=1, bq=1, phi=[], bphi=[], theta=[-.95], btheta=[-.4],
            mean_correction=True, log=False, innovation_variance=1., noise_variance=0.))
        retry = pykalos.seats_extract_wk(self.air, 1, btheta=[.8], **opts)
        self.assertTrue(retry["parameters_cut_off"])
        self.assertTrue(retry["model_approximated"])
        self.assertTrue(retry["model_changed"])
        self.assertFalse(retry["noisy_model_used"])
        replacement = pykalos.seats_extract_wk(self.air, 1, d=1, bd=1, theta=[-.95], btheta=[-.1])
        for field in ("effective_model", "initial", "final", "diagnostics"):
            self.assertEqual(retry[field], replacement[field])

        noisy = pykalos.seats_extract_wk(self.air, 1, d=1, bd=1, phi=[-.4], theta=[-.9],
                                        btheta=[.8], approximation="noisy")
        self.assertFalse(noisy["parameters_cut_off"])
        self.assertFalse(noisy["model_approximated"])
        self.assertTrue(noisy["noisy_model_used"])
        self.assertTrue(noisy["model_changed"])
        self.assertEqual(noisy["effective_model"]["phi"], [-.4])
        self.assertAlmostEqual(noisy["effective_model"]["noise_variance"], 1.6030244250027492, delta=1e-8)

    def test_kalman_trend_uncertainty_with_backcasts(self):
        # Backcasts supply no observations. The first trend standard error
        # should stay at the no-backcast value for an integrated airline.
        for backcast in (0, 12, 24, 48):
            with self.subTest(backcast=backcast):
                result = pykalos.seats_extract_wk(
                    self.air, 13, d=1, bd=1, theta=[-.45], btheta=[-.35], mean_correction=True,
                    start_year=1949, method="kalman_smoother", backcast=backcast)
                trend, = (row for row in result["initial"]
                          if row["component"] == "Trend" and row["information"] == "Stdev")
                self.assertAlmostEqual(trend["values"][0], 1.8001376059895176, delta=1e-6)

    def test_rsa0_observed_sample_and_fitted_model(self):
        fit = pykalos.tramoseats_fit(self.air, start_year=1949)
        expected = {
            "seasonal_variance": (133, .969469543797566, .801074020669041, .246103119476293, .493818690096755),
            "irregular_variance": (144, .044581880030827, .047948813544774, .007522273143688, .654445352427223),
            "cross_correlation": (133, .058595148575801, .065431443011256, .054330332112063, .899867823514245),
        }
        tests = fit["diagnostics"]["seats_wk"]
        self.assertEqual(tests.keys(), expected.keys())
        fields = ("estimate", "theory", "standard_error", "p_value")
        for name, (n, *values) in expected.items():
            test = tests[name]
            self.assertEqual(set(test), {"status", "n", *fields})
            self.assertEqual((test["status"], test["n"]), ("available", n))
            for key, value in zip(fields, values, strict=True):
                self.assertAlmostEqual(test[key], value, delta=1e-8, msg=f"{name}.{key}")

        model, likelihood = fit["model"], fit["likelihood"]
        options = dict(start_year=1949, d=1, bd=1, theta=model["theta"], btheta=model["btheta"], forecast=0)
        raw = pykalos.seats_extract_wk(self.air, model["innovation_variance"], **options)
        bridge = pykalos.seats_from_tramo(self.air, likelihood["ssq"], likelihood["effective"],
                                           likelihood["estimated"], **options)
        for result in (raw, bridge):
            self.assertEqual(result["diagnostics"]["seats_wk"], tests)
            self.assertEqual(result["effective_model"], fit["effective_model"])

    def test_stock_p_values_and_sibling_diagnostics(self):
        for template, seasonal, irregular, cross in (
            ("RSA1", .424658880426624, .604646132680151, .888638630001313),
            ("RSA2", .691740568136080, .436653142903066, .699825865738659),
            ("RSA3", .418629208340947, .643605427742696, .893691961430007),
            ("RSA4", .603455678593950, .589765714370172, .657914754673486),
            ("RSA5", .418629208340947, .643605427742696, .893691961430007),
            ("RSAfull", .586761916555299, .575978642763878, .645758256957604),
        ):
            with self.subTest(template=template):
                fit = pykalos.tramoseats_fit(self.air, start_year=1949, template=template)
                diagnostics = fit["diagnostics"]
                self.assertIn("combined_seasonality", diagnostics)
                self.assertIn("td.ftest.sa", diagnostics)
                tests = diagnostics["seats_wk"]
                self.assertAlmostEqual(tests["seasonal_variance"]["p_value"], seasonal, delta=1e-8)
                self.assertAlmostEqual(tests["irregular_variance"]["p_value"], irregular, delta=1e-8)
                self.assertAlmostEqual(tests["cross_correlation"]["p_value"], cross, delta=1e-8)

    def test_quarterly(self):
        totals = [sum(self.air[i:i+3]) for i in range(0, len(self.air), 3)]
        fit = pykalos.tramoseats_fit(totals, start_year=1949, frequency=4, template="RSA3", forecast=4)
        self.assertEqual(fit["effective_model"]["period"], 4)
        tests = fit["diagnostics"]["seats_wk"]
        for name, n, p in (("seasonal_variance", 45, .815247313109145),
                           ("irregular_variance", 48, .522497520188935),
                           ("cross_correlation", 45, .982091007436025)):
            self.assertEqual(tests[name]["n"], n)
            self.assertAlmostEqual(tests[name]["p_value"], p, delta=1e-8)

    def test_quarterly_forecast_dates(self):
        totals = [sum(self.air[i:i+3]) for i in range(0, len(self.air), 3)]
        for period in range(1, 5):
            with self.subTest(period=period):
                fit = pykalos.tramoseats_fit(totals, start_year=1949, start_month=period, frequency=4)
                self.assertEqual(fit["series_forecast_domain"],
                                 dict(start_year=1961, start_month=period, length=8))
                row, = (r for r in fit["merged"]
                        if r["component"] == "Series" and r["information"] == "Forecast")
                self.assertEqual((row["start_year"], row["start_month"], len(row["values"])),
                                 (1961, 3 * (period - 1) + 1, 8))

    def test_missing_seasonal_component(self):
        result = pykalos.seats_extract_wk(self.air, 1, d=1, theta=[-.3], mean_correction=False)
        tests = result["diagnostics"]["seats_wk"]
        self.assertEqual(tests["irregular_variance"]["status"], "available")
        for key in ("seasonal_variance", "cross_correlation"):
            self.assertEqual(tests[key], dict(status="unavailable", n=0, estimate=None,
                                              theory=None, standard_error=None, p_value=None))


def check_hex_rows(test, actual, records):
    test.assertEqual(len(actual), len(records))
    count = 0
    for row, tokens in zip(actual, records):
        test.assertEqual((row["component"], row["information"]), tuple(tokens[1:3]))
        test.assertEqual((row["start_year"], row["start_month"]), tuple(map(int, tokens[3:5])))
        test.assertEqual(len(row["values"]), int(tokens[5]))
        test.assertEqual(bits(row["values"]), bytes.fromhex("".join(tokens[6:])))
        count += len(row["values"])
    return count
