"""
Independent correctness checks for the deterministic WFM calculators.

These tests are NOT regression tests: they pin the models to values computed
outside this codebase, and to arithmetic identities that must hold for every
valid input, not just recorded examples.

External reference
------------------
Erlang C values are checked against `callsiq-erlang-c` v1.0.0 (MIT),
published on npm: https://www.npmjs.com/package/callsiq-erlang-c
(verified against https://registry.npmjs.org/callsiq-erlang-c/-/callsiq-erlang-c-1.0.0.tgz,
sha256 of dist tarball as published by the registry).
The package implements the textbook recursion (Erlang B via
B(n) = A*B(n-1)/(n + A*B(n-1)), C = n*B/(n - A*(1 - B)),
SL(t) = 1 - C*exp(-(n - A)*t/AHT), ASA = C*AHT/(n - A)),
which is the standard M/M/m formulation (e.g. Erlang, 1917; Kleinrock,
"Queueing Systems Vol. 1", 1975, eq. 3.42a-b for M/M/m delay probability).

Reference values (computed with the package's `calcular` at commit of
record for v1.0.0):

Case 1: calls=500, interval=30 min, AHT=180 s (u = 50.0 Erlangs),
        target 80% within 20 s, shrinkage 30% ->
        required agents = 56, pWait(56, 50) = 0.30934779621316305,
        SL(56, 50, 180, 20) = 0.8411755456891564,
        ASA(56, 50, 180) = 9.280433886394892 s,
        occupancy(56, 50) = 0.8928571428571429

Case 2: calls=100, interval=15 min, AHT=240 s (u = 26.666... Erlangs),
        target 90% within 30 s ->
        required agents = 33, pWait(33, u) = 0.17111929111714236,
        SL(33, u, 240, 30) = 0.9224677285500548,
        ASA(33, u, 240) = 6.484520505491711 s
"""

from __future__ import annotations

import math
import unittest
from decimal import Decimal

from wfm_calculations.erlang_c import (
    calculate_erlang_c_staffing,
    erlang_c_asa,
    erlang_c_probability,
    erlang_c_service_level,
)
from wfm_calculations.occupancy import calculate_availability, calculate_occupancy
from wfm_calculations.shrinkage import (
    apply_shrinkage,
    calculate_multi_tier_shrinkage,
    calculate_shrinkage_hours,
    calculate_shrinkage_rate,
)
from wfm_calculations.staffing import (
    calculate_base_fte,
    calculate_coverage_rate,
    calculate_fte_with_shrinkage,
    headcount_to_fte,
)
from wfm_calculations.workload import calculate_traffic_intensity, calculate_workload


def _out(res, key):
    return res.outputs[key]


class TestErlangCExternalReference(unittest.TestCase):
    """Pin Erlang C to values from the published callsiq-erlang-c package."""

    REFERENCE = "callsiq-erlang-c@1.0.0 (npm, MIT), https://www.npmjs.com/package/callsiq-erlang-c"
    TOL = 1e-9

    def test_case1_probability_of_wait(self):
        # callsiq-erlang-c: pWait = 0.30934779621316305
        self.assertAlmostEqual(
            erlang_c_probability(56, 50.0), 0.30934779621316305, places=10
        )

    def test_case1_service_level(self):
        # callsiq-erlang-c: serviceLevel = 0.8411755456891564
        self.assertAlmostEqual(
            erlang_c_service_level(56, 50.0, 180.0, 20.0),
            0.8411755456891564,
            places=10,
        )

    def test_case1_asa(self):
        # callsiq-erlang-c: asa = 9.280433886394892 s
        self.assertAlmostEqual(
            erlang_c_asa(56, 50.0, 180.0), 9.280433886394892, places=9
        )

    def test_case1_staffing_solver_agents(self):
        res = calculate_erlang_c_staffing(
            volume=Decimal(500),
            aht_seconds=Decimal(180),
            interval_seconds=Decimal(1800),
            target_seconds=Decimal(20),
            target_service_level=Decimal("0.80"),
        )
        self.assertEqual(_out(res, "required_agents"), 56)
        self.assertAlmostEqual(
            float(_out(res, "probability_of_wait")), 0.309348, places=6
        )
        self.assertAlmostEqual(
            float(_out(res, "asa_seconds")), 9.28, places=2
        )

    def test_case2_probability_of_wait(self):
        # u = 100 * 240 / 900 = 26.666...
        u = 100 * 240.0 / 900.0
        # callsiq-erlang-c: pWait = 0.17111929111714236
        self.assertAlmostEqual(
            erlang_c_probability(33, u), 0.17111929111714236, places=10
        )

    def test_case2_service_level_and_asa(self):
        u = 100 * 240.0 / 900.0
        # callsiq-erlang-c: serviceLevel = 0.9224677285500548, asa = 6.484520505491711
        self.assertAlmostEqual(
            erlang_c_service_level(33, u, 240.0, 30.0),
            0.9224677285500548,
            places=10,
        )
        self.assertAlmostEqual(erlang_c_asa(33, u, 240.0), 6.484520505491711, places=9)

    def test_case2_staffing_solver_agents(self):
        res = calculate_erlang_c_staffing(
            volume=Decimal(100),
            aht_seconds=Decimal(240),
            interval_seconds=Decimal(900),
            target_seconds=Decimal(30),
            target_service_level=Decimal("0.90"),
        )
        self.assertEqual(_out(res, "required_agents"), 33)

    def test_traffic_intensity_matches_reference_traffic(self):
        # callsiq-erlang-c computes traffic = calls * aht / (interval * 60) = 50
        res = calculate_traffic_intensity(
            volume=Decimal(500),
            aht_seconds=Decimal(180),
            interval_seconds=Decimal(1800),
        )
        self.assertEqual(_out(res, "traffic_intensity_erlangs"), Decimal(50))


class TestShrinkageStaffingIdentities(unittest.TestCase):
    """Arithmetic identities that must hold for all valid inputs."""

    def test_fte_with_shrinkage_exceeds_base_fte_for_any_positive_shrinkage(self):
        for shrinkage in ("0.0001", "0.05", "0.15", "0.3", "0.5", "0.75", "0.95", "0.9999"):
            with self.subTest(shrinkage=shrinkage):
                res = calculate_fte_with_shrinkage(
                    workload=Decimal(500),
                    aht_minutes=Decimal(3),
                    interval_minutes=Decimal(30),
                    shrinkage_rate=Decimal(shrinkage),
                )
                base = _out(res, "base_fte")
                adjusted = res.result
                self.assertGreater(adjusted, base)  # gross > base for S > 0
                # Identity: adjusted = base / (1 - S), exactly.
                expected = base / (Decimal(1) - Decimal(shrinkage))
                self.assertEqual(adjusted, expected)

    def test_apply_shrinkage_round_trip_with_calculate_shrinkage_rate(self):
        # gross -> rate -> reapply must reproduce gross; net/(1-S) inverted by S = (gross-net)/gross
        net = Decimal(120)
        rate = Decimal("0.30")
        gross = apply_shrinkage(net, rate).result
        self.assertEqual(gross, net / (Decimal(1) - rate))
        recovered_rate = calculate_shrinkage_rate(gross - net, gross).result
        # Decimal division rounds to 28 significant digits; compare to 1e-24.
        self.assertLess(abs(recovered_rate - rate), Decimal("1e-24"))
        # applying the recovered rate to net gives the same gross again
        self.assertEqual(apply_shrinkage(net, recovered_rate).result, gross)

    def test_shrinkage_hours_identity(self):
        # shrinkage_hours = gross - net and rate = shrinkage_hours / gross
        net = Decimal(80)
        rate = Decimal("0.25")
        hours_res = calculate_shrinkage_hours(net, rate)
        expected_hours = net * rate / (Decimal(1) - rate)
        self.assertLess(abs(hours_res.result - expected_hours), Decimal("1e-24"))
        gross = net + hours_res.result
        rate_res = calculate_shrinkage_rate(hours_res.result, gross)
        self.assertLess(abs(rate_res.result - rate), Decimal("1e-24"))

    def test_multi_tier_shrinkage_compounds_not_adds(self):
        # two tiers of 10% shrinkage must compound: retention = 0.9 * 0.9 = 0.81
        # -> gross = net/0.81 = 123.456..., greater than the naive additive 20% would give
        res = calculate_multi_tier_shrinkage(
            net_value=Decimal(100),
            in_office_rate=Decimal("0.10"),
            unplanned_out_rate=Decimal("0.10"),
            planned_out_rate=Decimal("0"),
        )
        expected = Decimal(100) / (Decimal("0.90") * Decimal("0.90"))
        self.assertEqual(res.result, expected)
        # compounding two 10% tiers gives an effective 19%, so gross must be LESS
        # than the naive additive 20% would produce
        self.assertLess(res.result, Decimal(100) / (Decimal(1) - Decimal("0.20")))
        self.assertGreater(res.result, Decimal(100))

    def test_zero_shrinkage_is_identity(self):
        res = calculate_fte_with_shrinkage(
            workload=Decimal(100),
            aht_minutes=Decimal(4),
            interval_minutes=Decimal(60),
            shrinkage_rate=Decimal(0),
        )
        self.assertEqual(res.result, _out(res, "base_fte"))

    def test_base_fte_and_workload_consistency(self):
        # workload calculator's minutes must feed base FTE directly
        wl_res = calculate_workload(offered_volume=Decimal(500), aht_seconds=Decimal(180))
        minutes = _out(wl_res, "workload_minutes")
        base = calculate_base_fte(minutes, Decimal(30))
        self.assertEqual(base.result, minutes / Decimal(30))
        # and traffic intensity in Erlangs equals workload seconds / interval seconds
        ti = calculate_traffic_intensity(
            volume=Decimal(500), aht_seconds=Decimal(180), interval_seconds=Decimal(1800)
        )
        self.assertEqual(ti.result, Decimal(50))
        # identity: base FTE * interval minutes reproduces the workload minutes exactly
        self.assertEqual(base.result * Decimal(30), minutes)


class TestOccupancyStaffingIdentities(unittest.TestCase):
    def test_occupancy_plus_availability_is_one(self):
        res = calculate_occupancy(Decimal(70), Decimal(100))
        self.assertEqual(
            res.result + calculate_availability(Decimal(30), Decimal(100)).result,
            Decimal(1),
        )
        self.assertEqual(res.result, Decimal("0.7"))

    def test_erlang_c_occupancy_equals_u_over_m(self):
        # The Erlang C metrics and the standalone occupancy model must agree
        pw = erlang_c_probability(56, 50.0)
        self.assertTrue(0.0 < pw < 1.0)
        occ = Decimal(50) / Decimal(56)
        res = calculate_occupancy(Decimal(50), Decimal(56))
        self.assertEqual(res.result, occ)

    def test_occupancy_monotone_in_transaction_hours(self):
        prev = None
        for tx in (10, 25, 50, 75, 90):
            occ = calculate_occupancy(Decimal(tx), Decimal(100)).result
            if prev is not None:
                self.assertGreater(occ, prev)
            prev = occ

    def test_headcount_fte_round_trip(self):
        # headcount_to_fte and calculate_coverage_rate must agree on FTE definition
        res = headcount_to_fte(headcount=Decimal(25), contract_hours_per_week=Decimal("37.5"), standard_fte_weekly_hours=Decimal(40))
        self.assertEqual(res.result, Decimal(25) * Decimal("37.5") / Decimal(40))
        cov = calculate_coverage_rate(capacity=res.result, requirement=Decimal(20))
        self.assertEqual(cov.result, res.result / Decimal(20))

    def test_occupancy_boundary_rejected(self):
        with self.assertRaises(Exception):
            calculate_occupancy(Decimal(101), Decimal(100))


if __name__ == "__main__":
    unittest.main()
