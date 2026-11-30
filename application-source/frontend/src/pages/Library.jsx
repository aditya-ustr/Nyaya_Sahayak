import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, BookOpen, ChevronRight, ExternalLink, FileText, Filter, Search } from "lucide-react";
import { get } from "../api.js";
import { useDocViewer } from "../components/DocViewer.jsx";
import { SourceItem } from "../components/Sources.jsx";
import { Badge, Card, Empty, ErrorBox, PageHeader, Spinner, Tabs, statusBadge } from "../components/ui.jsx";

export default function Library({ path, query, navigate }) {
  const actId = path.startsWith("/library/act/") ? decodeURIComponent(path.slice("/library/act/".length)) : null;
  return actId ? <ActView actId={actId} focus={query.get("s")} navigate={navigate} /> : <LibraryHome query={query} navigate={navigate} />;
}

function LibraryHome({ query, navigate }) {
  const [acts, setActs] = useState([]);
  const [guides, setGuides] = useState([]);
  const [tab, setTab] = useState(query.get("tab") || "acts");
  const [q, setQ] = useState(query.get("q") || "");
  const [filter, setFilter] = useState("");
  const [kind, setKind] = useState("");
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    get("/library/acts").then(setActs).catch(setError);
    get("/library/guides").then(setGuides).catch(() => {});
  }, []);

  useEffect(() => {
    if (query.get("q")) search(query.get("q"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function search(text = q) {
    if (!text.trim()) return;
    setBusy(true);
    setError(null);
    setTab("search");
    try {
      setResults(await get("/library/search", { q: text, acts: filter, kinds: kind, include_repealed: filter ? undefined : true, limit: 30 }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const grouped = useMemo(() => {
    const map = new Map();
    for (const act of acts) {
      if (!map.has(act.category)) map.set(act.category, []);
      map.get(act.category).push(act);
    }
    return [...map.entries()];
  }, [acts]);

  const guideGroups = useMemo(() => {
    const map = new Map();
    for (const g of guides) {
      const key = g.chapter || "general";
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(g);
    }
    return [...map.entries()];
  }, [guides]);

  return (
    <div>
      <PageHeader icon={BookOpen} title="Law library" subtitle="Bare acts, section by section, from India Code — with old ↔ new criminal-law equivalents and the landmark judgments on each provision." />
      <form
        className="search-bar"
        onSubmit={(e) => {
          e.preventDefault();
          search();
        }}
      >
        <Search size={18} aria-hidden />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder='Search the law: "anticipatory bail", "Section 498A IPC", "Article 21", "tenant eviction"…' />
        <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter by act">
          <option value="">All acts</option>
          {acts.map((a) => (
            <option key={a.act_id} value={a.act_id}>
              {a.short}
            </option>
          ))}
        </select>
        <select value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Filter by type">
          <option value="">Sections, guides &amp; cases</option>
          <option value="statute">Sections only</option>
          <option value="procedure">Guides only</option>
          <option value="case">Judgments only</option>
        </select>
        <button className="btn btn-primary" disabled={!q.trim()}>
          Search
        </button>
      </form>

      <Tabs
        value={tab}
        onChange={setTab}
        tabs={[
          { id: "acts", label: "Acts", count: acts.length, icon: BookOpen },
          { id: "guides", label: "How-to guides", count: guides.length, icon: FileText },
          ...(results ? [{ id: "search", label: "Search results", count: results.results.length, icon: Search }] : []),
        ]}
      />
      <ErrorBox error={error} />

      {tab === "acts" &&
        grouped.map(([category, list]) => (
          <section key={category} className="act-category">
            <h2 className="section-title">{category}</h2>
            <div className="act-grid">
              {list.map((act) => (
                <a key={act.act_id} href={`#/library/act/${act.act_id}`} className="act-card">
                  <div className="row between">
                    <Badge tone={act.status === "repealed" ? "warn" : "info"}>{act.short}</Badge>
                    <span className="muted small">
                      {act.sections} {act.unit === "Article" ? "articles" : "sections"}
                    </span>
                  </div>
                  <strong>{act.name}</strong>
                  <span className="muted small">{act.description}</span>
                </a>
              ))}
            </div>
          </section>
        ))}

      {tab === "guides" &&
        guideGroups.map(([group, list]) => (
          <section key={group} className="act-category">
            <h2 className="section-title">{group.replace(/-/g, " ")}</h2>
            <div className="sources-list">
              {list.map((g) => (
                <SourceItem key={g.id} source={g} />
              ))}
            </div>
          </section>
        ))}

      {tab === "search" && (
        <div>
          {busy && <Spinner label="Searching…" />}
          {results && (
            <p className="muted small">
              <Filter size={13} /> {results.results.length} results · {results.semantic ? "keyword + semantic search" : "keyword search"} · exact citations are matched first
            </p>
          )}
          {results?.results.length === 0 && <Empty icon={Search} title="No matches">Try simpler words or remove the filter.</Empty>}
          <div className="sources-list">{results?.results.map((r) => <SourceItem key={r.id} source={r} />)}</div>
        </div>
      )}
    </div>
  );
}

function ActView({ actId, focus, navigate }) {
  const [act, setAct] = useState(null);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState(null);
  const { open } = useDocViewer();

  useEffect(() => {
    get(`/library/acts/${actId}`)
      .then((a) => {
        setAct(a);
        const first = focus ? `${actId}:${focus}` : a.chapter_list[0]?.sections[0]?.id;
        if (first) setSelected(first);
      })
      .catch(setError);
  }, [actId, focus]);

  const chapters = useMemo(() => {
    if (!act) return [];
    const f = filter.trim().toLowerCase();
    if (!f) return act.chapter_list;
    return act.chapter_list
      .map((c) => ({ ...c, sections: c.sections.filter((s) => `${s.section} ${s.title}`.toLowerCase().includes(f)) }))
      .filter((c) => c.sections.length);
  }, [act, filter]);

  useEffect(() => {
    const t = setTimeout(() => document.querySelector(".toc-item.active")?.scrollIntoView({ block: "nearest" }), 50);
    return () => clearTimeout(t);
  }, [selected, act]);

  if (error) return <ErrorBox error={error} />;
  if (!act) return <Spinner label="Loading act…" />;

  return (
    <div>
      <button className="btn btn-ghost btn-sm" onClick={() => navigate("/library")}>
        <ArrowLeft size={15} /> All acts
      </button>
      <PageHeader
        icon={BookOpen}
        title={act.name}
        subtitle={act.description}
        actions={
          act.source_url && (
            <a className="btn btn-ghost btn-sm" href={act.source_url} target="_blank" rel="noreferrer">
              <ExternalLink size={15} /> Official text
            </a>
          )
        }
      />
      {act.status === "repealed" && (
        <p className="callout callout-warn">This Act was repealed on 1 July 2024. It still applies to offences and proceedings that began before that date.</p>
      )}
      <div className="act-layout">
        <aside className="toc">
          <input className="toc-filter" value={filter} onChange={(e) => setFilter(e.target.value)} placeholder={`Filter ${act.sections} ${act.unit === "Article" ? "articles" : "sections"}…`} />
          {chapters.map((c) => (
            <details key={c.name} open={chapters.length < 4 || c.sections.some((s) => s.id === selected) || !!filter}>
              <summary>{c.name}</summary>
              {c.sections.map((s) => (
                <button key={s.id} className={s.id === selected ? "toc-item active" : "toc-item"} onClick={() => setSelected(s.id)}>
                  <span className="toc-n">{s.section}</span> {s.title}
                </button>
              ))}
            </details>
          ))}
        </aside>
        <div className="act-reader">{selected && <SectionReader id={selected} onOpen={open} onSelect={setSelected} />}</div>
      </div>
    </div>
  );
}

function SectionReader({ id, onOpen, onSelect }) {
  const [doc, setDoc] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    setDoc(null);
    get(`/library/sections/${id}`).then(setDoc).catch(setError);
  }, [id]);
  if (error) return <ErrorBox error={error} />;
  if (!doc) return <Spinner label="Loading…" />;
  const eq = doc.equivalents;
  return (
    <Card>
      <div className="eyebrow">{doc.chapter}</div>
      <h2 className="big">
        {doc.label} — {doc.title}
      </h2>
      <div className="badge-row">
        {statusBadge(doc.status)}
        {doc.effective_date && <Badge tone="info">In force from {doc.effective_date}</Badge>}
      </div>
      <div className="law-text">{doc.text}</div>
      {doc.punishment_summary && (
        <div className="kv">
          <span>Punishment</span>
          <strong>{doc.punishment_summary}</strong>
        </div>
      )}
      {[...eq.replaced_by, ...eq.replaces].length > 0 && (
        <div className="drawer-section">
          <h3>{eq.replaced_by.length ? "Replaced by (new law)" : "Corresponds to (old law)"}</h3>
          {[...eq.replaced_by, ...eq.replaces].map((row, i) =>
            row.target ? (
              <button key={i} className="link-card" onClick={() => onOpen(row.target.id)}>
                <strong>{row.target.label}</strong> — {row.target.title}
                {row.note && <div className="muted small">{row.note}</div>}
              </button>
            ) : (
              <p key={i} className="muted small">
                {row.note || "No direct equivalent in the new code."}
              </p>
            ),
          )}
        </div>
      )}
      {doc.cases?.length > 0 && (
        <div className="drawer-section">
          <h3>Landmark judgments</h3>
          {doc.cases.map((c) => (
            <button key={c.id} className="link-card" onClick={() => onOpen(c.id)}>
              <strong>{c.title}</strong> <span className="muted">{c.citation}</span> {statusBadge(c.status)}
            </button>
          ))}
        </div>
      )}
      <div className="nav-row">
        {doc.prev ? (
          <button className="btn btn-ghost btn-sm" onClick={() => onSelect(doc.prev.id)}>
            ← {doc.prev.label}
          </button>
        ) : (
          <span />
        )}
        {doc.next && (
          <button className="btn btn-ghost btn-sm" onClick={() => onSelect(doc.next.id)}>
            {doc.next.label} <ChevronRight size={14} />
          </button>
        )}
      </div>
      <a className="btn btn-ghost btn-sm" href={`#/assistant?q=${encodeURIComponent(`Explain ${doc.label} (${doc.title}) in simple words with an example`)}`}>
        Explain this in simple words
      </a>
    </Card>
  );
}
