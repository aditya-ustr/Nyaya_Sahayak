import { BookMarked, FileText, Gavel, Scale } from "lucide-react";
import { useDocViewer } from "./DocViewer.jsx";
import { statusBadge } from "./ui.jsx";

const KIND_ICON = { statute: Scale, procedure: FileText, case: Gavel };

export function SourceItem({ source, n, compact }) {
  const { open } = useDocViewer();
  const Icon = KIND_ICON[source.kind] || BookMarked;
  return (
    <button className={`source ${compact ? "compact" : ""}`} onClick={() => open(source.id)} title="Open source">
      {n !== undefined && <span className="source-n">{n}</span>}
      <Icon size={15} className="source-icon" aria-hidden />
      <span className="source-body">
        <span className="source-label">
          {source.kind === "case" ? source.title : source.label}
          {source.kind === "case" && source.citation && <span className="muted"> {source.citation}</span>}
          {statusBadge(source.status)}
        </span>
        {source.kind === "statute" && <span className="source-title">{source.title}</span>}
        {!compact && source.snippet && <span className="source-snippet">{source.snippet}</span>}
      </span>
    </button>
  );
}

export default function Sources({ sources, title = "Sources", compact }) {
  if (!sources?.length) return null;
  return (
    <div className="sources">
      <div className="sources-title">
        <BookMarked size={14} aria-hidden /> {title}
      </div>
      <div className={compact ? "sources-grid" : "sources-list"}>
        {sources.map((s, i) => (
          <SourceItem key={s.id} source={s} n={s.n ?? i + 1} compact={compact} />
        ))}
      </div>
    </div>
  );
}

/** A list of {point, source} items produced by the grounded agents. */
export function GroundedList({ items, empty = "None identified." }) {
  const { open } = useDocViewer();
  if (!items?.length) return <p className="muted">{empty}</p>;
  return (
    <ul className="grounded">
      {items.map((item, i) => (
        <li key={i}>
          {item.source && (
            <button className="grounded-ref" onClick={() => open(item.source.id)}>
              {item.source.kind === "case" ? item.source.title : item.source.label}
              {statusBadge(item.source.status)}
            </button>
          )}
          <span>{item.point}</span>
        </li>
      ))}
    </ul>
  );
}
