from __future__ import annotations

import json
import math
import re
from collections import defaultdict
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

PRE4Q_METRICS = [
    ("pre4qRevenueSum", "營業收入淨額"),
    ("pre4qCostSum", "營業成本"),
    ("pre4qConsolidatedIncomeSum", "合併總損益"),
    ("pre4qParentNetIncomeSum", "歸屬母公司淨利(損)"),
    ("pre4qEpsSum", "每股盈餘"),
    ("pre4qEbitSum", "稅前息前淨利"),
]

LEGACY_INDUSTRY_MAP = {
    "電子科技": "電子與半導體",
    "生技醫療": "生技醫療",
    "傳產製造": "工業與製造",
    "能源環保": "綠能與環保",
    "金融保險": "金融保險",
    "食品農業": "食品與農業",
    "消費零售": "消費零售",
    "建材營建": "建材營建",
    "航運物流": "航運物流",
}

INDUSTRY_KEYWORDS = [
    ("半導體與IC設計", ["半導體", "IC", "晶圓", "矽", "封測", "晶", "聯發", "驅動IC"]),
    ("電子零組件", ["電容", "電阻", "PCB", "機殼", "連接器", "模組", "零組件", "電池"]),
    ("電腦與周邊", ["電腦", "筆電", "伺服器", "主機板", "周邊", "工業電腦"]),
    ("通訊網路", ["網通", "通訊", "5G", "光通訊", "基地台", "天線", "網路"]),
    ("軟體與雲服務", ["軟體", "雲端", "SaaS", "平台", "資訊", "資安", "數據", "AI", "大數據"]),
    ("生技製藥", ["生技", "生醫", "藥", "新藥", "疫苗", "再生", "細胞"]),
    ("醫材與醫療服務", ["醫材", "醫療", "診所", "醫院", "檢驗", "診斷", "照護"]),
    ("食品與農業", ["食品", "飲料", "農", "飼料", "畜", "漁", "麥", "米"]),
    ("化工與材料", ["化學", "化工", "材料", "塑膠", "樹脂", "纖維", "塗料"]),
    ("機械與設備", ["機械", "工具機", "設備", "自動化", "馬達", "泵", "閥"]),
    ("綠能與環保", ["太陽能", "風電", "儲能", "能源", "環保", "碳", "回收", "節能"]),
    ("建材營建", ["營造", "建設", "建材", "水泥", "不動產", "地產", "鋼構"]),
    ("航運物流", ["航運", "貨櫃", "航空", "物流", "快遞", "倉儲", "船務"]),
    ("觀光餐旅", ["觀光", "旅行", "旅遊", "飯店", "酒店", "餐飲", "旅館"]),
    ("金融保險", ["銀行", "金控", "證券", "保險", "投信", "租賃", "支付"]),
    ("消費零售", ["零售", "百貨", "電商", "通路", "家居", "生活", "商店"]),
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


def to_int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    return num


def parse_datetime(value: Any) -> pd.Timestamp:
    return pd.to_datetime(value, errors="coerce")


def parse_date_str(value: Any) -> str | None:
    parsed = parse_datetime(value)
    if pd.isna(parsed):
        if value is None:
            return None
        text = str(value).strip()
        return text or None
    return f"{parsed.month}/{parsed.day}/{parsed.year}"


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


def pct_change_or_none(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None:
        return None
    if not math.isfinite(current) or not math.isfinite(previous) or previous == 0:
        return None
    return (current / previous - 1.0) * 100.0


def sprint(last_segment: pd.Series, early_segment: pd.Series) -> float | None:
    last = pd.to_numeric(last_segment, errors="coerce").dropna()
    early = pd.to_numeric(early_segment, errors="coerce").dropna()
    if last.empty or early.empty:
        return None
    base = float(early.mean())
    if base == 0 or not math.isfinite(base):
        return None
    return float((float(last.mean()) / base - 1.0) * 100.0)


def detect_listing_file() -> Path | None:
    preferred = [f for f in sorted(ROOT.glob("*.xlsx")) if "上市日" in f.name]
    candidates = preferred + [f for f in sorted(ROOT.glob("*.xlsx")) if f not in preferred]
    for file in candidates:
        try:
            cols = [str(c) for c in pd.read_excel(file, nrows=0).columns]
        except Exception:
            continue
        has_reg = any("REG" in c.upper() for c in cols)
        has_tse = any("TSE" in c.upper() for c in cols)
        has_otc = any("OTC" in c.upper() for c in cols)
        has_code_name = len(cols) >= 2 and ("代號" in cols[0] or "code" in cols[0].lower())
        # Avoid picking derived outputs such as outcome*.xlsx (which only has reg_date).
        if has_reg and has_tse and has_otc and has_code_name:
            return file
    return None


def detect_history_files() -> list[Path]:
    files: list[Path] = []
    for file in sorted(ROOT.glob("*.xlsx")):
        try:
            cols = [str(c) for c in pd.read_excel(file, nrows=0).columns]
        except Exception:
            continue
        has_date = any("年月日" in c or "DATE" in c.upper() for c in cols)
        has_close = any("收盤價" in c or "CLOSE" in c.upper() for c in cols)
        has_mcap = any("市值" in c or "MCAP" in c.upper() for c in cols)
        has_pe = any("本益比" in c or ("PE" in c.upper() and "SAMPLE" not in c.upper()) for c in cols)
        has_ps = any("營收比" in c or "PS" in c.upper() for c in cols)
        looks_like_history_name = "歷史資料" in file.name
        if len(cols) >= 7 and has_date and has_close and has_mcap and has_pe and has_ps and looks_like_history_name:
            files.append(file)
    return files


def infer_industry(code: str, legacy_industry: Any, name: Any) -> str:
    company_name = str(name).strip() if name is not None else ""
    for industry, keywords in INDUSTRY_KEYWORDS:
        if any(keyword in company_name for keyword in keywords):
            return industry

    code_int = parse_code_int(code)
    prefix2 = int(code[:2]) if len(code) >= 2 and code[:2].isdigit() else None

    legacy_text = str(legacy_industry).strip() if legacy_industry is not None else ""
    if legacy_text and legacy_text in LEGACY_INDUSTRY_MAP:
        mapped = LEGACY_INDUSTRY_MAP[legacy_text]
        if mapped == "電子與半導體":
            if prefix2 in {24, 36, 49, 64, 65, 81}:
                return "半導體與IC設計"
            if prefix2 in {68, 74, 84}:
                return "軟體與雲服務"
            if prefix2 in {30, 32, 33, 34, 35, 61, 62, 66, 67, 80, 82}:
                return "電子零組件"
            return "電子零組件"
        if mapped == "工業與製造":
            if prefix2 in {31, 37, 45, 46, 47}:
                return "機械與設備"
            if prefix2 in {13, 14, 15, 17, 18}:
                return "化工與材料"
            return "工業與製造"
        if mapped == "生技醫療":
            return "生技製藥"
        if mapped == "食品與農業":
            return "食品與農業"
        if mapped == "綠能與環保":
            return "綠能與環保"
        if mapped == "消費零售":
            return "消費零售"
        if mapped == "航運物流":
            return "航運物流"
        if mapped == "金融保險":
            return "金融保險"
        if mapped == "建材營建":
            return "建材營建"
        if mapped:
            return mapped

    if code_int is None:
        return "其他"
    if prefix2 in {24, 36, 49, 64, 65, 81}:
        return "半導體與IC設計"
    if prefix2 in {30, 32, 33, 34, 35, 61, 62, 66, 67, 80, 82}:
        return "電子零組件"
    if prefix2 in {68, 74, 84}:
        return "軟體與雲服務"
    if prefix2 in {41}:
        return "生技製藥"
    if prefix2 in {11, 12}:
        return "食品與農業"
    if prefix2 in {13, 14, 15, 17, 18}:
        return "化工與材料"
    if prefix2 in {20, 21, 22, 23, 70, 71, 72, 73}:
        return "工業與製造"
    if prefix2 in {25}:
        return "建材營建"
    if prefix2 in {26}:
        return "航運物流"
    if prefix2 in {27}:
        return "觀光餐旅"
    if prefix2 in {28}:
        return "金融保險"
    if prefix2 in {29}:
        return "消費零售"
    if prefix2 in {31, 37, 45, 46, 47}:
        return "機械與設備"
    if prefix2 in {52, 53, 54, 55}:
        return "電子零組件"
    if prefix2 in {58}:
        return "金融保險"
    if 6100 <= code_int <= 6999:
        return "軟體與雲服務"
    if 8300 <= code_int <= 8399:
        return "綠能與環保"
    if 1000 <= code_int <= 1999:
        return "化工與材料"
    if 2000 <= code_int <= 2399:
        return "工業與製造"
    if 2400 <= code_int <= 3999:
        return "電子零組件"
    if 4000 <= code_int <= 4999:
        return "生技製藥"
    if 5000 <= code_int <= 5999:
        return "工業與製造"
    if 6000 <= code_int <= 6999:
        return "軟體與雲服務"
    if 7000 <= code_int <= 7999:
        return "消費零售"
    if 8000 <= code_int <= 8999:
        return "電子零組件"
    if 9000 <= code_int <= 9999:
        return "金融保險"
    return "其他"


def choose_transfer_date(row: pd.Series) -> pd.Timestamp:
    reg = parse_datetime(row.get("regDateMaster"))
    tse = parse_datetime(row.get("tseDate"))
    otc = parse_datetime(row.get("otcDate"))
    latest = parse_datetime(row.get("latestDate"))

    candidates = [d for d in (tse, otc) if pd.notna(d)]
    if pd.notna(reg):
        candidates = [d for d in candidates if d >= reg]
    if candidates:
        return min(candidates)
    if pd.notna(latest) and (pd.isna(reg) or latest >= reg):
        return latest
    return pd.NaT


def load_listing_master() -> pd.DataFrame:
    listing_file = detect_listing_file()
    if listing_file is None:
        return pd.DataFrame(columns=["code", "name", "regDateMaster", "listingType", "latestDate", "tseDate", "otcDate", "transferDate"])

    raw = pd.read_excel(listing_file)
    cols = [str(c) for c in raw.columns]

    reg_col = next((c for c in cols if "REG" in c.upper()), None)
    tse_col = next((c for c in cols if "TSE" in c.upper()), None)
    otc_col = next((c for c in cols if "OTC" in c.upper()), None)

    out = pd.DataFrame(
        {
            "code": raw.iloc[:, 0].map(parse_code),
            "name": raw.iloc[:, 1].astype(str).str.strip() if raw.shape[1] > 1 else "",
            "listingType": raw.iloc[:, 2].astype(str).str.strip() if raw.shape[1] > 2 else "",
            "latestDate": raw.iloc[:, 3] if raw.shape[1] > 3 else pd.NaT,
            "regDateMaster": raw[reg_col] if reg_col else pd.NaT,
            "tseDate": raw[tse_col] if tse_col else pd.NaT,
            "otcDate": raw[otc_col] if otc_col else pd.NaT,
        }
    )

    out["regDateMaster"] = pd.to_datetime(out["regDateMaster"], errors="coerce")
    out["latestDate"] = pd.to_datetime(out["latestDate"], errors="coerce")
    out["tseDate"] = pd.to_datetime(out["tseDate"], errors="coerce")
    out["otcDate"] = pd.to_datetime(out["otcDate"], errors="coerce")
    out = out[out["regDateMaster"] >= pd.Timestamp("2007-01-01")].copy()
    out = out.sort_values(["code", "regDateMaster"]).drop_duplicates("code", keep="first").reset_index(drop=True)
    out["transferDate"] = out.apply(choose_transfer_date, axis=1)
    return out


def load_history_data() -> tuple[pd.DataFrame, list[str]]:
    files = detect_history_files()
    parts: list[pd.DataFrame] = []
    skipped: list[str] = []

    for file in files:
        try:
            frame = pd.read_excel(file, usecols=list(range(7)))
        except Exception as exc:
            skipped.append(f"{file.name}: {exc}")
            continue

        if frame.shape[1] < 7:
            skipped.append(f"{file.name}: not enough columns")
            continue

        frame = frame.rename(
            columns={
                frame.columns[0]: "codeRaw",
                frame.columns[1]: "nameRaw",
                frame.columns[2]: "tradeDateRaw",
                frame.columns[3]: "close",
                frame.columns[4]: "mcapM",
                frame.columns[5]: "pe",
                frame.columns[6]: "ps",
            }
        )
        frame["code"] = frame["codeRaw"].map(parse_code)
        frame["tradeDate"] = pd.to_datetime(frame["tradeDateRaw"], errors="coerce")
        for c in ("close", "mcapM", "pe", "ps"):
            frame[c] = pd.to_numeric(frame[c], errors="coerce")
        parts.append(frame[["code", "tradeDate", "close", "mcapM", "pe", "ps"]])

    if not parts:
        empty = pd.DataFrame(columns=["code", "tradeDate", "close", "mcapM", "pe", "ps"])
        return empty, skipped

    history = pd.concat(parts, ignore_index=True)
    history = history.dropna(subset=["code", "tradeDate"]).copy()
    history = history.sort_values(["code", "tradeDate"])
    history = history.drop_duplicates(subset=["code", "tradeDate"], keep="last")
    history = history.reset_index(drop=True)
    return history, skipped


def find_snapshot(group: pd.DataFrame | None, target_date: pd.Timestamp, max_gap_days: int = 10) -> dict[str, Any]:
    if group is None or group.empty or pd.isna(target_date):
        return {"snapshotDate": None, "matchType": "missing", "close": None, "mcapM": None, "pe": None, "ps": None}

    g = group.sort_values("tradeDate").reset_index(drop=True)
    dates = g["tradeDate"].to_numpy(dtype="datetime64[ns]")
    target = target_date.normalize().to_datetime64()
    idx = dates.searchsorted(target)

    if idx < len(dates) and dates[idx] == target:
        row = g.iloc[idx]
        return {"snapshotDate": pd.Timestamp(dates[idx]), "matchType": "exact", "close": to_float_or_none(row["close"]), "mcapM": to_float_or_none(row["mcapM"]), "pe": to_float_or_none(row["pe"]), "ps": to_float_or_none(row["ps"])}

    if idx < len(dates):
        day_gap = int((dates[idx] - target) / pd.Timedelta(days=1).to_timedelta64())
        if day_gap <= max_gap_days:
            row = g.iloc[idx]
            return {"snapshotDate": pd.Timestamp(dates[idx]), "matchType": "next", "close": to_float_or_none(row["close"]), "mcapM": to_float_or_none(row["mcapM"]), "pe": to_float_or_none(row["pe"]), "ps": to_float_or_none(row["ps"])}

    if idx > 0:
        prev_idx = idx - 1
        day_gap = int((target - dates[prev_idx]) / pd.Timedelta(days=1).to_timedelta64())
        if day_gap <= max_gap_days:
            row = g.iloc[prev_idx]
            return {"snapshotDate": pd.Timestamp(dates[prev_idx]), "matchType": "prev", "close": to_float_or_none(row["close"]), "mcapM": to_float_or_none(row["mcapM"]), "pe": to_float_or_none(row["pe"]), "ps": to_float_or_none(row["ps"])}

    return {"snapshotDate": None, "matchType": "missing", "close": None, "mcapM": None, "pe": None, "ps": None}


def calc_pre1y_metrics(history_group: pd.DataFrame | None, reg_date: pd.Timestamp) -> dict[str, Any]:
    empty = {
        "pre1yPeMean": None,
        "pre1yPsMean": None,
        "peSprint90Pct": None,
        "psSprint90Pct": None,
        "pre1yPeStdEarly": None,
        "pre1yPeStdLate": None,
        "pre1yPriceVolEarlyPct": None,
        "pre1yPriceVolLatePct": None,
        "pre1yVolConverged": None,
        "pre1yFirstTradeDate": None,
        "pre1yLastTradeDate": None,
        "pre1ySeries": [],
    }
    if history_group is None or history_group.empty or pd.isna(reg_date):
        return empty

    pre = history_group[(history_group["tradeDate"] >= reg_date - pd.Timedelta(days=365)) & (history_group["tradeDate"] < reg_date)].copy()
    if pre.empty:
        return empty

    pe_series = pd.to_numeric(pre["pe"], errors="coerce").dropna()
    ps_series = pd.to_numeric(pre["ps"], errors="coerce").dropna()

    cut90 = reg_date - pd.Timedelta(days=90)
    pe_prev, pe_last = pre[pre["tradeDate"] < cut90]["pe"], pre[pre["tradeDate"] >= cut90]["pe"]
    ps_prev, ps_last = pre[pre["tradeDate"] < cut90]["ps"], pre[pre["tradeDate"] >= cut90]["ps"]

    ret = pd.to_numeric(pre["close"], errors="coerce").pct_change().dropna()
    mid = max(1, int(len(ret) / 2)) if not ret.empty else 0
    vol_early = to_float_or_none(ret.iloc[:mid].std(ddof=0) * 100.0) if mid else None
    vol_late = to_float_or_none(ret.iloc[mid:].std(ddof=0) * 100.0) if mid and len(ret.iloc[mid:]) else None

    pe_mid_date = pre["tradeDate"].min() + (pre["tradeDate"].max() - pre["tradeDate"].min()) / 2
    pe_std_early = std_or_none(pre[pre["tradeDate"] <= pe_mid_date]["pe"]) if not pre.empty else None
    pe_std_late = std_or_none(pre[pre["tradeDate"] > pe_mid_date]["pe"]) if not pre.empty else None
    vol_converged = bool(vol_late < vol_early) if vol_early is not None and vol_late is not None else None

    monthly = (
        pre.assign(period=pre["tradeDate"].dt.to_period("M"))
        .groupby("period", as_index=False)
        .agg(close=("close", "mean"), mcapM=("mcapM", "mean"), pe=("pe", "mean"), ps=("ps", "mean"))
    )
    reg_period = reg_date.to_period("M")
    monthly["offsetM"] = monthly["period"].map(lambda p: (p.year - reg_period.year) * 12 + (p.month - reg_period.month))
    monthly = monthly[(monthly["offsetM"] >= -12) & (monthly["offsetM"] <= -1)].sort_values("offsetM")
    base_close = to_float_or_none(monthly["close"].dropna().iloc[0]) if not monthly["close"].dropna().empty else None
    base_mcap = to_float_or_none(monthly["mcapM"].dropna().iloc[0]) if not monthly["mcapM"].dropna().empty else None

    series: list[dict[str, Any]] = []
    for _, row in monthly.iterrows():
        close_mean = to_float_or_none(row["close"])
        mcap_mean = to_float_or_none(row["mcapM"])
        series.append(
            {
                "offsetM": int(row["offsetM"]),
                "month": str(row["period"]),
                "closeMean": close_mean,
                "mcapMean": mcap_mean,
                "peMean": to_float_or_none(row["pe"]),
                "psMean": to_float_or_none(row["ps"]),
                "priceIndex": to_float_or_none((close_mean / base_close) * 100.0) if base_close and close_mean is not None else None,
                "mcapIndex": to_float_or_none((mcap_mean / base_mcap) * 100.0) if base_mcap and mcap_mean is not None else None,
            }
        )

    return {
        "pre1yPeMean": to_float_or_none(pe_series.mean()) if not pe_series.empty else None,
        "pre1yPsMean": to_float_or_none(ps_series.mean()) if not ps_series.empty else None,
        "peSprint90Pct": sprint(pe_last, pe_prev),
        "psSprint90Pct": sprint(ps_last, ps_prev),
        "pre1yPeStdEarly": pe_std_early,
        "pre1yPeStdLate": pe_std_late,
        "pre1yPriceVolEarlyPct": vol_early,
        "pre1yPriceVolLatePct": vol_late,
        "pre1yVolConverged": vol_converged,
        "pre1yFirstTradeDate": parse_datetime(pre["tradeDate"].min()),
        "pre1yLastTradeDate": parse_datetime(pre["tradeDate"].max()),
        "pre1ySeries": series,
    }


def calc_post_reg_metrics(
    history_group: pd.DataFrame | None,
    reg_date: pd.Timestamp,
    fallback_reg_close: float | None = None,
) -> dict[str, Any]:
    empty = {
        "regCloseRef": None,
        "regCloseRefDate": None,
        "regCloseRefMatchType": "missing",
        "regMcapRef": None,
        "post1mClose": None,
        "post1mDate": None,
        "post1mMatchType": "missing",
        "post1mReturnPct": None,
        "post3mClose": None,
        "post3mDate": None,
        "post3mMatchType": "missing",
        "post3mReturnPct": None,
        "post6mClose": None,
        "post6mDate": None,
        "post6mMatchType": "missing",
        "post6mReturnPct": None,
        "post9mClose": None,
        "post9mDate": None,
        "post9mMatchType": "missing",
        "post9mReturnPct": None,
        "post1yClose": None,
        "post1yDate": None,
        "post1yMatchType": "missing",
        "post1yReturnPct": None,
        "post3mMcap": None,
        "post3mMcapReturnPct": None,
        "post6mMcap": None,
        "post6mMcapReturnPct": None,
        "post9mMcap": None,
        "post9mMcapReturnPct": None,
        "post1yMcap": None,
        "post1yMcapReturnPct": None,
    }
    if pd.isna(reg_date):
        return empty

    reg_snapshot = find_snapshot(history_group, reg_date, max_gap_days=20)
    reg_close = to_float_or_none(reg_snapshot.get("close"))
    reg_mcap = to_float_or_none(reg_snapshot.get("mcapM"))
    if reg_close is None:
        reg_close = to_float_or_none(fallback_reg_close)

    result = dict(empty)
    result["regCloseRef"] = reg_close
    result["regCloseRefDate"] = reg_snapshot.get("snapshotDate")
    result["regCloseRefMatchType"] = reg_snapshot.get("matchType")
    result["regMcapRef"] = reg_mcap

    if reg_close is None or reg_close <= 0:
        return result

    horizons = [
        ("post1m", 30),
        ("post3m", 90),
        ("post6m", 180),
        ("post9m", 270),
        ("post1y", 365),
    ]
    for prefix, days in horizons:
        target_date = reg_date + pd.Timedelta(days=days)
        snapshot = find_snapshot(history_group, target_date, max_gap_days=20)
        close_val = to_float_or_none(snapshot.get("close"))
        mcap_val = to_float_or_none(snapshot.get("mcapM"))
        result[f"{prefix}Close"] = close_val
        result[f"{prefix}Date"] = snapshot.get("snapshotDate")
        result[f"{prefix}MatchType"] = snapshot.get("matchType")
        result[f"{prefix}ReturnPct"] = (
            ((close_val / reg_close) - 1.0) * 100.0
            if (close_val is not None and reg_close > 0)
            else None
        )
        if prefix in {"post3m", "post6m", "post9m", "post1y"}:
            result[f"{prefix}Mcap"] = mcap_val
            result[f"{prefix}McapReturnPct"] = (
                ((mcap_val / reg_mcap) - 1.0) * 100.0
                if (mcap_val is not None and reg_mcap is not None and reg_mcap > 0)
                else None
            )

    return result


def make_histogram(values: pd.Series, bins: list[float], overflow_label: str | None = None, underflow_label: str | None = None, decimals: int = 1) -> list[dict[str, Any]]:
    numeric = pd.to_numeric(values, errors="coerce").dropna().tolist()
    if len(bins) < 2:
        return []

    labels = [f"{bins[i]:.{decimals}f}-{bins[i+1]:.{decimals}f}" for i in range(len(bins) - 1)]
    counts = [0] * (len(bins) - 1)
    underflow = 0
    overflow = 0

    for value in numeric:
        placed = False
        for idx in range(len(bins) - 1):
            lo, hi = bins[idx], bins[idx + 1]
            if value >= lo and value < hi:
                counts[idx] += 1
                placed = True
                break
        if placed:
            continue
        if value < bins[0]:
            underflow += 1
        elif overflow_label is not None and value >= bins[-1]:
            overflow += 1
        else:
            counts[-1] += 1

    rows = []
    if underflow_label is not None:
        rows.append({"bucket": underflow_label, "count": int(underflow)})
    rows.extend({"bucket": label, "count": int(count)} for label, count in zip(labels, counts))
    if overflow_label is not None:
        rows.append({"bucket": overflow_label, "count": int(overflow)})
    return rows


def build_yearly_metrics(company_df: pd.DataFrame) -> list[dict[str, Any]]:
    data = company_df.dropna(subset=["regYear"]).copy()
    if data.empty:
        return []
    data["regYear"] = data["regYear"].astype(int)
    years = sorted(data["regYear"].unique().tolist())
    rows: list[dict[str, Any]] = []
    prev_rev, prev_net = None, None
    for year in years:
        g = data[data["regYear"] == year]
        rev_med = median_or_none(g["pre4qRevenueSum"])
        net_med = median_or_none(g["pre4qParentNetIncomeSum"])
        valid_profit = g[g["pre4qParentNetIncomeSum"].notna()]
        profitable_ratio = to_float_or_none((valid_profit["pre4qParentNetIncomeSum"] > 0).mean() * 100.0) if not valid_profit.empty else None
        rows.append(
            {
                "year": int(year),
                "companyCount": int(g.shape[0]),
                "psSampleCount": int(g["ps"].notna().sum()),
                "peSampleCount": int(g["pe"].notna().sum()),
                "revenueMedian": rev_med,
                "revenueYoYPct": pct_change_or_none(rev_med, prev_rev),
                "netIncomeMedian": net_med,
                "netIncomeYoYPct": pct_change_or_none(net_med, prev_net),
                "psMedian": median_or_none(g["ps"]),
                "peMedianAll": median_or_none(g["pe"]),
                "peMedianPositive": median_or_none(g[g["pe"] > 0]["pe"]),
                "profitableRatioPct": profitable_ratio,
            }
        )
        prev_rev, prev_net = rev_med, net_med
    return rows


def build_yearly_flow(listing_master: pd.DataFrame) -> list[dict[str, Any]]:
    if listing_master.empty:
        return []
    base = listing_master.copy()
    base["regYear"] = base["regDateMaster"].dt.year
    base["transferYear"] = pd.to_datetime(base["transferDate"], errors="coerce").dt.year
    min_year = int(base["regYear"].min())
    max_reg_year = int(base["regYear"].max())
    max_transfer_year = int(base["transferYear"].max()) if base["transferYear"].notna().any() else max_reg_year
    rows: list[dict[str, Any]] = []
    for year in range(min_year, max(max_reg_year, max_transfer_year) + 1):
        new_count = int((base["regYear"] == year).sum())
        transfer_count = int((base["transferYear"] == year).sum())
        active_count = int(base[(base["regYear"] <= year) & ((base["transferYear"].isna()) | (base["transferYear"] > year))].shape[0])
        transfer_rate = to_float_or_none((transfer_count / new_count) * 100.0) if new_count > 0 else None
        rows.append({"year": year, "newRegCount": new_count, "transferCount": transfer_count, "activeCount": active_count, "transferRatePct": transfer_rate})
    return rows


def build_research_availability(company_df: pd.DataFrame) -> list[dict[str, Any]]:
    total = int(company_df.shape[0])
    pe_count = int(company_df["pe"].notna().sum())
    ps_count = int(company_df["ps"].notna().sum())
    rev_count = int(company_df["pre4qRevenueSum"].notna().sum())
    net_count = int(company_df["pre4qParentNetIncomeSum"].notna().sum())
    pre1y_count = int(company_df["pre1yPeMean"].notna().sum())
    converge_count = int(company_df["pre1yVolConverged"].notna().sum())
    transfer_premium_count = int(company_df["transferPremiumPct"].notna().sum())
    return [
        {"topic": "營收中位數與YoY", "status": "可直接做", "coverage": f"{rev_count}/{total}", "note": "以前四季加總並按興櫃年分組。"},
        {"topic": "稅後淨利中位數與YoY", "status": "可直接做", "coverage": f"{net_count}/{total}", "note": "可觀察年度是否集體轉盈。"},
        {"topic": "P/S中位數", "status": "可直接做", "coverage": f"{ps_count}/{total}", "note": "適合虧損階段公司估值比較。"},
        {"topic": "P/E中位數（全體/獲利）", "status": "部分可做", "coverage": f"{pe_count}/{total}", "note": "P/E樣本較少，需分正P/E樣本。"},
        {"topic": "新登錄數 vs 轉上市櫃數", "status": "可直接做", "coverage": f"{total}/{total}", "note": "由REG/TSE/OTC日期計算年度流量。"},
        {"topic": "估值溢價與收斂", "status": "部分可做", "coverage": f"{pre1y_count}/{total}", "note": "前一年估值序列部分公司不足。"},
        {"topic": "轉上市櫃折溢價", "status": "部分可做", "coverage": f"{transfer_premium_count}/{total}", "note": "可估算，但受轉板日附近成交資料完整度影響。"},
        {"topic": "研發費用率", "status": "目前資料不足", "coverage": "0/0", "note": "現有檔案未含R&D欄位。"},
        {"topic": "董監持股比例", "status": "目前資料不足", "coverage": "0/0", "note": "現有檔案未含股權結構欄位。"},
        {"topic": "成交值週轉率", "status": "目前資料不足", "coverage": "0/0", "note": "現有歷史檔缺成交量/成交值欄位。"},
        {"topic": "TCRI信用風險", "status": "目前資料不足", "coverage": "0/0", "note": "現有檔案未含TCRI欄位。"},
        {"topic": "波動遞減檢驗", "status": "部分可做", "coverage": f"{converge_count}/{total}", "note": "以掛牌前一年日報酬波動前後半段比較。"},
    ]


def build_company_record(row: pd.Series) -> dict[str, Any]:
    reg_dt = parse_datetime(row.get("regDateRaw"))
    reg_year = int(reg_dt.year) if pd.notna(reg_dt) else None
    days_to_transfer = to_int_or_none(row.get("daysToTransfer"))
    years_to_transfer = to_float_or_none(row.get("yearsToTransfer"))
    return {
        "code": row.get("code"),
        "name": row.get("name"),
        "regDate": parse_date_str(row.get("regDateRaw")),
        "regYear": reg_year,
        "listingType": row.get("listingType"),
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
        "pre1yPeStdEarly": to_float_or_none(row.get("pre1yPeStdEarly")),
        "pre1yPeStdLate": to_float_or_none(row.get("pre1yPeStdLate")),
        "pre1yPriceVolEarlyPct": to_float_or_none(row.get("pre1yPriceVolEarlyPct")),
        "pre1yPriceVolLatePct": to_float_or_none(row.get("pre1yPriceVolLatePct")),
        "pre1yVolConverged": row.get("pre1yVolConverged"),
        "pre1yFirstTradeDate": parse_date_str(row.get("pre1yFirstTradeDate")),
        "pre1yLastTradeDate": parse_date_str(row.get("pre1yLastTradeDate")),
        "pre1ySeries": row.get("pre1ySeries") if isinstance(row.get("pre1ySeries"), list) else [],
        "valuationPremiumPePct": to_float_or_none(row.get("valuationPremiumPePct")),
        "valuationPremiumPsPct": to_float_or_none(row.get("valuationPremiumPsPct")),
        "post1mReturnPct": to_float_or_none(row.get("post1mReturnPct")),
        "post3mReturnPct": to_float_or_none(row.get("post3mReturnPct")),
        "post6mReturnPct": to_float_or_none(row.get("post6mReturnPct")),
        "post9mReturnPct": to_float_or_none(row.get("post9mReturnPct")),
        "post1yReturnPct": to_float_or_none(row.get("post1yReturnPct")),
        "post3mMcapReturnPct": to_float_or_none(row.get("post3mMcapReturnPct")),
        "post6mMcapReturnPct": to_float_or_none(row.get("post6mMcapReturnPct")),
        "post9mMcapReturnPct": to_float_or_none(row.get("post9mMcapReturnPct")),
        "post1yMcapReturnPct": to_float_or_none(row.get("post1yMcapReturnPct")),
        "regCloseRef": to_float_or_none(row.get("regCloseRef")),
        "regMcapRef": to_float_or_none(row.get("regMcapRef")),
        "regCloseRefDate": parse_date_str(row.get("regCloseRefDate")),
        "regCloseRefMatchType": row.get("regCloseRefMatchType"),
        "post1mDate": parse_date_str(row.get("post1mDate")),
        "post1mClose": to_float_or_none(row.get("post1mClose")),
        "post1mMatchType": row.get("post1mMatchType"),
        "post3mDate": parse_date_str(row.get("post3mDate")),
        "post3mClose": to_float_or_none(row.get("post3mClose")),
        "post3mMatchType": row.get("post3mMatchType"),
        "post6mDate": parse_date_str(row.get("post6mDate")),
        "post6mClose": to_float_or_none(row.get("post6mClose")),
        "post6mMatchType": row.get("post6mMatchType"),
        "post9mDate": parse_date_str(row.get("post9mDate")),
        "post9mClose": to_float_or_none(row.get("post9mClose")),
        "post9mMatchType": row.get("post9mMatchType"),
        "post1yDate": parse_date_str(row.get("post1yDate")),
        "post1yClose": to_float_or_none(row.get("post1yClose")),
        "post1yMatchType": row.get("post1yMatchType"),
        "transferDate": parse_date_str(row.get("transferDate")),
        "daysToTransfer": days_to_transfer,
        "yearsToTransfer": years_to_transfer,
        "transferClose": to_float_or_none(row.get("transferClose")),
        "transferRefClose": to_float_or_none(row.get("transferRefClose")),
        "transferMatchType": row.get("transferMatchType"),
        "transferPremiumPct": to_float_or_none(row.get("transferPremiumPct")),
    }


def main() -> None:
    valuation = read_csv_auto(SOURCE_DIR / "reg_day_valuation_2007plus.csv")
    pre4q = read_csv_auto(SOURCE_DIR / "pre4q_company_metrics_2007plus.csv")
    reg_stats = read_csv_auto(SOURCE_DIR / "reg_day_stats_copy_2007plus.csv")
    regression = read_csv_auto(SOURCE_DIR / "regression_threshold_2007plus.csv")

    listing_master = load_listing_master()
    history, history_skipped = load_history_data()
    history_groups = {code: g.sort_values("tradeDate").reset_index(drop=True) for code, g in history.groupby("code")}

    valuation_norm = pd.DataFrame(
        {
            "code": valuation.iloc[:, 0].map(parse_code),
            "name": valuation.iloc[:, 1].astype(str).str.strip(),
            "regDateRaw": pd.to_datetime(valuation.iloc[:, 2], errors="coerce"),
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
            "regDatePreRaw": pd.to_datetime(pre4q["reg_date"], errors="coerce"),
            "industryLegacy": pre4q["industry"].astype(str).str.strip(),
            "pre4qCount": pd.to_numeric(pre4q["pre4q_count"], errors="coerce"),
            "pre4qRevenueSum": pd.to_numeric(pre4q["pre4q_revenue_sum"], errors="coerce"),
            "pre4qCostSum": pd.to_numeric(pre4q["pre4q_cost_sum"], errors="coerce"),
            "pre4qConsolidatedIncomeSum": pd.to_numeric(pre4q["pre4q_consolidated_income_sum"], errors="coerce"),
            "pre4qParentNetIncomeSum": pd.to_numeric(pre4q["pre4q_parent_net_income_sum"], errors="coerce"),
            "pre4qEpsSum": pd.to_numeric(pre4q["pre4q_eps_sum"], errors="coerce"),
            "pre4qWeightedSharesSum": pd.to_numeric(pre4q["pre4q_weighted_shares_sum"], errors="coerce"),
            "pre4qEbitSum": pd.to_numeric(pre4q["pre4q_ebit_sum"], errors="coerce"),
            "pre1yPeMeanRaw": pd.to_numeric(pre4q["pre1y_pe_mean"], errors="coerce"),
            "pre1yPsMeanRaw": pd.to_numeric(pre4q["pre1y_ps_mean"], errors="coerce"),
            "peSprint90PctRaw": pd.to_numeric(pre4q["pe_sprint90_pct"], errors="coerce"),
            "psSprint90PctRaw": pd.to_numeric(pre4q["ps_sprint90_pct"], errors="coerce"),
            "valuationPremiumPePct": pd.to_numeric(pre4q["valuation_premium_pe_pct"], errors="coerce"),
            "valuationPremiumPsPct": pd.to_numeric(pre4q["valuation_premium_ps_pct"], errors="coerce"),
            "post3mReturnPct": pd.to_numeric(pre4q["post_3m_return_pct"], errors="coerce"),
        }
    )

    merged = valuation_norm.merge(pre4q_norm, how="left", on="code")
    merged = merged.merge(
        listing_master[["code", "name", "regDateMaster", "listingType", "latestDate", "tseDate", "otcDate", "transferDate"]],
        how="left",
        on="code",
        suffixes=("", "_listing"),
    )
    merged["name"] = merged["name"].fillna(merged["preName"]).fillna(merged["name_listing"])
    merged["regDateRaw"] = merged["regDateRaw"].fillna(merged["regDatePreRaw"]).fillna(merged["regDateMaster"])
    merged["regDateRaw"] = pd.to_datetime(merged["regDateRaw"], errors="coerce")
    merged["industryClass"] = merged.apply(lambda r: infer_industry(str(r.get("code", "")), r.get("industryLegacy"), r.get("name")), axis=1)

    event_bucket: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    enriched_rows: list[dict[str, Any]] = []
    for _, row in merged.iterrows():
        code = str(row.get("code", ""))
        reg_date = parse_datetime(row.get("regDateRaw"))
        history_group = history_groups.get(code)
        pre1y = calc_pre1y_metrics(history_group, reg_date)
        post_reg = calc_post_reg_metrics(history_group, reg_date, fallback_reg_close=to_float_or_none(row.get("close")))
        transfer_date = parse_datetime(row.get("transferDate"))
        transfer_snapshot = find_snapshot(history_group, transfer_date, max_gap_days=10)
        transfer_close = transfer_snapshot.get("close")
        days_to_transfer = None
        years_to_transfer = None
        if pd.notna(reg_date) and pd.notna(transfer_date):
            delta_days = int((transfer_date.normalize() - reg_date.normalize()).days)
            if delta_days >= 0:
                days_to_transfer = delta_days
                years_to_transfer = to_float_or_none(delta_days / 365.25)
        pre_transfer_close = None
        if history_group is not None and not history_group.empty and pd.notna(transfer_date):
            pre_transfer = history_group[history_group["tradeDate"] < transfer_date]
            if not pre_transfer.empty:
                pre_transfer_close = to_float_or_none(pre_transfer.iloc[-1]["close"])
        transfer_premium = (
            (transfer_close / pre_transfer_close - 1.0) * 100.0
            if (transfer_close is not None and pre_transfer_close is not None and pre_transfer_close > 0)
            else None
        )

        for point in pre1y["pre1ySeries"]:
            off = point.get("offsetM")
            if not isinstance(off, int):
                continue
            if point.get("priceIndex") is not None:
                event_bucket[off]["priceIndex"].append(point["priceIndex"])
            if point.get("mcapIndex") is not None:
                event_bucket[off]["mcapIndex"].append(point["mcapIndex"])
            if point.get("peMean") is not None:
                event_bucket[off]["peMean"].append(point["peMean"])

        rec = row.to_dict()
        rec["pre1yPeMean"] = pre1y["pre1yPeMean"] if pre1y["pre1yPeMean"] is not None else to_float_or_none(row.get("pre1yPeMeanRaw"))
        rec["pre1yPsMean"] = pre1y["pre1yPsMean"] if pre1y["pre1yPsMean"] is not None else to_float_or_none(row.get("pre1yPsMeanRaw"))
        rec["peSprint90Pct"] = pre1y["peSprint90Pct"] if pre1y["peSprint90Pct"] is not None else to_float_or_none(row.get("peSprint90PctRaw"))
        rec["psSprint90Pct"] = pre1y["psSprint90Pct"] if pre1y["psSprint90Pct"] is not None else to_float_or_none(row.get("psSprint90PctRaw"))
        rec["pre1yPeStdEarly"] = pre1y["pre1yPeStdEarly"]
        rec["pre1yPeStdLate"] = pre1y["pre1yPeStdLate"]
        rec["pre1yPriceVolEarlyPct"] = pre1y["pre1yPriceVolEarlyPct"]
        rec["pre1yPriceVolLatePct"] = pre1y["pre1yPriceVolLatePct"]
        rec["pre1yVolConverged"] = pre1y["pre1yVolConverged"]
        rec["pre1yFirstTradeDate"] = pre1y["pre1yFirstTradeDate"]
        rec["pre1yLastTradeDate"] = pre1y["pre1yLastTradeDate"]
        rec["pre1ySeries"] = pre1y["pre1ySeries"]
        rec["regCloseRef"] = post_reg["regCloseRef"]
        rec["regMcapRef"] = post_reg["regMcapRef"]
        rec["regCloseRefDate"] = post_reg["regCloseRefDate"]
        rec["regCloseRefMatchType"] = post_reg["regCloseRefMatchType"]
        rec["post1mClose"] = post_reg["post1mClose"]
        rec["post1mDate"] = post_reg["post1mDate"]
        rec["post1mMatchType"] = post_reg["post1mMatchType"]
        rec["post1mReturnPct"] = post_reg["post1mReturnPct"]
        rec["post3mClose"] = post_reg["post3mClose"]
        rec["post3mDate"] = post_reg["post3mDate"]
        rec["post3mMatchType"] = post_reg["post3mMatchType"]
        rec["post3mReturnPct"] = (
            post_reg["post3mReturnPct"]
            if post_reg["post3mReturnPct"] is not None
            else to_float_or_none(row.get("post3mReturnPct"))
        )
        rec["post6mClose"] = post_reg["post6mClose"]
        rec["post6mDate"] = post_reg["post6mDate"]
        rec["post6mMatchType"] = post_reg["post6mMatchType"]
        rec["post6mReturnPct"] = post_reg["post6mReturnPct"]
        rec["post9mClose"] = post_reg["post9mClose"]
        rec["post9mDate"] = post_reg["post9mDate"]
        rec["post9mMatchType"] = post_reg["post9mMatchType"]
        rec["post9mReturnPct"] = post_reg["post9mReturnPct"]
        rec["post1yClose"] = post_reg["post1yClose"]
        rec["post1yDate"] = post_reg["post1yDate"]
        rec["post1yMatchType"] = post_reg["post1yMatchType"]
        rec["post1yReturnPct"] = post_reg["post1yReturnPct"]
        rec["post3mMcap"] = post_reg["post3mMcap"]
        rec["post3mMcapReturnPct"] = post_reg["post3mMcapReturnPct"]
        rec["post6mMcap"] = post_reg["post6mMcap"]
        rec["post6mMcapReturnPct"] = post_reg["post6mMcapReturnPct"]
        rec["post9mMcap"] = post_reg["post9mMcap"]
        rec["post9mMcapReturnPct"] = post_reg["post9mMcapReturnPct"]
        rec["post1yMcap"] = post_reg["post1yMcap"]
        rec["post1yMcapReturnPct"] = post_reg["post1yMcapReturnPct"]
        rec["daysToTransfer"] = days_to_transfer
        rec["yearsToTransfer"] = years_to_transfer
        rec["transferClose"] = transfer_close
        rec["transferRefClose"] = pre_transfer_close
        rec["transferMatchType"] = transfer_snapshot.get("matchType")
        rec["transferPremiumPct"] = transfer_premium
        enriched_rows.append(rec)

    companies = [build_company_record(pd.Series(rec)) for rec in enriched_rows]
    companies.sort(key=lambda c: (c["code"] or "", c["regDate"] or ""))
    company_df = pd.DataFrame(companies)

    summary = {
        "companyCount": int(len(company_df)),
        "avgClose": mean_or_none(company_df["close"]),
        "avgMcapM": mean_or_none(company_df["mcapM"]),
        "medianPE": median_or_none(company_df["pe"]),
        "medianPS": median_or_none(company_df["ps"]),
        "medianRevenue": median_or_none(company_df["pre4qRevenueSum"]),
        "medianNetIncome": median_or_none(company_df["pre4qParentNetIncomeSum"]),
        "profitableRatioPct": to_float_or_none((company_df["pre4qParentNetIncomeSum"] > 0).mean() * 100.0),
        "medianDaysToTransfer": median_or_none(company_df["daysToTransfer"]),
    }

    stats_table = []
    for metric_name, field in [("收盤價(元)", "close"), ("市值(百萬元)", "mcapM"), ("本益比-TEJ", "pe"), ("股價營收比-TEJ", "ps")]:
        metric_series = pd.to_numeric(company_df[field], errors="coerce").dropna()
        stats_table.append({"metric": metric_name, "count": int(metric_series.shape[0]), "mean": mean_or_none(metric_series), "std": std_or_none(metric_series), "median": median_or_none(metric_series)})
    if not reg_stats.empty:
        stats_table = [{"metric": str(r.iloc[0]), "count": int(r.iloc[1]) if pd.notna(r.iloc[1]) else 0, "mean": to_float_or_none(r.iloc[2]), "std": to_float_or_none(r.iloc[3]), "median": to_float_or_none(r.iloc[4])} for _, r in reg_stats.iterrows()]

    regression_obj = {}
    if not regression.empty:
        regression_obj = {k: to_float_or_none(v) for k, v in regression.iloc[0].to_dict().items()}

    scatter_source = company_df[company_df["mcapM"].notna() & company_df["pre4qRevenueSum"].notna() & (company_df["mcapM"] > 0) & (company_df["pre4qRevenueSum"] > 0)].copy()
    scatter_source["logRevenue"] = scatter_source["pre4qRevenueSum"].map(lambda x: math.log10(x) if x and x > 0 else None)
    scatter_source["logMcap"] = scatter_source["mcapM"].map(lambda x: math.log10(x) if x and x > 0 else None)
    scatter_points = [
        {"code": r["code"], "name": r["name"], "industry": r["industryClass"], "regYear": to_int_or_none(r["regYear"]), "logRevenue": to_float_or_none(r["logRevenue"]), "logMcap": to_float_or_none(r["logMcap"]), "pre4qRevenueSum": to_float_or_none(r["pre4qRevenueSum"]), "mcapM": to_float_or_none(r["mcapM"]), "close": to_float_or_none(r["close"]), "pe": to_float_or_none(r["pe"]), "ps": to_float_or_none(r["ps"])}
        for _, r in scatter_source.iterrows()
    ]
    if not scatter_source.empty:
        regression_obj["corr_log_mcap_log_revenue"] = to_float_or_none(scatter_source[["logRevenue", "logMcap"]].corr().iloc[0, 1])

    global_medians = {
        "close": median_or_none(company_df["close"]),
        "mcapM": median_or_none(company_df["mcapM"]),
        "pe": median_or_none(company_df["pe"]),
        "ps": median_or_none(company_df["ps"]),
        "pre1yPeMean": median_or_none(company_df["pre1yPeMean"]),
        "pre1yPsMean": median_or_none(company_df["pre1yPsMean"]),
        "pre1yPriceVolEarlyPct": median_or_none(company_df["pre1yPriceVolEarlyPct"]),
        "pre1yPriceVolLatePct": median_or_none(company_df["pre1yPriceVolLatePct"]),
        "valuationPremiumPePct": median_or_none(company_df["valuationPremiumPePct"]),
        "valuationPremiumPsPct": median_or_none(company_df["valuationPremiumPsPct"]),
        "post1mReturnPct": median_or_none(company_df["post1mReturnPct"]),
        "post3mReturnPct": median_or_none(company_df["post3mReturnPct"]),
        "post6mReturnPct": median_or_none(company_df["post6mReturnPct"]),
        "post9mReturnPct": median_or_none(company_df["post9mReturnPct"]),
        "post1yReturnPct": median_or_none(company_df["post1yReturnPct"]),
        "post3mMcapReturnPct": median_or_none(company_df["post3mMcapReturnPct"]),
        "post6mMcapReturnPct": median_or_none(company_df["post6mMcapReturnPct"]),
        "post9mMcapReturnPct": median_or_none(company_df["post9mMcapReturnPct"]),
        "post1yMcapReturnPct": median_or_none(company_df["post1yMcapReturnPct"]),
        "daysToTransfer": median_or_none(company_df["daysToTransfer"]),
        "transferPremiumPct": median_or_none(company_df["transferPremiumPct"]),
    }
    for metric_key, _ in PRE4Q_METRICS:
        global_medians[metric_key] = median_or_none(company_df[metric_key])

    industry_distribution = company_df["industryClass"].fillna("其他").value_counts().rename_axis("industry").reset_index(name="count").sort_values(by="count", ascending=False)
    industry_distribution_rows = [{"industry": str(r["industry"]), "count": int(r["count"])} for _, r in industry_distribution.iterrows()]

    industry_valuation = (
        company_df.groupby("industryClass", dropna=False)
        .agg(count=("code", "count"), medianPE=("pe", "median"), medianPS=("ps", "median"), medianRevenue=("pre4qRevenueSum", "median"), medianNetIncome=("pre4qParentNetIncomeSum", "median"))
        .reset_index()
        .rename(columns={"industryClass": "industry"})
        .sort_values("count", ascending=False)
    )
    profitability = (
        company_df.assign(isProfitable=company_df["pre4qParentNetIncomeSum"] > 0)
        .groupby("industryClass", dropna=False)["isProfitable"]
        .mean()
        .reset_index()
        .rename(columns={"industryClass": "industry", "isProfitable": "profitableRatio"})
    )
    industry_valuation = industry_valuation.merge(profitability, on="industry", how="left")
    industry_valuation_rows = [{"industry": str(r["industry"]) if pd.notna(r["industry"]) else "其他", "count": int(r["count"]), "medianPE": to_float_or_none(r["medianPE"]), "medianPS": to_float_or_none(r["medianPS"]), "medianRevenue": to_float_or_none(r["medianRevenue"]), "medianNetIncome": to_float_or_none(r["medianNetIncome"]), "profitableRatioPct": to_float_or_none(r["profitableRatio"] * 100.0 if pd.notna(r["profitableRatio"]) else None)} for _, r in industry_valuation.iterrows()]

    yearly_metrics = build_yearly_metrics(company_df)
    yearly_flow = build_yearly_flow(listing_master)

    close_hist = make_histogram(company_df["close"], [0, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120, 150, 200, 300, 500, 800, 1200, 1600], overflow_label="1600+", decimals=0)
    pe_hist = make_histogram(company_df["pe"], [0, 8, 12, 16, 20, 25, 30, 40, 50, 70, 100, 150, 250, 400], overflow_label="400+", underflow_label="<=0", decimals=0)
    premium_hist = make_histogram(
        company_df["valuationPremiumPePct"],
        [-200, -150, -120, -100, -90, -80, -70, -60, -50, -40, -30, -20, -10, 0, 20, 50, 100, 200, 400, 800],
        overflow_label="800%+",
        underflow_label="<-200%",
        decimals=0,
    )

    event_median_series = [
        {
            "offsetM": off,
            "label": f"t{off}",
            "medianPriceIndex": median_or_none(pd.Series(event_bucket.get(off, {}).get("priceIndex", []))),
            "medianMcapIndex": median_or_none(pd.Series(event_bucket.get(off, {}).get("mcapIndex", []))),
            "medianPe": median_or_none(pd.Series(event_bucket.get(off, {}).get("peMean", []))),
            "priceSampleCount": int(len(event_bucket.get(off, {}).get("priceIndex", []))),
            "mcapSampleCount": int(len(event_bucket.get(off, {}).get("mcapIndex", []))),
            "peSampleCount": int(len(event_bucket.get(off, {}).get("peMean", []))),
        }
        for off in range(-12, 0)
    ]

    post_trend_series = []
    for label, p_col, m_col in [
        ("T+3M", "post3mReturnPct", "post3mMcapReturnPct"),
        ("T+6M", "post6mReturnPct", "post6mMcapReturnPct"),
        ("T+9M", "post9mReturnPct", "post9mMcapReturnPct"),
        ("T+12M", "post1yReturnPct", "post1yMcapReturnPct"),
    ]:
        p_series = pd.to_numeric(company_df[p_col], errors="coerce").dropna()
        m_series = pd.to_numeric(company_df[m_col], errors="coerce").dropna()
        p_med = median_or_none(p_series)
        m_med = median_or_none(m_series)
        post_trend_series.append(
            {
                "horizon": label,
                "priceIndexMedian": to_float_or_none((1.0 + p_med / 100.0) * 100.0) if p_med is not None else None,
                "mcapIndexMedian": to_float_or_none((1.0 + m_med / 100.0) * 100.0) if m_med is not None else None,
                "priceSampleCount": int(p_series.shape[0]),
                "mcapSampleCount": int(m_series.shape[0]),
            }
        )

    def has_pre1y_series(v: Any) -> bool:
        return isinstance(v, list) and len(v) > 0

    pre1y_mask = company_df["pre1ySeries"].apply(has_pre1y_series)
    pre1y_subset = company_df[pre1y_mask].copy()
    no_pre1y_subset = company_df[~pre1y_mask].copy()
    strategic_pattern = re.compile(r"(戰略|新板|創新板)")

    def strategic_flag(v: Any) -> bool:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return False
        return strategic_pattern.search(str(v)) is not None

    pre1y_strategic = pre1y_subset["listingType"].map(strategic_flag) if not pre1y_subset.empty else pd.Series(dtype=bool)
    no_pre1y_strategic = no_pre1y_subset["listingType"].map(strategic_flag) if not no_pre1y_subset.empty else pd.Series(dtype=bool)

    pre_reg_hypothesis = {
        "hypothesis": "興櫃前一年有交易序列的公司，可能較常見於戰略新板/新板制度轉換脈絡。",
        "pre1yCompanyCount": int(pre1y_subset.shape[0]),
        "pre1yStrategicKeywordCount": int(pre1y_strategic.sum()) if not pre1y_subset.empty else 0,
        "pre1yStrategicKeywordRatioPct": to_float_or_none((pre1y_strategic.mean() * 100.0) if not pre1y_subset.empty else None),
        "nonPre1yCompanyCount": int(no_pre1y_subset.shape[0]),
        "nonPre1yStrategicKeywordCount": int(no_pre1y_strategic.sum()) if not no_pre1y_subset.empty else 0,
        "nonPre1yStrategicKeywordRatioPct": to_float_or_none((no_pre1y_strategic.mean() * 100.0) if not no_pre1y_subset.empty else None),
        "samplePre1yCompanies": [
            {
                "code": row["code"],
                "name": row["name"],
                "listingType": row.get("listingType"),
                "regDate": row.get("regDate"),
                "pre1yFirstTradeDate": row.get("pre1yFirstTradeDate"),
                "pre1yLastTradeDate": row.get("pre1yLastTradeDate"),
            }
            for _, row in pre1y_subset.head(30).iterrows()
        ],
    }

    chart_sample_map = {
        "01_reg_day_price_vs_mcap_log_color_date.png": {
            "sampleCount": int(company_df[(company_df["close"] > 0) & (company_df["mcapM"] > 0)].shape[0]),
            "sampleNote": "收盤價與市值皆可用公司數",
        },
        "04_listing_timeline_heatmap.png": {
            "sampleCount": int(listing_master.shape[0]),
            "sampleNote": "掛牌主檔公司數",
        },
        "05_event_study_price_mcap_index.png": {
            "sampleCount": int(pre1y_subset.shape[0]),
            "sampleNote": "掛牌前一年事件窗可用公司數（各 t 點樣本不同）",
        },
        "06_pe_vs_ps_bubble_mcap.png": {
            "sampleCount": int(company_df[company_df["pe"].notna() & company_df["ps"].notna() & company_df["mcapM"].notna()].shape[0]),
            "sampleNote": "PE/PS/市值皆可用公司數",
        },
        "08_pre4q_growth_curve.png": {
            "sampleCount": int((company_df["pre4qCount"] >= 4).sum()),
            "sampleNote": "前四季完整公司數",
        },
        "09_pre1y_volatility_trend.png": {
            "sampleCount": int(company_df["pre1yVolConverged"].notna().sum()),
            "sampleNote": "可計算掛牌前波動公司數",
        },
    }

    availability = build_research_availability(company_df)
    charts = []
    for f in KEEP_CHART_FILES:
        if not (PUBLIC_CHART_DIR / f).exists():
            continue
        meta = CHART_META.get(f, {})
        sample_meta = chart_sample_map.get(f, {})
        charts.append(
            {
                "file": f,
                "title": meta.get("title", f),
                "description": meta.get("description", ""),
                "sampleCount": to_int_or_none(sample_meta.get("sampleCount")),
                "sampleNote": sample_meta.get("sampleNote"),
            }
        )

    output = {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "globalMedians": global_medians,
        "statsTable": stats_table,
        "regression": regression_obj,
        "industryDistribution": industry_distribution_rows,
        "industryValuation": industry_valuation_rows,
        "yearlyMetrics": yearly_metrics,
        "yearlyFlow": yearly_flow,
        "closeHistogram": close_hist,
        "peHistogram": pe_hist,
        "premiumHistogram": premium_hist,
        "eventMedianSeries": event_median_series,
        "postTrendSeries": post_trend_series,
        "scatterPoints": scatter_points,
        "preRegHypothesis": pre_reg_hypothesis,
        "researchAvailability": availability,
        "historyLoadWarnings": history_skipped,
        "companies": companies,
        "charts": charts,
    }

    PUBLIC_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with PUBLIC_DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {PUBLIC_DATA_PATH} ({len(companies)} companies)")
    if history_skipped:
        print("History warnings:")
        for warning in history_skipped:
            print(f"- {warning}")


if __name__ == "__main__":
    main()
