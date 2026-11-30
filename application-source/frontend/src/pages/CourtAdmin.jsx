import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, BarChart3, CheckCircle2, Database, Lightbulb, Plus, RefreshCw, Trash2 } from "lucide-react";
import { del, get, patch, post } from "../api.js";
import { Badge, Callout, Card, Empty, ErrorBox, Field, PageHeader, Spinner, Tabs } from "../components/ui.jsx";

const STAGES = ["Filing", "Scrutiny", "Notice / Service", "Pleadings", "Evidence", "Arguments", "Judgment reserved", "Disposed"];

function riskLevel(p) {
  return p >= 0.6 ? "high" : p >= 0.3 ? "medium" : "low";
}

function RiskBadge({ value }) {
  const level = riskLevel(value || 0);
  const tone = { high: "danger", medium: "warn", low: "ok" }[level];
  return (
    <Badge tone={tone}>
      {level === "high" ? <AlertTriangle size={12} /> : <CheckCircle2 size={12} />} {Math.round((value || 0) * 100)}% {level}
    </Badge>
  );
}

/** Single-series horizontal bar chart: one hue, direct value labels, hover tooltip. */
function BarList({ data, unit = "cases", tone = "series" }) {
  const [hover, setHover] = useState(null);
  const max = Math.max(1, ...data.map((d) => d.count));
  const total = data.reduce((s, d) => s + d.count, 0);
  return (
    <div className="barlist" role="table" aria-label="Bar chart">
      {data.map((d, i) => (
        <div
          key={d.label}
          className="barlist-row"
          role="row"
          onMouseEnter={() => setHover(i)}
          onMouseLeave={() => setHover(null)}
          tabIndex={0}
          onFocus={() => setHover(i)}
          onBlur={() => setHover(null)}
        >
          <span className="barlist-label" role="cell">
            {d.label}
          </span>
          <span className="barlist-track" role="cell">
            <span className={`barlist-bar bar-${d.tone || tone}`} style={{ width: `${(d.count / max) * 100}%` }} />
            {hover === i && (
              <span className="viz-tooltip">
                <strong>{d.label}</strong>
                <span>
                  {d.count} {unit} · {total ? Math.round((d.count / total) * 100) : 0}%
                </span>
              </span>
            )}
          </span>
          <span className="barlist-value" role="cell">
            {d.count}
          </span>
        </div>
      ))}
    </div>
  );
}

function Stat({ label, value, hint, tone }) {
  return (
    <div className={`stat ${tone ? `stat-${tone}` : ""}`}>
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
      {hint && <small>{hint}</small>}
    </div>
  );
}

export default function CourtAdmin({ navigate }) {
  const [tab, setTab] = useState("dashboard");
  const [dash, setDash] = useState(null);
  const [cases, setCases] = useState(null);
  const [types, setTypes] = useState([]);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    setError(null);
    try {
      const [d, c, t] = await Promise.all([get("/court/dashboard"), get("/court/cases"), get("/readiness/case-types")]);
      setDash(d);
      setCases(c);
      setTypes(t.case_types);
    } catch (e) {
      setError(e);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function seed() {
    setBusy(true);
    await post("/court/samples").catch(setError);
    await load();
    setBusy(false);
  }

  async function clearSamples() {
    if (!window.confirm("Delete all sample cases? Your own cases are kept.")) return;
    setBusy(true);
    await del("/court/samples").catch(setError);
    await load();
    setBusy(false);
  }

  if (!dash) return error ? <ErrorBox error={error} onRetry={load} /> : <Spinner label="Loading dashboard…" />;
  const t = dash.totals;

  return (
    <div>
      <PageHeader
        icon={BarChart3}
        title="Court administration"
        subtitle="Backlog by stage and age, hearings at risk of adjournment, and the commonest filing gaps — every case re-scored by the readiness engine."
        actions={
          <div className="row gap">
            <button className="btn btn-ghost btn-sm" onClick={load}>
              <RefreshCw size={15} /> Refresh
            </button>
            {t.sample_cases === 0 ? (
              <button className="btn btn-ghost btn-sm" onClick={seed} disabled={busy}>
                <Database size={15} /> Load sample data
              </button>
            ) : (
              <button className="btn btn-ghost btn-sm" onClick={clearSamples} disabled={busy}>
                <Trash2 size={15} /> Remove sample data
              </button>
            )}
          </div>
        }
      />
      {t.sample_cases > 0 && (
        <Callout tone="info">
          {t.sample_cases} of {t.cases} cases are <strong>synthetic sample data</strong> for demonstration (marked “Sample”). Add real matters from Case readiness or the registry.
        </Callout>
      )}
      <ErrorBox error={error} />
      <Tabs
        value={tab}
        onChange={setTab}
        tabs={[
          { id: "dashboard", label: "Dashboard", icon: BarChart3 },
          { id: "registry", label: "Case registry", count: cases?.length, icon: Database },
        ]}
      />

      {tab === "dashboard" &&
        (t.cases === 0 ? (
          <Empty icon={Database} title="No cases yet">
            Load sample data to explore the dashboard, or save a matter from Case readiness.
          </Empty>
        ) : (
          <div className="result-stack">
            <div className="stat-row">
              <Stat label="Pending cases" value={t.pending} hint={`${t.disposed} disposed`} />
              <Stat label="Hearings in next 30 days" value={t.hearings_next_30} />
              <Stat label="High-risk hearings" value={t.high_risk_next_30} hint="≥ 60% adjournment risk" tone={t.high_risk_next_30 ? "danger" : undefined} />
              <Stat label="Expected adjournments" value={t.expected_adjournments_next_30} hint="next 30 days (sum of risks)" />
              <Stat label="Average readiness" value={t.avg_readiness !== null ? `${t.avg_readiness}%` : "—"} />
            </div>
            {dash.recommendations.length > 0 && (
              <Card title="Recommended actions" icon={Lightbulb}>
                <ul className="list">
                  {dash.recommendations.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </Card>
            )}
            <div className="two-col">
              <Card title="Cases by stage">
                <BarList data={dash.by_stage} />
              </Card>
              <Card title="Pending cases by age">
                <BarList data={dash.by_age} />
              </Card>
            </div>
            <div className="two-col">
              <Card title="Adjournment risk (pending cases)">
                <BarList
                  data={dash.risk_distribution.map((d, i) => ({ ...d, tone: ["good", "warning", "critical"][i] }))}
                />
                <p className="muted tiny">Risk tiers are also named in each label; colour is never the only cue.</p>
              </Card>
              <Card title="Commonest missing critical documents">
                {dash.top_missing_documents.length ? <BarList data={dash.top_missing_documents} /> : <p className="muted">No critical gaps.</p>}
              </Card>
            </div>
            <Card title="Pending cases by type">
              <BarList data={dash.by_type} />
            </Card>
            <Card title="Hearings in the next 30 days, highest risk first">
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Matter</th>
                      <th>Court</th>
                      <th>Hearing</th>
                      <th>Readiness</th>
                      <th>Adjournment risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dash.upcoming_high_risk.map((c) => (
                      <tr key={c.id}>
                        <td>
                          <strong>{c.title}</strong>
                          <div className="muted small">
                            {c.case_number} {c.is_sample && <Badge>Sample</Badge>}
                          </div>
                        </td>
                        <td className="small">{c.court}</td>
                        <td className="small">
                          {c.next_hearing} <span className="muted">({c.days_to_hearing === 0 ? "today" : `in ${c.days_to_hearing}d`})</span>
                        </td>
                        <td>{Math.round(c.readiness_score)}%</td>
                        <td>
                          <RiskBadge value={c.adjournment_risk} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        ))}

      {tab === "registry" && <Registry cases={cases || []} types={types} reload={load} navigate={navigate} />}
    </div>
  );
}

function Registry({ cases, types, reload }) {
  const [filter, setFilter] = useState("");
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ title: "", case_number: "", case_type: "cheque_bounce", court: "", stage: "Filing", filing_date: "", next_hearing: "", prior_adjournments: 0 });
  const [error, setError] = useState(null);
  const label = Object.fromEntries(types.map((t) => [t.id, t.label]));
  const shown = useMemo(() => {
    const f = filter.toLowerCase();
    return cases.filter((c) => !f || `${c.title} ${c.case_number} ${c.court} ${label[c.case_type]}`.toLowerCase().includes(f));
  }, [cases, filter, label]);

  async function add() {
    setError(null);
    try {
      await post("/court/cases", { ...form, filing_date: form.filing_date || null, next_hearing: form.next_hearing || null, prior_adjournments: Number(form.prior_adjournments) || 0 });
      setAdding(false);
      setForm({ ...form, title: "", case_number: "" });
      reload();
    } catch (e) {
      setError(e);
    }
  }

  async function update(id, changes) {
    try {
      await patch(`/court/cases/${id}`, changes);
      reload();
    } catch (e) {
      setError(e);
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this case?")) return;
    await del(`/court/cases/${id}`).catch(setError);
    reload();
  }

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  return (
    <Card
      actions={
        <button className="btn btn-primary btn-sm" onClick={() => setAdding(!adding)}>
          <Plus size={15} /> Add case
        </button>
      }
      title="Registry"
    >
      <ErrorBox error={error} />
      {adding && (
        <div className="add-case">
          <div className="grid-3">
            <Field label="Title" required>
              <input value={form.title} onChange={set("title")} placeholder="e.g. Rao v. Sen" />
            </Field>
            <Field label="Case number">
              <input value={form.case_number} onChange={set("case_number")} />
            </Field>
            <Field label="Case type">
              <select value={form.case_type} onChange={set("case_type")}>
                {types.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Court">
              <input value={form.court} onChange={set("court")} />
            </Field>
            <Field label="Stage">
              <select value={form.stage} onChange={set("stage")}>
                {STAGES.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Field>
            <Field label="Earlier adjournments">
              <input type="number" min="0" value={form.prior_adjournments} onChange={set("prior_adjournments")} />
            </Field>
            <Field label="Filing date">
              <input type="date" value={form.filing_date} onChange={set("filing_date")} />
            </Field>
            <Field label="Next hearing">
              <input type="date" value={form.next_hearing} onChange={set("next_hearing")} />
            </Field>
          </div>
          <p className="muted small">Documents can be ticked later in Case readiness; a new case starts with an empty checklist.</p>
          <button className="btn btn-primary" onClick={add} disabled={form.title.trim().length < 2}>
            Save case
          </button>
        </div>
      )}
      <input className="toc-filter" value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="Filter cases…" />
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Matter</th>
              <th>Type</th>
              <th>Stage</th>
              <th>Next hearing</th>
              <th>Readiness</th>
              <th>Risk</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {shown.map((c) => (
              <tr key={c.id}>
                <td>
                  <strong>{c.title}</strong>
                  <div className="muted small">
                    {c.case_number} {c.is_sample && <Badge>Sample</Badge>}
                  </div>
                </td>
                <td className="small">{label[c.case_type] || c.case_type}</td>
                <td>
                  <select className="inline-select" value={c.stage} onChange={(e) => update(c.id, { stage: e.target.value })} aria-label="Stage">
                    {STAGES.map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </td>
                <td>
                  <input className="inline-select" type="date" value={c.next_hearing || ""} onChange={(e) => update(c.id, { next_hearing: e.target.value })} aria-label="Next hearing" />
                </td>
                <td>{c.readiness_score !== null ? `${Math.round(c.readiness_score)}%` : "—"}</td>
                <td>
                  <RiskBadge value={c.adjournment_risk} />
                </td>
                <td>
                  <button className="icon-btn" onClick={() => remove(c.id)} aria-label="Delete case">
                    <Trash2 size={15} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
