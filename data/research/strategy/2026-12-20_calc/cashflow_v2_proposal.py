"""PROPOSED replacement for uae_re_models/cashflow.py (strategy agent, 2026-12-20).

Not applied to the owner's repo. Drop-in compatible: the original Assumptions
fields keep their meaning; new fields default to values that change nothing
unless set, EXCEPT the financing block, which is corrected:

  F1  Loan is capped at the purchase balance still unpaid at drawdown
      (off-plan: the handover instalment and later; ready: the price).
      The old code drew price x LTV regardless, paying the investor cash.
  F2  Loan amortises (annuity, bank-style nominal rate compounded monthly),
      outstanding balance repaid at exit. Old code: interest-only.
  F3  Mortgage costs: registration % (DLD 0.25% / ADGM 0.1%), bank
      arrangement %, fixed valuation fee, early-settlement % at exit.
  F4  Fixed exit costs (NOC / admin / trustee) next to the % selling costs.
  F5  lease_up_periods: no rent for N periods after handover (opex still due).
  F6  summarize() adds levered/unlevered IRR, cash-on-cash (year 1 after
      lease-up), break-even exit price (IRR = 0 and IRR = hurdle), peak equity.

Usage: PYTHONPATH=/home/user/uae-real-estate-research/models python3 cashflow_v2_proposal.py
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from uae_re_models import metrics
from uae_re_models.cashflow import Assumptions as _A


@dataclass
class AssumptionsV2(_A):
    exit_cost_fixed: float = 0.0
    lease_up_periods: int = 0
    loan_term_years: int = 25
    mortgage_reg_pct: float = 0.0          # Dubai DLD 0.25% (+AED 290); ADGM 0.1%
    mortgage_arrangement_pct: float = 0.0  # bank fee, often up to 1%
    mortgage_fixed_fees: float = 0.0       # valuation etc.
    early_settlement_pct: float = 0.0      # CBUAE: max 1% of outstanding, capped AED 10,000
    early_settlement_cap: float = 10_000.0
    hurdle_rate: float = 0.08


def _period_loan_rate(annual_nominal: float, ppy: int) -> float:
    return (1 + annual_nominal / 12) ** (12 / ppy) - 1


def build_cash_flows(a: AssumptionsV2) -> list[dict]:
    a.validate()
    ppy, n = a.periods_per_year, a.hold_periods
    keys = ("purchase", "acquisition_costs", "rent", "opex", "loan", "loan_fees",
            "debt_service", "sale", "exit_costs")
    rows = [dict(period=t, **{k: 0.0 for k in keys}) for t in range(n + 1)]
    for t, pct in a.payment_plan:
        rows[t]["purchase"] -= a.purchase_price * pct
    rows[0]["acquisition_costs"] -= a.purchase_price * a.acquisition_cost_pct + a.acquisition_cost_fixed

    rent_start = a.handover_period + a.lease_up_periods
    for t in range(1, n + 1):
        years = t / ppy
        if t > a.handover_period:
            cost_factor = (1 + a.cost_inflation) ** years
            rows[t]["opex"] -= (a.annual_service_charge + a.annual_maintenance) * cost_factor / ppy
        if t > rent_start:
            collected = a.annual_rent * (1 + a.rent_growth) ** years / ppy * (1 - a.vacancy_pct)
            rows[t]["rent"] = collected
            rows[t]["opex"] -= collected * a.management_fee_pct

    # F1: cap loan at the unpaid balance at drawdown
    h = a.handover_period
    unpaid = sum(p for t, p in a.payment_plan if t >= h) * a.purchase_price
    loan = min(a.purchase_price * a.loan_ltv, unpaid)
    if loan > 0:
        if h + 1 > n:
            raise ValueError("no period left to service the loan")
        i = _period_loan_rate(a.loan_rate, ppy)
        k = a.loan_term_years * ppy
        pmt = loan * i / (1 - (1 + i) ** -k) if i else loan / k
        rows[h]["loan"] += loan
        rows[h]["loan_fees"] -= loan * (a.mortgage_reg_pct + a.mortgage_arrangement_pct) + a.mortgage_fixed_fees
        m = n - h                                   # payments made up to exit
        for t in range(h + 1, n + 1):
            rows[t]["debt_service"] -= pmt
        bal = loan * (1 + i) ** m - (pmt * ((1 + i) ** m - 1) / i if i else pmt * m)
        bal = max(bal, 0.0)
        rows[n]["loan"] -= bal
        rows[n]["loan_fees"] -= min(bal * a.early_settlement_pct, a.early_settlement_cap)

    exit_price = a.exit_price if a.exit_price is not None else \
        a.purchase_price * (1 + a.capital_growth) ** (n / ppy)
    rows[n]["sale"] = exit_price
    rows[n]["exit_costs"] = -(exit_price * a.exit_cost_pct + a.exit_cost_fixed)
    for r in rows:
        r["net"] = sum(v for k, v in r.items() if k != "period")
        r["net_unlevered"] = r["net"] - r["loan"] - r["loan_fees"] - r["debt_service"]
    return rows


def _irr(flows, ppy):
    p = metrics.irr(flows)
    return metrics.annualize(p, ppy) if p is not None else None


def break_even_exit(a: AssumptionsV2, target_irr: float = 0.0, levered: bool = False) -> float:
    """Gross exit price at which the (un)levered annual IRR equals target_irr."""
    key = "net" if levered else "net_unlevered"
    lo, hi = 0.0, a.purchase_price * 5
    for _ in range(200):
        mid = (lo + hi) / 2
        irr = _irr([r[key] for r in build_cash_flows(replace(a, exit_price=mid))], a.periods_per_year)
        if irr is None or irr < target_irr:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def summarize(a: AssumptionsV2) -> dict:
    rows = build_cash_flows(a)
    ppy = a.periods_per_year
    lev = [r["net"] for r in rows]
    unl = [r["net_unlevered"] for r in rows]
    cum, peak = 0.0, 0.0
    for f in lev:
        cum += f
        peak = min(peak, cum)
    first = a.handover_period + a.lease_up_periods + 1
    yr1 = sum(r["net"] for r in rows[first:first + ppy]) if first + ppy <= a.hold_periods else None
    return {
        "irr_unlevered": _irr(unl, ppy),
        "irr_levered": _irr(lev, ppy) if a.loan_ltv else None,
        "npv_unlevered": metrics.npv(metrics.period_rate(a.discount_rate, ppy), unl),
        "equity_multiple_levered": metrics.equity_multiple(lev),
        "peak_equity": -peak,
        "cash_on_cash_yr1": (yr1 / -peak) if yr1 is not None and peak else None,
        "net_yield_year1": metrics.net_yield(
            a.annual_rent, a.purchase_price, service_charge=a.annual_service_charge,
            maintenance=a.annual_maintenance, management_fee_pct=a.management_fee_pct,
            vacancy_pct=a.vacancy_pct,
            include_acquisition_costs=a.purchase_price * a.acquisition_cost_pct + a.acquisition_cost_fixed),
        "break_even_exit_0pct": break_even_exit(a, 0.0),
        "break_even_exit_hurdle": break_even_exit(a, a.hurdle_rate),
    }


if __name__ == "__main__":
    import unittest

    class T(unittest.TestCase):
        def test_loan_capped_at_handover_balance(self):
            a = AssumptionsV2(purchase_price=1_000_000, hold_periods=20, payment_plan=[(0, 0.6), (8, 0.4)],
                              handover_period=8, annual_rent=60_000, exit_price=1_100_000,
                              loan_ltv=0.5, loan_rate=0.0475)
            r = build_cash_flows(a)[8]
            self.assertAlmostEqual(r["loan"], 400_000)
            self.assertLessEqual(r["purchase"] + r["loan"], 0)

        def test_amortisation_balance(self):
            a = AssumptionsV2(purchase_price=1_000_000, periods_per_year=12, hold_periods=12,
                              exit_price=1_000_000, loan_ltv=0.5, loan_rate=0.06, loan_term_years=1)
            rows = build_cash_flows(a)
            self.assertAlmostEqual(rows[12]["loan"], 0.0, places=4)   # fully repaid in 12 payments

        def test_no_loan_matches_v1(self):
            from uae_re_models.cashflow import build_cash_flows as v1
            kw = dict(purchase_price=1000, periods_per_year=4, hold_periods=8,
                      payment_plan=[(0, 0.3), (4, 0.7)], handover_period=4, annual_rent=80,
                      exit_price=1200, management_fee_pct=0.05, annual_service_charge=10, exit_cost_pct=0.02)
            self.assertEqual([round(r["net"], 9) for r in v1(_A(**kw))],
                             [round(r["net"], 9) for r in build_cash_flows(AssumptionsV2(**kw))])

        def test_lease_up(self):
            a = AssumptionsV2(purchase_price=1000, periods_per_year=4, hold_periods=8, annual_rent=80,
                              exit_price=1000, lease_up_periods=2)
            rows = build_cash_flows(a)
            self.assertEqual([r["rent"] > 0 for r in rows[:4]], [False, False, False, True])

    unittest.main(argv=["x"], exit=False, verbosity=1)

    # Vista 1BR, levered, corrected financing (CBUAE 60% investor LTV; ADGM 0.1% reg; 1% bank fee).
    v = AssumptionsV2(purchase_price=1_250_000, periods_per_year=2, hold_periods=14,
                      acquisition_cost_pct=0.041, acquisition_cost_fixed=5_000, annual_rent=88_000,
                      rent_growth=0.02, vacancy_pct=0.07, management_fee_pct=0.09,
                      annual_service_charge=8_925, annual_maintenance=4_165, cost_inflation=0.03,
                      exit_price=1_491_184, exit_cost_pct=0.021, exit_cost_fixed=5_000,
                      loan_ltv=0.60, loan_rate=0.0475, mortgage_reg_pct=0.001,
                      mortgage_arrangement_pct=0.01, mortgage_fixed_fees=3_500,
                      early_settlement_pct=0.01)
    for k, val in summarize(v).items():
        print(f"{k:24s} {val:,.4f}" if isinstance(val, float) else f"{k:24s} {val}")
