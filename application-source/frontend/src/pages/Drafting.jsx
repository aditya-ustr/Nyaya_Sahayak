import { useEffect, useRef, useState } from "react";
import { Copy, Download, FileSignature, Pencil, Printer, Square, Wand2 } from "lucide-react";
import { get, stream } from "../api.js";
import Markdown from "../components/Markdown.jsx";
import Sources from "../components/Sources.jsx";
import { Card, Disclaimer, ErrorBox, Field, PageHeader, PrivacyNotice, Spinner, download, useCopy } from "../components/ui.jsx";
import { usePersisted, useSettings } from "../lib/store.jsx";

export default function Drafting({ query }) {
  const { persona, language } = useSettings();
  const [templates, setTemplates] = useState([]);
  const [templateId, setTemplateId] = useState(query.get("t") || "");
  const [fields, setFields] = usePersisted("draft.fields", {});
  const [instructions, setInstructions] = useState("");
  const [draft, setDraft] = useState("");
  const [sources, setSources] = useState([]);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [copied, setCopied] = useState(false);
  const abortRef = useRef(null);
  const copy = useCopy();

  useEffect(() => {
    get("/drafting/templates")
      .then((list) => {
        setTemplates(list);
        if (!templateId) {
          const first = list.find((t) => t.audience.includes(persona)) || list[0];
          setTemplateId(first?.id || "");
        }
      })
      .catch(setError);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const template = templates.find((t) => t.id === templateId);
  const values = fields[templateId] || {};
  const setValue = (id, v) => setFields((all) => ({ ...all, [templateId]: { ...(all[templateId] || {}), [id]: v } }));
  const missing = template?.fields.filter((f) => f.required && !values[f.id]?.trim()) || [];

  async function generate() {
    setBusy(true);
    setError(null);
    setDraft("");
    setSources([]);
    setEditing(false);
    const controller = new AbortController();
    abortRef.current = controller;
    let text = "";
    try {
      await stream(
        "/drafting/generate",
        { template_id: templateId, fields: values, language, instructions },
        {
          sources: setSources,
          delta: (d) => {
            text += d.text;
            setDraft(text);
          },
          error: (d) => {
            throw new Error(d.message);
          },
        },
        controller.signal,
      );
    } catch (e) {
      if (e.name !== "AbortError") setError(e);
    } finally {
      setBusy(false);
    }
  }

  const visible = templates.filter((t) => persona === "advocate" || persona === "judge" || t.audience.includes(persona) || t.id === templateId);

  return (
    <div>
      <PageHeader icon={FileSignature} title="Drafting assistant" subtitle="Generate a first draft in standard Indian format, grounded in the relevant provisions. Review and edit before you use it." />
      <div className="draft-layout">
        <Card className="draft-form">
          <Field label="Document">
            <select value={templateId} onChange={(e) => setTemplateId(e.target.value)}>
              {visible.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </Field>
          {template && <p className="muted small">{template.description}</p>}
          {template?.fields.map((f) => (
            <Field key={f.id} label={f.label} required={f.required}>
              {f.type === "textarea" ? (
                <textarea rows={3} value={values[f.id] || ""} onChange={(e) => setValue(f.id, e.target.value)} />
              ) : (
                <input value={values[f.id] || ""} onChange={(e) => setValue(f.id, e.target.value)} />
              )}
            </Field>
          ))}
          <Field label="Anything else? (tone, extra prayers, language)">
            <input value={instructions} onChange={(e) => setInstructions(e.target.value)} placeholder="e.g. Keep it short; add a prayer for costs" />
          </Field>
          <p className="muted small">Do not enter Aadhaar, PAN, passport, licence or card numbers — drafts use placeholders for ID proof.</p>
          {busy ? (
            <button className="btn btn-ghost btn-block" onClick={() => abortRef.current?.abort()}>
              <Square size={15} /> Stop
            </button>
          ) : (
            <button className="btn btn-primary btn-block" onClick={generate} disabled={!template || missing.length > 0}>
              <Wand2 size={16} /> {missing.length ? `Fill ${missing.length} required field(s)` : "Generate draft"}
            </button>
          )}
        </Card>

        <Card
          className="draft-output"
          title={template?.label || "Draft"}
          actions={
            draft && !busy ? (
              <div className="row gap">
                <button className="icon-btn" title={editing ? "Preview" : "Edit"} onClick={() => setEditing(!editing)}>
                  <Pencil size={15} />
                </button>
                <button
                  className="icon-btn"
                  title="Copy"
                  onClick={async () => {
                    setCopied(await copy(draft));
                    setTimeout(() => setCopied(false), 1500);
                  }}
                >
                  <Copy size={15} />
                </button>
                <button className="icon-btn" title="Download .md" onClick={() => download(`${templateId}.md`, draft)}>
                  <Download size={15} />
                </button>
                <button className="icon-btn" title="Print / save as PDF" onClick={() => window.print()}>
                  <Printer size={15} />
                </button>
              </div>
            ) : null
          }
        >
          {copied && <span className="badge badge-ok">Copied</span>}
          <ErrorBox error={error} />
          <PrivacyNotice notice={notice} />
          {!draft && !busy && <p className="muted">Fill in the facts and press Generate. The draft streams here and can be edited.</p>}
          {busy && !draft && <Spinner label="Finding provisions and drafting…" />}
          {editing ? (
            <textarea className="draft-editor" value={draft} onChange={(e) => setDraft(e.target.value)} />
          ) : (
            draft && (
              <div className="printable">
                <Markdown sources={sources}>{draft}</Markdown>
              </div>
            )
          )}
          {draft && <Sources sources={sources} title="Provisions consulted" compact />}
          {draft && <Disclaimer />}
        </Card>
      </div>
    </div>
  );
}
