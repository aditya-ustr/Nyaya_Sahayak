import { useState } from "react";
import { AlertTriangle, HelpCircle, Landmark, ListChecks, MessagesSquare, Scale, Shield, Swords } from "lucide-react";
import { post } from "../api.js";
import { useDocViewer } from "../components/DocViewer.jsx";
import Markdown from "../components/Markdown.jsx";
import Sources, { GroundedList } from "../components/Sources.jsx";
import { Card, Disclaimer, ErrorBox, Field, List, PageHeader, PrivacyNotice, Spinner } from "../components/ui.jsx";
import { usePersisted, useSettings } from "../lib/store.jsx";

const SIDES = ["petitioner", "respondent", "complainant", "accused", "plaintiff", "defendant", "appellant"];
const EXAMPLE = {
  case_summary:
    "Client is accused under BNS 85 (cruelty) on a complaint by his wife. FIR lodged two years after the couple separated. No medical records are attached. Client has emails showing the wife left the matrimonial home voluntarily and later demanded a lump-sum settlement.",
  side: "accused",
  court: "Court of Session, Pune",
  stage: "Anticipatory bail hearing",
  relief: "Anticipatory bail under BNSS 482",
};

export default function HearingPrep({ navigate }) {
  const { language } = useSettings();
  const [form, setForm] = usePersisted("hearing.form", { case_summary: "", side: "petitioner", court: "", stage: "", relief: "" });
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const { open } = useDocViewer();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setResult(await post("/copilot/hearing-prep", { ...form, language }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const p = result?.prep;
  return (
    <div>
      <PageHeader
        icon={Landmark}
        title="Hearing preparation co-pilot"
        subtitle="Case theory, arguments with authorities, counter-arguments, questions from the bench and an evidence checklist."
        actions={
          <button className="btn btn-ghost btn-sm" onClick={() => navigate("/courtroom")}>
            <Swords size={15} /> Rehearse in courtroom simulation
          </button>
        }
      />
      <Card>
        <Field label="Case summary" required>
          <textarea rows={5} value={form.case_summary} onChange={set("case_summary")} placeholder="Facts, allegations, documents you have, what the other side says…" />
        </Field>
        <div className="grid-3">
          <Field label="We act for">
            <select value={form.side} onChange={set("side")}>
              {SIDES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Court">
            <input value={form.court} onChange={set("court")} placeholder="e.g. Sessions Court, Pune" />
          </Field>
          <Field label="Stage">
            <input value={form.stage} onChange={set("stage")} placeholder="e.g. Bail hearing, final arguments" />
          </Field>
        </div>
        <Field label="Relief sought / opposed">
          <input value={form.relief} onChange={set("relief")} />
        </Field>
        <div className="row gap">
          {!form.case_summary && (
            <button className="btn btn-ghost btn-sm" onClick={() => setForm(EXAMPLE)}>
              Load example
            </button>
          )}
          <div className="grow" />
          <button className="btn btn-primary" onClick={run} disabled={busy || form.case_summary.trim().length < 20}>
            {busy ? <Spinner label="Preparing brief (≈30s)…" /> : "Prepare for hearing"}
          </button>
        </div>
      </Card>
      <ErrorBox error={error} onRetry={run} />
      <PrivacyNotice notice={result?.privacy_notice} />

      {p && (
        <div className="result-stack">
          <Card title="Case theory" icon={Shield}>
            <Markdown sources={result.sources}>{p.case_theory}</Markdown>
            <h3 className="small-heading">Key issues</h3>
            <List items={p.key_issues} ordered sources={result.sources} />
          </Card>
          <Card title="Arguments" icon={Scale}>
            <ol className="steps">
              {p.arguments.map((a, i) => (
                <li key={i}>
                  <Markdown sources={result.sources}>{a.point}</Markdown>
                  {a.evidence && (
                    <p className="small">
                      <strong>Evidence:</strong> {a.evidence}
                    </p>
                  )}
                  {a.support_sources?.length > 0 && (
                    <div className="chip-row">
                      {a.support_sources.map((s) => (
                        <button key={s.id} className="chip" onClick={() => open(s.id)}>
                          {s.kind === "case" ? s.title : s.label}
                        </button>
                      ))}
                    </div>
                  )}
                </li>
              ))}
            </ol>
          </Card>
          <div className="two-col">
            <Card title="Counter-arguments & rebuttals" icon={MessagesSquare}>
              {p.counter_arguments.map((c, i) => (
                <div key={i} className="qa">
                  <p className="q">
                    <strong>They may say:</strong> {c.opponent_point}
                  </p>
                  <p className="a">
                    <strong>Rebuttal:</strong> {c.rebuttal}
                  </p>
                </div>
              ))}
            </Card>
            <Card title="Likely questions from the bench" icon={HelpCircle}>
              {p.bench_questions.map((q, i) => (
                <div key={i} className="qa">
                  <p className="q">
                    <strong>Q:</strong> {q.question}
                  </p>
                  <p className="a">
                    <strong>Suggested answer:</strong> {q.suggested_answer}
                  </p>
                </div>
              ))}
            </Card>
          </div>
          <Card title="Evidence checklist" icon={ListChecks}>
            <table className="table">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Purpose</th>
                  <th>Status / action</th>
                </tr>
              </thead>
              <tbody>
                {p.evidence_checklist.map((e, i) => (
                  <tr key={i}>
                    <td>{e.item}</td>
                    <td className="small">{e.purpose}</td>
                    <td className="small">{e.status_hint}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <div className="two-col">
            <Card title="Authorities to cite" icon={Scale}>
              <GroundedList items={p.authorities} />
            </Card>
            <Card title="Risks" icon={AlertTriangle}>
              <List items={p.risks} sources={result.sources} />
            </Card>
          </div>
          <Card title="Outline of oral submissions">
            <Markdown sources={result.sources}>{p.oral_submission_outline}</Markdown>
          </Card>
          <Sources sources={result.sources} />
          <Disclaimer />
        </div>
      )}
    </div>
  );
}
