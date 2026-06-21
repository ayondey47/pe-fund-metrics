import pytest

from pefund import (
    CashFlow, paid_in, distributed, dpi, rvpi, tvpi, moic, irr, fund_report,
)


def cf(date, amount):
    return CashFlow.create(date, amount)


# A simple fund: call 1,000 at inception, distribute 600 later, NAV 800.
FLOWS = [cf("2022-01-01", -1000), cf("2024-01-01", 600)]
NAV = 800.0


def test_paid_in_and_distributed():
    assert paid_in(FLOWS) == 1000
    assert distributed(FLOWS) == 600


def test_dpi():
    assert dpi(FLOWS) == pytest.approx(0.6)


def test_rvpi():
    assert rvpi(FLOWS, NAV) == pytest.approx(0.8)


def test_tvpi_is_dpi_plus_rvpi():
    assert tvpi(FLOWS, NAV) == pytest.approx(dpi(FLOWS) + rvpi(FLOWS, NAV))
    assert tvpi(FLOWS, NAV) == pytest.approx(1.4)


def test_moic():
    # (600 + 800) / 1000 = 1.4
    assert moic(FLOWS, NAV) == pytest.approx(1.4)


def test_multiple_calls_summed():
    flows = [cf("2022-01-01", -500), cf("2022-07-01", -500), cf("2024-01-01", 600)]
    assert paid_in(flows) == 1000
    assert dpi(flows) == pytest.approx(0.6)


def test_no_paid_in_raises():
    with pytest.raises(ValueError):
        dpi([cf("2022-01-01", 100)])


# ---- IRR --------------------------------------------------------------------

def test_irr_simple_doubling():
    # -100 today, +200 in exactly one year -> 100% IRR
    flows = [cf("2022-01-01", -100), cf("2023-01-01", 200)]
    assert irr(flows) == pytest.approx(1.0, abs=1e-4)


def test_irr_with_terminal_nav():
    # -100 today, NAV 110 in one year -> ~10% IRR
    flows = [cf("2022-01-01", -100)]
    assert irr(flows, nav=110, nav_date="2023-01-01") == pytest.approx(0.10, abs=1e-3)


def test_irr_zero_when_money_back_flat():
    flows = [cf("2022-01-01", -100), cf("2023-01-01", 100)]
    assert irr(flows) == pytest.approx(0.0, abs=1e-4)


def test_irr_npv_is_zero_at_solution():
    rate = irr(FLOWS, NAV, nav_date="2026-01-01")
    # reconstruct NPV at the solved rate -> ~0
    start = min(c.date for c in FLOWS)
    from datetime import date
    dated = [((c.date - start).days / 365.0, c.amount) for c in FLOWS]
    dated.append(((date(2026, 1, 1) - start).days / 365.0, NAV))
    npv = sum(a / (1 + rate) ** t for t, a in dated)
    assert npv == pytest.approx(0.0, abs=1e-4)


def test_irr_requires_sign_change():
    with pytest.raises(ValueError):
        irr([cf("2022-01-01", -100), cf("2023-01-01", -50)])


def test_fund_report_keys():
    rep = fund_report(FLOWS, NAV, nav_date="2026-01-01")
    assert set(rep) == {"paid_in", "distributed", "nav", "dpi", "rvpi",
                        "tvpi", "moic", "irr"}
