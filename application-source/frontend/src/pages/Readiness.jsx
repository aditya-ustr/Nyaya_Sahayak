import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CalendarClock, CheckCircle2, CircleDashed, ClipboardCheck, FileSearch, Save, Sparkles, XCircle } from "lucide-react";
import { get, post } from "../api.js";
import FileDrop from "../components/FileDrop.jsx";
import { SourceItem } from "../components/Sources.jsx";
import { Badge, Callout, Card, ErrorBox, Field, PageHeader, PrivacyNotice, ScoreRing, Spinner } from "../components/ui.jsx";
import { useSettings } from "../lib/store.jsx";

const RISK_TONE = { low: "ok", medium: "warn", high: "danger" };

export default function Readiness({ query, navigate }) {
  const { language } = useSettings();
  const [config, setConfig] = useState(null);
  const [typeId, setTypeId] = useState(query.get("type") || "cheque_bounce");
  const [present, setPresent] = useState([]);
  const [na, setNa] = useState([]);
  const [done, setDone] = useState([]);
  const [dates, setDates] = useState({});
  const [prior, setPrior] = useState(0);
  const [nextHearing, setNextHearing] = useState("");
  const [result, setResult] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [review, setReview] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(null);

  useEffect(() => {
    get("/readiness/case-types").then(setConfig).catch(setError);
  }, []);

  const type = useMemo(() => config?.case_types.find((c) => c.id === typeId), [config, typeId]);

  useEffect(() => {
    setPresent([]);
    setNa([]);
    setDates({});
    setReview(null);
  }, [typeId]);

  // Re-assess on every change: the rules engine is deterministic and instant.
  useEffect(() => {
    if (!type) return;
    const t = setTimeout(() => {
      post("/readiness/assess", {
        case_type: typeId,
        documents_present: present,
        not_applicable: na,
        procedural_done: done,
        dates,
        prior_adjournments: Number(prior) || 0,
        next_hearing: nextHearing || null,
        filing_date: dates.filing_date || null,
      })
        .then(setResult)
        .catch(setError);
    }, 150);
    return () => clearTimeout(t);
  }, [type, typeId, present, na, done, dates, prior, nextHearing]);

  const toggle = (list, setList, id) => setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);

  async function runReview() {
    setBusy("review");
    setError(null);
    try {
      const r = await post("/readiness/review", { case_type: typeId, documents: documents.map((d) => ({ name: d.name, text: d.text })), language });
      setReview(r);
      const detected = r.review.detected_documents.map((d) => d.checklist_id);
      setPresent((p) => [...new Set([...p, ...detected])]);
    } catch (e) {
      setError(e);
    } finally {
      setBusy("");
    }
  }

  async function saveCase() {
    setBusy("save");
    try {
      const title = window.prompt("Name this matter for the court registry (no ID numbers):", `${type.label.split(" (")[0]} matter`);
      if (!title) return;
      const created = await post("/court/cases", {
        title,
        case_type: typeId,
        documents_present: present,
        not_applicable: na,
        procedural_done: done,
        dates,
        prior_adjournments: Number(prior) || 0,
        next_hearing: nextHearing || null,
        filing_date: dates.filing_date || null,
      });
      setSaved(created);
    } catch (e) {
      setError(e);
    } finally {
      setBusy("");
    }
  }

  if (!config) return error ? <ErrorBox error={error} /> : <Spinner label="Loading checklists…" />;

  const risk = result?.adjournment_risk;
  return (
    <div>
      <PageHeader icon={ClipboardCheck} title="Case readiness & adjournment prevention" subtitle="Check a filing against the checklist for its case type before the hearing: readiness score, missing-document alerts, time-limit checks and adjournment risk." />
      <Card>
        <div className="row wrap gap end">
          <Field label="Case type">
            <select value={typeId} onChange={(e) => setTypeId(e.target.value)}>
              {config.case_types.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Earlier adjournments">
            <input type="number" min="0" max="50" value={prior} onChange={(e) => setPrior(e.target.value)} style={{ width: 90 }} />
          </Field>
          <Field label="Next hearing">
            <input type="date" value={nextHearing} onChange={(e) => setNextHearing(e.target.value)} />
          </Field>
        </div>
        {type && (
          <p className="muted small">
            <strong>Forum:</strong> {type.forum}
          </p>
        )}
        {type?.law_refs?.length > 0 && (
          <div className="sources-grid">
            {type.law_refs.map((s) => (
              <SourceItem key={s.id} source={s} compact />
            ))}
          </div>
        )}
      </Card>
      <ErrorBox error={error} />

      <div className="readiness-layout">
        <div className="result-stack">
          <Card title="Documents" icon={FileSearch}>
            <ul className="checklist">
              {type?.documents.map((d) => {
                const isNa = na.includes(d.id);
                return (
                  <li key={d.id} className={isNa ? "na" : ""}>
                    <label className="check">
                      <input type="checkbox" checked={present.includes(d.id)} disabled={isNa} onChange={() => toggle(present, setPresent, d.id)} />
                      <span>
                        {d.label} {d.critical && <Badge tone="danger">critical</Badge>} {d.conditional && <Badge>if applicable</Badge>}
                      </span>
                    </label>
                    <button className="link small" onClick={() => toggle(na, setNa, d.id)}>
                      {isNa ? "applicable" : "not applicable"}
                    </button>
                  </li>
                );
              })}
            </ul>
          </Card>
          <Card title="Procedural steps" icon={CheckCircle2}>
            <ul className="checklist">
              {config.procedural_checks.map((c) => (
                <li key={c.id}>
                  <label className="check">
                    <input type="checkbox" checked={done.includes(c.id)} onChange={() => toggle(done, setDone, c.id)} />
                    <span>{c.label}</span>
                  </label>
                </li>
              ))}
            </ul>
          </Card>
          {type?.date_fields?.length > 0 && (
            <Card title="Dates (for limitation checks)" icon={CalendarClock}>
              <div className="grid-2">
                {type.date_fields.map((f) => (
                  <Field key={f.id} label={f.label}>
                    <input type="date" value={dates[f.id] || ""} onChange={(e) => setDates({ ...dates, [f.id]: e.target.value })} />
                  </Field>
                ))}
              </div>
            </Card>
          )}
          <Card title="AI scrutiny of uploaded documents" icon={Sparkles}>
            <p className="muted small">Upload the filing; the AI ticks the checklist items it can see and lists defects that commonly cause returns or adjournments.</p>
            <FileDrop documents={documents} onChange={setDocuments} />
            <button className="btn btn-primary" onClick={runReview} disabled={!documents.length || busy === "review"}>
              {busy === "review" ? <Spinner label="Scrutinising…" /> : "Scrutinise documents"}
            </button>
            <PrivacyNotice notice={review?.privacy_notice} />
            {review && (
              <div className="review">
                <p>{review.review.summary}</p>
                {review.review.issues.map((issue, i) => (
                  <div key={i} className={`issue issue-${issue.severity}`}>
                    {issue.severity === "critical" ? <XCircle size={16} /> : issue.severity === "warning" ? <AlertTriangle size={16} /> : <CircleDashed size={16} />}
                    <div>
                      <strong>{issue.issue}</strong>
                      <div className="small">Fix: {issue.fix}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        <aside className="readiness-score">
          {result && (
            <Card>
              <div className="score-head">
                <ScoreRing value={result.score} label="readiness" size={128} />
                <div>
                  <h2 className="big">{result.grade}</h2>
                  <p className="muted small">
                    Documents {result.document_score}% · Procedure {result.procedural_score}%
                  </p>
                </div>
              </div>
              <div className={`risk risk-${risk.level}`}>
                <span>Adjournment risk</span>
                <strong>{Math.round(risk.probability * 100)}%</strong>
                <Badge tone={RISK_TONE[risk.level]}>
                  {risk.level === "high" ? <AlertTriangle size={12} /> : <CheckCircle2 size={12} />} {risk.level}
                </Badge>
              </div>
              {risk.factors.length > 0 && (
                <div>
                  <h3 className="small-heading">What drives the risk</h3>
                  <ul className="factors">
                    {risk.factors.map((f, i) => (
                      <li key={i}>
                        <span>{f.label}</span>
                        <span className="factor-bar" style={{ width: `${Math.min(100, f.weight * 40)}%` }} title={`+${f.weight} log-odds`} />
                      </li>
                    ))}
                  </ul>
                  <p className="muted tiny">{risk.model}</p>
                </div>
              )}
              {result.missing_critical.length > 0 && (
                <Callout tone="danger">
                  <strong>Missing critical documents</strong>
                  <ul className="list">
                    {result.missing_critical.map((d) => (
                      <li key={d.id}>{d.label}</li>
                    ))}
                  </ul>
                </Callout>
              )}
              {result.date_checks.length > 0 && (
                <div>
                  <h3 className="small-heading">Time limits</h3>
                  {result.date_checks.map((c) => (
                    <div key={c.id} className={`date-check dc-${c.status}`}>
                      {c.status === "pass" ? <CheckCircle2 size={15} /> : c.status === "fail" ? <XCircle size={15} /> : <CircleDashed size={15} />}
                      <div>
                        <div className="small">{c.label}</div>
                        <div className="muted tiny">{c.message}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {result.actions.length > 0 && (
                <div>
                  <h3 className="small-heading">Next actions</h3>
                  <ol className="list small">
                    {result.actions.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ol>
                </div>
              )}
              <button className="btn btn-ghost btn-block" onClick={saveCase} disabled={busy === "save"}>
                <Save size={15} /> Save to court registry
              </button>
              {saved && (
                <p className="small">
                  Saved as #{saved.id}.{" "}
                  <button className="link" onClick={() => navigate("/court")}>
                    Open dashboard
                  </button>
                </p>
              )}
            </Card>
          )}
        </aside>
      </div>
    </div>
  );
}
