"""Strategy agent, run test-20261220 (2026-12-20, Asia/Dubai).

Independent checks of the owner's uae_re_models package and of the Al Maryah
Vista 1BR case (report 05 / workbook 05_Al_Maryah_Island_Investment_Valuation_Model.xlsx,
sheets 00_Inputs, 09_Valuation, 10_Payment_Schedules row 7, 11_Cash_Flows rows 24-38).

Own code only (standard library). Reads nothing from the research repo except by
importing the package for the comparison runs. Run:
    python3 verify.py /home/user/uae-real-estate-research/models
"""
import sys
from datetime import date, timedelta

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/home/user/uae-real-estate-research/models")


# ---------------------------------------------------------------- own XIRR / XNPV
def xnpv(rate, flows):
    t0 = flows[0][0]
    return sum(cf / (1 + rate) ** ((d - t0).days / 365.0) for d, cf in flows)


def xirr(flows, lo=-0.99, hi=5.0):
    f_lo = xnpv(lo, flows)
    for _ in range(300):
        mid = (lo + hi) / 2
        f_mid = xnpv(mid, flows)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def eomonth_plus6(d):
    m = d.month + 6
    y = d.year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    nxt = date(y + (m // 12), m % 12 + 1, 1)
    return nxt - timedelta(days=1)


# ---------------------------------------------------------------- CHECK 1
# Rebuild workbook 05, unit U02 (Vista 1 1BR), base scenario, 7-year hold, from the
# workbook's own inputs and formulas (transcribed, not copied as values: the file
# has no cached values).
START = date(2026, 12, 15)
EXIT = date(2033, 12, 31)
dates = [START]
for _ in range(20):
    dates.append(eomonth_plus6(dates[-1]))

def vista_1br(price=1_250_000, area=595, rent=88_000, vac=0.07, sc=15, mt=3, ffe=4,
              mgmt=0.05, lease=0.04, g_rent=0.02, esc=0.03, fv_psf=None,
              mg=(0.005, 0.04, 0.035), alpha=0.005, levered=False, ltv=0.65,
              rate=0.0475, term=25, exit_basis="fair_value"):
    fee_rate = 0.02 + 0.02 * 1.05          # ADGM 2% + buyer brokerage 2% + 5% VAT
    fixed = 5_000
    if fv_psf is None:                      # 09_Valuation row 9 (methods A, B, D)
        a = 2100 * (1 - 0.06)
        noi = rent / area * (1 - vac) * (1 - mgmt - lease) - sc - mt - ffe
        b = noi / 0.0525
        d = 3174 * 0.66
        fv_psf = 0.45 * a + 0.40 * b + 0.15 * d
    gf = 1.0
    for yr in range(2027, EXIT.year + 1):
        gf *= 1 + (mg[0] if yr <= 2028 else mg[1] if yr <= 2031 else mg[2])
    base_value = fv_psf * area if exit_basis == "fair_value" else price
    exit_value = base_value * gf * (1 + alpha) ** (EXIT.year - 2026)
    exit_net = exit_value * (1 - 0.02 * 1.05) - 5_000
    rent_start = date(2027, 1, 15)          # EDATE(Start, lease-up 1 month)
    z = rent * (1 - vac)
    loan = ltv * price if levered else 0.0
    i = rate / 2
    pmt = loan * i / (1 - (1 + i) ** (-term * 2)) if loan else 0.0
    mfees = loan * (0.001 + 0.01) + (3_500 if loan else 0)
    flows = []
    for k, d in enumerate(dates):
        if d > EXIT:
            break
        prev = dates[k - 1] if k else START
        cf = 0.0
        if d == START:
            cf -= price + price * fee_rate + fixed
            cf += loan - mfees
        yrs = (d - START).days / 365.25
        days_rent = max(0, (min(d, EXIT) - max(prev, rent_start)).days) if k else 0
        days_own = max(0, (min(d, EXIT) - max(prev, START)).days) if k else 0
        r = z * (1 + g_rent) ** yrs * days_rent / 365.25
        cf += r - (mgmt + lease) * r
        cf -= (sc + mt + ffe) * area * (1 + esc) ** yrs * days_own / 365.25
        if loan and d > START:
            cf -= pmt
        if d == EXIT:
            cf += exit_net
            if loan:
                n = k
                bal = loan * (1 + i) ** n - pmt * ((1 + i) ** n - 1) / i
                cf -= bal
        flows.append((d, cf))
    return flows, dict(fv_unit=fv_psf * area, exit_value=exit_value, exit_net=exit_net,
                       total_in=price * (1 + fee_rate) + fixed)


def report(label, flows, extra=None):
    irr = xirr(flows)
    npv8 = xnpv(0.08, flows)
    pos = sum(c for _, c in flows if c > 0)
    neg = -sum(c for _, c in flows if c < 0)
    print(f"{label}: XIRR {irr:.4%}  XNPV@8% {npv8:,.0f}  multiple {pos/neg:.3f}x  "
          f"net profit {pos-neg:,.0f}", "" if extra is None else extra)
    return irr


print("=== CHECK 1: workbook 05 Vista 1BR rebuild (own XIRR) ===")
f, info = vista_1br()
print({k: round(v) for k, v in info.items()})
report("Unlevered, exit at fair value (report 05: 6.3%, 06: 6.27%, XNPV -123,535)", f)
f, _ = vista_1br(levered=True)
report("Levered 65% LTV 4.75% 25y amortising (report 05: 7.9%)", f)
f, _ = vista_1br(levered=True, ltv=0.60)
report("Levered at CBUAE 60% investor LTV", f)
f, _ = vista_1br(exit_basis="price")
report("Unlevered, exit at price x market (audit E02 basis; 06: 7.0%)", f)
f, _ = vista_1br(area=543, rent=85_000)
report("Median unit 543 sq ft / AED 85k rent (audit E06: 5.0%)", f)

# Price solve for 8% hurdle (linear in price, exit independent of price)
def max_price(hurdle, **kw):
    f0, _ = vista_1br(price=0.0, **kw)
    f1, _ = vista_1br(price=1.0, **kw)
    per_aed = xnpv(hurdle, f1) - xnpv(hurdle, f0)
    return -xnpv(hurdle, f0) / per_aed

for h in (0.07, 0.08):
    p = max_price(h)
    print(f"Max price at {h:.0%} hurdle (595 sq ft, 88k): AED {p:,.0f} = {p/595:,.0f}/sq ft  (05: 1,136,126 at 8%)")
p = max_price(0.08, area=543, rent=85_000)
print(f"Max price at 8% (543 sq ft, 85k): AED {p:,.0f} = {p/543:,.0f}/sq ft, {p/85_000:.1f}x rent")

print("\n--- Sensitivity, unlevered XIRR, exit at fair value ---")
for lab, kw in [("rent -10%", dict(rent=79_200)), ("rent +10%", dict(rent=96_800)),
                ("growth 2029-33 -1pp", dict(mg=(-0.005, 0.03, 0.025))),
                ("growth +1pp", dict(mg=(0.015, 0.05, 0.045))),
                ("bear path", dict(mg=(-0.07, 0.01, 0.025), g_rent=0.0)),
                ("bull path", dict(mg=(0.04, 0.07, 0.05), g_rent=0.035)),
                ("service charge AED 18", dict(sc=18)),
                ("price -10% (1.125m)", dict(price=1_125_000))]:
    f, _ = vista_1br(**kw)
    print(f"  {lab:24s} {xirr(f):.2%}")
for rate in (0.0475, 0.0575, 0.0675):
    f, _ = vista_1br(levered=True, ltv=0.60, rate=rate)
    print(f"  levered 60% LTV @ {rate:.2%}    {xirr(f):.2%}")

# Break-even exit (unlevered, 0% IRR = get money back)
def irr_at_exit_net(target_exit_net):
    f, info = vista_1br()
    d, cf = f[-1]
    f[-1] = (d, cf - info["exit_net"] + target_exit_net)
    return f
lo, hi = 0, 3_000_000
for _ in range(100):
    mid = (lo + hi) / 2
    if sum(c for _, c in irr_at_exit_net(mid)) < 0:
        lo = mid
    else:
        hi = mid
gross = (mid + 5000) / (1 - 0.021)
print(f"Break-even gross exit (undiscounted, 0% return): AED {gross:,.0f} = {gross/595:,.0f}/sq ft (05: 1,468)")


# ---------------------------------------------------------------- CHECK 2
print("\n=== CHECK 2: package metrics vs own code ===")
from uae_re_models import metrics, Assumptions, build_cash_flows, summarize
flows = [-1000, 30, 30, 30, 30, 30, 30, 30, 1080]           # quarterly
p_irr = metrics.irr(flows)
own = xirr([(date(2027, 1, 1) + timedelta(days=round(91.3125 * k)), c) for k, c in enumerate(flows)])
print(f"package per-period {p_irr:.6%} -> annualised {metrics.annualize(p_irr, 4):.4%}; own XIRR {own:.4%}")
print(f"package equity multiple {metrics.equity_multiple(flows):.4f}; own {sum(c for c in flows if c>0)/1000:.4f}")

# Same Vista 1BR case through the package (semi-annual), unlevered.
# Package cannot take: fixed exit fee, lease-up month, path-dependent growth -> exit_price supplied.
_, info = vista_1br()
a = Assumptions(purchase_price=1_250_000, periods_per_year=2, hold_periods=14,
                acquisition_cost_pct=0.041, acquisition_cost_fixed=5_000,
                annual_rent=88_000, rent_growth=0.02, vacancy_pct=0.07,
                management_fee_pct=0.09, annual_service_charge=15 * 595,
                annual_maintenance=7 * 595, cost_inflation=0.03,
                exit_price=info["exit_value"], exit_cost_pct=0.021 + 5_000 / info["exit_value"],
                discount_rate=0.08, benchmark_rate=0.05)
s = summarize(a)
print(f"package Vista 1BR unlevered: IRR {s['irr_annual']:.4%}  NPV@8% {s['npv']:,.0f}  "
      f"multiple {s['equity_multiple']:.3f}  net yield y1 {s['net_yield_year1']:.3%}")


# ---------------------------------------------------------------- CHECK 3: defects
print("\n=== CHECK 3: financing defects in cashflow.py ===")
# 3a. Loan exceeds the instalment due at handover -> phantom cash to investor.
a = Assumptions(purchase_price=1_000_000, periods_per_year=4, hold_periods=20,
                payment_plan=[(0, 0.6), (8, 0.4)], handover_period=8,
                annual_rent=60_000, exit_price=1_100_000, loan_ltv=0.5, loan_rate=0.0475)
rows = build_cash_flows(a)
print(f"off-plan 60/40, LTV 50%: handover period net = {rows[8]['net']:,.0f} "
      f"(purchase {rows[8]['purchase']:,.0f}, loan {rows[8]['loan']:,.0f}) -> investor RECEIVES cash")
s_bug = summarize(a)
a_cap = Assumptions(**{**a.__dict__, "loan_ltv": 0.4})
s_cap = summarize(a_cap)
print(f"levered IRR as modelled {s_bug['irr_annual']:.2%} vs loan capped at 40% balance {s_cap['irr_annual']:.2%}")
# 3b. Ready purchase: loan arrives at t=0 but no principal amortisation, no bank fees.
a_ready = Assumptions(purchase_price=1_250_000, periods_per_year=2, hold_periods=14,
                      acquisition_cost_pct=0.041, acquisition_cost_fixed=5_000,
                      annual_rent=88_000, rent_growth=0.02, vacancy_pct=0.07,
                      management_fee_pct=0.09, annual_service_charge=15 * 595,
                      annual_maintenance=7 * 595, cost_inflation=0.03,
                      exit_price=info["exit_value"], exit_cost_pct=0.021 + 5_000 / info["exit_value"],
                      loan_ltv=0.65, loan_rate=0.0475)
s_io = summarize(a_ready)
f_am, _ = vista_1br(levered=True)
print(f"Vista 1BR levered 65%: package interest-only {s_io['irr_annual']:.2%} vs amortising + fees {xirr(f_am):.2%}")
# 3c. Rate conversion: effective-annual vs monthly-compounded bank quote.
q_pkg = metrics.period_rate(0.0475, 4)
q_bank = (1 + 0.0475 / 12) ** 3 - 1
print(f"quarterly rate: package {q_pkg:.5%} vs bank (4.75% nominal, monthly) {q_bank:.5%}; "
      f"interest understated {1 - q_pkg / q_bank:.1%}")
