import { useState } from "react";
import { AlertOctagon, CheckCircle2, ClipboardCheck, Clock, FileText, Landmark, ListChecks, MapPin, Phone, Scale, Stethoscope } from "lucide-react";
import { post } from "../api.js";
import Sources, { GroundedList } from "../components/Sources.jsx";
import { Badge, Card, Confidence, Disclaimer, ErrorBox, Field, List, PageHeader, PrivacyNotice, Spinner } from "../components/ui.jsx";
import { usePersisted, useSettings } from "../lib/store.jsx";

const EXAMPLES = [
  "I bought a washing machine 4 months ago. It stopped working and the company is refusing to repair it under warranty.",
  "My husband and in-laws are demanding more dowry and beat me last week. I am staying at my parents' house now.",
  "I lent ₹3 lakh to a friend. He gave me a cheque that bounced on 2 October 2026 because of insufficient funds.",
  "My employer has not paid my salary for three months and now says I am fired.",
];

const STATES = ["", "Andhra Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", "Telangana", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Other"];

const URGENCY_TONE = { low: "ok", medium: "info", high: "warn", emergency: "danger" };

export default function Analyzer({ navigate }) {
  const { persona, language } = useSettings();
  const [description, setDescription] = usePersisted("analyze.text", "");
  const [state, setState] = usePersisted("analyze.state", "");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setResult(await post("/assistant/analyze", { description, persona, language, state: state || null }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const a = result?.analysis;
  return (
    <div>
      <PageHeader icon={Stethoscope} title="Analyse my legal issue" subtitle="Describe what happened in your own words. You'll get the type of case, the laws that apply, your rights and a step-by-step plan." />
      <Card>
        <Field label="What happened?" hint="Include dates, amounts and who was involved. Do not include ID or card numbers.">
          <textarea rows={6} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="e.g. I paid a builder for a flat in 2022 and possession is delayed by two years…" />
        </Field>
        <div className="row wrap gap">
          <Field label="State / UT (optional)">
            <select value={state} onChange={(e) => setState(e.target.value)}>
              {STATES.map((s) => (
                <option key={s} value={s}>
                  {s || "Not specified"}
                </option>
              ))}
            </select>
          </Field>
          <div className="grow" />
          <button className="btn btn-primary" onClick={run} disabled={busy || description.trim().length < 10}>
            {busy ? <Spinner label="Analysing…" /> : "Analyse"}
          </button>
        </div>
        {!description && (
          <div className="chip-row">
            {EXAMPLES.map((e) => (
              <button key={e} className="chip" onClick={() => setDescription(e)}>
                {e.slice(0, 70)}…
              </button>
            ))}
          </div>
        )}
      </Card>
      <ErrorBox error={error} onRetry={run} />
      <PrivacyNotice notice={result?.privacy_notice} />
      {busy && !a && <p className="muted center">Finding the relevant law and building your plan — this takes about 20 seconds.</p>}

      {a && (
        <div className="result-stack">
          <Card className="summary-card">
            <div className="row wrap gap between">
              <div>
                <div className="eyebrow">{a.area_of_law}</div>
                <h2 className="big">{a.case_type}</h2>
              </div>
              <div className="row gap">
                <Badge tone={URGENCY_TONE[a.urgency]}>{a.urgency === "emergency" ? "Emergency" : `${a.urgency} urgency`}</Badge>
                <Confidence value={a.confidence} />
              </div>
            </div>
            <p>{a.summary}</p>
            {a.urgency_reason && (
              <p className={`callout callout-${URGENCY_TONE[a.urgency]} small`}>
                <AlertOctagon size={16} /> <span>{a.urgency_reason}</span>
              </p>
            )}
            {a.readiness_case_type !== "none" && (
              <button className="btn btn-ghost btn-sm" onClick={() => navigate(`/readiness?type=${a.readiness_case_type}`)}>
                <ClipboardCheck size={15} /> Check if my filing is ready
              </button>
            )}
          </Card>

          <div className="two-col">
            <Card title="Laws that apply" icon={Scale}>
              <GroundedList items={a.applicable_laws} />
            </Card>
            <Card title="Constitutional provisions" icon={Landmark}>
              <GroundedList items={a.constitutional_provisions} empty="None directly engaged." />
            </Card>
          </div>

          <Card title="Your rights" icon={CheckCircle2}>
            <List items={a.rights} sources={result.sources} />
          </Card>

          <Card title="Step-by-step plan" icon={ListChecks}>
            <ol className="steps">
              {a.steps.map((s, i) => (
                <li key={i}>
                  <strong>{s.title}</strong>
                  <p>{s.detail}</p>
                  <div className="row wrap gap small muted">
                    {s.where && (
                      <span>
                        <MapPin size={13} /> {s.where}
                      </span>
                    )}
                    {s.timeline && (
                      <span>
                        <Clock size={13} /> {s.timeline}
                      </span>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          </Card>

          <div className="two-col">
            <Card title="Documents to gather" icon={FileText}>
              <List items={a.documents_required} sources={result.sources} />
            </Card>
            <Card title="Where to file and time limits" icon={Clock}>
              <p>
                <strong>{a.where_to_file}</strong>
              </p>
              <List items={a.time_limits} sources={result.sources} />
            </Card>
          </div>

          <div className="two-col">
            <Card title="Questions to ask a lawyer" icon={Scale}>
              <List items={a.questions_for_lawyer} sources={result.sources} />
            </Card>
            <Card title="Helplines" icon={Phone}>
              <List items={a.helplines} sources={result.sources} />
              {a.caveats?.length > 0 && (
                <>
                  <h3 className="small-heading">Keep in mind</h3>
                  <List items={a.caveats} sources={result.sources} />
                </>
              )}
            </Card>
          </div>
          <Sources sources={result.sources} title="Sources used" />
          <Disclaimer />
        </div>
      )}
    </div>
  );
}
