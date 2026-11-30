import { useEffect, useState } from "react";
import {
  ArrowLeftRight,
  BarChart3,
  BookOpen,
  ClipboardCheck,
  FileSignature,
  Gavel,
  Home as HomeIcon,
  Info,
  Landmark,
  Menu,
  MessageSquare,
  Moon,
  Search,
  Stethoscope,
  Sun,
  Swords,
  X,
} from "lucide-react";
import { DocViewerProvider } from "./components/DocViewer.jsx";
import { LANGUAGES, PERSONAS, navigate, useHashRoute, useSettings } from "./lib/store.jsx";
import Home from "./pages/Home.jsx";
import Assistant from "./pages/Assistant.jsx";
import Analyzer from "./pages/Analyzer.jsx";
import Library from "./pages/Library.jsx";
import Converter from "./pages/Converter.jsx";
import Research from "./pages/Research.jsx";
import Drafting from "./pages/Drafting.jsx";
import HearingPrep from "./pages/HearingPrep.jsx";
import JudgeAssistant from "./pages/JudgeAssistant.jsx";
import Courtroom from "./pages/Courtroom.jsx";
import Readiness from "./pages/Readiness.jsx";
import CourtAdmin from "./pages/CourtAdmin.jsx";
import About from "./pages/About.jsx";

export const NAV = [
  { path: "/", label: "Home", icon: HomeIcon, page: Home },
  { path: "/assistant", label: "Ask Nyay Sahayak", icon: MessageSquare, page: Assistant },
  { path: "/analyze", label: "Analyse my issue", icon: Stethoscope, page: Analyzer },
  { path: "/library", label: "Law library", icon: BookOpen, page: Library },
  { path: "/converter", label: "IPC → BNS converter", icon: ArrowLeftRight, page: Converter },
  { path: "/research", label: "Research engine", icon: Search, page: Research },
  { path: "/drafting", label: "Drafting", icon: FileSignature, page: Drafting },
  { path: "/hearing", label: "Hearing prep", icon: Landmark, page: HearingPrep },
  { path: "/judge", label: "Judge assistant", icon: Gavel, page: JudgeAssistant },
  { path: "/courtroom", label: "Courtroom simulation", icon: Swords, page: Courtroom },
  { path: "/readiness", label: "Case readiness", icon: ClipboardCheck, page: Readiness },
  { path: "/court", label: "Court dashboard", icon: BarChart3, page: CourtAdmin },
  { path: "/about", label: "Sources & responsible AI", icon: Info, page: About },
];

// Primary tools per persona, in order; everything else is under "More tools".
export const PERSONA_NAV = {
  citizen: ["/", "/assistant", "/analyze", "/library", "/converter", "/drafting", "/readiness"],
  advocate: ["/", "/assistant", "/research", "/drafting", "/hearing", "/courtroom", "/readiness", "/converter", "/library"],
  judge: ["/", "/judge", "/research", "/courtroom", "/court", "/library", "/converter", "/assistant"],
  student: ["/", "/assistant", "/library", "/converter", "/research", "/courtroom", "/analyze"],
  admin: ["/", "/court", "/readiness", "/library", "/assistant"],
};

function PersonaGate() {
  const { update } = useSettings();
  return (
    <div className="gate">
      <div className="gate-card">
        <img src="/logo.png" alt="" className="gate-logo" />
        <h1>Nyay Sahayak</h1>
        <p className="lede">AI-assisted access to Indian law — grounded in the official text of 33 Acts, the Constitution and landmark judgments.</p>
        <h2>How will you use it?</h2>
        <div className="persona-grid">
          {PERSONAS.map((p) => (
            <button key={p.id} className="persona-card" onClick={() => update({ persona: p.id })}>
              <strong>{p.label}</strong>
              <span>{p.blurb}</span>
            </button>
          ))}
        </div>
        <p className="muted small">You can switch role at any time. Role selection tailors the tools and tone; it is not a login.</p>
      </div>
    </div>
  );
}

function Sidebar({ path, open, onClose }) {
  const { persona } = useSettings();
  const primary = PERSONA_NAV[persona] || PERSONA_NAV.citizen;
  const items = primary.map((p) => NAV.find((n) => n.path === p));
  const more = NAV.filter((n) => !primary.includes(n.path));
  const active = (p) => (p === "/" ? path === "/" : path.startsWith(p));

  const link = (n) => (
    <a key={n.path} href={`#${n.path}`} className={active(n.path) ? "nav-link active" : "nav-link"} onClick={onClose}>
      <n.icon size={17} aria-hidden />
      <span>{n.label}</span>
    </a>
  );

  return (
    <>
      {open && <div className="sidebar-backdrop" onClick={onClose} />}
      <nav className={`sidebar ${open ? "open" : ""}`} aria-label="Main">
        <a className="brand" href="#/" onClick={onClose}>
          <img src="/logo.png" alt="" />
          <span>
            <strong>Nyay Sahayak</strong>
            <small>न्याय सहायक</small>
          </span>
        </a>
        <div className="nav-group">{items.map(link)}</div>
        <div className="nav-heading">More tools</div>
        <div className="nav-group">{more.map(link)}</div>
        <div className="sidebar-foot">
          <a href="tel:15100" className="helpline">
            Free legal aid <strong>15100</strong>
          </a>
          <a href="tel:112" className="helpline">
            Emergency <strong>112</strong>
          </a>
        </div>
      </nav>
    </>
  );
}

function TopBar({ onMenu }) {
  const { persona, language, theme, update } = useSettings();
  const dark = theme === "dark" || (theme === "system" && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  return (
    <div className="topbar">
      <button className="icon-btn menu-btn" onClick={onMenu} aria-label="Open menu">
        <Menu size={20} />
      </button>
      <div className="topbar-spacer" />
      <label className="select-inline" title="Your role">
        <span>Role</span>
        <select value={persona} onChange={(e) => update({ persona: e.target.value })}>
          {PERSONAS.map((p) => (
            <option key={p.id} value={p.id}>
              {p.label}
            </option>
          ))}
        </select>
      </label>
      <label className="select-inline" title="Answer language">
        <span>Language</span>
        <select value={language} onChange={(e) => update({ language: e.target.value })}>
          {LANGUAGES.map((l) => (
            <option key={l} value={l}>
              {l === "auto" ? "Auto (match my question)" : l}
            </option>
          ))}
        </select>
      </label>
      <button className="icon-btn" onClick={() => update({ theme: dark ? "light" : "dark" })} aria-label="Toggle dark mode">
        {dark ? <Sun size={18} /> : <Moon size={18} />}
      </button>
    </div>
  );
}

export default function App() {
  const { persona } = useSettings();
  const route = useHashRoute();
  const [menuOpen, setMenuOpen] = useState(false);
  const [path, query] = route.split("?");
  const match = [...NAV].sort((a, b) => b.path.length - a.path.length).find((n) => (n.path === "/" ? path === "/" : path.startsWith(n.path)));
  const Page = match?.page || Home;

  useEffect(() => {
    document.title = match && match.path !== "/" ? `${match.label} · Nyay Sahayak` : "Nyay Sahayak";
  }, [match]);

  if (!persona) return <PersonaGate />;

  return (
    <DocViewerProvider>
      <div className="shell">
        <Sidebar path={path} open={menuOpen} onClose={() => setMenuOpen(false)} />
        <div className="main">
          <TopBar onMenu={() => setMenuOpen(true)} />
          <main className="content" key={path}>
            <Page path={path} query={new URLSearchParams(query || "")} navigate={navigate} />
          </main>
        </div>
        {menuOpen && (
          <button className="icon-btn close-menu" onClick={() => setMenuOpen(false)} aria-label="Close menu">
            <X size={20} />
          </button>
        )}
      </div>
    </DocViewerProvider>
  );
}
