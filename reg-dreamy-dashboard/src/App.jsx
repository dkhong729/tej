import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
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

const EVENT_META = [
  { key: "valuationPremiumPePct", label: "PE 溢價率(%)" },
  { key: "valuationPremiumPsPct", label: "PS 溢價率(%)" },
  { key: "post3mReturnPct", label: "興櫃後3月報酬(%)" },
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

function logTickFormatter(v) {
  if (!Number.isFinite(v)) return "";
  const real = Math.pow(10, v);
  if (real >= 1_000_000) return `${(real / 1_000_000).toFixed(1)}M`;
  if (real >= 1_000) return `${(real / 1_000).toFixed(1)}K`;
  return real.toFixed(0);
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
      "post3mReturnPct",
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
    return METRIC_META.map((metric) => {
      const r = ratio(selectedCompany[metric.key], globalMedians[metric.key]);
      return {
        label: `${metric.label} / 全體中位數`,
        value: Number.isFinite(r) ? `${formatNumber(r, 2)}x` : "--",
      };
    });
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
      const denom = Number.isFinite(median) && median !== 0 ? Math.abs(median) : null;
      return {
        metric: metric.label,
        company,
        median,
        companyIndex: denom ? (company / denom) * 100 : null,
        medianIndex: denom ? (median / denom) * 100 : null,
      };
    }).filter((item) => Number.isFinite(item.companyIndex) && Number.isFinite(item.medianIndex));
  }, [selectedCompany, globalMedians]);

  const eventCompareData = useMemo(() => {
    if (!selectedCompany) return [];
    return EVENT_META.map((metric) => ({
      metric: metric.label,
      company: selectedCompany[metric.key],
      median: globalMedians[metric.key],
    })).filter((item) => Number.isFinite(item.company) || Number.isFinite(item.median));
  }, [selectedCompany, globalMedians]);

  const industryData = data?.industryDistribution ?? [];
  const closeHist = data?.closeHistogram ?? [];
  const peHist = data?.peHistogram ?? [];
  const scatterData = data?.scatterPoints ?? [];
  const statsTable = data?.statsTable ?? [];
  const regression = data?.regression ?? {};
  const chartGallery = data?.charts ?? [];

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
                <KPI title="前四季樣本數" value={formatNumber(selectedCompany.pre4qCount, 0)} />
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
                  <p className="chart-note">保留雙長條比較；為了解決市值壓扁其他欄位，Y 軸改成對數刻度。</p>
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
                  <p className="chart-note">百分位就是在全體樣本中的相對位置，例如 80 表示高於約 80% 的公司。</p>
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
                  <p className="chart-note">保留雙長條比較。此圖採用中位數指數化：每個指標以該指標中位數絕對值作基準（中位數約為 ±100）。</p>
                  <ResponsiveContainer width="100%" height={290}>
                    <BarChart data={pre4qCompareData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="metric" angle={-18} height={76} textAnchor="end" />
                      <YAxis />
                      <ReferenceLine y={0} stroke="#8b6fbf" strokeDasharray="4 4" />
                      <Tooltip
                        formatter={(value, name, props) => {
                          if (name === "companyIndex") {
                            return [`${formatNumber(value, 1)}`, `個股（原值: ${formatNumber(props?.payload?.company, 2)}）`];
                          }
                          if (name === "medianIndex") {
                            return [`${formatNumber(value, 1)}`, `全體中位數（原值: ${formatNumber(props?.payload?.median, 2)}）`];
                          }
                          return formatNumber(value);
                        }}
                      />
                      <Legend />
                      <Bar dataKey="companyIndex" name="個股" fill="#7bdcb5" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="medianIndex" name="全體中位數" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                <ChartCard title="圖4｜興櫃前一年估值溢價與掛牌後3月報酬">
                  <p className="chart-note">用 PE/PS 溢價率描述掛牌前一年估值位置，並對照掛牌後三個月報酬。</p>
                  <ResponsiveContainer width="100%" height={290}>
                    <BarChart data={eventCompareData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="metric" angle={-12} height={68} textAnchor="end" />
                      <YAxis />
                      <ReferenceLine y={0} stroke="#8b6fbf" strokeDasharray="4 4" />
                      <Tooltip formatter={(value) => formatPercent(value)} />
                      <Legend />
                      <Bar dataKey="company" name="個股" fill="#ff9fd1" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="median" name="全體中位數" fill="#8ec5ff" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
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
            <KPI title="估值有資料家公司數" value={formatNumber(summary.snapshotAvailable, 0)} />
            <KPI title="前四季完整家公司數" value={formatNumber(summary.pre4qComplete, 0)} />
            <KPI title="平均收盤價(元)" value={formatNumber(summary.avgClose)} />
            <KPI title="平均市值(百萬元)" value={formatNumber(summary.avgMcapM)} />
            <KPI title="本益比中位數" value={formatNumber(summary.medianPE)} />
          </div>

          <div className="chart-grid">
            <ChartCard title="產業分布（細分類）">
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
              <ResponsiveContainer width="100%" height={290}>
                <ScatterChart>
                  <CartesianGrid />
                  <XAxis
                    dataKey="logRevenue"
                    name="前四季營收(對數)"
                    tickFormatter={logTickFormatter}
                    label={{ value: "前四季營收（log10）", position: "insideBottom", offset: -6 }}
                  />
                  <YAxis
                    dataKey="logMcap"
                    name="市值(對數)"
                    tickFormatter={logTickFormatter}
                    label={{ value: "市值（log10）", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip
                    formatter={(value, name, props) => {
                      if (name === "logRevenue") return formatNumber(props?.payload?.pre4qRevenueSum, 0);
                      if (name === "logMcap") return formatNumber(props?.payload?.mcapM, 2);
                      return formatNumber(value, 2);
                    }}
                    labelFormatter={(_, payload) => {
                      const p = payload?.[0]?.payload;
                      return p ? `${p.code} ${p.name}` : "";
                    }}
                  />
                  <Scatter data={scatterData} fill="#ff7fb1" />
                </ScatterChart>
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
          </div>

          <div className="research-section">
            <h2>圖表總覽</h2>
            <div className="chart-grid">
              {chartGallery.map((item) => (
                <ChartCard key={item.file} title={item.title || item.file}>
                  <p className="chart-note">{item.description || "宏觀視角圖表"}</p>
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
