# pe-fund-metrics

![tests](https://github.com/ayondey47/pe-fund-metrics/actions/workflows/tests.yml/badge.svg)

Private-equity / venture-fund performance metrics from a stream of dated
cashflows plus a residual NAV: **DPI, RVPI, TVPI, MOIC**, and a money-weighted
**IRR (XIRR)**. Pure Python standard library, no dependencies.

## Conventions and formulas

Cashflows are from the limited partner's perspective — **contributions are
negative, distributions are positive**. NAV (unrealised residual value) is
supplied separately.

```
paid_in = total capital contributed (absolute)
DPI     = distributions / paid_in            (realised "cash back" multiple)
RVPI    = NAV / paid_in                       (unrealised multiple)
TVPI    = (distributions + NAV) / paid_in = DPI + RVPI
MOIC    = (distributions + NAV) / paid_in     (total value to invested)
IRR     = XIRR of the dated flows + terminal NAV
```

IRR is solved by Newton's method with a bisection fallback over a wide bracket,
and raises if the flows never change sign.

## Usage

```bash
python cli.py flows.csv --nav 1200000 --nav-date 2026-06-30
```

CSV columns: `date,amount` (`YYYY-MM-DD`, contributions negative).

```python
from pefund import CashFlow, fund_report

flows = [CashFlow.create("2022-01-01", -1000), CashFlow.create("2024-01-01", 600)]
fund_report(flows, nav=800, nav_date="2026-01-01")
# {'paid_in': 1000, 'distributed': 600, 'dpi': 0.6, 'rvpi': 0.8,
#  'tvpi': 1.4, 'moic': 1.4, 'irr': ...}
```

## Tests

```bash
python -m pytest -q
```

Covers the multiples, multi-call paid-in, a `-100 → +200` one-year 100% IRR, a
terminal-NAV IRR, the zero-return case, and an NPV-is-zero-at-the-solution check.

## License

MIT © Ayon Dey
