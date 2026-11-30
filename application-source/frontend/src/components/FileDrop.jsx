import { useRef, useState } from "react";
import { FileUp, X } from "lucide-react";
import { upload } from "../api.js";
import { ErrorBox, PrivacyNotice, Spinner } from "./ui.jsx";

/**
 * Upload PDFs / DOCX / TXT / images (OCR) or paste text. Calls onChange with
 * [{name, text, method, entities}].
 */
export default function FileDrop({ documents, onChange, max = 6, hint }) {
  const input = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [over, setOver] = useState(false);

  async function handle(files) {
    setError(null);
    setBusy(true);
    const next = [...documents];
    try {
      for (const file of Array.from(files).slice(0, max - documents.length)) {
        const result = await upload(file);
        if (result.privacy_notice) setNotice(result.privacy_notice);
        next.push(result);
      }
      onChange(next);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div
        className={`dropzone ${over ? "over" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          handle(e.dataTransfer.files);
        }}
        onClick={() => input.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
      >
        <FileUp size={22} aria-hidden />
        <div>
          <strong>Drop files or click to upload</strong>
          <div className="muted small">{hint || "PDF, DOCX, TXT, or photos of documents (PNG/JPG, read with OCR). Up to 15 MB each."}</div>
        </div>
        <input
          ref={input}
          type="file"
          hidden
          multiple
          accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg,.webp"
          onChange={(e) => {
            handle(e.target.files);
            e.target.value = "";
          }}
        />
      </div>
      {busy && <Spinner label="Reading document…" />}
      <ErrorBox error={error} />
      <PrivacyNotice notice={notice} />
      {documents.length > 0 && (
        <ul className="file-list">
          {documents.map((d, i) => (
            <li key={i}>
              <span>
                <strong>{d.name}</strong>{" "}
                <span className="muted small">
                  {d.method?.toUpperCase()} · {(d.chars ?? d.text?.length ?? 0).toLocaleString()} chars
                  {d.entities?.citations?.length ? ` · ${d.entities.citations.length} citations` : ""}
                  {d.entities?.dates?.length ? ` · ${d.entities.dates.length} dates` : ""}
                </span>
              </span>
              <button className="icon-btn" aria-label={`Remove ${d.name}`} onClick={() => onChange(documents.filter((_, j) => j !== i))}>
                <X size={15} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
