import {
  BarChart3, Building2, Calculator, ChartNoAxesCombined, Clock3, Coins,
  ChevronDown, Database, LayoutGrid, Layers3, X
} from "lucide-react";
import { StrictMode, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { SpendChart } from "./SpendChart";
import {
  type Catalog, type Filters, type Report, type Totals, compact, fetchJson, hours, money, percent
} from "./report";
import "./styles.css";

const initialFilters: Filters = { start: "", end: "", department: "" };
const departmentIcons = ["department-blue", "department-purple", "department-green"];

function useLedger() {
  const [catalog, setCatalog] = useState<Catalog>();
  const [report, setReport] = useState<Report>();
  const [filters, setFilters] = useState(initialFilters);
  const [pending, setPending] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    fetchJson<Catalog>("/api/catalog", controller.signal)
      .then(setCatalog)
      .catch((failure: Error) => { if (!controller.signal.aborted) setError(failure.message); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams();
    if (filters.start) params.set("start", filters.start);
    if (filters.end) params.set("end", filters.end);
    if (filters.department) params.set("department", filters.department);
    fetchJson<Report>(`/api/report?${params}`, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setReport(result);
          setPending(false);
        }
      })
      .catch((failure: Error) => {
        if (!controller.signal.aborted) {
          setError(failure.message);
          setPending(false);
        }
      });
    return () => controller.abort();
  }, [filters.department, filters.end, filters.start]);

  function applyFilters(next: Filters) {
    if (next.start === filters.start && next.end === filters.end && next.department === filters.department) return;
    setError("");
    setPending(true);
    setFilters(next);
  }

  return { catalog, report, filters, applyFilters, pending, error };
}

function MetricCards({ totals }: { totals: Totals }) {
  const cards = [
    { title: "Attributed spend", icon: Coins, value: money(totals.spend_usd), caption: "Billed charges + rated tokens", theme: "blue" },
    { title: "Modeled labor value", icon: BarChart3, value: totals.timed_workflows ? money(totals.labor_value_usd) : "N/A", caption: `${totals.timed_workflows} timed workflow batches`, theme: "mint" },
    { title: "Time saved", icon: Clock3, value: totals.timed_workflows ? hours(totals.seconds_saved) : "N/A", caption: `${hours(totals.baseline_seconds)} baseline · ${hours(totals.observed_seconds)} observed`, theme: "lilac" },
    { title: "Modeled ROI", icon: ChartNoAxesCombined, value: percent(totals.roi_percent), caption: "Net labor value ÷ spend", theme: "amber" }
  ];
  return <div className="metrics">{cards.map(({ title, icon: Icon, value, caption, theme }) => (
    <article className="metric panel" key={title}>
      <div className="metric-label"><span className={`metric-icon ${theme}`}><Icon size={16} /></span>{title}</div>
      <strong>{value}</strong><span className="metric-caption">{caption}</span>
    </article>
  ))}</div>;
}

function SpendSources({ totals }: { totals: Totals }) {
  const rated = Number(totals.rated_usd);
  const billed = Number(totals.billed_usd);
  const billedShare = rated >= 0 && billed >= 0 && rated + billed > 0 ? billed / (rated + billed) * 100 : null;
  return (
    <section className="panel sources" aria-labelledby="sources-heading">
      <div className="panel-heading"><div><h2 id="sources-heading">Spend sources</h2><p>Breakdown of attributed costs</p></div><span className="sources-icon"><Layers3 size={17} /></span></div>
      <div className="source-total"><strong>{money(totals.spend_usd)}</strong><span>USD</span></div>
      {billedShare === null ? null : <div className="stack" aria-hidden="true"><i className="spend" style={{ width: `${billedShare}%` }} /><i className="rated" style={{ width: `${100 - billedShare}%` }} /></div>}
      <dl className="source-list">
        <div><dt><i className="square spend" />Billed charges</dt><dd>{money(totals.billed_usd)}</dd></div>
        <div><dt><i className="square rated" />Rated token usage</dt><dd>{money(totals.rated_usd)}</dd></div>
        <div><dt>Tokens processed</dt><dd>{compact(totals.input_tokens + totals.output_tokens)}</dd></div>
      </dl>
    </section>
  );
}

function Departments({ report }: { report: Report }) {
  return <section className="panel departments" id="departments" aria-labelledby="departments-heading">
    <div className="panel-heading"><div><h2 id="departments-heading">Department breakdown</h2><p>Spend, time savings, and returns by team</p></div><span className="sources-icon"><Building2 size={17} /></span></div>
    {report.departments.length === 0 ? <p className="table-empty">No departments have usage in this view.</p> : (
      <div className="table-scroll"><table>
        <thead><tr><th scope="col">Department</th><th scope="col">Spend</th><th scope="col">Modeled value</th><th scope="col">Time saved</th><th scope="col">Modeled ROI</th></tr></thead>
        <tbody>
          {report.departments.map(({ department, totals }, index) => <tr key={department}>
            <th scope="row"><span className="department-name"><i className={`team-icon ${departmentIcons[index % departmentIcons.length]}`}><Building2 size={14} /></i>{department}</span></th>
            <td>{money(totals.spend_usd)}</td><td>{totals.timed_workflows ? money(totals.labor_value_usd) : "N/A"}</td>
            <td>{totals.timed_workflows ? hours(totals.seconds_saved) : "N/A"}</td>
            <td><span className={totals.roi_percent !== null && Number(totals.roi_percent) >= 0 ? "roi-positive" : "roi-neutral"}>{percent(totals.roi_percent)}</span></td>
          </tr>)}
        </tbody>
      </table></div>
    )}
  </section>;
}

function App() {
  const { catalog, report, filters, applyFilters, pending, error } = useLedger();
  const dialog = useRef<HTMLDialogElement>(null);
  const [section, setSection] = useState("overview");
  const start = filters.start || report?.start || "";
  const end = filters.end || report?.end || "";
  const hasFilters = Boolean(filters.start || filters.end || filters.department);

  return (
    <div className="shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" onClick={() => setSection("overview")}><span className="brand-mark"><BarChart3 size={21} /></span><span>AI FinOps</span></a>
        <nav aria-label="Dashboard">
          <a href="#overview" aria-current={section === "overview" ? "location" : undefined} onClick={() => setSection("overview")}><LayoutGrid size={17} />Overview</a>
          <a href="#departments" aria-current={section === "departments" ? "location" : undefined} onClick={() => setSection("departments")}><Building2 size={17} />Departments</a>
        </nav>
        <div className="workspace"><Database size={17} /><span>Local ledger<small>Sample workspace</small></span></div>
      </aside>
      <main id="overview">
        <header className="page-heading">
          <div><h1>AI spend &amp; ROI</h1><p>Track department costs and modeled returns from AI workflows.</p></div>
          <button className="secondary formula-button" type="button" onClick={() => dialog.current?.showModal()}><Calculator size={16} />Calculation notes</button>
        </header>
        <div className="filters">
          <label><span>Department</span><span className="select-wrap"><select aria-label="Department" value={filters.department} onChange={event => applyFilters({ ...filters, department: event.target.value })}><option value="">All departments</option>
            {Object.keys(catalog?.labor_rates ?? {}).map(department => <option key={department}>{department}</option>)}
          </select><ChevronDown size={14} /></span></label>
          <label><span>From</span><input type="date" value={start} max={end || undefined} onChange={event => applyFilters({ ...filters, start: event.target.value })} /></label>
          <label><span>Through</span><input type="date" value={end} min={start || undefined} onChange={event => applyFilters({ ...filters, end: event.target.value })} /></label>
          {hasFilters ? <button type="button" className="clear" onClick={() => applyFilters(initialFilters)}>Reset filters</button> : null}
        </div>
        <div className="results" aria-busy={pending}>
          {error ? <p className="error" role="alert">{error}</p> : null}
          {report ? <>
            <MetricCards totals={report.totals} />
            <div className="detail-grid"><SpendChart days={report.days} /><SpendSources totals={report.totals} /></div>
            <Departments report={report} />
          </> : pending ? <p className="loading" role="status">Loading ledger…</p> : null}
        </div>
      </main>
      <dialog ref={dialog} aria-labelledby="notes-heading">
        <div className="dialog-heading"><h2 id="notes-heading">Calculation notes</h2><form method="dialog"><button type="submit" className="icon-button" aria-label="Close calculation notes"><X size={20} /></button></form></div>
        <dl className="formula-list">
          <dt>Attributed spend</dt><dd>Billed charges plus input and output tokens priced at the rate effective on the usage date. A billed usage event contributes its charge once.</dd>
          <dt>Time saved</dt><dd>Baseline time minus observed time. The baseline is the time measured for a comparable workflow before AI.</dd>
          <dt>Modeled labor value</dt><dd>Hours saved multiplied by the corresponding department’s hourly labor rate.</dd>
          <dt>Modeled ROI</dt><dd>(Modeled labor value − attributed spend) ÷ attributed spend × 100. ROI requires time measurements and positive spend.</dd>
        </dl>
        <h3>Hourly labor rates</h3><dl className="hourly-rates">{Object.entries(catalog?.labor_rates ?? {}).map(([department, rate]) => <div key={department}><dt>{department}</dt><dd>{money(rate)} / hour</dd></div>)}</dl>
        <h3>Token rates <small>USD per million</small></h3>
        <div className="table-scroll"><table className="rate-table"><thead><tr><th>Model</th><th>Effective</th><th>Input</th><th>Output</th></tr></thead><tbody>
          {catalog?.rates.map(rate => <tr key={`${rate.model}-${rate.effective_on}`}><th scope="row">{rate.model}</th><td>{rate.effective_on}</td><td>{money(rate.input_per_million)}</td><td>{money(rate.output_per_million)}</td></tr>)}
        </tbody></table></div>
      </dialog>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
