import { AlertTriangle, Info, Loader2, ShieldCheck } from "lucide-react";
import Markdown from "./Markdown.jsx";

export function Spinner({ label = "Working…", size = 16 }) {
  return (
    <span className="spinner" role="status">
      <Loader2 size={size} className="spin" aria-hidden />
      {label && <span>{label}</span>}
    </span>
  );
}

export function Badge({ tone = "neutral", children, title }) {
  return (
    <span className={`badge badge-${tone}`} title={title}>
      {children}
    </span>
  );
}

export function statusBadge(status) {
  const map = {
    in_force: null,
    repealed: ["warn", "Repealed"],
    overruled: ["danger", "Overruled"],
    partly_overruled: ["warn", "Partly overruled"],
    superseded_by_statute: ["warn", "Superseded by statute"],
    under_review: ["info", "Under review"],
    good_law: ["ok", "Good law"],
  };
  const entry = map[status];
  return entry ? <Badge tone={entry[0]}>{entry[1]}</Badge> : null;
}

export function ErrorBox({ error, onRetry }) {
  if (!error) return null;
  return (
    <div className="callout callout-danger" role="alert">
      <AlertTriangle size={18} aria-hidden />
      <div>
        <div>{String(error.message || error)}</div>
        {onRetry && (
          <button className="btn btn-ghost btn-sm" onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  );
}

export function Callout({ tone = "info", icon, children }) {
  const Icon = icon || (tone === "ok" ? ShieldCheck : tone === "warn" || tone === "danger" ? AlertTriangle : Info);
  return (
    <div className={`callout callout-${tone}`}>
      <Icon size={18} aria-hidden />
      <div>{children}</div>
    </div>
  );
}

export function PrivacyNotice({ notice }) {
  if (!notice) return null;
  return (
    <Callout tone="ok" icon={ShieldCheck}>
      {notice}
    </Callout>
  );
}

export function PageHeader({ icon: Icon, title, subtitle, actions }) {
  return (
    <header className="page-header">
      <div className="page-title">
        {Icon && (
          <span className="page-icon">
            <Icon size={22} aria-hidden />
          </span>
        )}
        <div>
          <h1>{title}</h1>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}

export function Card({ title, icon: Icon, actions, children, className = "" }) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && (
        <div className="card-head">
          <h2>
            {Icon && <Icon size={17} aria-hidden />}
            {title}
          </h2>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}

export function Empty({ icon: Icon, title, children }) {
  return (
    <div className="empty-state">
      {Icon && <Icon size={34} aria-hidden />}
      <h3>{title}</h3>
      {children && <p>{children}</p>}
    </div>
  );
}

export function Field({ label, hint, children, required }) {
  return (
    <label className="field">
      <span className="field-label">
        {label}
        {required && <span className="req"> *</span>}
      </span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          aria-selected={value === t.id}
          className={value === t.id ? "tab active" : "tab"}
          onClick={() => onChange(t.id)}
        >
          {t.icon && <t.icon size={15} aria-hidden />}
          {t.label}
          {t.count !== undefined && <span className="tab-count">{t.count}</span>}
        </button>
      ))}
    </div>
  );
}

/** Circular gauge for 0-100 scores. */
export function ScoreRing({ value, label, size = 112, tone }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const r = (size - 14) / 2;
  const c = 2 * Math.PI * r;
  const t = tone || (v >= 85 ? "ok" : v >= 65 ? "info" : v >= 40 ? "warn" : "danger");
  return (
    <div className="score-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth="10" fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          className={`ring-value ring-${t}`}
          strokeWidth="10"
          fill="none"
          strokeLinecap="round"
          strokeDasharray={`${(v / 100) * c} ${c}`}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>
      <div className="score-ring-label">
        <strong>{Math.round(v)}</strong>
        {label && <span>{label}</span>}
      </div>
    </div>
  );
}

export function Confidence({ value }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const tone = v >= 75 ? "ok" : v >= 50 ? "info" : "warn";
  return (
    <div className="confidence" title="Model's self-reported confidence in how well the sources cover this">
      <span>Confidence</span>
      <div className="meter">
        <div className={`meter-fill meter-${tone}`} style={{ width: `${v}%` }} />
      </div>
      <strong>{v}%</strong>
    </div>
  );
}

/** Bullet list; string items with [n] citations become clickable when `sources` is given. */
export function List({ items, empty = "None", ordered, sources }) {
  if (!items?.length) return <p className="muted">{empty}</p>;
  const Tag = ordered ? "ol" : "ul";
  const render = (item) => {
    if (typeof item !== "string") return item;
    if (sources?.length) return <Markdown sources={sources}>{item}</Markdown>;
    return item.replace(/\s?\[\d{1,2}\]/g, "");
  };
  return (
    <Tag className="list">
      {items.map((item, i) => (
        <li key={i}>{render(item)}</li>
      ))}
    </Tag>
  );
}

export function Disclaimer({ judge }) {
  return (
    <p className="disclaimer">
      {judge
        ? "AI-generated decision support. The judge retains complete authority; verify every reference against the record and the official text."
        : "General legal information, not legal advice. Verify against the official text on indiacode.gov.in and consult an advocate or DLSA (free legal aid: 15100) for your case."}
    </p>
  );
}

export function useCopy() {
  return async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return false;
    }
  };
}

export function download(filename, text, type = "text/markdown") {
  const blob = new Blob([text], { type: `${type};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
