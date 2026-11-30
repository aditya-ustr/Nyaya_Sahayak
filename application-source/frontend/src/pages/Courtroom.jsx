import { useEffect, useRef, useState } from "react";
import { Gavel, Play, Square, Swords, Trophy, User, UserCheck } from "lucide-react";
import { stream } from "../api.js";
import Markdown from "../components/Markdown.jsx";
import Sources from "../components/Sources.jsx";
import { Card, Disclaimer, ErrorBox, Field, List, PageHeader, Spinner } from "../components/ui.jsx";
import { usePersisted } from "../lib/store.jsx";

const EXAMPLE = {
  facts: "Complaint under s.138 NI Act for a dishonoured cheque of Rs 5 lakh. The cheque was returned for insufficient funds on 05/08/2026. The accused says it was a blank security cheque given for a business deal that fell through.",
  petitioner_brief: "The loan was given in cash on 10/01/2026. We have a diary entry and the complainant's brother as a witness. The notice was served within time.",
  respondent_brief: "There was no loan. The complainant's ITR does not show Rs 5 lakh cash. Postal tracking shows notice was received on 02/09/2026, not 25/08/2026. The brother was abroad on 10/01/2026.",
  court: "Court of Judicial Magistrate First Class, Pune",
  rounds: 2,
};

const ICONS = { petitioner: User, respondent: UserCheck, judge: Gavel };

export default function Courtroom() {
  const [form, setForm] = usePersisted("court.sim", { facts: "", petitioner_brief: "", respondent_brief: "", court: "", rounds: 2 });
  const [turns, setTurns] = useState([]);
  const [thinking, setThinking] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [sources, setSources] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const abortRef = useRef(null);
  const endRef = useRef(null);
  const set = (k) => (e) => setForm({ ...form, [k]: k === "rounds" ? Number(e.target.value) : e.target.value });

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [turns.length, evaluation]);

  async function run() {
    setBusy(true);
    setError(null);
    setTurns([]);
    setEvaluation(null);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await stream(
        "/simulation/run",
        form,
        {
          sources: setSources,
          thinking: setThinking,
          turn: (t) => setTurns((all) => [...all, t]),
          evaluation: (e) => {
            setEvaluation(e);
            setThinking(null);
          },
          error: (d) => {
            throw new Error(d.message);
          },
          done: () => setThinking(null),
        },
        controller.signal,
      );
    } catch (e) {
      if (e.name !== "AbortError") setError(e);
    } finally {
      setBusy(false);
      setThinking(null);
    }
  }

  return (
    <div>
      <PageHeader icon={Swords} title="AI courtroom simulation" subtitle="Rehearse a hearing before it happens. Two AI advocates argue from separate, private briefs; an AI judge questions both; an independent evaluator scores the hearing." />
      <div className="two-col">
        <Card title="Case record (both sides see this)">
          <Field label="Facts and allegations" required>
            <textarea rows={5} value={form.facts} onChange={set("facts")} />
          </Field>
          <div className="grid-2">
            <Field label="Court">
              <input value={form.court} onChange={set("court")} placeholder="e.g. Sessions Court, Delhi" />
            </Field>
            <Field label="Rounds">
              <select value={form.rounds} onChange={set("rounds")}>
                {[1, 2, 3].map((n) => (
                  <option key={n} value={n}>
                    {n} round{n > 1 ? "s" : ""} ({n * 3 + 1} AI turns)
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </Card>
        <Card title="Private briefs (each advocate sees only its own)">
          <Field label="Advocate A — petitioner / complainant">
            <textarea rows={3} value={form.petitioner_brief} onChange={set("petitioner_brief")} />
          </Field>
          <Field label="Advocate B — respondent / accused">
            <textarea rows={3} value={form.respondent_brief} onChange={set("respondent_brief")} />
          </Field>
          <div className="row gap">
            {!form.facts && (
              <button className="btn btn-ghost btn-sm" onClick={() => setForm(EXAMPLE)}>
                Load example
              </button>
            )}
            <div className="grow" />
            {busy ? (
              <button className="btn btn-ghost" onClick={() => abortRef.current?.abort()}>
                <Square size={15} /> Stop
              </button>
            ) : (
              <button className="btn btn-primary" onClick={run} disabled={form.facts.trim().length < 20}>
                <Play size={15} /> Start hearing
              </button>
            )}
          </div>
        </Card>
      </div>
      <ErrorBox error={error} onRetry={run} />

      {(turns.length > 0 || thinking) && (
        <Card title="Hearing transcript" icon={Gavel}>
          <div className="transcript">
            {turns.map((t, i) => {
              const Icon = ICONS[t.speaker];
              return (
                <div key={i} className={`turn turn-${t.speaker}`}>
                  <div className="turn-who">
                    <Icon size={16} /> {t.label} <span className="muted small">· round {t.round}</span>
                  </div>
                  <Markdown sources={sources}>{t.text}</Markdown>
                </div>
              );
            })}
            {thinking && (
              <div className={`turn turn-${thinking.speaker} thinking`}>
                <Spinner label={`${thinking.label} is ${thinking.speaker === "evaluator" ? "evaluating the hearing" : "preparing"}…`} />
              </div>
            )}
          </div>
        </Card>
      )}

      {evaluation && (
        <Card title="Independent evaluation" icon={Trophy}>
          <div className="score-compare">
            <div>
              <span>Advocate A (petitioner)</span>
              <div className="meter big">
                <div className="meter-fill meter-info" style={{ width: `${evaluation.petitioner_score}%` }} />
              </div>
              <strong>{evaluation.petitioner_score}/100</strong>
            </div>
            <div>
              <span>Advocate B (respondent)</span>
              <div className="meter big">
                <div className="meter-fill meter-warn" style={{ width: `${evaluation.respondent_score}%` }} />
              </div>
              <strong>{evaluation.respondent_score}/100</strong>
            </div>
          </div>
          <div>
            <strong>Likely outcome</strong> <span className="muted">(confidence {evaluation.confidence}%)</span>
            <Markdown sources={sources}>{evaluation.predicted_outcome}</Markdown>
          </div>
          <div className="grid-2">
            <div>
              <h3 className="small-heading">Petitioner — strengths</h3>
              <List items={evaluation.petitioner_strengths} sources={sources} />
              <h3 className="small-heading">Petitioner — weaknesses</h3>
              <List items={evaluation.petitioner_weaknesses} sources={sources} />
              <h3 className="small-heading">Advice for petitioner</h3>
              <List items={evaluation.advice_petitioner} sources={sources} />
            </div>
            <div>
              <h3 className="small-heading">Respondent — strengths</h3>
              <List items={evaluation.respondent_strengths} sources={sources} />
              <h3 className="small-heading">Respondent — weaknesses</h3>
              <List items={evaluation.respondent_weaknesses} sources={sources} />
              <h3 className="small-heading">Advice for respondent</h3>
              <List items={evaluation.advice_respondent} sources={sources} />
            </div>
          </div>
          <div className="grid-3">
            <div>
              <h3 className="small-heading">Evidence gaps</h3>
              <List items={evaluation.evidence_gaps} sources={sources} />
            </div>
            <div>
              <h3 className="small-heading">Likely objections</h3>
              <List items={evaluation.likely_objections} sources={sources} />
            </div>
            <div>
              <h3 className="small-heading">Legal gaps</h3>
              <List items={evaluation.legal_gaps} sources={sources} />
            </div>
          </div>
        </Card>
      )}
      <div ref={endRef} />
      {sources.length > 0 && <Sources sources={sources} title="Authorities available to the agents" compact />}
      {(turns.length > 0 || evaluation) && <Disclaimer />}
    </div>
  );
}
