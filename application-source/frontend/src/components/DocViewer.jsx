import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { ArrowLeftRight, BookOpen, ExternalLink, Gavel, MessageSquare, X } from "lucide-react";
import { get } from "../api.js";
import { navigate } from "../lib/store.jsx";
import { Badge, ErrorBox, Spinner, statusBadge } from "./ui.jsx";

const DocViewerContext = createContext({ open: () => {} });

export function useDocViewer() {
  return useContext(DocViewerContext);
}

/** Global side panel that shows any section, guide or case by id. */
export function DocViewerProvider({ children }) {
  const [docId, setDocId] = useState(null);
  const open = useCallback((id) => setDocId(id), []);
  const close = useCallback(() => setDocId(null), []);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && close();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  return (
    <DocViewerContext.Provider value={{ open }}>
      {children}
      {docId && <Drawer docId={docId} onClose={close} onOpen={open} />}
    </DocViewerContext.Provider>
  );
}

function endpoint(id) {
  if (id.startsWith("case:")) return `/precedents/${encodeURIComponent(id.slice(5))}`;
  if (id.startsWith("procedures_kb:")) return `/library/guides/${encodeURIComponent(id.slice(14))}`;
  return `/library/sections/${id}`;
}

function Drawer({ docId, onClose, onOpen }) {
  const [doc, setDoc] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setDoc(null);
    setError(null);
    get(endpoint(docId))
      .then((d) => !cancelled && setDoc(d))
      .catch((e) => !cancelled && setError(e));
    return () => {
      cancelled = true;
    };
  }, [docId]);

  const ask = () => {
    onClose();
    const q = doc.kind === "case" ? `Explain ${doc.title} and why it matters` : `Explain ${doc.label} (${doc.title}) in simple words`;
    navigate(`/assistant?q=${encodeURIComponent(q)}`);
  };

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="drawer" onClick={(e) => e.stopPropagation()} aria-label="Source document">
        <div className="drawer-head">
          <div>
            {doc && <div className="eyebrow">{doc.kind === "case" ? doc.extra?.court : doc.act_name}</div>}
            <h2>{doc ? (doc.kind === "statute" ? `${doc.label} — ${doc.title}` : doc.title) : "Loading…"}</h2>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>
        <div className="drawer-body">
          <ErrorBox error={error} />
          {!doc && !error && <Spinner label="Loading source…" />}
          {doc && (doc.kind === "case" ? <CaseView doc={doc} onOpen={onOpen} /> : <SectionView doc={doc} onOpen={onOpen} />)}
        </div>
        {doc && (
          <div className="drawer-foot">
            <button className="btn btn-primary btn-sm" onClick={ask}>
              <MessageSquare size={15} /> Ask about this
            </button>
            {doc.kind === "statute" && (
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => {
                  onClose();
                  navigate(`/library/act/${doc.act_id}?s=${encodeURIComponent(doc.section)}`);
                }}
              >
                <BookOpen size={15} /> Open in library
              </button>
            )}
            {doc.source_url && (
              <a className="btn btn-ghost btn-sm" href={doc.source_url} target="_blank" rel="noreferrer">
                <ExternalLink size={15} /> Official source
              </a>
            )}
          </div>
        )}
      </aside>
    </div>
  );
}

function SectionView({ doc, onOpen }) {
  const eq = doc.equivalents || { replaces: [], replaced_by: [] };
  return (
    <>
      <div className="badge-row">
        {doc.chapter && <Badge>{doc.chapter}</Badge>}
        {statusBadge(doc.status)}
        {doc.effective_date && <Badge tone="info">In force from {doc.effective_date}</Badge>}
      </div>
      {doc.status === "repealed" && (
        <p className="callout callout-warn small">
          This provision was repealed on 1 July 2024. It still governs offences and proceedings from before that date.
        </p>
      )}
      <div className="law-text">{doc.text}</div>
      {doc.punishment_summary && (
        <div className="kv">
          <span>Punishment</span>
          <strong>{doc.punishment_summary}</strong>
        </div>
      )}
      {(eq.replaces.length > 0 || eq.replaced_by.length > 0) && (
        <div className="drawer-section">
          <h3>
            <ArrowLeftRight size={15} /> {eq.replaced_by.length ? "Now replaced by" : "Replaces (old law)"}
          </h3>
          {[...eq.replaced_by, ...eq.replaces].map((row, i) =>
            row.target ? (
              <button key={i} className="link-card" onClick={() => onOpen(row.target.id)}>
                <strong>{row.target.label}</strong> — {row.target.title}
                {row.note && <span className="muted small"> {row.note}</span>}
              </button>
            ) : (
              <p key={i} className="muted small">
                {row.old_act} {row.old_section}: {row.note || "No direct equivalent."}
              </p>
            ),
          )}
        </div>
      )}
      {doc.cases?.length > 0 && (
        <div className="drawer-section">
          <h3>
            <Gavel size={15} /> Landmark judgments on this provision
          </h3>
          {doc.cases.map((c) => (
            <button key={c.id} className="link-card" onClick={() => onOpen(c.id)}>
              <strong>{c.title}</strong> <span className="muted">{c.citation}</span> {statusBadge(c.status)}
            </button>
          ))}
        </div>
      )}
      {doc.cross_references?.length > 0 && (
        <div className="drawer-section">
          <h3>Cross-references</h3>
          <div className="chip-row">
            {doc.cross_references.map((c) => (
              <button key={c.doc_id} className="chip" onClick={() => onOpen(c.doc_id)}>
                {c.act_short} {c.section}
              </button>
            ))}
          </div>
        </div>
      )}
      <div className="nav-row">
        {doc.prev && (
          <button className="btn btn-ghost btn-sm" onClick={() => onOpen(doc.prev.id)}>
            ← {doc.prev.label}
          </button>
        )}
        {doc.next && (
          <button className="btn btn-ghost btn-sm" onClick={() => onOpen(doc.next.id)}>
            {doc.next.label} →
          </button>
        )}
      </div>
    </>
  );
}

const RELATION_LABEL = {
  overrules: "Overrules",
  overruled_by: "Overruled by",
  follows: "Follows",
  followed_by: "Followed by",
  superseded_by_statute: "Superseded by statute",
};

function CaseView({ doc, onOpen }) {
  const extra = doc.extra || {};
  return (
    <>
      <div className="badge-row">
        <Badge tone="info">{extra.citation}</Badge>
        {statusBadge(doc.status)}
        {(extra.area || []).map((a) => (
          <Badge key={a}>{a}</Badge>
        ))}
      </div>
      <h3>Summary</h3>
      <p>{extra.summary}</p>
      <h3>Holding</h3>
      <p>{extra.holding}</p>
      {doc.relations?.length > 0 && (
        <div className="drawer-section">
          <h3>Precedent relations</h3>
          {doc.relations.map((r, i) =>
            r.target ? (
              <button key={i} className="link-card" onClick={() => onOpen(r.target.id)}>
                <span className={`rel rel-${r.type}`}>{RELATION_LABEL[r.type] || r.type}</span> <strong>{r.target.title}</strong>{" "}
                <span className="muted">{r.target.citation}</span>
              </button>
            ) : (
              <p key={i} className="small">
                <span className={`rel rel-${r.type}`}>{RELATION_LABEL[r.type] || r.type}</span> {r.statute}
              </p>
            ),
          )}
        </div>
      )}
      {doc.provisions?.length > 0 && (
        <div className="drawer-section">
          <h3>Provisions</h3>
          <div className="chip-row">
            {doc.provisions.map((p) => (
              <button key={p.id} className="chip" onClick={() => onOpen(p.id)}>
                {p.label}
              </button>
            ))}
          </div>
        </div>
      )}
      <p className="disclaimer">Editorial summary. Read the full judgment on sci.gov.in or judgments.ecourts.gov.in before relying on it.</p>
    </>
  );
}
