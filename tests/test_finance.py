"""Automated unit tests for Stage 4 Corrected Financial Engine (src/finance.py).

Covers all 10 required tests from the correction specification plus validation,
edge-case, and sanity-scenario tests.
"""

from __future__ import annotations

import json
import math
import unittest

from src.finance import calculate_cac, simulate_financials


def _assert_no_nan_or_inf(obj, path="root"):
    if isinstance(obj, float):
        assert not math.isnan(obj), f"NaN found at {path}"
        assert not math.isinf(obj), f"Infinity found at {path}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_nan_or_inf(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_no_nan_or_inf(v, f"{path}[{i}]")


class TestFinanceEngine(unittest.TestCase):
    # TEST 1: GST-INCLUSIVE SELLING PRICE
    def test_01_gst_inclusive_selling_price(self):
        r = simulate_financials(selling_price_inr=1180, gst_rate_pct=18, price_includes_gst=True)
        self.assertEqual(r["customer_price_inr"], 1180.0)
        self.assertEqual(r["net_selling_price_inr"], 1000.0)
        self.assertEqual(r["output_gst_per_unit_inr"], 180.0)
        # Also verify GST-exclusive mode
        re = simulate_financials(selling_price_inr=1000, gst_rate_pct=18, price_includes_gst=False)
        self.assertEqual(re["net_selling_price_inr"], 1000.0)
        self.assertEqual(re["output_gst_per_unit_inr"], 180.0)
        self.assertEqual(re["customer_price_inr"], 1180.0)
        # Also verify unregistered business
        ru = simulate_financials(selling_price_inr=1000, gst_rate_pct=18, gst_registered=False)
        self.assertEqual(ru["output_gst_per_unit_inr"], 0.0)
        self.assertEqual(ru["net_selling_price_inr"], 1000.0)
        self.assertEqual(ru["net_gst_payable_inr"], 0.0)

    # TEST 2: GROSS PROFIT
    def test_02_gross_profit(self):
        r = simulate_financials(selling_price_inr=1180, gst_rate_pct=18, price_includes_gst=True, cogs_per_unit_inr=250)
        self.assertEqual(r["net_selling_price_inr"], 1000.0)
        self.assertEqual(r["gross_profit_per_unit_inr"], 750.0)
        self.assertEqual(r["gross_margin_pct"], 75.0)

    # TEST 3: CONTRIBUTION
    def test_03_contribution(self):
        r = simulate_financials(
            selling_price_inr=1000,
            gst_rate_pct=0,
            cogs_per_unit_inr=250,
            packaging_per_unit_inr=50,
            shipping_per_unit_inr=50,
            platform_fee_pct=0,
            platform_fee_fixed_inr=50,
            platform_fee_includes_gateway=True,
            fulfilment_fee_per_unit_inr=0,
            expected_return_cost_per_unit_inr=0,
            other_variable_cost_per_unit_inr=0,
        )
        self.assertEqual(r["variable_cost_per_unit_inr"], 400.0)
        self.assertEqual(r["contribution_ex_cac_inr"], 600.0)
        self.assertEqual(r["unit_economics"]["contribution_margin_pct"], 60.0)
        # Gateway fee must NOT double-count when platform_fee_includes_gateway=True
        self.assertEqual(r["unit_economics"]["payment_gateway_fee_per_unit_inr"], 0.0)

    # TEST 4: BREAK-EVEN
    def test_04_break_even(self):
        r = simulate_financials(
            selling_price_inr=1000,
            gst_rate_pct=0,
            cogs_per_unit_inr=250,
            packaging_per_unit_inr=50,
            shipping_per_unit_inr=100,
            platform_fee_pct=0,
            platform_fee_includes_gateway=True,
            expected_return_cost_per_unit_inr=0,
            estimated_new_customer_pct=100,
            estimated_cac_inr=0,
            monthly_fixed_cost_inr=60000,
        )
        self.assertEqual(r["contribution_after_acquisition_inr"], 600.0)
        self.assertEqual(r["break_even_units_incl_acquisition"], 100)
        self.assertEqual(r["break_even_revenue_ex_gst_inr"], 100000.0)
        # Zero fixed cost returns 0 units
        r0 = simulate_financials(selling_price_inr=1000, gst_rate_pct=0, monthly_fixed_cost_inr=0, estimated_cac_inr=0)
        self.assertEqual(r0["break_even_units_incl_acquisition"], 0)

    # TEST 5: NEGATIVE CONTRIBUTION
    def test_05_negative_contribution(self):
        r = simulate_financials(
            selling_price_inr=1000,
            gst_rate_pct=0,
            cogs_per_unit_inr=400,
            packaging_per_unit_inr=0,
            shipping_per_unit_inr=0,
            platform_fee_pct=0,
            platform_fee_includes_gateway=True,
            expected_return_cost_per_unit_inr=0,
            estimated_new_customer_pct=100,
            estimated_cac_inr=700,
            monthly_fixed_cost_inr=20000,
        )
        self.assertEqual(r["contribution_after_acquisition_inr"], -100.0)
        self.assertIsNone(r["break_even_units_incl_acquisition"])
        self.assertIsNone(r["break_even_revenue_ex_gst_inr"])
        self.assertTrue(any("negative" in w.lower() for w in r["warnings"]))

    # TEST 6: CAC
    def test_06_cac(self):
        self.assertEqual(calculate_cac(20000, 100), 200.0)
        self.assertIsNone(calculate_cac(20000, 0))
        # Blended new + repeat CAC check: 50% × ₹200 + 50% × ₹20 = ₹110
        r = simulate_financials(
            selling_price_inr=1000,
            gst_rate_pct=0,
            estimated_new_customer_pct=50,
            estimated_cac_inr=200,
            repeat_order_acquisition_cost_inr=20,
        )
        self.assertEqual(r["expected_cac_per_order_inr"], 110.0)

    # TEST 7: ZERO ADVERTISING BUDGET
    def test_07_zero_advertising_budget(self):
        r = simulate_financials(
            category="Skincare",
            platform="Instagram",
            budget_inr=200000,
            monthly_ad_spend_inr=0,
        )
        for m in r["scenarios"]["base"]["months"]:
            self.assertEqual(m["ad_spend_inr"], 0.0)
            self.assertEqual(m["new_customer_orders"], 0)
        self.assertEqual(r["scenarios"]["base"]["year1_marketing_spend_inr"], 0.0)

    # TEST 8: BUDGET ALLOCATION
    def test_08_budget_allocation(self):
        r = simulate_financials(category="Skincare", platform="Instagram", budget_inr=200000)
        total = sum(item["amount_inr"] for item in r["startup_allocation"]["items"])
        self.assertEqual(round(total, 2), 200000.0)
        self.assertTrue(r["startup_allocation"]["allocation_balanced"])
        # Marketing pool & reserve must NOT be included in initial_launch_expenditure
        expected_init = round(
            200000.0
            - r["startup_allocation"]["allocated_marketing_budget_inr"]
            - r["startup_allocation"]["working_capital_reserve_inr"],
            2,
        )
        self.assertEqual(r["initial_launch_expenditure_inr"], expected_init)

    # TEST 9: PROFIT AND CASH SEPARATION (DELAYED COLLECTION)
    def test_09_profit_and_cash_separation(self):
        r = simulate_financials(
            selling_price_inr=1000,
            gst_rate_pct=0,
            cogs_per_unit_inr=200,
            packaging_per_unit_inr=0,
            shipping_per_unit_inr=0,
            platform_fee_pct=0,
            platform_fee_includes_gateway=True,
            expected_return_cost_per_unit_inr=0,
            monthly_fixed_cost_inr=10000,
            monthly_ad_spend_inr=0,
            initial_monthly_orders=100,
            estimated_new_customer_pct=0,
            customer_payment_collection_delay_days=30,
            supplier_payment_delay_days=0,
        )
        m1 = r["scenarios"]["base"]["months"][0]
        m2 = r["scenarios"]["base"]["months"][1]
        # Revenue recorded in Month 1, cash received delayed to Month 2
        self.assertGreater(m1["revenue_ex_gst_inr"], 0.0)
        self.assertEqual(m1["cash_received_inr"], 0.0)
        self.assertEqual(m2["cash_received_inr"], m1["customer_collections_billed_incl_gst_inr"])
        self.assertNotEqual(m1["operating_profit_inr"], m1["net_cashflow_inr"])

    # TEST 10: JSON VALIDITY (NO NaN / Infinity)
    def test_10_json_validity(self):
        r = simulate_financials(category="Skincare", platform="Instagram", budget_inr=200000, benchmark_price_inr=1150.0)
        _assert_no_nan_or_inf(r)
        serialized = json.dumps(r, allow_nan=False)
        self.assertIsInstance(json.loads(serialized), dict)

    # Extra: Marketing budget cap cannot be exceeded
    def test_marketing_budget_cap(self):
        r = simulate_financials(
            category="Skincare",
            platform="Instagram",
            budget_inr=200000,
            allocated_marketing_budget_override_inr=25000,
            monthly_ad_spend_inr=10000,
        )
        base = r["scenarios"]["base"]
        self.assertEqual(base["year1_marketing_spend_inr"], 25000.0)
        self.assertEqual(base["marketing_budget_remaining_inr"], 0.0)
        self.assertEqual(base["marketing_exhausted_month"], 3)

    # Extra: Input Validation Errors
    def test_input_validation_errors(self):
        with self.assertRaises(ValueError):
            simulate_financials(selling_price_inr=0)
        with self.assertRaises(ValueError):
            simulate_financials(gst_rate_pct=-5)
        with self.assertRaises(ValueError):
            simulate_financials(cogs_per_unit_inr=-10)
        with self.assertRaises(ValueError):
            simulate_financials(estimated_cac_inr=-50)
        with self.assertRaises(ValueError):
            simulate_financials(monthly_fixed_cost_inr=-1000)
        with self.assertRaises(ValueError):
            simulate_financials(monthly_ad_spend_inr=-500)
        with self.assertRaises(ValueError):
            simulate_financials(monthly_growth_rate_pct=900)
        with self.assertRaises(ValueError):
            simulate_financials(
                budget_inr=100000,
                custom_startup_allocation={"inventory_initial_purchase_inr": 50000},
            )

    # Extra: GST ITC & Excess ITC
    def test_gst_itc_tracking(self):
        r = simulate_financials(
            selling_price_inr=1180,
            gst_rate_pct=18,
            price_includes_gst=True,
            input_gst_rate_pct=18,
            input_tax_credit_eligible=True,
            input_tax_credit_eligible_pct=100,
            gst_registered=True,
        )
        g = r["gst_tracking"]
        expected_net = max(0.0, round(g["month1_output_gst_inr"] - g["month1_eligible_input_gst_inr"], 2))
        self.assertEqual(g["month1_net_gst_payable_inr"], expected_net)

    # Extra: Sanity scenarios complete with valid JSON
    def test_sanity_scenarios(self):
        s1 = simulate_financials(category="Skincare", platform="Instagram", budget_inr=200000, benchmark_price_inr=1150.0)
        s2 = simulate_financials(category="Cloud Kitchen", platform="Zomato/Swiggy", budget_inr=300000)
        s3 = simulate_financials(category="Skincare", platform="Marketplace", budget_inr=150000, selling_price_inr=299, cogs_per_unit_inr=120, estimated_cac_inr=220)
        for s in (s1, s2, s3):
            json.dumps(s, allow_nan=False)
        self.assertTrue(s3["unit_economics"]["unit_economics_negative"])
        self.assertIsNone(s3["break_even_units_incl_acquisition"])

    def test_service_agency_archetype_zero_inventory(self):
        r = simulate_financials(
            category="Influencer Ad Agency",
            idea="Launch an influencer marketing agency for D2C brands in Delhi",
            platform="Instagram",
            budget_inr=200000,
        )
        self.assertEqual(r["inputs_resolved"]["category_key"], "service_agency")
        self.assertEqual(r["inputs_resolved"]["business_archetype"], "service_agency")
        self.assertEqual(r["inputs_resolved"]["unit_label"], "client retainers")
        self.assertEqual(r["unit_economics"]["packaging_per_unit_inr"], 0.0)
        self.assertEqual(r["unit_economics"]["shipping_per_unit_inr"], 0.0)
        self.assertEqual(r["working_capital"]["inventory_days"], 0)
        self.assertEqual(r["working_capital"]["inventory_value_inr"], 0.0)
        self.assertEqual(r["startup_allocation"]["sum_check_inr"], 200000.0)

    def test_explicit_business_model_override_any_niche(self):
        r = simulate_financials(
            category="Drone Roof Inspection",
            idea="Inspect commercial roofs with thermal drones",
            business_model="service_agency",
            budget_inr=250000,
        )
        self.assertEqual(r["inputs_resolved"]["business_archetype"], "service_agency")
        self.assertEqual(r["unit_economics"]["packaging_per_unit_inr"], 0.0)
        self.assertEqual(r["unit_economics"]["shipping_per_unit_inr"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
