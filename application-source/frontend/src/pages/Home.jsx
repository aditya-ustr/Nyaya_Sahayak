import { useEffect, useState } from "react";
import { ArrowRight, Phone, Search, Sparkles } from "lucide-react";
import { get } from "../api.js";
import { NAV, PERSONA_NAV } from "../App.jsx";
import { PERSONAS, useSettings } from "../lib/store.jsx";

const QUESTIONS = {
  citizen: [
    "Police refused to register my FIR. What can I do?",
    "Someone cheated me online through UPI. How do I get my money back?",
    "My landlord is not returning my security deposit",
    "What are my rights if I am arrested?",
  ],
  advocate: [
    "Ingredients of cheating under BNS 318 and how it differs from criminal breach of trust",
    "Is a 65B / BSA 63 certificate mandatory for WhatsApp chats?",
    "Limitation for filing a cheque bounce complaint",
    "Grounds for quashing an FIR under BNSS 528",
  ],
  judge: [
    "Rarest of rare doctrine and the sentencing balance-sheet",
    "Presumptions under NI Act s.139 and how they are rebutted",
    "When can interim compensation be ordered under s.143A NI Act?",
    "Safeguards before authorising detention under BNSS 187",
  ],
  student: [
    "Explain the basic structure doctrine with cases",
    "What changed when BNS replaced the IPC?",
    "Difference between culpable homicide and murder",
    "Explain Article 21 and how its meaning expanded",
  ],
  admin: [
    "What documents are needed to file a consumer complaint?",
    "What are the common reasons for adjournments in cheque bounce cases?",
    "Time limits for filing a motor accident claim",
    "What is pre-institution mediation for commercial suits?",
  ],
};

export default function Home({ navigate }) {
  const { persona } = useSettings();
  const [meta, setMeta] = useState(null);
  const [q, setQ] = useState("");
  const role = PERSONAS.find((p) => p.id === persona);
  const tools = (PERSONA_NAV[persona] || []).filter((p) => p !== "/").map((p) => NAV.find((n) => n.path === p));

  useEffect(() => {
    get("/meta").then(setMeta).catch(() => {});
  }, []);

  const ask = (text) => navigate(`/assistant?q=${encodeURIComponent(text)}`);

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-text">
          <span className="eyebrow">
            <Sparkles size={14} /> For {role?.label.toLowerCase()}s
          </span>
          <h1>Indian law, explained and cited.</h1>
          <p>
            Ask in English, Hindi or any Indian language. Every answer is grounded in the official text of the BNS, BNSS, BSA,
            the Constitution and {meta ? meta.stats.acts - 4 : 29} other Acts, with links to the exact section.
          </p>
          <form
            className="hero-search"
            onSubmit={(e) => {
              e.preventDefault();
              if (q.trim()) ask(q.trim());
            }}
          >
            <Search size={18} aria-hidden />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Describe your situation or ask a legal question…" />
            <button className="btn btn-primary" disabled={!q.trim()}>
              Ask <ArrowRight size={16} />
            </button>
          </form>
          <div className="chip-row">
            {(QUESTIONS[persona] || QUESTIONS.citizen).map((s) => (
              <button key={s} className="chip" onClick={() => ask(s)}>
                {s}
              </button>
            ))}
          </div>
        </div>
        {meta && (
          <div className="hero-stats">
            <div>
              <strong>{meta.stats.sections.toLocaleString()}</strong>
              <span>sections &amp; articles</span>
            </div>
            <div>
              <strong>{meta.stats.acts}</strong>
              <span>Acts + Constitution</span>
            </div>
            <div>
              <strong>{meta.stats.mappings.toLocaleString()}</strong>
              <span>IPC/CrPC/IEA → new-code mappings</span>
            </div>
            <div>
              <strong>{meta.stats.cases}</strong>
              <span>landmark judgments</span>
            </div>
          </div>
        )}
      </section>

      <h2 className="section-title">Your tools</h2>
      <div className="tool-grid">
        {tools.map((t) => (
          <a key={t.path} href={`#${t.path}`} className="tool-card">
            <t.icon size={22} aria-hidden />
            <strong>{t.label}</strong>
            <span>{TOOL_BLURB[t.path]}</span>
          </a>
        ))}
      </div>

      <div className="two-col">
        <section className="card">
          <div className="card-head">
            <h2>New criminal laws since 1 July 2024</h2>
          </div>
          <div className="law-change">
            <div>
              <span className="old">IPC, 1860</span> <ArrowRight size={14} /> <strong>Bharatiya Nyaya Sanhita, 2023</strong>
            </div>
            <div>
              <span className="old">CrPC, 1973</span> <ArrowRight size={14} /> <strong>Bharatiya Nagarik Suraksha Sanhita, 2023</strong>
            </div>
            <div>
              <span className="old">Evidence Act, 1872</span> <ArrowRight size={14} /> <strong>Bharatiya Sakshya Adhiniyam, 2023</strong>
            </div>
          </div>
          <p className="muted small">
            Offences committed before 1 July 2024 are still tried under the old codes. Use the converter to find the new section for
            any old one, e.g. IPC 420 → BNS 318.
          </p>
          <a className="btn btn-ghost btn-sm" href="#/converter">
            Open converter <ArrowRight size={14} />
          </a>
        </section>
        <section className="card">
          <div className="card-head">
            <h2>
              <Phone size={17} /> Helplines
            </h2>
          </div>
          <ul className="helplines">
            {(meta?.helplines || []).map((h) => (
              <li key={h.number}>
                <a href={`tel:${h.number}`}>{h.number}</a>
                <span>{h.label}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}

export const TOOL_BLURB = {
  "/assistant": "Chat about any legal question; answers cite the exact sections.",
  "/analyze": "Describe a problem; get laws, rights, filing steps and documents.",
  "/library": "Browse and search 33 Acts and the Constitution, section by section.",
  "/converter": "Map IPC, CrPC and Evidence Act sections to BNS, BNSS and BSA.",
  "/research": "Statutes and precedents, with supporting and contradicting judgments.",
  "/drafting": "Generate legal notices, complaints, RTI and bail applications.",
  "/hearing": "Arguments, counter-arguments and likely questions from the bench.",
  "/judge": "Case summary, timeline, evidence map, contradictions, recommendation.",
  "/courtroom": "Rehearse a hearing with AI advocates and an AI judge.",
  "/readiness": "Readiness score, missing documents and adjournment risk.",
  "/court": "Backlog, hearing risk forecast and the case registry.",
  "/about": "Where the data comes from and how the AI is kept honest.",
};
