import { useEffect, useState } from "react";
import { Database, ExternalLink, Info, ShieldCheck } from "lucide-react";
import { get } from "../api.js";
import { Badge, Card, PageHeader } from "../components/ui.jsx";

const PRINCIPLES = [
  ["Grounded answers", "Every module retrieves the relevant sections and judgments first (keyword + semantic search + exact citation lookup) and the model must cite them as [n]. References the model invents are dropped before they reach you."],
  ["Deterministic extraction first", "Dates, section numbers, amounts, FIR and case numbers are pulled from documents by rules before any AI reads them, so they can be checked against the source."],
  ["Explainable scores", "Readiness and adjournment risk come from a transparent rules engine; every factor and its weight is shown. AI recommendations carry a confidence indicator and a reasoning path."],
  ["Human in the loop", "The AI recommends; the judge decides. The Judge assistant and Courtroom simulation are decision support, never decisions."],
  ["Isolated agents", "In the courtroom simulation each advocate agent sees only the public record and its own client's brief; the evaluator runs separately after the hearing."],
  ["Privacy by default", "Aadhaar, PAN, passport, driving-licence, card and patient-record numbers are redacted from everything you type or upload before it is processed or stored. Chats stay in your browser."],
  ["Current law", "Answers use the BNS, BNSS and BSA (in force from 1 July 2024) and show the old IPC / CrPC / Evidence Act section where useful. Repealed and overruled authorities are labelled."],
];

export default function About() {
  const [meta, setMeta] = useState(null);
  const [health, setHealth] = useState(null);
  useEffect(() => {
    get("/meta").then(setMeta).catch(() => {});
    get("/health").then(setHealth).catch(() => {});
  }, []);
  return (
    <div>
      <PageHeader icon={Info} title="Sources & responsible AI" subtitle="Where Nyay Sahayak's legal data comes from, and how the AI is kept honest." />
      {health && (
        <div className="badge-row">
          <Badge tone={health.llm_configured ? "ok" : "warn"}>AI model {health.llm_configured ? "connected" : "not configured"}</Badge>
          <Badge tone={health.semantic_search ? "ok" : "warn"}>Semantic search {health.semantic_search ? "on" : `off (${health.semantic_status})`}</Badge>
          <Badge tone="info">
            {health.corpus.sections.toLocaleString()} sections · {health.corpus.cases} judgments · {health.corpus.procedures} guides
          </Badge>
        </div>
      )}
      <Card title="Data sources" icon={Database}>
        <table className="table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Used for</th>
            </tr>
          </thead>
          <tbody>
            {(meta?.data_sources || []).map((s) => (
              <tr key={s.name}>
                <td>
                  {s.url ? (
                    <a href={s.url} target="_blank" rel="noreferrer">
                      {s.name} <ExternalLink size={12} />
                    </a>
                  ) : (
                    s.name
                  )}
                </td>
                <td className="small">{s.use}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted small">
          Statutory text is Government of India material, in the public domain in India under Section 52(1)(q) of the Copyright Act, 1957. Statutes change: always verify
          against the current text on <a href="https://www.indiacode.gov.in/" target="_blank" rel="noreferrer">India Code</a>. Judgment summaries are editorial; read the
          full judgment before relying on it. Court case status: <a href="https://services.ecourts.gov.in/" target="_blank" rel="noreferrer">eCourts services</a>; national
          pendency statistics: <a href="https://njdg.ecourts.gov.in/" target="_blank" rel="noreferrer">NJDG</a>.
        </p>
      </Card>
      <Card title="Responsible-AI principles" icon={ShieldCheck}>
        <dl className="principles">
          {PRINCIPLES.map(([title, body]) => (
            <div key={title}>
              <dt>{title}</dt>
              <dd>{body}</dd>
            </div>
          ))}
        </dl>
      </Card>
      <Card title="Not legal advice">
        <p>
          Nyay Sahayak provides general legal information. The practice of law in India is reserved to advocates enrolled under the Advocates Act, 1961. For your matter,
          consult an advocate. Free legal aid is available to women, children, SC/ST members, persons with disabilities, industrial workmen, people in custody and others
          through NALSA / your District Legal Services Authority — call <a href="tel:15100">15100</a>.
        </p>
      </Card>
    </div>
  );
}
