from valuation import compute_pe_valuation, quarter_zh


def _row(period, eps):
    return {
        "period": period,
        "BasicEarningsLossPerShareTotal": eps,
        "ProfitLoss": eps * 1000,
    }


def test_quarter_zh():
    assert quarter_zh(3) == "第三季"
    assert quarter_zh(9) is None


def test_compute_pe_valuation_matches_mock_card():
    """示意：收盤 120、YTD 6、近四季 7.5 → 粗估全年 8、本益比 15。"""
    rows = [
        _row("202503", 2.5),
        _row("202504", 1.5),
        _row("202601", 1.5),
        _row("202602", 2.0),
        _row("202603", 2.5),
    ]
    result = compute_pe_valuation(
        close_price=120,
        close_date="2026-11-28",
        single_eps_rows=rows,
        latest_period="202603",
    )
    assert result is not None
    assert result["periodQuarterLabel"] == "第三季"
    assert result["latestSingleEps"] == 2.5
    assert result["ytdEps"] == 6.0
    assert result["ttmEps"] == 7.5
    assert result["ttmPe"] == 16.0
    assert result["estAnnualEps"] == 8.0
    assert result["estPe"] == 15.0
    assert result["closePrice"] == 120.0


def test_q4_est_equals_full_year():
    rows = [
        _row("202501", 1.0),
        _row("202502", 1.0),
        _row("202503", 1.0),
        _row("202504", 1.0),
    ]
    result = compute_pe_valuation(
        close_price=40,
        single_eps_rows=rows,
        latest_period="202504",
    )
    assert result["ytdEps"] == 4.0
    assert result["estAnnualEps"] == 4.0
    assert result["estPe"] == 10.0
    assert result["ttmEps"] == 4.0


def test_missing_eps_returns_none():
    assert (
        compute_pe_valuation(
            close_price=100,
            single_eps_rows=[],
            latest_period="202603",
        )
        is None
    )
