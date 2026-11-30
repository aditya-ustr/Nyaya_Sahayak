import { useEffect, useMemo, useState } from "react";
import { ArrowLeftRight, ArrowRight, FileSearch, Table } from "lucide-react";
import { get, post } from "../api.js";
import { useDocViewer } from "../components/DocViewer.jsx";
import { Badge, Card, Empty, ErrorBox, Field, PageHeader, PrivacyNotice, Spinner, Tabs } from "../components/ui.jsx";

const ACTS = ["IPC", "CrPC", "IEA", "BNS", "BNSS", "BSA"];
const POPULAR = [
  ["IPC", "302"], ["IPC", "420"], ["IPC", "498A"], ["IPC", "376"], ["IPC", "379"], ["IPC", "124A"], ["IPC", "306"], ["IPC", "354"],
  ["CrPC", "154"], ["CrPC", "438"], ["CrPC", "125"], ["CrPC", "482"], ["IEA", "65B"], ["BNS", "103"],
];

export default function Converter() {
  const [tab, setTab] = useState("single");
  return (
    <div>
      <PageHeader icon={ArrowLeftRight} title="Old ↔ new criminal law converter" subtitle="IPC → BNS, CrPC → BNSS and Evidence Act → BSA (and back), from the official correspondence tables." />
      <Tabs
        value={tab}
        onChange={setTab}
        tabs={[
          { id: "single", label: "Convert a section", icon: ArrowLeftRight },
          { id: "text", label: "Convert a document", icon: FileSearch },
          { id: "table", label: "Full table", icon: Table },
        ]}
      />
      {tab === "single" && <Single />}
      {tab === "text" && <FromText />}
      {tab === "table" && <FullTable />}
    </div>
  );
}

function Single() {
  const [act, setAct] = useState("IPC");
  const [section, setSection] = useState("420");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { open } = useDocViewer();

  async function run(a = act, s = section) {
    setBusy(true);
    setError(null);
    try {
      setResult(await get("/mappings/convert", { act: a, section: s }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <>
      <Card>
        <form
          className="row wrap gap end"
          onSubmit={(e) => {
            e.preventDefault();
            run();
          }}
        >
          <Field label="Act">
            <select value={act} onChange={(e) => setAct(e.target.value)}>
              {ACTS.map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </Field>
          <Field label="Section">
            <input value={section} onChange={(e) => setSection(e.target.value)} placeholder="e.g. 498A" style={{ width: 120 }} />
          </Field>
          <button className="btn btn-primary" disabled={!section.trim() || busy}>
            Convert
          </button>
        </form>
        <div className="chip-row">
          {POPULAR.map(([a, s]) => (
            <button
              key={a + s}
              className="chip"
              onClick={() => {
                setAct(a);
                setSection(s);
                run(a, s);
              }}
            >
              {a} {s}
            </button>
          ))}
        </div>
      </Card>
      <ErrorBox error={error} />
      {busy && <Spinner />}
      {result && (
        <div className="convert-result">
          <Card className="convert-side">
            <div className="eyebrow">{result.direction === "old_to_new" ? "Old law" : "New law"}</div>
            {result.source ? (
              <>
                <h2 className="big">
                  {result.source.label} — {result.source.title}
                </h2>
                <div className="law-text clamp">{result.source.text}</div>
                <button className="btn btn-ghost btn-sm" onClick={() => open(result.source.id)}>
                  Read full section
                </button>
              </>
            ) : (
              <p className="muted">{result.query} is not in the bundled text.</p>
            )}
          </Card>
          <div className="convert-arrow">
            <ArrowRight size={28} />
          </div>
          <Card className="convert-side">
            <div className="eyebrow">{result.direction === "old_to_new" ? "New law (from 1 July 2024)" : "Old law (before 1 July 2024)"}</div>
            {result.results.length === 0 && <Empty title="No mapping found">This section has no entry in the official table.</Empty>}
            {result.results.map((r, i) => (
              <div key={i} className="convert-target">
                {r.target ? (
                  <>
                    <h2 className="big">
                      {r.target.label} — {r.target.title}
                    </h2>
                    {r.note && <p className="callout callout-info small">{r.note}</p>}
                    <div className="law-text clamp">{r.target.text}</div>
                    {r.target.punishment_summary && (
                      <div className="kv">
                        <span>Punishment</span>
                        <strong>{r.target.punishment_summary}</strong>
                      </div>
                    )}
                    <button className="btn btn-ghost btn-sm" onClick={() => open(r.target.id)}>
                      Read full section
                    </button>
                  </>
                ) : (
                  <>
                    <h2 className="big">No equivalent</h2>
                    <p className="callout callout-warn small">{r.note}</p>
                  </>
                )}
                {r.corrected && (
                  <Badge tone="info" title="The upstream table pairs this with a neighbouring section; corrected by Nyay Sahayak after checking section headings.">
                    corrected mapping
                  </Badge>
                )}
              </div>
            ))}
          </Card>
        </div>
      )}
    </>
  );
}

function FromText() {
  const [text, setText] = useState("FIR registered under Sections 323, 504, 506 and 34 IPC. Accused also charged u/s 66D IT Act. Bail sought under Section 438 CrPC.");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { open } = useDocViewer();

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setResult(await post("/mappings/extract", { text }));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Card>
        <Field label="Paste an FIR, charge-sheet, order or any text" hint="Every section citation is detected and converted to the new code.">
          <textarea rows={6} value={text} onChange={(e) => setText(e.target.value)} />
        </Field>
        <button className="btn btn-primary" onClick={run} disabled={busy || !text.trim()}>
          {busy ? <Spinner label="Converting…" /> : "Find and convert citations"}
        </button>
      </Card>
      <ErrorBox error={error} />
      <PrivacyNotice notice={result?.privacy_notice} />
      {result && (
        <Card title={`${result.citations.length} citation(s) found`}>
          {result.citations.length === 0 && <p className="muted">No section references detected.</p>}
          <table className="table">
            <thead>
              <tr>
                <th>Found in text</th>
                <th>Provision</th>
                <th>Equivalent</th>
              </tr>
            </thead>
            <tbody>
              {result.citations.map((c, i) => (
                <tr key={i}>
                  <td className="muted small">{c.raw}</td>
                  <td>
                    {c.doc_id ? (
                      <button className="link" onClick={() => open(c.doc_id)}>
                        {c.act_short} {c.section}
                      </button>
                    ) : (
                      `${c.act_short} ${c.section}`
                    )}
                    {c.title && <div className="muted small">{c.title}</div>}
                  </td>
                  <td>
                    {c.equivalents.length === 0 && <span className="muted">{c.direction ? "No equivalent" : "Not a mapped code"}</span>}
                    {c.equivalents.map((e, j) => (
                      <div key={j}>
                        {e.doc_id ? (
                          <button className="link" onClick={() => open(e.doc_id)}>
                            {e.label}
                          </button>
                        ) : (
                          e.label || "—"
                        )}
                        {e.title && <span className="muted small"> {e.title}</span>}
                        {e.note && <div className="muted small">{e.note}</div>}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}

function FullTable() {
  const [oldAct, setOldAct] = useState("IPC");
  const [rows, setRows] = useState(null);
  const [filter, setFilter] = useState("");
  const { open } = useDocViewer();
  useEffect(() => {
    setRows(null);
    get("/mappings/table", { old_act: oldAct }).then(setRows).catch(() => setRows([]));
  }, [oldAct]);
  const shown = useMemo(() => {
    const f = filter.trim().toLowerCase();
    return (rows || []).filter((r) => !f || `${r.old_section} ${r.old_title} ${r.new_section} ${r.new_title}`.toLowerCase().includes(f));
  }, [rows, filter]);
  return (
    <Card>
      <div className="row wrap gap end">
        <Field label="Old code">
          <select value={oldAct} onChange={(e) => setOldAct(e.target.value)}>
            <option value="IPC">IPC → BNS</option>
            <option value="CrPC">CrPC → BNSS</option>
            <option value="IEA">Evidence Act → BSA</option>
          </select>
        </Field>
        <Field label="Filter">
          <input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="section or words" />
        </Field>
        <span className="muted small">{shown.length} rows</span>
      </div>
      {!rows && <Spinner />}
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Old</th>
              <th>Heading</th>
              <th>New</th>
              <th>Heading</th>
            </tr>
          </thead>
          <tbody>
            {shown.slice(0, 400).map((r, i) => (
              <tr key={i}>
                <td>
                  <button className="link" onClick={() => open(r.old_id)}>
                    {r.old_act} {r.old_section}
                  </button>
                </td>
                <td className="small">{r.old_title}</td>
                <td>
                  {r.new_id ? (
                    <button className="link" onClick={() => open(r.new_id)}>
                      {r.new_act} {r.new_section}
                    </button>
                  ) : (
                    <span className="muted">—</span>
                  )}
                </td>
                <td className="small">{r.new_title || <span className="muted">{r.note}</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {shown.length > 400 && <p className="muted small">Showing the first 400 rows — use the filter to narrow down.</p>}
    </Card>
  );
}
