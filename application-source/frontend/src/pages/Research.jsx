import { useState } from "react";
import { AlertTriangle, BookOpenCheck, ExternalLink, FileText, Gavel, Scale, Search, ThumbsDown, ThumbsUp } from "lucide-react";
import { post } from "../api.js";
import { useDocViewer } from "../components/DocViewer.jsx";
import Markdown from "../components/Markdown.jsx";
import Sources, { GroundedList, SourceItem } from "../components/Sources.jsx";
import { Callout, Card, Confidence, Disclaimer, Empty, ErrorBox, Field, List, PageHeader, PrivacyNotice, Spinner, Tabs, statusBadge } from "../components/ui.jsx";
import { usePersisted, useSettings } from "../lib/store.jsx";

const REL = { overrules: "Overrules", overruled_by: "Overruled by", follows: "Follows", followed_by: "Followed by", superseded_by_statute: "Superseded by statute" };

export default function Research() {
  const { language } = useSettings();
  const [query, setQuery] = usePersisted("research.q", "");
  const [facts, setFacts] = usePersisted("research.facts", "");
  const [includeRepealed, setIncludeRepealed] = useState(true);
  const [results, setResults] = useState(null);
  const [memo, setMemo] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("cases");
  const { open } = useDocViewer();

  async function search() {
    setBusy("search");
    setError(null);
    setMemo(null);
    try {
      setResults(await post("/research/search", { query, include_repealed: includeRepealed }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy("");
    }
  }

  async function writeMemo() {
    setBusy("memo");
    setError(null);
    try {
      setMemo(await post("/research/memo", { query, facts, language }));
      setTab("memo");
    } catch (e) {
      setError(e);
    } finally {
      setBusy("");
    }
  }

  const m = memo?.memo;
  return (
    <div>
      <PageHeader icon={Search} title="AI legal research engine" subtitle="Search statutes and precedents together, follow the precedent graph (overruled, followed), and generate a research memo with supporting and contradicting authority." />
      <Card>
        <Field label="Research question">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && query.trim().length > 2 && search()}
            placeholder="e.g. Is a 65B certificate mandatory for electronic evidence?"
          />
        </Field>
        <Field label="Facts (optional, for the memo)">
          <textarea rows={3} value={facts} onChange={(e) => setFacts(e.target.value)} placeholder="Brief facts of your matter…" />
        </Field>
        <div className="row wrap gap">
          <label className="check">
            <input type="checkbox" checked={includeRepealed} onChange={(e) => setIncludeRepealed(e.target.checked)} /> Include repealed IPC / CrPC / Evidence Act
          </label>
          <div className="grow" />
          <button className="btn btn-ghost" onClick={search} disabled={!!busy || query.trim().length < 3}>
            {busy === "search" ? <Spinner label="Searching…" /> : "Search"}
          </button>
          <button className="btn btn-primary" onClick={writeMemo} disabled={!!busy || query.trim().length < 3}>
            {busy === "memo" ? <Spinner label="Writing memo…" /> : (
              <>
                <BookOpenCheck size={16} /> Research memo
              </>
            )}
          </button>
        </div>
      </Card>
      <ErrorBox error={error} />
      <PrivacyNotice notice={memo?.privacy_notice} />

      {(results || memo) && (
        <Tabs
          value={tab}
          onChange={setTab}
          tabs={[
            ...(memo ? [{ id: "memo", label: "Memo", icon: BookOpenCheck }] : []),
            ...(results
              ? [
                  { id: "cases", label: "Precedents", count: results.cases.length, icon: Gavel },
                  { id: "statutes", label: "Statutes", count: results.statutes.length, icon: Scale },
                  { id: "guides", label: "Guides", count: results.guides.length, icon: FileText },
                  { id: "external", label: "Indian Kanoon", icon: ExternalLink },
                ]
              : []),
          ]}
        />
      )}

      {tab === "memo" && m && (
        <div className="result-stack">
          <Card>
            <div className="row between wrap gap">
              <div>
                <div className="eyebrow">Issue</div>
                <h2 className="big">{m.issue}</h2>
              </div>
              <Confidence value={m.confidence} />
            </div>
            <Callout tone="info">
              <strong>Short answer.</strong> <Markdown sources={memo.sources}>{m.short_answer}</Markdown>
            </Callout>
          </Card>
          <Card title="Statutory framework" icon={Scale}>
            <GroundedList items={m.statutory_framework} />
          </Card>
          <div className="two-col">
            <Card title="Supporting precedents" icon={ThumbsUp}>
              <GroundedList items={m.supporting_precedents} />
            </Card>
            <Card title="Contradicting / adverse precedents" icon={ThumbsDown}>
              <GroundedList items={m.contradicting_precedents} empty="No adverse authority among the sources." />
            </Card>
          </div>
          {m.overruled_or_superseded_warnings?.length > 0 && (
            <Callout tone="warn" icon={AlertTriangle}>
              <strong>Overruled or superseded authority</strong>
              <List items={m.overruled_or_superseded_warnings} sources={memo.sources} />
            </Callout>
          )}
          <Card title="Analysis">
            <Markdown sources={memo.sources}>{m.analysis}</Markdown>
          </Card>
          <Card title="Open questions">
            <List items={m.open_questions} sources={memo.sources} />
          </Card>
          <Sources sources={memo.sources} />
          <Disclaimer />
        </div>
      )}

      {tab === "cases" && results && (
        <div className="case-list">
          {results.cases.length === 0 && <Empty icon={Gavel} title="No matching precedents in the curated set" />}
          {results.cases.map((c) => (
            <Card key={c.id} className="case-card">
              <button className="case-title" onClick={() => open(c.id)}>
                {c.title}
              </button>
              <div className="row wrap gap small">
                <span className="muted">{c.citation}</span>
                <span className="muted">{c.court}</span>
                {statusBadge(c.status)}
              </div>
              <p className="small">{c.snippet}</p>
              {c.relations?.length > 0 && (
                <div className="chip-row">
                  {c.relations.map((r, i) =>
                    r.target ? (
                      <button key={i} className={`chip rel-chip rel-${r.type}`} onClick={() => open(r.target.id)}>
                        {REL[r.type]}: {r.target.title}
                      </button>
                    ) : (
                      <span key={i} className={`chip rel-chip rel-${r.type}`}>
                        {REL[r.type]}: {r.statute}
                      </span>
                    ),
                  )}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
      {tab === "statutes" && results && <div className="sources-list">{results.statutes.map((s) => <SourceItem key={s.id} source={s} />)}</div>}
      {tab === "guides" && results && <div className="sources-list">{results.guides.map((s) => <SourceItem key={s.id} source={s} />)}</div>}
      {tab === "external" && results && (
        <Card>
          {!results.external_configured ? (
            <Callout tone="info">
              Live judgment search uses the paid <a href="https://api.indiankanoon.org/" target="_blank" rel="noreferrer">Indian Kanoon API</a>. Set{" "}
              <code>INDIAN_KANOON_API_TOKEN</code> on the backend to enable it. Until then, research uses the curated landmark-judgment set.
            </Callout>
          ) : results.external?.error ? (
            <ErrorBox error={results.external.error} />
          ) : (
            <div className="sources-list">
              {results.external?.results.map((r) => (
                <a key={r.url} className="source" href={r.url} target="_blank" rel="noreferrer">
                  <Gavel size={15} className="source-icon" />
                  <span className="source-body">
                    <span className="source-label">{r.title}</span>
                    <span className="source-title">
                      {r.court} · {r.date}
                    </span>
                    <span className="source-snippet">{r.snippet}</span>
                  </span>
                </a>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
