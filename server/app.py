# -*- coding: utf-8 -*-
"""QuantGems 財報引擎 — 讀取 Neon 季報資料的 API。"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

import psycopg2
from flask import Flask, Response, jsonify, request
from flask_cors import CORS
from psycopg2.extras import RealDictCursor

from labels import (
    EMPHASIS_KEYS,
    EPS_KEYS,
    FINANCIAL_NOT_APPLICABLE_RATIO_KEYS,
    LABELS_ZH,
    RATIO_KEYS,
    RATIO_MULTIPLE_KEYS,
    RATIO_SECTIONS,
    RATIO_UNITS,
    INCOME_LINKED_RATIO_KEYS,
)
from fields import (
    build_statement_sections,
    fields_meta,
    filter_balance_columns,
    label_for,
    load_catalog,
)
from income_basis import ensure_income_year_context, parse_period, transform_income_rows
from screener import (
    list_industries,
    list_periods,
    list_presets,
    parse_screener_args,
    run_screener,
)
from sitemap import DEFAULT_ORIGIN, build_sitemap_xml
from valuation import compute_pe_valuation

# 綜合報表：三表精選科目
COMBINED_SECTIONS = [
    (
        "income",
        "損益精選",
        [
            "Revenue",
            "OperatingCosts",
            "GrossProfitFromOperations",
            "ProfitLossFromOperatingActivities",
            "ProfitLossBeforeTax",
            "ProfitLoss",
            "BasicEarningsLossPerShareTotal",
            "DilutedEarningsLossPerShareTotal",
        ],
    ),
    (
        "balance",
        "資產負債精選",
        [
            "CashAndCashEquivalents",
            "CurrentAssets",
            "NoncurrentAssets",
            "Assets",
            "CurrentLiabilities",
            "Liabilities",
            "Equity",
            "EquityAndLiabilities",
        ],
    ),
    (
        "cashflow",
        "現金流精選",
        [
            "NetCashFlowsFromUsedInOperatingActivities",
            "NetCashFlowsFromUsedInInvestingActivities",
            "NetCashFlowsFromUsedInFinancingActivities",
            "NetIncreaseDecreaseInCashAndCashEquivalents",
            "CashAndCashEquivalentsAtEndOfPeriod",
        ],
    ),
]

ROOT = Path(__file__).resolve().parents[1]
PARENT_ENV = ROOT.parent / ".env"
LOCAL_ENV = ROOT / ".env"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    if PARENT_ENV.exists():
        load_dotenv(PARENT_ENV)
    if LOCAL_ENV.exists():
        load_dotenv(LOCAL_ENV, override=True)


_load_env()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

TABLES = {
    "income": os.getenv("NEON_INCOME_STATEMENT_TABLE")
    or os.getenv("INCOME_STATEMENT_TABLE")
    or "tw_income_statement",
    "balance": os.getenv("NEON_BALANCE_SHEET_TABLE")
    or os.getenv("BALANCE_SHEET_TABLE")
    or "tw_balance_sheet",
    "cashflow": os.getenv("NEON_CASH_FLOW_TABLE")
    or os.getenv("CASH_FLOW_TABLE")
    or "tw_cash_flow_statement",
    "ratios": os.getenv("NEON_FINANCIAL_RATIOS_TABLE")
    or os.getenv("FINANCIAL_RATIOS_TABLE")
    or "tw_financial_ratios",
    "symbols": os.getenv("SYMBOLS_TABLE") or "tw_stock_symbols",
}


def get_conn():
    url = os.environ.get("DATABASE_URL") or os.environ.get("NEON_DATABASE_URL")
    if url:
        return psycopg2.connect(url, cursor_factory=RealDictCursor)
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        dbname=os.getenv("DB_NAME", "postgres"),
        cursor_factory=RealDictCursor,
    )


def normalize_code(raw: str) -> str:
    s = (raw or "").strip().upper()
    # 必須把完整市場後綴一次移除；若先 replace(".TW")，
    # 上櫃代號 8277.TWO 會被截成 8277O。
    s = re.sub(r"\.(?:TWO|TW)$", "", s)
    s = re.sub(r"[^0-9A-Z]", "", s)
    return s


def ratio_symbol(code: str) -> str:
    return f"{code}.TW"


def to_number(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, Decimal):
        return float(v)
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


HIGHLIGHT_FROM_INCOME = {
    "revenue": "Revenue",
    "gross_profit": "GrossProfitFromOperations",
    "op_profit": "ProfitLossFromOperatingActivities",
    "net_profit": "ProfitLoss",
    "eps": "BasicEarningsLossPerShareTotal",
}


def apply_highlight_income_basis(highlight: dict, income_row: dict) -> dict:
    """累計／Q4 單季換算後寫回 highlight 慣用欄位，保留資產負債等 join 欄位。"""
    out = dict(highlight)
    for dest, src in HIGHLIGHT_FROM_INCOME.items():
        if src in income_row and income_row[src] is not None:
            val = income_row[src]
            out[dest] = float(val) if isinstance(val, Decimal) else val
    return out


def enrich_highlight_ratios(hl: dict, ratio_row: Optional[dict] = None) -> dict:
    """以 highlight 同期財報計算比率；ratios 表有值時優先採用。"""
    computed = {
        "gross_margin": safe_div(hl.get("gross_profit"), hl.get("revenue")),
        "op_margin": safe_div(hl.get("op_profit"), hl.get("revenue")),
        "net_margin": safe_div(hl.get("net_profit"), hl.get("revenue")),
        "roa": safe_div(hl.get("net_profit"), hl.get("assets")),
        "roe": safe_div(hl.get("net_profit"), hl.get("equity")),
        "debt_ratio": safe_div(hl.get("liabilities"), hl.get("assets")),
    }
    same_period = (
        ratio_row
        and str(ratio_row.get("period") or "") == str(hl.get("period") or "")
    )
    for key, val in computed.items():
        from_table = ratio_row.get(key) if same_period and ratio_row else None
        hl[key] = to_number(from_table) if from_table is not None else val
    for key in ("roic", "interest_coverage", "current_ratio", "revenue_yoy"):
        from_table = ratio_row.get(key) if same_period and ratio_row else None
        num = to_number(from_table)
        if num is not None:
            hl[key] = num
    return hl


def period_label(period: str) -> str:
    p = str(period or "")
    if len(p) >= 6 and p[:4].isdigit() and p[4:6].isdigit():
        y, s = p[:4], int(p[4:6])
        if 1 <= s <= 4:
            return f"{y} Q{s}"
    return p


def _price_symbol_candidates(code: str) -> list[str]:
    return [f"{code}.TW", f"{code}.TWO", code]


def fetch_latest_close(code: str) -> tuple[Optional[float], Any]:
    """讀取最新收盤價；找不到時回 (None, None)。"""
    candidates = _price_symbol_candidates(code)
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT symbol
                    FROM tw_stock_prices
                    WHERE symbol = ANY(%s)
                    GROUP BY symbol
                    ORDER BY MAX(date) DESC, symbol
                    LIMIT 1
                    """,
                    (candidates,),
                )
                hit = cur.fetchone()
                if not hit:
                    return None, None
                price_symbol = hit["symbol"]
                cur.execute(
                    """
                    SELECT close_price, date
                    FROM tw_stock_prices
                    WHERE symbol = %s
                    ORDER BY date DESC
                    LIMIT 1
                    """,
                    (price_symbol,),
                )
                row = cur.fetchone()
                if not row:
                    return None, None
                return to_number(row.get("close_price")), row.get("date")
    except Exception:
        return None, None


def _normalize_year_month(ym: Any) -> Optional[str]:
    if ym is None:
        return None
    s = str(ym)
    if len(s) == 5 and s.isdigit():
        # 民國年月 → 西元 YYYY-MM
        ad = int(s[:3]) + 1911
        return f"{ad}-{s[3:]}"
    return s


def _normalize_pct_ratio(raw: Any) -> Optional[float]:
    """把 59.7 或 0.597 統一成比率（0.597）。"""
    n = to_number(raw)
    if n is None:
        return None
    if abs(n) > 1.5:
        return n / 100.0
    return n


def _empty_monthly() -> dict:
    return {"revenue": None, "yearMonth": None, "yoy": None}


def fetch_monthly_from_finmind(code: str) -> dict:
    """FinMind 單股月營收（含自行計算 YoY）。"""
    empty = _empty_monthly()
    try:
        start = date.today().replace(year=date.today().year - 2).isoformat()
        url = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockMonthRevenue&data_id={quote(code)}"
            f"&start_date={start}"
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "QuantGems-FinEngine/1.0",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rows = payload.get("data") or []
        if not rows:
            return empty
        rows = sorted(
            rows,
            key=lambda r: (
                int(r.get("revenue_year") or 0),
                int(r.get("revenue_month") or 0),
            ),
        )
        latest = rows[-1]
        rev = to_number(latest.get("revenue"))
        year = int(latest.get("revenue_year") or 0)
        month = int(latest.get("revenue_month") or 0)
        ym = f"{year}-{month:02d}" if year and month else None
        prev = next(
            (
                r
                for r in reversed(rows[:-1])
                if int(r.get("revenue_year") or 0) == year - 1
                and int(r.get("revenue_month") or 0) == month
            ),
            None,
        )
        yoy = None
        if prev is not None:
            prev_rev = to_number(prev.get("revenue"))
            if rev is not None and prev_rev not in (None, 0):
                yoy = (rev - prev_rev) / abs(prev_rev)
        return {"revenue": rev, "yearMonth": ym, "yoy": yoy}
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError):
        return empty
    except Exception:
        return empty


def fetch_monthly_revenue(code: str) -> dict:
    """讀最新月營收與月營收成長率（YoY）。優先資料庫，否則 FinMind。"""
    empty = _empty_monthly()
    candidates = [
        (
            """
            SELECT revenue, year_month, yoy
            FROM tw_monthly_revenue
            WHERE code = %s OR code = ANY(%s)
            ORDER BY year_month DESC
            LIMIT 1
            """,
            (code, _price_symbol_candidates(code)),
        ),
        (
            """
            SELECT
              "當月營收" AS revenue,
              "資料年月" AS year_month,
              "營業收入-去年同月增減(%)" AS yoy
            FROM tw_stock_monthly_revenue
            WHERE "公司代號" = %s
            ORDER BY "資料年月" DESC
            LIMIT 1
            """,
            (code,),
        ),
        (
            """
            SELECT
              "當月營收" AS revenue,
              "資料年月" AS year_month,
              "去年同月增減(%)" AS yoy
            FROM tw_stock_monthly_revenue
            WHERE "公司代號" = %s
            ORDER BY "資料年月" DESC
            LIMIT 1
            """,
            (code,),
        ),
    ]
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                for sql, binds in candidates:
                    try:
                        cur.execute(sql, binds)
                        row = cur.fetchone()
                    except Exception:
                        conn.rollback()
                        continue
                    if not row:
                        continue
                    rev = to_number(row.get("revenue"))
                    # MOPS 月營收常以「千元」入庫；數值偏小時放大
                    if rev is not None and rev < 1e9:
                        rev = rev * 1000.0
                    yoy = _normalize_pct_ratio(row.get("yoy"))
                    return {
                        "revenue": rev,
                        "yearMonth": _normalize_year_month(row.get("year_month")),
                        "yoy": yoy,
                    }
    except Exception:
        pass
    return fetch_monthly_from_finmind(code) or empty


def build_overview_valuation(code: str, periods: list[str], latest: Optional[str]) -> Optional[dict]:
    """overview 用本益比摘要：收盤價 + 單季 EPS（YTD／近四季／粗估全年）。"""
    if not latest or not periods:
        return None
    close_price, close_date = fetch_latest_close(code)
    income_t = TABLES["income"]
    # 近四季 + Q4 換算可能需要同年其他季；抓足夠窗口後再補齊各年全年
    window = periods[: max(8, min(len(periods), 12))]
    years = sorted(
        {
            parse_period(p)[0]
            for p in window
            if parse_period(p)[1]
        }
    )
    if not years:
        return None
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                year_rows: list[dict] = []
                for y in years:
                    cur.execute(
                        f"""
                        SELECT * FROM {income_t}
                        WHERE "股票代號" = %s AND period LIKE %s
                        ORDER BY period
                        """,
                        (code, f"{y}%"),
                    )
                    year_rows.extend(serialize_row(r) for r in cur.fetchall())
    except Exception:
        return None
    if not year_rows:
        return None
    single_rows = transform_income_rows(year_rows, "single")
    return compute_pe_valuation(
        close_price=close_price,
        close_date=close_date,
        single_eps_rows=single_rows,
        latest_period=latest,
    )


def serialize_row(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if k in ("created_at", "updated_at"):
            out[k] = v.isoformat() if v else None
        elif isinstance(v, Decimal):
            out[k] = float(v)
        else:
            out[k] = v
    return out


_schema_cache: dict[str, list[str]] = {}


def table_columns(table: str) -> list[str]:
    if table in _schema_cache:
        return _schema_cache[table]
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %s
                ORDER BY ordinal_position
                """,
                (table,),
            )
            cols = [r["column_name"] for r in cur.fetchall()]
    data_cols = [c for c in cols if c not in {"股票代號", "period", "created_at", "updated_at"}]
    _schema_cache[table] = data_cols
    return data_cols


def schema_select_expressions(
    requested: list[str], available: set[str], *, alias: str = ""
) -> list[str]:
    """建立缺欄安全的 SELECT；缺少的 materialized 欄位以 NULL 回傳。"""
    prefix = f"{alias}." if alias else ""
    return [
        f'{prefix}"{key}"' if key in available else f'NULL AS "{key}"'
        for key in requested
    ]


@app.get("/api/health")
def health():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 AS ok")
                cur.fetchone()
        return jsonify({"ok": True, "service": "quantgems-finengine"})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.get("/api/meta")
def meta():
    catalog = load_catalog()
    fields = fields_meta()
    db_counts = {}
    for kind in ("income", "balance", "cashflow"):
        try:
            cols = table_columns(TABLES[kind])
            if kind == "balance":
                cols = filter_balance_columns(cols)
            db_counts[kind] = len(cols)
        except Exception:
            db_counts[kind] = fields[kind]["count"]
        fields[kind]["dbCount"] = db_counts[kind]
    combined_count = sum(len(keys) for _, _, keys in COMBINED_SECTIONS)
    ratio_count = sum(len(keys) for _, _, keys in RATIO_SECTIONS)
    db_counts["combined"] = combined_count + ratio_count
    db_counts["ratios"] = ratio_count
    return jsonify(
        {
            "brand": "QuantGems",
            "product": "財報引擎",
            "labels": LABELS_ZH,
            "fields": fields,
            "fieldCounts": db_counts,
            "catalogCounts": {
                k: len(catalog.get(k, {}).get("order", []))
                for k in ("income", "balance", "cashflow")
            },
            "emphasis": sorted(EMPHASIS_KEYS),
            "epsKeys": sorted(EPS_KEYS),
            "ratioKeys": RATIO_KEYS,
            "ratioUnits": RATIO_UNITS,
        }
    )


@app.get("/api/fields")
def api_fields():
    kind = (request.args.get("kind") or "").strip().lower()
    meta_all = fields_meta()
    if kind:
        if kind not in meta_all:
            return jsonify({"error": "kind must be income|balance|cashflow"}), 400
        return jsonify({"kind": kind, **meta_all[kind]})
    return jsonify(meta_all)


@app.get("/api/symbols/search")
def search_symbols():
    q = (request.args.get("q") or "").strip()
    if len(q) < 1:
        return jsonify({"items": []})
    limit = min(int(request.args.get("limit") or 20), 50)
    code = normalize_code(q)
    like = f"%{q}%"
    table = TABLES["symbols"]
    sql = f"""
        SELECT symbol, name, short_name, market, industry
        FROM {table}
        WHERE symbol ILIKE %s
           OR short_name ILIKE %s
           OR name ILIKE %s
           OR REPLACE(symbol, '.TW', '') = %s
           OR REPLACE(symbol, '.TWO', '') = %s
        ORDER BY
          CASE
            WHEN REPLACE(symbol, '.TW', '') = %s OR REPLACE(symbol, '.TWO', '') = %s THEN 0
            WHEN symbol ILIKE %s THEN 1
            WHEN short_name ILIKE %s THEN 2
            ELSE 3
          END,
          symbol
        LIMIT %s
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (like, like, like, code, code, code, code, f"{code}%", f"{q}%", limit),
            )
            rows = [serialize_row(r) for r in cur.fetchall()]
    for r in rows:
        r["code"] = normalize_code(r.get("symbol") or "")
        r["label"] = r.get("short_name") or r.get("name") or r["code"]
    return jsonify({"items": rows, "q": q})


@app.get("/api/reports/<code>/overview")
def report_overview(code: str):
    code = normalize_code(code)
    if not code:
        return jsonify({"error": "invalid code"}), 400

    basis = (request.args.get("basis") or "single").strip().lower()
    if basis not in ("single", "cumulative"):
        basis = "single"

    income_t = TABLES["income"]
    balance_t = TABLES["balance"]
    cash_t = TABLES["cashflow"]
    ratios_t = TABLES["ratios"]
    symbols_t = TABLES["symbols"]
    rsym = ratio_symbol(code)

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT symbol, name, short_name, market, industry
                FROM {symbols_t}
                WHERE REPLACE(symbol, '.TW', '') = %s
                   OR REPLACE(symbol, '.TWO', '') = %s
                LIMIT 1
                """,
                (code, code),
            )
            meta_row = cur.fetchone()

            cur.execute(
                f"""
                SELECT period FROM {income_t}
                WHERE "股票代號" = %s
                ORDER BY period DESC
                """,
                (code,),
            )
            periods = [r["period"] for r in cur.fetchall()]

            latest = periods[0] if periods else None
            highlight = None
            if latest:
                cur.execute(
                    f"""
                    SELECT
                      i.period,
                      i."Revenue" AS revenue,
                      i."GrossProfitFromOperations" AS gross_profit,
                      i."ProfitLossFromOperatingActivities" AS op_profit,
                      i."ProfitLoss" AS net_profit,
                      i."BasicEarningsLossPerShareTotal" AS eps,
                      b."Assets" AS assets,
                      b."Equity" AS equity,
                      b."Liabilities" AS liabilities,
                      c."NetCashFlowsFromUsedInOperatingActivities" AS cfo,
                      c."NetCashFlowsFromUsedInInvestingActivities" AS cfi,
                      c."NetCashFlowsFromUsedInFinancingActivities" AS cff
                    FROM {income_t} i
                    LEFT JOIN {balance_t} b
                      ON i."股票代號" = b."股票代號" AND i.period = b.period
                    LEFT JOIN {cash_t} c
                      ON i."股票代號" = c."股票代號" AND i.period = c.period
                    WHERE i."股票代號" = %s AND i.period = %s
                    """,
                    (code, latest),
                )
                highlight = cur.fetchone()

            ratio_sql = f"""
                SELECT period, gross_margin, op_margin, net_margin, roa, roe,
                       debt_ratio, current_ratio, quick_ratio,
                       roic, interest_coverage, revenue_yoy,
                       revenue, gross_profit, op_profit, net_profit, assets, equity
                FROM {ratios_t}
                WHERE symbol = %s OR symbol = %s
                   OR REPLACE(REPLACE(symbol, '.TWO', ''), '.TW', '') = %s
                ORDER BY period DESC
                LIMIT 16
            """
            try:
                cur.execute(ratio_sql, (rsym, code, code))
            except Exception:
                conn.rollback()
                cur.execute(
                    f"""
                    SELECT period, gross_margin, op_margin, net_margin, roa, roe,
                           debt_ratio, current_ratio, quick_ratio,
                           roic, interest_coverage,
                           revenue, gross_profit, op_profit, net_profit, assets, equity
                    FROM {ratios_t}
                    WHERE symbol = %s OR symbol = %s
                       OR REPLACE(REPLACE(symbol, '.TWO', ''), '.TW', '') = %s
                    ORDER BY period DESC
                    LIMIT 16
                    """,
                    (rsym, code, code),
                )
            ratios = [serialize_row(r) for r in cur.fetchall()]

    symbol = serialize_row(meta_row) if meta_row else {
        "symbol": f"{code}.TW",
        "name": None,
        "short_name": None,
        "market": None,
        "industry": None,
    }
    symbol["code"] = code
    symbol["label"] = symbol.get("short_name") or symbol.get("name") or code

    hl = serialize_row(highlight) if highlight else None
    if hl:
        hl["periodLabel"] = period_label(hl.get("period"))
        matched_ratio = next(
            (r for r in ratios if str(r.get("period") or "") == str(hl.get("period") or "")),
            ratios[0] if ratios else None,
        )
        _, hq = parse_period(hl.get("period"))
        needs_basis_rows = (basis == "single" and hq == 4) or (
            basis == "cumulative" and hq in (2, 3)
        )
        if needs_basis_rows:
            hy = str(hl.get("period") or "")[:4]
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        f"""
                        SELECT * FROM {income_t}
                        WHERE "股票代號" = %s AND period LIKE %s
                        ORDER BY period
                        """,
                        (code, f"{hy}%"),
                    )
                    year_rows = [serialize_row(r) for r in cur.fetchall()]
            transformed = transform_income_rows(year_rows, basis)
            matched_income = next(
                (r for r in transformed if r.get("period") == hl.get("period")),
                None,
            )
            if matched_income:
                hl = apply_highlight_income_basis(hl, matched_income)
            hl["periodLabel"] = period_label(hl.get("period"))
        hl = enrich_highlight_ratios(hl, matched_ratio)

    valuation = build_overview_valuation(code, periods, latest)
    monthly = fetch_monthly_revenue(code)

    if hl:
        if valuation:
            hl["est_pe"] = valuation.get("estPe")
            hl["est_annual_eps"] = valuation.get("estAnnualEps")
            hl["ttm_pe"] = valuation.get("ttmPe")
            hl["close_price"] = valuation.get("closePrice")
            if valuation.get("latestSingleEps") is not None:
                hl["eps_single"] = valuation.get("latestSingleEps")
            if valuation.get("ytdEps") is not None:
                hl["eps_cumulative"] = valuation.get("ytdEps")
        if hl.get("eps_single") is None:
            hl["eps_single"] = hl.get("eps")
        if hl.get("eps_cumulative") is None:
            hl["eps_cumulative"] = hl.get("eps")
        hl["monthly_revenue"] = monthly.get("revenue")
        hl["monthly_revenue_yoy"] = monthly.get("yoy")
        hl["monthlyRevenuePeriod"] = monthly.get("yearMonth")

    return jsonify(
        {
            "symbol": symbol,
            "periods": [{"value": p, "label": period_label(p)} for p in periods],
            "latestPeriod": latest,
            "highlight": hl,
            "valuation": valuation,
            "incomeBasis": basis,
            "ratios": [
                {**r, "periodLabel": period_label(r.get("period"))} for r in ratios
            ],
        }
    )


def _fetch_table_rows(code: str, kind: str, *, limit: int, periods: Optional[list[str]] = None) -> list[dict]:
    table = TABLES[kind]
    with get_conn() as conn:
        with conn.cursor() as cur:
            if periods:
                cur.execute(
                    f"""
                    SELECT * FROM {table}
                    WHERE "股票代號" = %s AND period = ANY(%s)
                    ORDER BY period DESC
                    """,
                    (code, periods),
                )
            else:
                cur.execute(
                    f"""
                    SELECT * FROM {table}
                    WHERE "股票代號" = %s
                    ORDER BY period DESC
                    LIMIT %s
                    """,
                    (code, limit),
                )
            return [serialize_row(r) for r in cur.fetchall()]


def _apply_income_basis(code: str, rows: list[dict], basis: str) -> list[dict]:
    if not rows:
        return rows
    original_periods = {str(r.get("period")) for r in rows}
    extra_rows: list[dict] = []
    years_q4 = {
        parse_period(r.get("period"))[0]
        for r in rows
        if parse_period(r.get("period"))[1] == 4
    }
    if years_q4:
        table = TABLES["income"]
        with get_conn() as conn:
            with conn.cursor() as cur:
                for year in years_q4:
                    cur.execute(
                        f"""
                        SELECT * FROM {table}
                        WHERE "股票代號" = %s AND period LIKE %s
                        ORDER BY period
                        """,
                        (code, f"{year}%"),
                    )
                    extra_rows.extend(serialize_row(r) for r in cur.fetchall())
    ctx_rows = ensure_income_year_context(rows, extra_rows)
    transformed = transform_income_rows(ctx_rows, basis)
    return [r for r in transformed if str(r.get("period")) in original_periods]


def _rows_by_period(rows: list[dict]) -> dict[str, dict]:
    return {str(r.get("period")): r for r in rows if r.get("period") is not None}


def _is_financial_symbol(code: str) -> bool:
    table = TABLES["symbols"]
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    SELECT name, short_name, industry
                    FROM {table}
                    WHERE REPLACE(REPLACE(symbol, '.TWO', ''), '.TW', '') = %s
                    LIMIT 1
                    """,
                    (code,),
                )
                row = cur.fetchone() or {}
    except Exception:
        return False
    text = " ".join(
        str(row.get(key) or "") for key in ("name", "short_name", "industry")
    ).lower()
    return any(
        word in text
        for word in ("金融", "金控", "銀行", "保險", "證券", "票券", "bank", "insurance")
    )


def _fetch_ratio_rows(code: str, *, limit: int, periods: Optional[list[str]] = None) -> list[dict]:
    table = TABLES["ratios"]
    rsym = ratio_symbol(code)
    available = set(table_columns(table))
    fields = ", ".join(schema_select_expressions(RATIO_KEYS, available))
    with get_conn() as conn:
        with conn.cursor() as cur:
            if periods:
                cur.execute(
                    f"""
                    SELECT period, {fields} FROM {table}
                    WHERE (
                      symbol = %s OR symbol = %s
                      OR REPLACE(REPLACE(symbol, '.TWO', ''), '.TW', '') = %s
                    )
                      AND period = ANY(%s)
                    ORDER BY period DESC
                    """,
                    (rsym, code, code, periods),
                )
            else:
                cur.execute(
                    f"""
                    SELECT period, {fields} FROM {table}
                    WHERE symbol = %s OR symbol = %s
                       OR REPLACE(REPLACE(symbol, '.TWO', ''), '.TW', '') = %s
                    ORDER BY period DESC
                    LIMIT %s
                    """,
                    (rsym, code, code, limit),
                )
            return [serialize_row(r) for r in cur.fetchall()]


def _first_number(row: dict, *keys: str) -> Optional[float]:
    for key in keys:
        val = to_number(row.get(key))
        if val is not None:
            return val
    return None


def _compute_ratio_fallback(
    key: str,
    income_row: Optional[dict],
    balance_row: Optional[dict],
    cashflow_row: Optional[dict] = None,
) -> Optional[float]:
    income_row = income_row or {}
    balance_row = balance_row or {}
    cashflow_row = cashflow_row or {}
    rev = to_number(income_row.get("Revenue"))
    gp = to_number(income_row.get("GrossProfitFromOperations"))
    op = to_number(income_row.get("ProfitLossFromOperatingActivities"))
    np_ = to_number(income_row.get("ProfitLoss"))
    assets = _first_number(balance_row, "Assets", "TotalAssets")
    equity = _first_number(
        balance_row,
        "Equity",
        "TotalEquity",
        "EquityAttributableToOwnersOfParent",
    )
    liab = _first_number(balance_row, "Liabilities", "TotalLiabilities")
    ca = _first_number(balance_row, "CurrentAssets", "TotalCurrentAssets")
    cl = _first_number(balance_row, "CurrentLiabilities", "TotalCurrentLiabilities")
    cash = to_number(balance_row.get("CashAndCashEquivalents"))
    cfo = _first_number(
        cashflow_row,
        "NetCashFlowsFromUsedInOperatingActivities",
        "CashFlowsFromUsedInOperations",
    )
    capex = _first_number(
        cashflow_row,
        "AcquisitionOfPropertyPlantAndEquipment",
        "AcquisitionOfIntangibleAssets",
    )
    fcf = cfo - abs(capex) if cfo is not None and capex is not None else None

    if key == "gross_margin":
        return safe_div(gp, rev)
    if key == "op_margin":
        return safe_div(op, rev)
    if key == "net_margin":
        return safe_div(np_, rev)
    if key == "roa":
        return safe_div(np_, assets)
    if key == "roe":
        return safe_div(np_, equity)
    if key == "debt_ratio":
        return safe_div(liab, assets)
    if key == "equity_ratio":
        return safe_div(equity, assets)
    if key == "debt_to_equity":
        return safe_div(liab, equity)
    if key == "current_ratio":
        return safe_div(ca, cl)
    if key == "quick_ratio":
        # 無細項時以流動資產近似
        return safe_div(ca, cl)
    if key == "cash_ratio" or key == "cash_cl_ratio":
        return safe_div(cash, cl)
    if key == "operating_cash_flow":
        return cfo
    if key == "free_cash_flow":
        return fcf
    if key == "operating_cash_to_net_income":
        return safe_div(cfo, np_)
    if key == "free_cash_flow_margin":
        return safe_div(fcf, rev)
    return None


def _ratio_value_for_period(
    key: str,
    period: str,
    ratio_by_period: dict[str, dict],
    income_by_period: dict[str, dict],
    balance_by_period: dict[str, dict],
    cashflow_by_period: Optional[dict[str, dict]] = None,
    *,
    prefer_computed_income: bool = False,
) -> Optional[float]:
    # 獲利相關比率：依單季／累計損益重算，避免吃到資料庫累計 Q4
    if prefer_computed_income and key in INCOME_LINKED_RATIO_KEYS:
        computed = _compute_ratio_fallback(
            key,
            income_by_period.get(period),
            balance_by_period.get(period),
            (cashflow_by_period or {}).get(period),
        )
        if computed is not None:
            return computed

    row = ratio_by_period.get(period) or {}
    val = to_number(row.get(key))
    if val is not None:
        return val
    return _compute_ratio_fallback(
        key,
        income_by_period.get(period),
        balance_by_period.get(period),
        (cashflow_by_period or {}).get(period),
    )


def build_ratio_sections(
    periods: list[str],
    *,
    ratio_rows: list[dict],
    income_rows: list[dict],
    balance_rows: list[dict],
    cashflow_rows: Optional[list[dict]] = None,
    only_with_values: bool = True,
    prefer_computed_income: bool = False,
    not_applicable_keys: Optional[set[str]] = None,
) -> list[dict]:
    ratio_by = _rows_by_period(ratio_rows)
    income_by = _rows_by_period(income_rows)
    balance_by = _rows_by_period(balance_rows)
    cashflow_by = _rows_by_period(cashflow_rows or [])
    guarded_keys = not_applicable_keys or set()
    sections = []
    for sid, title, keys in RATIO_SECTIONS:
        items = []
        for key in keys:
            values = {}
            any_val = False
            for p in periods:
                val = _ratio_value_for_period(
                    key,
                    p,
                    ratio_by,
                    income_by,
                    balance_by,
                    cashflow_by,
                    prefer_computed_income=prefer_computed_income,
                )
                values[p] = val
                if val is not None:
                    any_val = True
            if only_with_values and not any_val and key not in guarded_keys:
                continue
            not_applicable = key in guarded_keys
            has_materialized = any(
                to_number((ratio_by.get(p) or {}).get(key)) is not None
                for p in periods
            )
            items.append(
                {
                    "key": key,
                    "label": LABELS_ZH.get(key, key),
                    "emphasis": key in {"gross_margin", "roe", "debt_ratio", "current_ratio"},
                    "isEps": False,
                    "isRatio": True,
                    "isMultiple": key in RATIO_MULTIPLE_KEYS,
                    "unit": RATIO_UNITS.get(key, "percent"),
                    "applicable": not not_applicable,
                    "applicability": {
                        p: not not_applicable for p in periods
                    },
                    "source": (
                        "materialized"
                        if has_materialized
                        else ("fallback" if any_val else None)
                    ),
                    "values": values,
                }
            )
        if items:
            sections.append({"section": title, "id": sid, "items": items})
    return sections


def build_ratios_statement(
    code: str,
    *,
    limit: int = 8,
    basis: str = "single",
    only_with_values: bool = True,
) -> dict:
    if basis not in ("single", "cumulative"):
        basis = "single"

    income_rows = _fetch_table_rows(code, "income", limit=limit)
    income_rows = _apply_income_basis(code, income_rows, basis)[:limit]
    periods = [str(r.get("period")) for r in income_rows if r.get("period")]
    if not periods:
        ratio_rows = _fetch_ratio_rows(code, limit=limit)
        periods = [str(r.get("period")) for r in ratio_rows if r.get("period")]
        income_rows = []
        balance_rows = []
        cashflow_rows = []
        ratio_rows = ratio_rows[:limit]
    else:
        balance_rows = _fetch_table_rows(code, "balance", limit=limit, periods=periods)
        cashflow_rows = _fetch_table_rows(code, "cashflow", limit=limit, periods=periods)
        ratio_rows = _fetch_ratio_rows(code, limit=limit, periods=periods)

    sections = build_ratio_sections(
        periods,
        ratio_rows=ratio_rows,
        income_rows=income_rows,
        balance_rows=balance_rows,
        cashflow_rows=cashflow_rows,
        only_with_values=only_with_values,
        prefer_computed_income=True,
        not_applicable_keys=(
            FINANCIAL_NOT_APPLICABLE_RATIO_KEYS
            if _is_financial_symbol(code)
            else set()
        ),
    )
    field_total = sum(len(keys) for _, _, keys in RATIO_SECTIONS)
    return {
        "code": code,
        "kind": "ratios",
        "periods": [{"value": p, "label": period_label(p)} for p in periods],
        "sections": sections,
        "fieldTotal": field_total,
        "fieldShown": sum(len(s["items"]) for s in sections),
        "showAllFields": not only_with_values,
        "incomeBasis": basis,
        "raw": ratio_rows,
    }


def build_combined_statement(
    code: str,
    *,
    limit: int = 8,
    basis: str = "single",
    only_with_values: bool = True,
) -> dict:
    income_rows = _fetch_table_rows(code, "income", limit=limit)
    income_rows = _apply_income_basis(code, income_rows, basis)[:limit]
    periods = [str(r.get("period")) for r in income_rows if r.get("period")]
    if not periods:
        field_total = sum(len(keys) for _, _, keys in COMBINED_SECTIONS) + sum(
            len(keys) for _, _, keys in RATIO_SECTIONS
        )
        return {
            "code": code,
            "kind": "combined",
            "periods": [],
            "sections": [],
            "fieldTotal": field_total,
            "fieldShown": 0,
            "showAllFields": not only_with_values,
            "incomeBasis": basis,
            "raw": [],
        }

    balance_rows = _fetch_table_rows(code, "balance", limit=limit, periods=periods)
    cash_rows = _fetch_table_rows(code, "cashflow", limit=limit, periods=periods)
    ratio_rows = _fetch_ratio_rows(code, limit=limit, periods=periods)
    by_kind = {
        "income": _rows_by_period(income_rows),
        "balance": _rows_by_period(balance_rows),
        "cashflow": _rows_by_period(cash_rows),
    }

    sections = []
    for sid, title, keys in COMBINED_SECTIONS:
        items = []
        source = by_kind[sid]
        for key in keys:
            values = {}
            any_val = False
            for p in periods:
                raw = source.get(p, {}).get(key)
                val = to_number(raw)
                values[p] = val
                if val is not None:
                    any_val = True
            if only_with_values and not any_val:
                continue
            items.append(
                {
                    "key": key,
                    "label": label_for(sid, key),
                    "emphasis": key in EMPHASIS_KEYS,
                    "isEps": key in EPS_KEYS,
                    "isRatio": False,
                    "values": values,
                }
            )
        if items:
            sections.append({"section": title, "id": sid, "items": items})

    ratio_sections = build_ratio_sections(
        periods,
        ratio_rows=ratio_rows,
        income_rows=income_rows,
        balance_rows=balance_rows,
        cashflow_rows=cash_rows,
        only_with_values=only_with_values,
        prefer_computed_income=True,
        not_applicable_keys=(
            FINANCIAL_NOT_APPLICABLE_RATIO_KEYS
            if _is_financial_symbol(code)
            else set()
        ),
    )
    sections.extend(ratio_sections)

    field_total = sum(len(keys) for _, _, keys in COMBINED_SECTIONS) + sum(
        len(keys) for _, _, keys in RATIO_SECTIONS
    )
    field_shown = sum(len(s["items"]) for s in sections)
    return {
        "code": code,
        "kind": "combined",
        "periods": [{"value": p, "label": period_label(p)} for p in periods],
        "sections": sections,
        "fieldTotal": field_total,
        "fieldShown": field_shown,
        "showAllFields": not only_with_values,
        "incomeBasis": basis,
        "raw": income_rows,
    }


@app.get("/api/reports/<code>/<kind>")
def report_statement(code: str, kind: str):
    code = normalize_code(code)
    kind = (kind or "").strip().lower()
    if not code:
        return jsonify({"error": "invalid code"}), 400

    limit = min(int(request.args.get("limit") or 8), 20)
    periods_arg = (request.args.get("periods") or "").strip()
    show_all = request.args.get("full", "").lower() in ("1", "true", "yes")
    basis = (request.args.get("basis") or "single").strip().lower()
    if basis not in ("single", "cumulative"):
        basis = "single"

    if kind == "combined":
        return jsonify(
            build_combined_statement(
                code,
                limit=limit,
                basis=basis,
                only_with_values=not show_all,
            )
        )

    if kind == "ratios":
        return jsonify(
            build_ratios_statement(
                code,
                limit=limit,
                basis=basis,
                only_with_values=not show_all,
            )
        )

    if kind not in TABLES or kind in ("ratios", "symbols"):
        return jsonify(
            {"error": "kind must be income|balance|cashflow|combined|ratios"}
        ), 400
    table = TABLES[kind]

    if periods_arg:
        wanted = [p.strip() for p in periods_arg.split(",") if p.strip()]
        rows = _fetch_table_rows(code, kind, limit=limit, periods=wanted)
    else:
        rows = _fetch_table_rows(code, kind, limit=limit)

    if kind == "income":
        rows = _apply_income_basis(code, rows, basis)

    db_columns = table_columns(table)
    if kind == "balance":
        db_columns = filter_balance_columns(db_columns)
    rows = rows[:limit]
    periods = [r.get("period") for r in rows]
    sections = build_statement_sections(
        kind,
        rows,
        db_columns,
        only_with_values=not show_all,
    )
    field_total = len(db_columns)
    field_shown = sum(len(s["items"]) for s in sections)

    return jsonify(
        {
            "code": code,
            "kind": kind,
            "periods": [{"value": p, "label": period_label(p)} for p in periods],
            "sections": sections,
            "fieldTotal": field_total,
            "fieldShown": field_shown,
            "showAllFields": show_all,
            "incomeBasis": basis if kind in ("income", "combined") else None,
            "raw": rows,
        }
    )


@app.get("/api/screener/meta")
def screener_meta():
    with get_conn() as conn:
        industries = list_industries(conn, TABLES["symbols"])
        periods = list_periods(conn, TABLES["ratios"], 16)
    return jsonify(
        {
            "presets": list_presets(),
            "industries": industries,
            "periods": periods,
            "markets": [
                {"id": "both", "label": "上市＋上櫃"},
                {"id": "listed", "label": "上市"},
                {"id": "otc", "label": "上櫃"},
            ],
        }
    )


@app.get("/api/screener")
def screener():
    params = parse_screener_args(request.args)
    try:
        with get_conn() as conn:
            payload = run_screener(conn, TABLES, params)
        return jsonify(payload)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def list_public_seo_items(limit: int = 4000) -> list[dict]:
    table = TABLES["symbols"]
    sql = f"""
        SELECT
          symbol,
          COALESCE(NULLIF(short_name, ''), NULLIF(name, ''), symbol) AS name
        FROM {table}
        WHERE COALESCE(symbol, '') <> ''
        ORDER BY symbol
        LIMIT %s
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (limit,))
            rows = [serialize_row(r) for r in cur.fetchall()]
    items = []
    seen: set[str] = set()
    for row in rows:
        code = normalize_code(row.get("symbol") or "")
        if not code or code in seen:
            continue
        seen.add(code)
        items.append({"code": code, "name": row.get("name") or code})
    return items


@app.get("/api/symbols/public-seo")
def public_seo_symbols():
    """公開個股清單，供 sitemap 與 SEO 落地頁使用。"""
    try:
        limit = min(max(int(request.args.get("limit") or 4000), 1), 8000)
    except (TypeError, ValueError):
        limit = 4000
    items = list_public_seo_items(limit)
    return jsonify({"items": items, "count": len(items)})


@app.get("/sitemap.xml")
@app.get("/api/sitemap.xml")
def sitemap_xml():
    """即時 sitemap：建置當下不必打 live API，第一次 deploy 就有個股 URL。"""
    origin = (os.getenv("SITE_URL") or os.getenv("VITE_SITE_URL") or DEFAULT_ORIGIN).rstrip("/")
    try:
        items = list_public_seo_items(4000)
        codes = [item["code"] for item in items]
    except Exception:
        codes = ["2330"]
    xml = build_sitemap_xml(origin, codes)
    return Response(
        xml,
        mimetype="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=0, s-maxage=3600"},
    )


@app.get("/api/stats")
def stats():
    with get_conn() as conn:
        with conn.cursor() as cur:
            out = {}
            for key, table in TABLES.items():
                if key == "symbols":
                    continue
                cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
                out[key] = cur.fetchone()["n"]
            cur.execute(
                f'SELECT COUNT(DISTINCT "股票代號") AS n FROM {TABLES["income"]}'
            )
            out["companies"] = cur.fetchone()["n"]
            cur.execute(f"SELECT MAX(period) AS p FROM {TABLES['income']}")
            out["latestPeriod"] = cur.fetchone()["p"]
            for fk, table in (
                ("incomeFields", TABLES["income"]),
                ("balanceFields", TABLES["balance"]),
                ("cashflowFields", TABLES["cashflow"]),
            ):
                try:
                    cols = table_columns(table)
                    if fk == "balanceFields":
                        cols = filter_balance_columns(cols)
                    out[fk] = len(cols)
                except Exception:
                    out[fk] = None
    return jsonify(out)


if __name__ == "__main__":
    port = int(os.getenv("FINENGINE_PORT", "8787"))
    app.run(host="0.0.0.0", port=port, debug=True)
