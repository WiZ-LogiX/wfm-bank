from __future__ import annotations

import unittest
from decimal import Decimal

from wfm_calculations import (
    CalculationError,
    CalculationStatus,
    CalculationValidationError,
    REGISTRY,
    apply_shrinkage,
    calculate_adherence,
    calculate_availability,
    calculate_base_fte,
    calculate_conformance,
    calculate_coverage_rate,
    calculate_direct_cost_pph,
    calculate_effective_aht,
    calculate_erlang_c_metrics,
    calculate_erlang_c_staffing,
    calculate_estimated_gross_margin,
    calculate_fte_with_shrinkage,
    calculate_gross_margin_sensitivity,
    calculate_hourly_waterfall_forward,
    calculate_hourly_waterfall_reverse,
    calculate_multi_tier_shrinkage,
    calculate_occupancy,
    calculate_required_production_hours,
    calculate_scheduling_efficiency,
    calculate_shrinkage_hours,
    calculate_shrinkage_rate,
    calculate_traffic_intensity,
    calculate_utilization,
    calculate_workload,
    erlang_c_asa,
    erlang_c_probability,
    erlang_c_service_level,
    execute_calculation,
    format_decimal,
    headcount_to_fte,
)


class ShrinkageCalculationsTests(unittest.TestCase):
    def test_calculate_shrinkage_rate_normal(self) -> None:
        result = calculate_shrinkage_rate(shrinkage_hours=20, base_hours=100)
        self.assertEqual(result.status, CalculationStatus.CALCULATED)
        self.assertEqual(result.result, Decimal("0.2"))
        self.assertEqual(result.outputs["shrinkage_percentage"], "20%")
        self.assertEqual(len(result.calculation_steps), 3)

    def test_calculate_shrinkage_rate_boundary_and_zeros(self) -> None:
        zero_res = calculate_shrinkage_rate(shrinkage_hours=0, base_hours=100)
        self.assertEqual(zero_res.result, Decimal("0"))
        self.assertEqual(zero_res.outputs["shrinkage_percentage"], "0%")

        full_res = calculate_shrinkage_rate(shrinkage_hours=100, base_hours=100)
        self.assertEqual(full_res.result, Decimal("1"))
        self.assertEqual(full_res.outputs["shrinkage_percentage"], "100%")

    def test_calculate_shrinkage_rate_validation(self) -> None:
        with self.assertRaises(CalculationValidationError):
            calculate_shrinkage_rate(shrinkage_hours=120, base_hours=100)

        with self.assertRaises(CalculationValidationError):
            calculate_shrinkage_rate(shrinkage_hours=-5, base_hours=100)

        with self.assertRaises(CalculationValidationError):
            calculate_shrinkage_rate(shrinkage_hours=20, base_hours=0)

    def test_calculate_shrinkage_hours(self) -> None:
        result = calculate_shrinkage_hours(net_hours=80, shrinkage_rate=Decimal("0.20"))
        self.assertEqual(result.result, Decimal("20"))
        self.assertEqual(result.outputs["gross_hours"], Decimal("100"))

    def test_apply_shrinkage_single_tier(self) -> None:
        res = apply_shrinkage(net_value=100, shrinkage_rate="20%")
        self.assertEqual(res.result, Decimal("125"))
        self.assertEqual(res.outputs["shrinkage_amount"], Decimal("25"))

        zero_res = apply_shrinkage(net_value=100, shrinkage_rate=0)
        self.assertEqual(zero_res.result, Decimal("100"))

        with self.assertRaises(CalculationValidationError):
            apply_shrinkage(net_value=100, shrinkage_rate=Decimal("1.0"))

    def test_multi_tier_compound_shrinkage(self) -> None:
        # Net=100, S_in=10%, S_unplanned=5%, S_planned=10%
        # Retention = 0.90 * 0.95 * 0.90 = 0.7695
        # Gross = 100 / 0.7695 = 129.9545159...
        # Compound rate = 1 - 0.7695 = 0.2305 (23.05%)
        res = calculate_multi_tier_shrinkage(
            net_value=100,
            in_office_rate=Decimal("0.10"),
            unplanned_out_rate=Decimal("0.05"),
            planned_out_rate=Decimal("0.10"),
        )
        self.assertEqual(res.status, CalculationStatus.CALCULATED)
        self.assertEqual(format_decimal(res.result, 4), "129.9545")
        self.assertEqual(res.outputs["effective_shrinkage_percentage"], "23.05%")
        self.assertEqual(res.outputs["combined_retention_factor"], Decimal("0.7695"))


class StaffingCalculationsTests(unittest.TestCase):
    def test_calculate_base_fte(self) -> None:
        res = calculate_base_fte(workload_minutes=3000, interval_minutes=60)
        self.assertEqual(res.result, Decimal("50"))

        with self.assertRaises(CalculationValidationError):
            calculate_base_fte(workload_minutes=3000, interval_minutes=0)

    def test_calculate_fte_with_shrinkage(self) -> None:
        # Test exact parity with existing benchmark: 1000 workload, 300s (5m) AHT, 60m interval, 30% shrinkage
        res = calculate_fte_with_shrinkage(
            workload=1000,
            aht_minutes=5,
            interval_minutes=60,
            shrinkage_rate=Decimal("0.30"),
        )
        self.assertEqual(format_decimal(res.result, 4), "119.0476")
        self.assertEqual(len(res.calculation_steps), 3)

    def test_headcount_to_fte(self) -> None:
        res = headcount_to_fte(headcount=100, contract_hours_per_week=30, standard_fte_weekly_hours=40)
        self.assertEqual(res.result, Decimal("75"))

    def test_calculate_coverage_rate(self) -> None:
        under = calculate_coverage_rate(capacity=90, requirement=100)
        self.assertEqual(under.result, Decimal("0.9"))
        self.assertEqual(under.outputs["status"], "UNDER_STAFFED")

        balanced = calculate_coverage_rate(capacity=100, requirement=100)
        self.assertEqual(balanced.result, Decimal("1.0"))
        self.assertEqual(balanced.outputs["status"], "BALANCED")

        over = calculate_coverage_rate(capacity=110, requirement=100)
        self.assertEqual(over.result, Decimal("1.1"))
        self.assertEqual(over.outputs["status"], "OVER_STAFFED")


class WorkloadCalculationsTests(unittest.TestCase):
    def test_calculate_effective_aht_voice_and_concurrency(self) -> None:
        voice = calculate_effective_aht(talk_time=240, hold_time=30, acw_time=30, concurrency=1.0)
        self.assertEqual(voice.result, Decimal("300"))

        chat = calculate_effective_aht(talk_time=300, hold_time=60, acw_time=60, concurrency=2.0)
        self.assertEqual(chat.result, Decimal("210"))

        with self.assertRaises(CalculationValidationError):
            calculate_effective_aht(talk_time=100, concurrency=0.5)

    def test_calculate_traffic_intensity_erlangs(self) -> None:
        res = calculate_traffic_intensity(volume=600, aht_seconds=180, interval_seconds=3600)
        self.assertEqual(res.result, Decimal("30"))
        self.assertEqual(res.outputs["workload_hours"], Decimal("30"))

    def test_calculate_workload_comprehensive(self) -> None:
        res = calculate_workload(
            offered_volume=1000,
            aht_seconds=240,
            abandonment_rate=Decimal("0.05"),
            concurrency=Decimal("1.0"),
            interval_seconds=3600,
        )
        self.assertEqual(res.outputs["handled_volume"], Decimal("950"))
        self.assertEqual(res.outputs["abandoned_volume"], Decimal("50"))
        # 950 * 240 = 228,000s = 63.3333 hrs = 63.3333 Erlangs
        self.assertEqual(format_decimal(res.result, 4), "63.3333")
        self.assertEqual(format_decimal(res.outputs["traffic_intensity_erlangs"], 4), "63.3333")


class OccupancyCalculationsTests(unittest.TestCase):
    def test_calculate_occupancy_and_availability(self) -> None:
        occ = calculate_occupancy(transaction_hours=85, production_hours=100)
        self.assertEqual(occ.result, Decimal("0.85"))
        self.assertEqual(occ.outputs["occupancy_percentage"], "85%")
        self.assertEqual(occ.outputs["availability_percentage"], "15%")
        self.assertEqual(occ.outputs["available_hours"], Decimal("15"))

        with self.assertRaises(CalculationValidationError):
            calculate_occupancy(transaction_hours=110, production_hours=100)

    def test_calculate_availability(self) -> None:
        avail = calculate_availability(available_hours=20, production_hours=100)
        self.assertEqual(avail.result, Decimal("0.2"))
        self.assertEqual(avail.outputs["occupancy_rate"], Decimal("0.8"))

    def test_calculate_required_production_hours(self) -> None:
        req = calculate_required_production_hours(transaction_hours=85, target_occupancy=Decimal("0.85"))
        self.assertEqual(req.result, Decimal("100"))

    def test_calculate_utilization_vs_occupancy_distinction(self) -> None:
        util = calculate_utilization(production_hours=85, present_hours=100)
        self.assertEqual(util.result, Decimal("0.85"))
        self.assertEqual(util.outputs["in_office_shrinkage_hours"], Decimal("15"))
        self.assertEqual(util.outputs["in_office_shrinkage_rate"], Decimal("0.15"))


class ErlangCCalculationsTests(unittest.TestCase):
    def test_erlang_c_textbook_benchmark(self) -> None:
        # Standard queueing theory benchmark: u = 10 Erlangs, m = 12 agents
        pw = erlang_c_probability(agents=12, traffic_intensity=10.0)
        self.assertAlmostEqual(pw, 0.4494, places=3)

        # Service level at 20s with AHT=180s
        sl = erlang_c_service_level(agents=12, traffic_intensity=10.0, aht_seconds=180.0, target_seconds=20.0)
        self.assertAlmostEqual(sl, 0.6402, places=3)

        # ASA
        asa = erlang_c_asa(agents=12, traffic_intensity=10.0, aht_seconds=180.0)
        self.assertAlmostEqual(asa, 40.44, places=1)

    def test_erlang_c_zero_and_boundary_traffic(self) -> None:
        self.assertEqual(erlang_c_probability(agents=5, traffic_intensity=0.0), 0.0)
        self.assertEqual(
            erlang_c_service_level(agents=5, traffic_intensity=0.0, aht_seconds=180.0, target_seconds=20.0),
            1.0,
        )

    def test_erlang_c_stability_boundary(self) -> None:
        """m == u is unstable; the error names the minimum stable staffing, and m = u + 1 calculates."""
        with self.assertRaises(CalculationValidationError) as ctx:
            calculate_erlang_c_metrics(agents=20, traffic_intensity=20, aht_seconds=180)
        message = str(ctx.exception)
        self.assertIn("minimum stable staffing is 21 agents", message)

        res = calculate_erlang_c_metrics(agents=21, traffic_intensity=20, aht_seconds=180)
        self.assertEqual(res.status, CalculationStatus.CALCULATED)
        self.assertEqual(res.outputs["minimum_stable_agents"], 21)

    def test_erlang_c_extreme_scale_numerical_stability(self) -> None:
        # High traffic: u = 500 Erlangs, m = 530 agents.
        # Direct formula would overflow float (500^530 > 10^1400); log-sum-exp must succeed without overflow.
        pw = erlang_c_probability(agents=530, traffic_intensity=500.0)
        self.assertTrue(0.0 < pw < 1.0)
        self.assertAlmostEqual(pw, 0.1227, places=3)

    def test_calculate_erlang_c_staffing_sizing(self) -> None:
        # u = 10 Erlangs, AHT = 180s, target = 80% within 20s
        res = calculate_erlang_c_staffing(
            traffic_intensity=10.0,
            aht_seconds=180.0,
            target_seconds=20.0,
            target_service_level=Decimal("0.80"),
        )
        self.assertEqual(res.status, CalculationStatus.CALCULATED)
        # 12 agents yielded 64.0%; 13 agents yielded 79.56% (<80%); 14 agents meets 88.84% (>=80%)
        self.assertEqual(res.result, 14)
        self.assertGreaterEqual(res.outputs["achieved_service_level"], Decimal("0.80"))

    def test_calculate_erlang_c_staffing_with_max_occupancy_constraint(self) -> None:
        # u = 10 Erlangs, target SL 80% (needs 13 agents), but max occupancy = 70% (requires ceil(10/0.7) = 15 agents)
        res = calculate_erlang_c_staffing(
            traffic_intensity=10.0,
            aht_seconds=180.0,
            target_seconds=20.0,
            target_service_level=Decimal("0.80"),
            max_occupancy=Decimal("0.70"),
        )
        self.assertEqual(res.result, 15)
        self.assertLessEqual(res.outputs["achieved_occupancy"], Decimal("0.70"))


class AdherenceConformanceTests(unittest.TestCase):
    def test_calculate_adherence(self) -> None:
        res = calculate_adherence(adherent_minutes=450, scheduled_minutes=480)
        self.assertEqual(res.result, Decimal("93.75"))
        self.assertEqual(res.outputs["non_adherent_minutes"], Decimal("30"))

        with self.assertRaises(CalculationValidationError):
            calculate_adherence(adherent_minutes=500, scheduled_minutes=480)

    def test_calculate_conformance(self) -> None:
        res = calculate_conformance(actual_work_minutes=510, scheduled_work_minutes=480)
        self.assertEqual(res.result, Decimal("106.25"))
        self.assertEqual(res.outputs["variance_minutes"], Decimal("30"))


class SchedulingEfficiencyTests(unittest.TestCase):
    def test_calculate_scheduling_efficiency(self) -> None:
        # 4 intervals:
        # int 1: req=10, sch=10 (cov 100% -> in band)
        # int 2: req=10, sch=9  (cov 90%  -> in band)
        # int 3: req=10, sch=14 (cov 140% -> over, out of band)
        # int 4: req=10, sch=7  (cov 70%  -> under, out of band)
        intervals = [
            {"required": 10, "scheduled": 10},
            {"required": 10, "scheduled": 9},
            {"required": 10, "scheduled": 14},
            {"required": 10, "scheduled": 7},
        ]
        res = calculate_scheduling_efficiency(intervals, tolerance_band_low="85%", tolerance_band_high="115%")
        self.assertEqual(res.result, Decimal("50"))  # 2 of 4 in band = 50%
        self.assertEqual(res.outputs["intervals_in_band"], 2)
        self.assertEqual(res.outputs["total_intervals"], 4)
        # Total req = 40. Total sch = 40. Over = 0 + 0 + 4 + 0 = 4. Under = 0 + 1 + 0 + 3 = 4.
        self.assertEqual(res.outputs["total_over_hours"], Decimal("4"))
        self.assertEqual(res.outputs["over_percentage"], Decimal("10"))  # 4/40 = 10%
        self.assertEqual(res.outputs["total_under_hours"], Decimal("4"))
        self.assertEqual(res.outputs["under_percentage"], Decimal("10"))  # 4/40 = 10%

    def test_calculate_scheduling_efficiency_validation(self) -> None:
        with self.assertRaises(CalculationValidationError):
            calculate_scheduling_efficiency([])

        with self.assertRaises(CalculationValidationError):
            calculate_scheduling_efficiency([(10, 10)], tolerance_band_low="1.10", tolerance_band_high="0.90")


class HourlyWaterfallTests(unittest.TestCase):
    def test_forward_waterfall_and_reverse_roundtrip(self) -> None:
        # Run forward waterfall
        fwd = calculate_hourly_waterfall_forward(
            offered_volume=10000,
            aht_seconds=240,
            abandonment_rate=Decimal("0.05"),
            concurrency=Decimal("1.0"),
            occupancy_rate=Decimal("0.85"),
            in_office_shrinkage=Decimal("0.10"),
            unplanned_out_shrinkage=Decimal("0.05"),
            planned_out_shrinkage=Decimal("0.10"),
            weekly_fte_hours=Decimal("40.0"),
        )
        self.assertEqual(fwd.status, CalculationStatus.CALCULATED)
        lines = fwd.outputs["waterfall_lines"]
        self.assertEqual(lines["A_offered_volume"], Decimal("10000"))
        self.assertEqual(lines["B_abandoned_volume"], Decimal("500"))
        self.assertEqual(lines["C_handled_volume"], Decimal("9500"))
        # Effective AHT = 240. Tx hours = 9500 * 240 / 3600 = 633.3333 hrs
        self.assertEqual(format_decimal(lines["G_transaction_hours"], 4), "633.3333")

        gross_hours = fwd.result

        # Run reverse waterfall with the exact Gross Scheduled Hours produced by forward
        rev = calculate_hourly_waterfall_reverse(
            gross_scheduled_hours=gross_hours,
            aht_seconds=240,
            abandonment_rate=Decimal("0.05"),
            concurrency=Decimal("1.0"),
            occupancy_rate=Decimal("0.85"),
            in_office_shrinkage=Decimal("0.10"),
            unplanned_out_shrinkage=Decimal("0.05"),
            planned_out_shrinkage=Decimal("0.10"),
            weekly_fte_hours=Decimal("40.0"),
        )
        self.assertEqual(rev.status, CalculationStatus.CALCULATED)
        # Capable offered volume should reproduce 10000 within 1 contact
        self.assertAlmostEqual(float(rev.result), 10000.0, places=1)
        self.assertAlmostEqual(float(rev.outputs["capable_handled_volume"]), 9500.0, places=1)


class FinancialCalculationsTests(unittest.TestCase):
    def test_calculate_direct_cost_pph(self) -> None:
        res = calculate_direct_cost_pph(total_direct_costs=150000, paid_present_hours=10000, currency="EUR")
        self.assertEqual(res.result, Decimal("15"))
        self.assertEqual(res.result_unit, "EUR/hour")

    def test_calculate_estimated_gross_margin(self) -> None:
        res = calculate_estimated_gross_margin(net_revenue=200000, direct_costs=150000, currency="USD")
        self.assertEqual(res.result, Decimal("25"))  # 50,000 / 200,000 = 25%
        self.assertEqual(res.outputs["gross_margin_amount"], Decimal("50000"))

    def test_calculate_gross_margin_sensitivity(self) -> None:
        # Baseline: Rev $200k, 10,000 Present hrs @ $15/hr = $150k cost -> 25% GM ($50k)
        # AHT reduced by 5%, Shrinkage reduced by 2%
        res = calculate_gross_margin_sensitivity(
            baseline_revenue=200000,
            baseline_present_hours=10000,
            direct_cost_per_pph=15,
            aht_reduction_pct=Decimal("0.05"),
            shrinkage_reduction_pct=Decimal("0.02"),
        )
        self.assertEqual(res.outputs["baseline_gross_margin_percentage"], Decimal("25"))
        self.assertGreater(res.outputs["projected_gross_margin_percentage"], Decimal("25"))
        self.assertGreater(res.outputs["cost_savings"], Decimal("0"))


class RegistryAndExecutionTests(unittest.TestCase):
    def test_registry_contains_all_core_calculators(self) -> None:
        self.assertIn("calculate_shrinkage_rate", REGISTRY)
        self.assertIn("apply_shrinkage", REGISTRY)
        self.assertIn("fte_with_shrinkage", REGISTRY)
        self.assertIn("coverage_rate", REGISTRY)
        self.assertIn("calculate_workload", REGISTRY)
        self.assertIn("calculate_occupancy", REGISTRY)
        self.assertIn("erlang_c_staffing", REGISTRY)
        self.assertIn("calculate_adherence", REGISTRY)
        self.assertIn("calculate_scheduling_efficiency", REGISTRY)
        self.assertIn("calculate_hourly_waterfall_forward", REGISTRY)
        self.assertIn("calculate_direct_cost_pph", REGISTRY)

    def test_execute_calculation_generic_runner(self) -> None:
        res = execute_calculation("apply_shrinkage", net_value=80, shrinkage_rate=Decimal("0.20"))
        self.assertEqual(res.result, Decimal("100"))

    def test_execute_calculation_rejects_unknown(self) -> None:
        with self.assertRaises(CalculationError):
            execute_calculation("non_existent_calc")

    def test_execute_calculation_missing_arguments_raises_validation_error(self) -> None:
        with self.assertRaises(CalculationValidationError):
            execute_calculation("apply_shrinkage")


if __name__ == "__main__":
    unittest.main()
