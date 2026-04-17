import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  Legend,
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const METRIC_META = [
  { key: "close", label: "收盤價(元)", digits: 2 },
  { key: "mcapM", label: "市值(百萬元)", digits: 2 },
  { key: "pe", label: "本益比-TEJ", digits: 2 },
  { key: "ps", label: "股價營收比-TEJ", digits: 2 },
];

const PRE4Q_META = [
  { key: "pre4qRevenueSum", label: "營業收入淨額", digits: 0 },
  { key: "pre4qCostSum", label: "營業成本", digits: 0 },
  { key: "pre4qConsolidatedIncomeSum", label: "合併總損益", digits: 0 },
  { key: "pre4qParentNetIncomeSum", label: "歸屬母公司淨利(損)", digits: 0 },
  { key: "pre4qEpsSum", label: "每股盈餘(前四季加總)", digits: 2 },
  { key: "pre4qEbitSum", label: "稅前息前淨利", digits: 0 },
];

const STORY_TIMELINE = [
  {
    title: "萌芽期：創業公司",
    detail: "公司先累積產品、客戶與初步財務紀錄，通常會先完成私募或策略投資。",
  },
  {
    title: "制度期：公開發行",
    detail: "建立董事會、內控制度、會計師查核流程，開始走向可被市場驗證的治理架構。",
  },
  {
    title: "市場期：登錄興櫃",
    detail: "透過推薦證券商與資訊揭露，讓市場形成價格，並觀察估值是否穩定。",
  },
  {
    title: "驗證期：估值與流動性",
    detail: "市場會檢驗成長故事是否對得上營收、獲利、現金流與波動風險。",
  },
  {
    title: "進階期：轉上市櫃",
    detail: "若治理與財務達標，且市場接受度高，公司再評估轉上市或上櫃。",
  },
];

const STORY_CARDS = [
  {
    title: "法規小筆記",
    text: "興櫃不是法規空窗。公司仍受證交法、重大訊息揭露、財報申報與公司治理規範約束，差別在審查強度與市場定位。",
  },
  {
    title: "估值小故事",
    text: "很多公司在掛牌前會出現估值拉升，但是否能延續，通常取決於掛牌後一到兩季是否拿得出對應的營收與獲利證據。",
  },
  {
    title: "流動性小故事",
    text: "興櫃交易量常比上市櫃薄，容易放大波動。看單日漲跌不如看一段時間的價格發現是否逐步收斂。",
  },
  {
    title: "產業差異小故事",
    text: "電子、軟體、生技、傳產的估值邏輯差很多。把所有公司放同一把尺比較，通常會錯估風險與成長性。",
  },
  {
    title: "投資人視角",
    text: "成熟投資人會同時看三件事：掛牌日估值位置、前四季財務品質、掛牌前一年價格與估值波動是否異常。",
  },
  {
    title: "主管最愛問",
    text: "這家公司貴不貴？和同業比是溢價還折價？溢價是靠營收、靠獲利、還是靠故事？這些都可以在本頁快速對照。",
  },
];

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return Number(value).toLocaleString("zh-TW", { maximumFractionDigits: digits });
}

function formatPercent(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return `${formatNumber(value, digits)}%`;
}

function ratio(value, baseline) {
  if (!Number.isFinite(value) || !Number.isFinite(baseline) || baseline === 0) return null;
  return value / baseline;
}

function percentile(values, target) {
  const valid = values.filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
  if (!valid.length || !Number.isFinite(target)) return null;
  let count = 0;
  for (const v of valid) {
    if (v <= target) count += 1;
  }
  return (count / valid.length) * 100;
}

function App() {
  const [data, setData] = useState(null);
  const [activeTab, setActiveTab] = useState("stock");
  const [query, setQuery] = useState("");

  useEffect(() => {
    fetch("/data/dashboard-data.json")
      .then((res) => res.json())
      .then((json) => {
        setData(json);
        if (json?.companies?.length) setQuery(String(json.companies[0].code || ""));
      });
  }, []);

  const companies = data?.companies ?? [];

  const selectedCompany = useMemo(() => {
    const key = query.trim();
    if (!key) return null;
    return (
      companies.find((c) => String(c.code) === key) ||
      companies.find((c) => (c.name || "").includes(key)) ||
      null
    );
  }, [companies, query]);

  const computedMedians = useMemo(() => {
    const result = {};
    const keys = [
      "close",
      "mcapM",
      "pe",
      "ps",
      "pre4qRevenueSum",
      "pre4qCostSum",
      "pre4qConsolidatedIncomeSum",
      "pre4qParentNetIncomeSum",
      "pre4qEpsSum",
      "pre4qEbitSum",
      "valuationPremiumPePct",
      "valuationPremiumPsPct",
      "post1mReturnPct",
      "post3mReturnPct",
      "post6mReturnPct",
      "post1yReturnPct",
      "daysToTransfer",
    ];
    keys.forEach((key) => {
      const values = companies
        .map((c) => c[key])
        .filter((v) => Number.isFinite(v))
        .sort((a, b) => a - b);
      if (!values.length) {
        result[key] = null;
        return;
      }
      const mid = Math.floor(values.length / 2);
      result[key] = values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2;
    });
    return result;
  }, [companies]);

  const globalMedians = data?.globalMedians || computedMedians;
  const summary = data?.summary || {};

  const metricCompareData = useMemo(() => {
    if (!selectedCompany) return [];
    return METRIC_META.map((metric) => {
      const company = selectedCompany[metric.key];
      const median = globalMedians[metric.key];
      return {
        metric: metric.label,
        company,
        median,
        ratio: ratio(company, median),
      };
    }).filter((item) => Number.isFinite(item.company) && item.company > 0 && Number.isFinite(item.median) && item.median > 0);
  }, [selectedCompany, globalMedians]);

  const ratioBadges = useMemo(() => {
    if (!selectedCompany) return [];
    const items = [
      ...METRIC_META.map((metric) => ({
        label: `${metric.label} / 全體中位數`,
        value: ratio(selectedCompany[metric.key], globalMedians[metric.key]),
      })),
      {
        label: "前四季營收 / 全體中位數",
        value: ratio(selectedCompany.pre4qRevenueSum, globalMedians.pre4qRevenueSum),
      },
      {
        label: "前四季淨利 / 全體中位數",
        value: ratio(selectedCompany.pre4qParentNetIncomeSum, globalMedians.pre4qParentNetIncomeSum),
      },
    ];
    return items.map((item) => ({
      label: item.label,
      value: Number.isFinite(item.value) ? `${formatNumber(item.value, 2)}x` : "--",
    }));
  }, [selectedCompany, globalMedians]);

  const percentileData = useMemo(() => {
    if (!selectedCompany) return [];
    return METRIC_META.map((metric) => ({
      metric: metric.label,
      percentile: percentile(
        companies.map((c) => c[metric.key]),
        selectedCompany[metric.key]
      ),
    })).filter((item) => Number.isFinite(item.percentile));
  }, [selectedCompany, companies]);

  const pre4qCompareData = useMemo(() => {
    if (!selectedCompany) return [];
    return PRE4Q_META.map((metric) => {
      const company = selectedCompany[metric.key];
      const median = globalMedians[metric.key];
      const denom =
        Number.isFinite(company) || Number.isFinite(median)
          ? Math.max(Math.abs(Number(company) || 0), Math.abs(Number(median) || 0))
          : null;
      return {
        metric: metric.label,
        company,
        median,
        companyScaled: denom ? (company / denom) * 100 : null,
        medianScaled: denom ? (median / denom) * 100 : null,
      };
    }).filter((item) => Number.isFinite(item.companyScaled) && Number.isFinite(item.medianScaled));
  }, [selectedCompany, globalMedians]);

  const eventMedianSeries = data?.eventMedianSeries ?? [];
  const stockPre1ySeries = useMemo(() => {
    if (!selectedCompany) return [];
    const companyMap = new Map((selectedCompany.pre1ySeries || []).map((p) => [p.offsetM, p]));
    const marketMap = new Map(eventMedianSeries.map((p) => [p.offsetM, p]));
    const rows = [];
    for (let off = -12; off <= -1; off += 1) {
      const c = companyMap.get(off) || {};
      const m = marketMap.get(off) || {};
      rows.push({
        offsetM: off,
        label: `t${off}`,
        companyPriceIndex: c.priceIndex,
        marketPriceIndex: m.medianPriceIndex,
        companyMcapIndex: c.mcapIndex,
        marketMcapIndex: m.medianMcapIndex,
      });
    }
    return rows.filter((row) =>
      [row.companyPriceIndex, row.marketPriceIndex, row.companyMcapIndex, row.marketMcapIndex].some((v) =>
        Number.isFinite(v)
      )
    );
  }, [selectedCompany, eventMedianSeries]);

  const postRegReturnCompareData = useMemo(() => {
    if (!selectedCompany) return [];
    return [
      { horizon: "1M", company: selectedCompany.post1mReturnPct, median: globalMedians.post1mReturnPct },
      { horizon: "3M", company: selectedCompany.post3mReturnPct, median: globalMedians.post3mReturnPct },
      { horizon: "6M", company: selectedCompany.post6mReturnPct, median: globalMedians.post6mReturnPct },
      { horizon: "1Y", company: selectedCompany.post1yReturnPct, median: globalMedians.post1yReturnPct },
    ].filter((row) => Number.isFinite(row.company) || Number.isFinite(row.median));
  }, [selectedCompany, globalMedians]);

  const industryData = data?.industryDistribution ?? [];
  const industryValuation = data?.industryValuation ?? [];
  const yearlyMetrics = data?.yearlyMetrics ?? [];
  const yearlyFlow = data?.yearlyFlow ?? [];
  const closeHist = data?.closeHistogram ?? [];
  const peHist = data?.peHistogram ?? [];
  const premiumHist = data?.premiumHistogram ?? [];
  const scatterData = data?.scatterPoints ?? [];
  const postTrendSeries = data?.postTrendSeries ?? [];
  const preRegHypothesis = data?.preRegHypothesis ?? {};
  const statsTable = data?.statsTable ?? [];
  const regression = data?.regression ?? {};
  const chartGallery = data?.charts ?? [];

  const countFromHistogram = (rows) => rows.reduce((acc, row) => acc + (Number(row?.count) || 0), 0);
  const totalCompanies = Number(summary.companyCount) || companies.length;
  const closeHistCount = countFromHistogram(closeHist);
  const peHistCount = countFromHistogram(peHist);
  const premiumHistCount = countFromHistogram(premiumHist);
  const pre4qCompleteCount = companies.filter((row) => Number(row?.pre4qCount) >= 4).length;
  const scatterPlotData = scatterData.filter(
    (row) => Number.isFinite(row?.pre4qRevenueSum) && row.pre4qRevenueSum > 0 && Number.isFinite(row?.mcapM) && row.mcapM > 0
  );
  const eventMarketMaxSample = eventMedianSeries.reduce(
    (acc, row) => Math.max(acc, Number(row?.priceSampleCount) || 0, Number(row?.mcapSampleCount) || 0),
    0
  );
  const postTrendSampleText = postTrendSeries
    .map((row) => `${row.horizon}: 價格n=${formatNumber(row.priceSampleCount, 0)} / 市值n=${formatNumber(row.mcapSampleCount, 0)}`)
    .join("；");

  const valuationMissingYears = useMemo(
    () =>
      yearlyMetrics
        .filter((row) => (row.peSampleCount || 0) === 0 || (row.psSampleCount || 0) === 0)
        .map((row) => `${row.year}(PE:${row.peSampleCount || 0}, PS:${row.psSampleCount || 0})`),
    [yearlyMetrics]
  );

  if (!data) {
    return <div className="loading">正在整理興櫃資料站...</div>;
  }

  return (
    <div className="page">
      <div className="floating floating-1" />
      <div className="floating floating-2" />
      <div className="floating floating-3" />

      <header className="hero">
        <h1>興櫃資料站</h1>
        <p>可愛版興櫃可視化：個股查詢、宏觀查詢、興櫃小故事</p>
        <div className="tab-switch">
          <button className={activeTab === "stock" ? "active" : ""} onClick={() => setActiveTab("stock")}>
            個股查詢
          </button>
          <button className={activeTab === "macro" ? "active" : ""} onClick={() => setActiveTab("macro")}>
            宏觀查詢
          </button>
          <button className={activeTab === "story" ? "active" : ""} onClick={() => setActiveTab("story")}>
            興櫃小故事
          </button>
        </div>
      </header>

      {activeTab === "stock" && (
        <section className="panel">
          <div className="query-box">
            <label htmlFor="stock-code">輸入公司代號或名稱</label>
            <input
              id="stock-code"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              list="stock-list"
              placeholder="例如：1259 或 安心"
            />
            <datalist id="stock-list">
              {companies.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.code} {c.name}
                </option>
              ))}
            </datalist>
          </div>

          {selectedCompany ? (
            <>
              <div className="kpi-grid">
                <KPI title="公司" value={`${selectedCompany.code} ${selectedCompany.name}`} />
                <KPI title="興櫃日" value={selectedCompany.regDate || "--"} />
                <KPI title="收盤價(元)" value={formatNumber(selectedCompany.close)} />
                <KPI title="市值(百萬元)" value={formatNumber(selectedCompany.mcapM)} />
                <KPI title="本益比-TEJ" value={formatNumber(selectedCompany.pe)} />
                <KPI title="股價營收比-TEJ" value={formatNumber(selectedCompany.ps)} />
                <KPI title="產業分類" value={selectedCompany.industryClass || "--"} />
                <KPI title="轉上市櫃日期" value={selectedCompany.transferDate || "--"} />
                <KPI
                  title="興櫃到上市天數"
                  value={
                    selectedCompany.daysToTransfer === null || selectedCompany.daysToTransfer === undefined
                      ? "--"
                      : `${formatNumber(selectedCompany.daysToTransfer, 0)} 天`
                  }
                />
              </div>

              <div className="ratio-row">
                {ratioBadges.map((item) => (
                  <div key={item.label} className="ratio-chip">
                    <span>{item.label}</span>
                    <strong>{item.value}</strong>
                  </div>
                ))}
              </div>

              <div className="chart-grid">
                <ChartCard title="圖1｜個股 vs 全體中位數（雙長條，log軸）">
                  <p className="chart-note">樣本數：全體公司 {formatNumber(totalCompanies, 0)} 家。為避免市值壓扁其他欄位，Y 軸使用對數刻度。</p>
                  <ResponsiveContainer width="100%" height={290}>
                    <BarChart data={metricCompareData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="metric" />
                      <YAxis scale="log" domain={["auto", "auto"]} />
                      <Tooltip
                        formatter={(value, name, props) => {
                          if (name === "company") return [formatNumber(value), "個股"];
                          if (name === "median") return [formatNumber(value), "全體中位數"];
                          return formatNumber(value);
                        }}
                        labelFormatter={(label) => {
                          const row = metricCompareData.find((d) => d.metric === label);
                          const r = row?.ratio;
                          return r ? `${label}（個股/中位數: ${formatNumber(r, 2)}x）` : label;
                        }}
                      />
                      <Legend />
                      <Bar dataKey="company" name="個股" fill="#ff9fd1" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="median" name="全體中位數" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                <ChartCard title="圖2｜估值百分位（全體排名）">
                  <p className="chart-note">樣本數：全體公司 {formatNumber(totalCompanies, 0)} 家。百分位代表在全體中的相對排名。</p>
                  <ResponsiveContainer width="100%" height={290}>
                    <RadarChart data={percentileData}>
                      <PolarGrid />
                      <PolarAngleAxis dataKey="metric" />
                      <PolarRadiusAxis domain={[0, 100]} />
                      <Radar dataKey="percentile" stroke="#ff6f91" fill="#ff6f91" fillOpacity={0.4} />
                      <Tooltip formatter={(value) => `${formatNumber(value, 1)}%`} />
                    </RadarChart>
                  </ResponsiveContainer>
                </ChartCard>

                <ChartCard title="圖3｜前四季財務（四季加總）vs 全體中位數（雙長條）">
                  <p className="chart-note">樣本數：前四季完整公司 {formatNumber(pre4qCompleteCount, 0)} 家。此圖改為每個指標以「該指標公司值與中位數的最大絕對值」縮放，不再固定中位數=100。</p>
                  <ResponsiveContainer width="100%" height={290}>
                    <BarChart data={pre4qCompareData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="metric" angle={-18} height={76} textAnchor="end" />
                      <YAxis />
                      <ReferenceLine y={0} stroke="#8b6fbf" strokeDasharray="4 4" />
                      <Tooltip
                        formatter={(value, name, props) => {
                          if (name === "companyScaled") {
                            return [`${formatNumber(value, 1)}`, `個股（原值: ${formatNumber(props?.payload?.company, 2)}）`];
                          }
                          if (name === "medianScaled") {
                            return [`${formatNumber(value, 1)}`, `全體中位數（原值: ${formatNumber(props?.payload?.median, 2)}）`];
                          }
                          return formatNumber(value);
                        }}
                      />
                      <Legend />
                      <Bar dataKey="companyScaled" name="個股(尺度化)" fill="#7bdcb5" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="medianScaled" name="全體中位數(尺度化)" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                <ChartCard title="圖4｜興櫃前一年事件窗（個股 vs 全體中位數）">
                  <p className="chart-note">以掛牌日為 t=0，回看 t-12 到 t-1 的股價/市值指數。市場序列最大樣本約 {formatNumber(eventMarketMaxSample, 0)} 家。</p>
                  {stockPre1ySeries.length ? (
                    <ResponsiveContainer width="100%" height={290}>
                      <LineChart data={stockPre1ySeries}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="label" />
                        <YAxis />
                        <Tooltip formatter={(value) => formatNumber(value, 1)} />
                        <Legend />
                        <Line type="monotone" dataKey="companyPriceIndex" name="個股股價指數" stroke="#ff7fb1" strokeWidth={2.2} dot={false} />
                        <Line type="monotone" dataKey="marketPriceIndex" name="全體中位數股價指數" stroke="#7aa8ff" strokeWidth={2.2} dot={false} />
                        <Line type="monotone" dataKey="companyMcapIndex" name="個股市值指數" stroke="#7ad7b8" strokeWidth={1.8} strokeDasharray="4 3" dot={false} />
                        <Line type="monotone" dataKey="marketMcapIndex" name="全體中位數市值指數" stroke="#9776ff" strokeWidth={1.8} strokeDasharray="4 3" dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="hint">此公司掛牌前一年交易序列不足，暫無法畫事件窗。</div>
                  )}
                </ChartCard>

                <ChartCard title="圖5｜興櫃後股價報酬（1M/3M/6M/1Y）">
                  <p className="chart-note">以興櫃日收盤價為基準，對比個股與全體中位數在不同持有週期的報酬差異。</p>
                  {postRegReturnCompareData.length ? (
                    <ResponsiveContainer width="100%" height={290}>
                      <BarChart data={postRegReturnCompareData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="horizon" />
                        <YAxis tickFormatter={(v) => `${formatNumber(v, 0)}%`} />
                        <ReferenceLine y={0} stroke="#8b6fbf" strokeDasharray="4 4" />
                        <Tooltip formatter={(value) => `${formatNumber(value, 2)}%`} />
                        <Legend />
                        <Bar dataKey="company" name="個股" fill="#ff9fd1" radius={[8, 8, 0, 0]} />
                        <Bar dataKey="median" name="全體中位數" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="hint">此公司掛牌後歷史價格不足，暫無法計算 1M/3M/6M/1Y 報酬。</div>
                  )}
                </ChartCard>
              </div>

            </>
          ) : (
            <div className="hint">查不到這個公司，請換代號或名稱再試一次。</div>
          )}
        </section>
      )}

      {activeTab === "macro" && (
        <section className="panel">
          <div className="kpi-grid">
            <KPI title="樣本公司數" value={formatNumber(summary.companyCount, 0)} />
            <KPI title="平均收盤價(元)" value={formatNumber(summary.avgClose)} />
            <KPI title="平均市值(百萬元)" value={formatNumber(summary.avgMcapM)} />
            <KPI title="本益比中位數" value={formatNumber(summary.medianPE)} />
            <KPI title="股價營收比中位數" value={formatNumber(summary.medianPS)} />
            <KPI title="營收中位數(前四季)" value={formatNumber(summary.medianRevenue, 0)} />
            <KPI title="淨利中位數(前四季)" value={formatNumber(summary.medianNetIncome, 0)} />
            <KPI
              title="興櫃到上市中位天數"
              value={
                summary.medianDaysToTransfer === null || summary.medianDaysToTransfer === undefined
                  ? "--"
                  : `${formatNumber(summary.medianDaysToTransfer, 0)} 天`
              }
            />
          </div>

          <div className="chart-grid">
            <ChartCard title="產業分布（細分類）">
              <p className="chart-note">納入公司數：{formatNumber(totalCompanies, 0)} 家。</p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={industryData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="industry" angle={-16} height={74} textAnchor="end" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Bar dataKey="count" fill="#ff9fd1" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="興櫃日收盤價分布（細分箱）">
              <p className="chart-note">納入公司數：{formatNumber(closeHistCount, 0)} 家。</p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={closeHist}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="bucket" angle={-20} height={76} textAnchor="end" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Bar dataKey="count" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="興櫃日本益比分布（400+ 合併）">
              <p className="chart-note">納入公司數：{formatNumber(peHistCount, 0)} 家。</p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={peHist}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="bucket" angle={-20} height={76} textAnchor="end" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Bar dataKey="count" fill="#9f86ff" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="市值 vs 前四季營收（雙log）">
              <p className="chart-note">納入公司數：{formatNumber(scatterPlotData.length, 0)} 家（僅保留營收、市值皆為正值公司）。</p>
              <ResponsiveContainer width="100%" height={290}>
                <ScatterChart>
                  <CartesianGrid />
                  <XAxis
                    type="number"
                    scale="log"
                    domain={["auto", "auto"]}
                    dataKey="pre4qRevenueSum"
                    name="前四季營收"
                    tickFormatter={(v) => formatNumber(v, 0)}
                    label={{ value: "前四季營收（log）", position: "insideBottom", offset: -6 }}
                  />
                  <YAxis
                    type="number"
                    scale="log"
                    domain={["auto", "auto"]}
                    dataKey="mcapM"
                    name="市值"
                    tickFormatter={(v) => formatNumber(v, 0)}
                    label={{ value: "市值（log）", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip
                    formatter={(value, name, props) => {
                      if (name === "pre4qRevenueSum" || name === "前四季營收") return formatNumber(props?.payload?.pre4qRevenueSum, 0);
                      if (name === "mcapM" || name === "市值") return formatNumber(props?.payload?.mcapM, 2);
                      return formatNumber(value, 2);
                    }}
                    labelFormatter={(_, payload) => {
                      const p = payload?.[0]?.payload;
                      return p ? `${p.code} ${p.name}` : "";
                    }}
                  />
                  <Scatter data={scatterPlotData} fill="#ff7fb1" />
                </ScatterChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="興櫃後股價/市值走勢（T+3M/T+6M/T+9M/T+12M）">
              <p className="chart-note">{postTrendSampleText || "資料不足，暫無法計算。"}</p>
              <ResponsiveContainer width="100%" height={290}>
                <LineChart data={postTrendSeries}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="horizon" />
                  <YAxis />
                  <ReferenceLine y={100} stroke="#8b6fbf" strokeDasharray="4 4" />
                  <Tooltip
                    formatter={(v, name, props) => {
                      if (name === "股價中位指數") {
                        return [`${formatNumber(v, 2)}`, `股價中位指數（n=${formatNumber(props?.payload?.priceSampleCount, 0)}）`];
                      }
                      if (name === "市值中位指數") {
                        return [`${formatNumber(v, 2)}`, `市值中位指數（n=${formatNumber(props?.payload?.mcapSampleCount, 0)}）`];
                      }
                      return formatNumber(v, 2);
                    }}
                  />
                  <Legend />
                  <Line type="monotone" dataKey="priceIndexMedian" name="股價中位指數" stroke="#ff7fb1" strokeWidth={2.2} dot />
                  <Line type="monotone" dataKey="mcapIndexMedian" name="市值中位指數" stroke="#7aa8ff" strokeWidth={2.2} dot />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="年度中位數趨勢（營收/淨利）">
              <p className="chart-note">納入公司數：{formatNumber(totalCompanies, 0)} 家（依掛牌年度彙總）。</p>
              <ResponsiveContainer width="100%" height={290}>
                <LineChart data={yearlyMetrics}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year" />
                  <YAxis yAxisId="left" tickFormatter={(v) => formatNumber(v, 0)} />
                  <YAxis yAxisId="right" orientation="right" tickFormatter={(v) => formatNumber(v, 0)} />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Legend />
                  <Line yAxisId="left" type="monotone" dataKey="revenueMedian" name="營收中位數" stroke="#ff7fb1" strokeWidth={2.2} dot={false} />
                  <Line yAxisId="right" type="monotone" dataKey="netIncomeMedian" name="淨利中位數" stroke="#7aa8ff" strokeWidth={2.2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="年度估值中位數（P/S、P/E）">
              <p className="chart-note">
                納入公司數：{formatNumber(totalCompanies, 0)} 家。若某年度樣本數為 0，該年點位會留空。
                {valuationMissingYears.length > 0 ? ` 目前缺值年度：${valuationMissingYears.join("、")}` : ""}
              </p>
              <ResponsiveContainer width="100%" height={290}>
                <LineChart data={yearlyMetrics}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year" />
                  <YAxis />
                  <Tooltip
                    formatter={(v, name) => {
                      if (name === "P/S中位數" || name === "P/E中位數(正值樣本)") return formatNumber(v, 2);
                      return formatNumber(v, 0);
                    }}
                    labelFormatter={(label) => {
                      const row = yearlyMetrics.find((x) => String(x.year) === String(label));
                      if (!row) return label;
                      return `${label}（PE樣本:${row.peSampleCount || 0} / PS樣本:${row.psSampleCount || 0}）`;
                    }}
                  />
                  <Legend />
                  <Line type="monotone" dataKey="psMedian" name="P/S中位數" stroke="#7ad7b8" strokeWidth={2.2} dot={false} />
                  <Line type="monotone" dataKey="peMedianPositive" name="P/E中位數(正值樣本)" stroke="#9f86ff" strokeWidth={2.2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="年度流量：新登錄 vs 轉上市櫃">
              <p className="chart-note">納入公司數：{formatNumber(totalCompanies, 0)} 家。</p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={yearlyFlow}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Legend />
                  <Bar dataKey="newRegCount" name="新登錄數" fill="#ff9fd1" radius={[8, 8, 0, 0]} />
                  <Bar dataKey="transferCount" name="轉上市櫃數" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="產業中位數估值（前12大產業）">
              <p className="chart-note">納入公司數：{formatNumber(industryValuation.reduce((acc, row) => acc + (Number(row?.count) || 0), 0), 0)} 家。</p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={industryValuation.slice(0, 12)}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="industry" angle={-18} height={84} textAnchor="end" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 2)} />
                  <Legend />
                  <Bar dataKey="medianPE" name="PE中位數" fill="#9f86ff" radius={[8, 8, 0, 0]} />
                  <Bar dataKey="medianPS" name="PS中位數" fill="#7ad7b8" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="PE溢價率分布（同產業比較）">
              <p className="chart-note">
                納入公司數：{formatNumber(premiumHistCount, 0)} 家。公式：PE 溢價率 = (公司 PE / 同產業平均 PE - 1) × 100%。
              </p>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={premiumHist}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="bucket" angle={-18} height={84} textAnchor="end" />
                  <YAxis />
                  <Tooltip formatter={(v) => formatNumber(v, 0)} />
                  <Bar dataKey="count" fill="#ff8ebd" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <div className="stats-and-regression">
            <div className="card">
              <h3>興櫃日估值統計</h3>
              <table>
                <thead>
                  <tr>
                    <th>指標</th>
                    <th>平均</th>
                    <th>標準差</th>
                    <th>中位數</th>
                  </tr>
                </thead>
                <tbody>
                  {statsTable.map((row) => (
                    <tr key={row.metric}>
                      <td>{row.metric}</td>
                      <td>{formatNumber(row.mean)}</td>
                      <td>{formatNumber(row.std)}</td>
                      <td>{formatNumber(row.median)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="card">
              <h3>關聯與門檻重點</h3>
              <ul className="metric-list">
                <li>R²（市值~營收）: {formatNumber(regression.r2_mcap_revenue, 3)}</li>
                <li>R²（市值~淨利）: {formatNumber(regression.r2_mcap_net_income, 3)}</li>
                <li>Corr（log 市值 vs log 營收）: {formatNumber(regression.corr_log_mcap_log_revenue, 3)}</li>
                <li>高市值組掛牌後3月: {formatPercent(regression.post3m_high_mcap_return)}</li>
                <li>低市值組掛牌後3月: {formatPercent(regression.post3m_low_mcap_return)}</li>
                <li>高營收組掛牌後3月: {formatPercent(regression.post3m_high_rev_return)}</li>
                <li>低營收組掛牌後3月: {formatPercent(regression.post3m_low_rev_return)}</li>
              </ul>
            </div>

            <div className="card">
              <h3>戰略新板假說檢核</h3>
              <ul className="metric-list">
                <li>有興櫃前一年序列公司數: {formatNumber(preRegHypothesis.pre1yCompanyCount, 0)}</li>
                <li>其中含「戰略/新板」關鍵字: {formatNumber(preRegHypothesis.pre1yStrategicKeywordCount, 0)}</li>
                <li>比例: {formatPercent(preRegHypothesis.pre1yStrategicKeywordRatioPct)}</li>
                <li>無前一年序列公司數: {formatNumber(preRegHypothesis.nonPre1yCompanyCount, 0)}</li>
                <li>其中含「戰略/新板」關鍵字: {formatNumber(preRegHypothesis.nonPre1yStrategicKeywordCount, 0)}</li>
                <li>比例: {formatPercent(preRegHypothesis.nonPre1yStrategicKeywordRatioPct)}</li>
              </ul>
              <p className="chart-note">
                這是關鍵字比對的初步檢核（非最終因果判定），用來快速驗證你提出的制度變更假說。
              </p>
            </div>
          </div>

          <div className="research-section">
            <h2>研究圖庫</h2>
            <div className="chart-grid">
              {chartGallery.map((item) => (
                <ChartCard key={item.file} title={item.title || item.file}>
                  <p className="chart-note">{item.description || "宏觀視角圖表"}</p>
                  {Number.isFinite(item.sampleCount) && (
                    <p className="chart-note">
                      納入公司數：{formatNumber(item.sampleCount, 0)} 家{item.sampleNote ? `（${item.sampleNote}）` : ""}。
                    </p>
                  )}
                  <div className="research-image-wrap">
                    <img src={`/charts/${item.file}`} alt={item.title || item.file} className="research-image" />
                  </div>
                </ChartCard>
              ))}
            </div>
          </div>
        </section>
      )}

      {activeTab === "story" && (
        <section className="panel story-panel">
          <div className="story-hero">
            <h2>興櫃小故事</h2>
            <p>
              興櫃像一座夢幻月台，讓公司從「創業敘事」走向「可驗證的市場定價」。
              在這段旅程中，最關鍵的不是短期漲跌，而是估值、財務、揭露是否一起成熟。
            </p>
            <div className="story-badges">
              <span>市場歷史</span>
              <span>法規流程</span>
              <span>估值收斂</span>
              <span>流動性觀察</span>
            </div>
          </div>

          <div className="story-timeline">
            {STORY_TIMELINE.map((item, idx) => (
              <article key={item.title} className="story-step">
                <div className="story-step-index">{idx + 1}</div>
                <div className="story-step-content">
                  <h3>{item.title}</h3>
                  <p>{item.detail}</p>
                </div>
              </article>
            ))}
          </div>

          <div className="story-grid">
            {STORY_CARDS.map((card) => (
              <article key={card.title} className="story-card">
                <h3>{card.title}</h3>
                <p>{card.text}</p>
              </article>
            ))}
          </div>

          <div className="story-disclaimer">
            <h3>資料來源與版權聲明</h3>
            <p>本網站之財務與估值資料，主要整理自 TEJ（台灣經濟新報）資料庫與你提供之匯出檔案。</p>
            <p>TEJ 原始資料及其著作權，仍歸屬 TEJ 與原始權利人；本站僅就授權範圍進行研究分析與視覺化呈現。</p>
            <p>本站文字、圖表與版面為本專案二次整理成果；若需對外引用，請註明「興櫃資料站」與 TEJ 資料來源。</p>
          </div>
        </section>
      )}
    </div>
  );
}

function KPI({ title, value }) {
  return (
    <div className="kpi">
      <span>{title}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ChartCard({ title, children }) {
  return (
    <div className="card chart-card">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

export default App;
