# -*- coding: utf-8 -*-
"""個股本益比粗估：收盤價 × EPS（YTD／近四季／年化）。"""

from __future__ import annotations

from typing import Any, Optional

from income_basis import parse_period

QUARTER_ZH = {
    1: "第一季",
    2: "第二季",
    3: "第三季",
    4: "第四季",
}

EPS_KEY = "BasicEarningsLossPerShareTotal"


def to_number(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def safe_div(numerator: Any, denominator: Any) -> Optional[float]:
    num = to_number(numerator)
    den = to_number(denominator)
    if num is None or den is None or den == 0:
        return None
    return num / den


def quarter_zh(quarter: int) -> Optional[str]:
    return QUARTER_ZH.get(quarter)


def _eps_map(rows: list[dict], *, eps_key: str = EPS_KEY) -> dict[str, float]:
    out: dict[str, float] = {}
    for row in rows:
        period = str(row.get("period") or "")
        eps = to_number(row.get(eps_key))
        if period and eps is not None:
            out[period] = eps
    return out


def _sorted_periods(eps_by_period: dict[str, float]) -> list[str]:
    return sorted(eps_by_period.keys(), reverse=True)


def compute_pe_valuation(
    *,
    close_price: Any,
    close_date: Any = None,
    single_eps_rows: list[dict],
    latest_period: Optional[str] = None,
    eps_key: str = EPS_KEY,
) -> Optional[dict]:
    """依單季 EPS 計算 YTD／近四季／粗估全年 EPS 與本益比。

    single_eps_rows 須已轉成單季口徑（含 Q4 換算後單季）。
    """
    price = to_number(close_price)
    eps_by_period = _eps_map(single_eps_rows, eps_key=eps_key)
    if not eps_by_period:
        return None

    periods_desc = _sorted_periods(eps_by_period)
    period = str(latest_period or periods_desc[0])
    if period not in eps_by_period and periods_desc:
        period = periods_desc[0]

    year, quarter = parse_period(period)
    if not (1 <= quarter <= 4):
        return None

    ytd_eps = 0.0
    ytd_count = 0
    for q in range(1, quarter + 1):
        p = f"{year}{q:02d}"
        if p not in eps_by_period:
            continue
        ytd_eps += eps_by_period[p]
        ytd_count += 1
    if ytd_count == 0:
        return None

    ttm_periods = [p for p in periods_desc if p <= period][:4]
    if len(ttm_periods) < 1:
        return None
    ttm_eps = sum(eps_by_period[p] for p in ttm_periods)

    if quarter >= 4:
        est_annual_eps = ytd_eps
    else:
        est_annual_eps = (ytd_eps / quarter) * 4.0

    ttm_pe = safe_div(price, ttm_eps) if price is not None else None
    est_pe = safe_div(price, est_annual_eps) if price is not None else None

    close_date_out = None
    if close_date is not None:
        close_date_out = (
            close_date.isoformat() if hasattr(close_date, "isoformat") else str(close_date)
        )

    def _round(v: Optional[float], digits: int = 4) -> Optional[float]:
        if v is None:
            return None
        return round(v, digits)

    return {
        "closePrice": _round(price, 4),
        "closeDate": close_date_out,
        "period": period,
        "periodQuarterLabel": quarter_zh(quarter),
        "latestSingleEps": _round(eps_by_period.get(period)),
        "ytdEps": _round(ytd_eps),
        "ttmEps": _round(ttm_eps),
        "ttmPe": _round(ttm_pe),
        "estAnnualEps": _round(est_annual_eps),
        "estPe": _round(est_pe),
        "ttmPeriods": list(reversed(ttm_periods)),
        "ytdQuarters": ytd_count,
    }
