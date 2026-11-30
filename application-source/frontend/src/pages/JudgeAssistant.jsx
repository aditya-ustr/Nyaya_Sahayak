import { useState } from "react";
import { AlertTriangle, CalendarClock, ClipboardList, FileStack, Gavel, GitCompare, Network, Route, Scale, Users } from "lucide-react";
import { post } from "../api.js";
import FileDrop from "../components/FileDrop.jsx";
import Markdown from "../components/Markdown.jsx";
import Sources, { GroundedList } from "../components/Sources.jsx";
import { Badge, Callout, Card, Confidence, Disclaimer, ErrorBox, Field, List, PageHeader, PrivacyNotice, Spinner, Tabs } from "../components/ui.jsx";
import { useSettings } from "../lib/store.jsx";

const SAMPLE = [
  {
    name: "Complaint (s.138 NI Act)",
    method: "sample",
    text: "IN THE COURT OF JUDICIAL MAGISTRATE FIRST CLASS, PUNE. Complaint Case No. 1452/2026. A. Rao v. B. Sen. The complainant states that on 10/01/2026 he advanced a friendly loan of Rs. 5,00,000 to the accused in cash. Towards repayment, the accused issued cheque no. 456789 dated 01/08/2026 drawn on his savings account. The cheque was presented and returned unpaid on 05/08/2026 with the memo 'funds insufficient'. The complainant sent a demand notice on 20/08/2026 by registered post, which was served on 25/08/2026. The accused failed to pay within 15 days. The complaint is filed on 30/09/2026. The complainant relies on a diary entry dated 10/01/2026 and the testimony of his brother who was present when the cash was handed over.",
  },
  {
    name: "Reply of the accused",
    method: "sample",
    text: "The accused denies receiving any loan. The cheque in question was a blank signed security cheque handed over in March 2025 in connection with a proposed business partnership that never materialised. The complainant's income-tax return for the assessment year 2026-27 does not reflect any cash in hand of Rs. 5,00,000. The demand notice was actually received on 02/09/2026 and not on 25/08/2026; the postal tracking report will show this. The accused further states that the complainant's brother was not present on 10/01/2026 as he was travelling abroad.",
  },
  {
    name: "Postal tracking report",
    method: "sample",
    text: "India Post tracking — Registered letter booked 20/08/2026 at Pune GPO. Arrived at delivery office 22/08/2026. Delivery attempted 23/08/2026 — addressee absent, intimation left. Item delivered 02/09/2026, signed by addressee.",
  },
];

const STRENGTH = { strong: "ok", moderate: "info", weak: "warn", disputed: "danger" };

export default function JudgeAssistant() {
  const { language } = useSettings();
  const [documents, setDocuments] = useState([]);
  const [pasteName, setPasteName] = useState("");
  const [pasteText, setPasteText] = useState("");
  const [focus, setFocus] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("summary");

  async function run() {
    setBusy(true);
    setError(null);
    try {
      const r = await post("/judge/brief", { documents: documents.map((d) => ({ name: d.name, text: d.text })), focus, language });
      setResult(r);
      setTab("summary");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const addPasted = () => {
    if (!pasteText.trim()) return;
    setDocuments([...documents, { name: pasteName.trim() || `Document ${documents.length + 1}`, text: pasteText, method: "pasted" }]);
    setPasteName("");
    setPasteText("");
  };

  const b = result?.brief;
  const rec = b?.recommendation;
  return (
    <div>
      <PageHeader icon={Gavel} title="Judge assistant" subtitle="Upload the case file. Get a neutral bench brief: summary, issues, timeline, evidence map, contradictions, applicable law and an explainable recommendation." />
      <Callout tone="info" icon={Scale}>
        <strong>The judge decides.</strong> Recommendations are advisory, show their reasoning path and confidence, and link every legal reference to its source.
      </Callout>
      <div className="two-col">
        <Card title="Case documents" icon={FileStack}>
          <FileDrop documents={documents} onChange={setDocuments} max={8} />
          <details className="paste">
            <summary>Or paste text</summary>
            <Field label="Document name">
              <input value={pasteName} onChange={(e) => setPasteName(e.target.value)} placeholder="e.g. Written statement" />
            </Field>
            <Field label="Text">
              <textarea rows={5} value={pasteText} onChange={(e) => setPasteText(e.target.value)} />
            </Field>
            <button className="btn btn-ghost btn-sm" onClick={addPasted} disabled={!pasteText.trim()}>
              Add document
            </button>
          </details>
          {documents.length === 0 && (
            <button className="btn btn-ghost btn-sm" onClick={() => setDocuments(SAMPLE)}>
              Load sample case file (cheque bounce)
            </button>
          )}
        </Card>
        <Card title="Focus (optional)" icon={ClipboardList}>
          <Field label="What should the brief concentrate on?">
            <textarea rows={4} value={focus} onChange={(e) => setFocus(e.target.value)} placeholder="e.g. Whether the complaint is within limitation; whether the presumption under s.139 is rebutted" />
          </Field>
          <button className="btn btn-primary btn-block" onClick={run} disabled={busy || documents.length === 0}>
            {busy ? <Spinner label="Analysing the record (≈20–40s)…" /> : "Prepare bench brief"}
          </button>
          <p className="muted small">Dates, section numbers and amounts are extracted deterministically before the AI reads the documents.</p>
        </Card>
      </div>
      <ErrorBox error={error} onRetry={run} />
      <PrivacyNotice notice={result?.privacy_notice} />

      {b && (
        <>
          <Tabs
            value={tab}
            onChange={setTab}
            tabs={[
              { id: "summary", label: "Summary & issues", icon: ClipboardList },
              { id: "timeline", label: "Timeline", count: b.timeline.length, icon: CalendarClock },
              { id: "evidence", label: "Evidence map", count: b.evidence_map.length, icon: Network },
              { id: "contradictions", label: "Contradictions", count: b.contradictions.length, icon: GitCompare },
              { id: "law", label: "Law & precedents", icon: Scale },
              { id: "recommendation", label: "Recommendation", icon: Route },
              { id: "entities", label: "Extracted entities", icon: FileStack },
            ]}
          />
          {tab === "summary" && (
            <div className="result-stack">
              <Card title="Case summary">
                <Markdown sources={result.sources}>{b.case_summary}</Markdown>
              </Card>
              <div className="two-col">
                <Card title="Parties" icon={Users}>
                  <ul className="list">
                    {b.parties.map((p, i) => (
                      <li key={i}>
                        <strong>{p.name}</strong> — {p.role}
                      </li>
                    ))}
                  </ul>
                </Card>
                <Card title="Issues for determination">
                  <List items={b.issues_for_determination.map((x, i) => <Markdown key={i} sources={result.sources}>{x}</Markdown>)} ordered />
                </Card>
              </div>
              <div className="two-col">
                <Card title="Petitioner / complainant">
                  <List items={b.petitioner_arguments} sources={result.sources} />
                </Card>
                <Card title="Respondent / accused">
                  <List items={b.respondent_arguments} sources={result.sources} />
                </Card>
              </div>
              {b.gaps_and_missing_evidence?.length > 0 && (
                <Callout tone="warn" icon={AlertTriangle}>
                  <strong>Gaps and missing evidence</strong>
                  <List items={b.gaps_and_missing_evidence} sources={result.sources} />
                </Callout>
              )}
            </div>
          )}
          {tab === "timeline" && (
            <Card>
              <ol className="timeline">
                {b.timeline.map((e, i) => (
                  <li key={i}>
                    <span className="timeline-date">{e.date || "Undated"}</span>
                    <div>
                      <p>{e.event}</p>
                      <span className="muted small">Source: {e.source_document}</span>
                    </div>
                  </li>
                ))}
              </ol>
            </Card>
          )}
          {tab === "evidence" && (
            <Card>
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Evidence</th>
                      <th>Supports</th>
                      <th>Offered by</th>
                      <th>Source</th>
                      <th>Strength</th>
                    </tr>
                  </thead>
                  <tbody>
                    {b.evidence_map.map((e, i) => (
                      <tr key={i}>
                        <td>{e.evidence}</td>
                        <td className="small">{e.supports_fact}</td>
                        <td className="small">{e.offered_by}</td>
                        <td className="small muted">{e.source_document}</td>
                        <td>
                          <Badge tone={STRENGTH[e.strength]}>{e.strength}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
          {tab === "contradictions" && (
            <div className="result-stack">
              {b.contradictions.length === 0 && <Card>No contradictions detected between the documents.</Card>}
              {b.contradictions.map((c, i) => (
                <Card key={i} className="contradiction">
                  <div className="contra-grid">
                    <div>
                      <div className="eyebrow">{c.source_a}</div>
                      <p>“{c.statement_a}”</p>
                    </div>
                    <GitCompare size={20} className="muted" />
                    <div>
                      <div className="eyebrow">{c.source_b}</div>
                      <p>“{c.statement_b}”</p>
                    </div>
                  </div>
                  <p className="small">
                    <strong>Why it matters:</strong> {c.significance}
                  </p>
                </Card>
              ))}
            </div>
          )}
          {tab === "law" && (
            <div className="two-col">
              <Card title="Applicable law" icon={Scale}>
                <GroundedList items={b.applicable_law} />
              </Card>
              <Card title="Precedents" icon={Gavel}>
                <GroundedList items={b.precedents} />
              </Card>
            </div>
          )}
          {tab === "recommendation" && rec && (
            <div className="result-stack">
              <Card title="Reasoning path" icon={Route}>
                <ol className="reasoning">
                  {b.reasoning_path.map((step, i) => (
                    <li key={i}>
                      <Markdown sources={result.sources}>{step}</Markdown>
                    </li>
                  ))}
                </ol>
              </Card>
              <Card title="Suggested outcome (advisory)" icon={Gavel}>
                <div className="row between wrap gap">
                  <Markdown sources={result.sources}>{rec.suggested_outcome}</Markdown>
                  <Confidence value={rec.confidence} />
                </div>
                <p className="small muted">{rec.confidence_rationale}</p>
                <h3 className="small-heading">Alternatives the court may consider</h3>
                <List items={rec.alternatives} sources={result.sources} />
              </Card>
            </div>
          )}
          {tab === "entities" && (
            <div className="result-stack">
              {result.entities.map((e) => (
                <Card key={e.name} title={e.name}>
                  <div className="entity-grid">
                    <div>
                      <h3 className="small-heading">Dates</h3>
                      <List items={e.dates.map((d) => `${d.date} — “${d.raw}”`)} />
                    </div>
                    <div>
                      <h3 className="small-heading">Sections cited</h3>
                      <List items={e.citations.map((c) => `${c.act_short} ${c.section}${c.title ? ` — ${c.title}` : ""}`)} />
                    </div>
                    <div>
                      <h3 className="small-heading">Amounts</h3>
                      <List items={e.amounts.map((a) => `₹${a.value.toLocaleString("en-IN")} — “${a.raw}”`)} />
                    </div>
                    <div>
                      <h3 className="small-heading">Case / FIR numbers, courts</h3>
                      <List items={[...e.case_numbers, ...e.fir_numbers.map((f) => `FIR ${f}`), ...e.courts, ...e.police_stations.map((p) => `PS ${p}`)]} />
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )}
          <Sources sources={result.sources} title="Sources consulted" compact />
          <Disclaimer judge />
        </>
      )}
    </div>
  );
}
