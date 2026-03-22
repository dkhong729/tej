from __future__ import annotations

import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "data" / "processed" / "reg_listing_analysis"
PUBLIC_DATA_PATH = ROOT / "reg-dreamy-dashboard" / "public" / "data" / "dashboard-data.json"
PUBLIC_CHART_DIR = ROOT / "reg-dreamy-dashboard" / "public" / "charts"

KEEP_CHART_FILES = [
    "01_reg_day_price_vs_mcap_log_color_date.png",
    "04_listing_timeline_heatmap.png",
    "05_event_study_price_mcap_index.png",
    "06_pe_vs_ps_bubble_mcap.png",
    "08_pre4q_growth_curve.png",
    "09_pre1y_volatility_trend.png",
]

CHART_META = {
    "01_reg_day_price_vs_mcap_log_color_date.png": {
        "title": "興櫃日股價 vs 市值（log）",
        "description": "用日期著色觀察不同年度掛牌公司在興櫃日的估值位置。",
    },
    "04_listing_timeline_heatmap.png": {
        "title": "興櫃掛牌時間熱圖",
        "description": "檢視年份與月份分布，辨識掛牌旺季與週期。",
    },
    "05_event_study_price_mcap_index.png": {
        "title": "掛牌前 12 個月事件研究",
        "description": "以掛牌日為 t=0，回看 t-12 至 t-1 的平均動能路徑。",
    },
    "06_pe_vs_ps_bubble_mcap.png": {
        "title": "P/E vs P/S 泡泡圖",
        "description": "泡泡大小為市值，用來區分高成長估值與獲利型公司。",
    },
    "08_pre4q_growth_curve.png": {
        "title": "興櫃前四季財務成長曲線",
        "description": "聚焦掛牌前四季的營運與獲利結構變化。",
    },
    "09_pre1y_volatility_trend.png": {
        "title": "興櫃前一年波動趨勢",
        "description": "觀察掛牌前一年價格波動是否收斂。",
    },
}

LEGACY_INDUSTRY_MAP = {
    "電子科技": "電子與半導體",
    "生技醫療": "生技醫療",
    "傳產製造": "工業製造",
    "能源環保": "綠能環保",
    "金融保險": "金融保險",
    "食品農業": "食品農業",
    "消費零售": "消費與零售",
    "建材營建": "建材營建",
    "航運物流": "運輸物流",
}

INDUSTRY_KEYWORDS = [
    ("金融保險", ["金控", "銀行", "保險", "證券", "投信", "租賃", "票券", "保經"]),
    ("運輸物流", ["航運", "航空", "物流", "貨櫃", "船務", "運通", "車隊", "快遞", "倉儲"]),
    ("觀光餐旅", ["觀光", "旅行", "旅遊", "飯店", "酒店", "餐飲", "餐旅", "休閒", "旅館"]),
    ("食品農業", ["食品", "農", "畜", "牧", "漁", "飲", "酒", "米", "肉", "麥"]),
    ("綠能環保", ["能源", "太陽能", "風電", "碳", "環保", "回收", "節能", "環科", "環境"]),
    ("生技醫療", ["生醫", "生技", "醫", "藥", "療", "幹細胞", "再生", "疫苗", "診斷", "醫材"]),
    ("建材營建", ["營造", "建設", "建材", "水泥", "地產", "不動產", "房屋", "鋼構"]),
    ("消費與零售", ["零售", "百貨", "電商", "超商", "通路", "五金", "家居", "商店", "生活"]),
]

PRE4Q_METRICS = [
    ("pre4qRevenueSum", "營業收入淨額"),
    ("pre4qCostSum", "營業成本"),
    ("pre4qConsolidatedIncomeSum", "合併總損益"),
    ("pre4qParentNetIncomeSum", "歸屬母公司淨利(損)"),
    ("pre4qEpsSum", "每股盈餘"),
    ("pre4qEbitSum", "稅前息前淨利"),
]


def read_csv_auto(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp950", "big5", "latin1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"Cannot read file: {path}")


def parse_code(value: Any) -> str:
    digits = re.sub(r"\D", "", str(value))
    return digits.zfill(4) if digits else ""


def parse_code_int(code: str) -> int | None:
    try:
        return int(code)
    except (TypeError, ValueError):
        return None


def parse_date_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        text = str(value).strip()
        return text or None
    return f"{parsed.month}/{parsed.day}/{parsed.year}"


def to_float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return num


def median_or_none(series: pd.Series) -> float | None:
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    if numeric.empty:
        return None
    return float(numeric.median())


def mean_or_none(series: pd.Series) -> float | None:
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    if numeric.empty:
        return None
    return float(numeric.mean())


def std_or_none(series: pd.Series) -> float | None:
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    if numeric.empty:
        return None
    return float(numeric.std(ddof=0))


def infer_industry(code: str, legacy_industry: Any, name: Any) -> str:
    legacy_text = str(legacy_industry).strip() if legacy_industry is not None else ""
    if legacy_text and legacy_text != "其他":
        return LEGACY_INDUSTRY_MAP.get(legacy_text, legacy_text)

    company_name = str(name).strip() if name is not None else ""
    for industry, keywords in INDUSTRY_KEYWORDS:
        if any(keyword in company_name for keyword in keywords):
            return industry

    code_int = parse_code_int(code)
    if code_int is None:
        return "其他"

    if 1100 <= code_int <= 1399:
        return "食品農業"
    if 1400 <= code_int <= 1799:
        return "生技醫療"
    if 1800 <= code_int <= 2399:
        return "工業製造"
    if 2400 <= code_int <= 2499:
        return "電子與半導體"
    if 2500 <= code_int <= 2599:
        return "建材營建"
    if 2600 <= code_int <= 2699:
        return "運輸物流"
    if 2700 <= code_int <= 2799:
        return "觀光餐旅"
    if 2800 <= code_int <= 2899:
        return "金融保險"
    if 2900 <= code_int <= 2999:
        return "消費與零售"
    if 3000 <= code_int <= 3999:
        return "電子與半導體"
    if 4100 <= code_int <= 4199:
        return "生技醫療"
    if 4200 <= code_int <= 4999:
        return "工業製造"
    if 5200 <= code_int <= 5399:
        return "電子與半導體"
    if 5400 <= code_int <= 5599:
        return "工業製造"
    if 5800 <= code_int <= 6099:
        return "金融保險"
    if 6100 <= code_int <= 6399:
        return "電子與半導體"
    if 6400 <= code_int <= 6999:
        return "創新科技與軟體"
    if 7400 <= code_int <= 7999:
        return "創新科技與軟體"
    if 8000 <= code_int <= 8299:
        return "電子與半導體"
    if 8300 <= code_int <= 8399:
        return "工業製造"
    if 8400 <= code_int <= 8499:
        return "創新科技與軟體"
    if 8900 <= code_int <= 8999:
        return "工業製造"
    return "其他"


def make_histogram(
    values: pd.Series,
    bins: list[float],
    overflow_label: str | None = None,
    decimals: int = 1,
) -> list[dict[str, Any]]:
    numeric = pd.to_numeric(values, errors="coerce").dropna().tolist()
    if len(bins) < 2:
        return []

    bucket_labels = []
    bucket_counts = []

    for idx in range(len(bins) - 1):
        lo = bins[idx]
        hi = bins[idx + 1]
        label = f"{lo:.{decimals}f}-{hi:.{decimals}f}"
        bucket_labels.append(label)
        bucket_counts.append(0)

    overflow_count = 0
    for value in numeric:
        placed = False
        for idx in range(len(bins) - 1):
            lo = bins[idx]
            hi = bins[idx + 1]
            is_last = idx == len(bins) - 2 and overflow_label is None
            if value >= lo and (value < hi or (is_last and value <= hi)):
                bucket_counts[idx] += 1
                placed = True
                break
        if not placed:
            if overflow_label is not None and value >= bins[-1]:
                overflow_count += 1
            elif value < bins[0]:
                bucket_counts[0] += 1
            else:
                bucket_counts[-1] += 1

    hist = [{"bucket": label, "count": int(count)} for label, count in zip(bucket_labels, bucket_counts)]
    if overflow_label is not None:
        hist.append({"bucket": overflow_label, "count": int(overflow_count)})
    return hist


def company_record(row: pd.Series) -> dict[str, Any]:
    reg_date = parse_date_str(row.get("regDateRaw"))
    reg_year = None
    if reg_date:
        parts = reg_date.split("/")
        if len(parts) == 3 and parts[-1].isdigit():
            reg_year = int(parts[-1])

    return {
        "code": row.get("code"),
        "name": row.get("name"),
        "regDate": reg_date,
        "close": to_float_or_none(row.get("close")),
        "mcapM": to_float_or_none(row.get("mcapM")),
        "pe": to_float_or_none(row.get("pe")),
        "ps": to_float_or_none(row.get("ps")),
        "matchType": row.get("matchType"),
        "industryLegacy": row.get("industryLegacy"),
        "industryClass": row.get("industryClass"),
        "pre4qCount": to_float_or_none(row.get("pre4qCount")),
        "pre4qRevenueSum": to_float_or_none(row.get("pre4qRevenueSum")),
        "pre4qCostSum": to_float_or_none(row.get("pre4qCostSum")),
        "pre4qConsolidatedIncomeSum": to_float_or_none(row.get("pre4qConsolidatedIncomeSum")),
        "pre4qParentNetIncomeSum": to_float_or_none(row.get("pre4qParentNetIncomeSum")),
        "pre4qEpsSum": to_float_or_none(row.get("pre4qEpsSum")),
        "pre4qWeightedSharesSum": to_float_or_none(row.get("pre4qWeightedSharesSum")),
        "pre4qEbitSum": to_float_or_none(row.get("pre4qEbitSum")),
        "pre1yPeMean": to_float_or_none(row.get("pre1yPeMean")),
        "pre1yPsMean": to_float_or_none(row.get("pre1yPsMean")),
        "peSprint90Pct": to_float_or_none(row.get("peSprint90Pct")),
        "psSprint90Pct": to_float_or_none(row.get("psSprint90Pct")),
        "valuationPremiumPePct": to_float_or_none(row.get("valuationPremiumPePct")),
        "valuationPremiumPsPct": to_float_or_none(row.get("valuationPremiumPsPct")),
        "post3mReturnPct": to_float_or_none(row.get("post3mReturnPct")),
        "regYear": reg_year,
    }


def main() -> None:
    valuation = read_csv_auto(SOURCE_DIR / "reg_day_valuation_2007plus.csv")
    pre4q = read_csv_auto(SOURCE_DIR / "pre4q_company_metrics_2007plus.csv")
    reg_stats = read_csv_auto(SOURCE_DIR / "reg_day_stats_copy_2007plus.csv")
    regression = read_csv_auto(SOURCE_DIR / "regression_threshold_2007plus.csv")

    v_code_col = valuation.columns[0]
    v_name_col = valuation.columns[1]

    valuation_norm = pd.DataFrame(
        {
            "code": valuation[v_code_col].map(parse_code),
            "name": valuation[v_name_col].astype(str).str.strip(),
            "regDateRaw": valuation.iloc[:, 2],
            "close": pd.to_numeric(valuation.iloc[:, 3], errors="coerce"),
            "mcapM": pd.to_numeric(valuation.iloc[:, 4], errors="coerce"),
            "pe": pd.to_numeric(valuation.iloc[:, 5], errors="coerce"),
            "ps": pd.to_numeric(valuation.iloc[:, 6], errors="coerce"),
            "matchType": valuation.iloc[:, 7].astype(str).str.strip(),
        }
    )

    pre4q_norm = pd.DataFrame(
        {
            "code": pre4q["code"].map(parse_code),
            "preName": pre4q["name"].astype(str).str.strip(),
            "regDatePreRaw": pre4q["reg_date"],
            "industryLegacy": pre4q["industry"].astype(str).str.strip(),
            "pre4qCount": pd.to_numeric(pre4q["pre4q_count"], errors="coerce"),
            "pre4qRevenueSum": pd.to_numeric(pre4q["pre4q_revenue_sum"], errors="coerce"),
            "pre4qCostSum": pd.to_numeric(pre4q["pre4q_cost_sum"], errors="coerce"),
            "pre4qConsolidatedIncomeSum": pd.to_numeric(pre4q["pre4q_consolidated_income_sum"], errors="coerce"),
            "pre4qParentNetIncomeSum": pd.to_numeric(pre4q["pre4q_parent_net_income_sum"], errors="coerce"),
            "pre4qEpsSum": pd.to_numeric(pre4q["pre4q_eps_sum"], errors="coerce"),
            "pre4qWeightedSharesSum": pd.to_numeric(pre4q["pre4q_weighted_shares_sum"], errors="coerce"),
            "pre4qEbitSum": pd.to_numeric(pre4q["pre4q_ebit_sum"], errors="coerce"),
            "pre1yPeMean": pd.to_numeric(pre4q["pre1y_pe_mean"], errors="coerce"),
            "pre1yPsMean": pd.to_numeric(pre4q["pre1y_ps_mean"], errors="coerce"),
            "peSprint90Pct": pd.to_numeric(pre4q["pe_sprint90_pct"], errors="coerce"),
            "psSprint90Pct": pd.to_numeric(pre4q["ps_sprint90_pct"], errors="coerce"),
            "valuationPremiumPePct": pd.to_numeric(pre4q["valuation_premium_pe_pct"], errors="coerce"),
            "valuationPremiumPsPct": pd.to_numeric(pre4q["valuation_premium_ps_pct"], errors="coerce"),
            "post3mReturnPct": pd.to_numeric(pre4q["post_3m_return_pct"], errors="coerce"),
        }
    )

    merged = valuation_norm.merge(pre4q_norm, how="left", on="code")
    merged["name"] = merged["name"].fillna(merged["preName"])
    merged["regDateRaw"] = merged["regDateRaw"].fillna(merged["regDatePreRaw"])
    merged["industryClass"] = merged.apply(
        lambda r: infer_industry(str(r.get("code", "")), r.get("industryLegacy"), r.get("name")),
        axis=1,
    )

    companies = [company_record(row) for _, row in merged.iterrows()]
    companies.sort(key=lambda c: (c["code"] or "", c["regDate"] or ""))

    company_df = pd.DataFrame(companies)

    summary = {
        "companyCount": int(len(company_df)),
        "snapshotAvailable": int(company_df["close"].notna().sum()),
        "pre4qComplete": int((company_df["pre4qCount"] >= 4).sum()),
        "avgClose": mean_or_none(company_df["close"]),
        "avgMcapM": mean_or_none(company_df["mcapM"]),
        "medianPE": median_or_none(company_df["pe"]),
        "medianPS": median_or_none(company_df["ps"]),
    }

    stats_table = []
    for metric_name, field in [
        ("收盤價(元)", "close"),
        ("市值(百萬元)", "mcapM"),
        ("本益比-TEJ", "pe"),
        ("股價營收比-TEJ", "ps"),
    ]:
        metric_series = pd.to_numeric(company_df[field], errors="coerce").dropna()
        stats_table.append(
            {
                "metric": metric_name,
                "count": int(metric_series.shape[0]),
                "mean": mean_or_none(metric_series),
                "std": std_or_none(metric_series),
                "median": median_or_none(metric_series),
            }
        )

    if not reg_stats.empty:
        stats_table = []
        for _, row in reg_stats.iterrows():
            stats_table.append(
                {
                    "metric": str(row.iloc[0]),
                    "count": int(row.iloc[1]) if pd.notna(row.iloc[1]) else 0,
                    "mean": to_float_or_none(row.iloc[2]),
                    "std": to_float_or_none(row.iloc[3]),
                    "median": to_float_or_none(row.iloc[4]),
                }
            )

    regression_obj = {}
    if not regression.empty:
        first = regression.iloc[0].to_dict()
        regression_obj = {k: to_float_or_none(v) for k, v in first.items()}

    global_medians = {
        "close": median_or_none(company_df["close"]),
        "mcapM": median_or_none(company_df["mcapM"]),
        "pe": median_or_none(company_df["pe"]),
        "ps": median_or_none(company_df["ps"]),
        "valuationPremiumPePct": median_or_none(company_df["valuationPremiumPePct"]),
        "valuationPremiumPsPct": median_or_none(company_df["valuationPremiumPsPct"]),
        "post3mReturnPct": median_or_none(company_df["post3mReturnPct"]),
    }
    for metric_key, _ in PRE4Q_METRICS:
        global_medians[metric_key] = median_or_none(company_df[metric_key])

    industry_distribution = (
        company_df["industryClass"]
        .fillna("其他")
        .value_counts()
        .rename_axis("industry")
        .reset_index(name="count")
        .sort_values(by="count", ascending=False)
    )
    industry_distribution_rows = [
        {"industry": str(row["industry"]), "count": int(row["count"])}
        for _, row in industry_distribution.iterrows()
    ]

    close_hist_bins = [0, 20, 30, 40, 50, 60, 70, 80, 90, 100, 120, 150, 200, 300, 500, 800, 1200, 1600]
    pe_hist_bins = [0, 5, 10, 15, 20, 30, 50, 80, 120, 200, 300, 400]
    close_hist = make_histogram(company_df["close"], close_hist_bins, overflow_label="1600+")
    pe_hist = make_histogram(company_df["pe"], pe_hist_bins, overflow_label="400+")

    scatter_source = company_df[
        company_df["mcapM"].notna() & company_df["pre4qRevenueSum"].notna() & (company_df["mcapM"] > 0) & (company_df["pre4qRevenueSum"] > 0)
    ].copy()
    scatter_source["logRevenue"] = scatter_source["pre4qRevenueSum"].map(lambda x: math.log10(x) if x and x > 0 else None)
    scatter_source["logMcap"] = scatter_source["mcapM"].map(lambda x: math.log10(x) if x and x > 0 else None)

    scatter_points = []
    for _, row in scatter_source.iterrows():
        scatter_points.append(
            {
                "code": row["code"],
                "name": row["name"],
                "industry": row["industryClass"],
                "regYear": int(row["regYear"]) if pd.notna(row["regYear"]) else None,
                "logRevenue": to_float_or_none(row["logRevenue"]),
                "logMcap": to_float_or_none(row["logMcap"]),
                "pre4qRevenueSum": to_float_or_none(row["pre4qRevenueSum"]),
                "mcapM": to_float_or_none(row["mcapM"]),
                "close": to_float_or_none(row["close"]),
                "pe": to_float_or_none(row["pe"]),
                "ps": to_float_or_none(row["ps"]),
            }
        )

    if not scatter_source.empty:
        corr = scatter_source[["logRevenue", "logMcap"]].corr().iloc[0, 1]
        regression_obj["corr_log_mcap_log_revenue"] = to_float_or_none(corr)

    charts = []
    for chart_file in KEEP_CHART_FILES:
        chart_path = PUBLIC_CHART_DIR / chart_file
        if chart_path.exists():
            meta = CHART_META.get(chart_file, {})
            charts.append(
                {
                    "file": chart_file,
                    "title": meta.get("title", chart_file),
                    "description": meta.get("description", ""),
                }
            )

    output = {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "globalMedians": global_medians,
        "statsTable": stats_table,
        "regression": regression_obj,
        "industryDistribution": industry_distribution_rows,
        "closeHistogram": close_hist,
        "peHistogram": pe_hist,
        "scatterPoints": scatter_points,
        "companies": companies,
        "charts": charts,
    }

    PUBLIC_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with PUBLIC_DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Wrote {PUBLIC_DATA_PATH} ({len(companies)} companies)")


if __name__ == "__main__":
    main()
