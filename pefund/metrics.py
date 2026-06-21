"""Private-equity fund performance metrics.

Cash-flow sign convention (from the limited partner's perspective):
    contributions / capital calls -> negative amounts
    distributions                 -> positive amounts

Residual value (NAV) is supplied separately as the unrealised value still held.

    paid_in   = total capital contributed (absolute)
    DPI       = distributions / paid_in                 (realised, "cash back")
    RVPI      = NAV / paid_in                            (unrealised)
    TVPI      = (distributions + NAV) / paid_in = DPI + RVPI
    MOIC      = (distributions + NAV) / paid_in          (total value to invested)
    IRR       = the money-weighted XIRR of the dated flows plus terminal NAV

Pure standard library.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Sequence, Tuple, Union

DateLike = Union[str, date, datetime]


def _to_date(value: DateLike) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()


@dataclass(frozen=True)
class CashFlow:
    date: date
    amount: float  # contributions negative, distributions positive

    @classmethod
    def create(cls, date: DateLike, amount: float) -> "CashFlow":
        return cls(_to_date(date), float(amount))


def paid_in(cashflows: Sequence[CashFlow]) -> float:
    return round(sum(-cf.amount for cf in cashflows if cf.amount < 0), 10)


def distributed(cashflows: Sequence[CashFlow]) -> float:
    return round(sum(cf.amount for cf in cashflows if cf.amount > 0), 10)


def dpi(cashflows: Sequence[CashFlow]) -> float:
    pi = paid_in(cashflows)
    if pi == 0:
        raise ValueError("no capital paid in")
    return distributed(cashflows) / pi


def rvpi(cashflows: Sequence[CashFlow], nav: float) -> float:
    pi = paid_in(cashflows)
    if pi == 0:
        raise ValueError("no capital paid in")
    return nav / pi


def tvpi(cashflows: Sequence[CashFlow], nav: float) -> float:
    return dpi(cashflows) + rvpi(cashflows, nav)


def moic(cashflows: Sequence[CashFlow], nav: float) -> float:
    pi = paid_in(cashflows)
    if pi == 0:
        raise ValueError("no capital paid in")
    return (distributed(cashflows) + nav) / pi


def _npv(rate: float, flows: Sequence[Tuple[float, float]]) -> float:
    """flows: (years_from_start, amount). NPV at the given annual rate."""
    return sum(amt / (1 + rate) ** t for t, amt in flows)


def _npv_deriv(rate: float, flows: Sequence[Tuple[float, float]]) -> float:
    return sum(-t * amt / (1 + rate) ** (t + 1) for t, amt in flows)


def irr(cashflows: Sequence[CashFlow], nav: float = 0.0,
        nav_date: DateLike = None) -> float:
    """Money-weighted IRR (XIRR) of the flows plus a terminal NAV.

    The NAV is treated as a final positive distribution on ``nav_date`` (or the
    latest cash-flow date if omitted). Solved by Newton's method with a
    bisection fallback. Raises ValueError if no sign change exists.
    """
    flows = list(cashflows)
    if not flows:
        raise ValueError("no cashflows")
    start = min(cf.date for cf in flows)
    dated = [((cf.date - start).days / 365.0, cf.amount) for cf in flows]
    if nav:
        nd = _to_date(nav_date) if nav_date is not None else max(cf.date for cf in flows)
        dated.append(((nd - start).days / 365.0, nav))

    amounts = [a for _, a in dated]
    if not (any(a > 0 for a in amounts) and any(a < 0 for a in amounts)):
        raise ValueError("need both positive and negative flows for IRR")

    # Newton's method
    rate = 0.1
    for _ in range(100):
        f = _npv(rate, dated)
        if abs(f) < 1e-9:
            return rate
        d = _npv_deriv(rate, dated)
        if d == 0:
            break
        step = f / d
        new_rate = rate - step
        if new_rate <= -0.9999:
            new_rate = (rate - 0.9999) / 2
        if abs(new_rate - rate) < 1e-12:
            return new_rate
        rate = new_rate

    # Bisection fallback over a wide bracket
    lo, hi = -0.9999, 100.0
    f_lo = _npv(lo, dated)
    f_hi = _npv(hi, dated)
    if f_lo * f_hi > 0:
        raise ValueError("IRR did not converge (no bracket)")
    for _ in range(500):
        mid = (lo + hi) / 2
        f_mid = _npv(mid, dated)
        if abs(f_mid) < 1e-10:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def fund_report(cashflows: Sequence[CashFlow], nav: float = 0.0,
                nav_date: DateLike = None) -> dict:
    return {
        "paid_in": round(paid_in(cashflows), 4),
        "distributed": round(distributed(cashflows), 4),
        "nav": round(nav, 4),
        "dpi": round(dpi(cashflows), 6),
        "rvpi": round(rvpi(cashflows, nav), 6),
        "tvpi": round(tvpi(cashflows, nav), 6),
        "moic": round(moic(cashflows, nav), 6),
        "irr": round(irr(cashflows, nav, nav_date), 6),
    }
