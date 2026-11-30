import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

const KEY = "ns.settings";

function read(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function write(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* private mode or blocked storage */
  }
}

export const PERSONAS = [
  { id: "citizen", label: "Citizen", blurb: "Understand your rights and what to do next" },
  { id: "advocate", label: "Advocate", blurb: "Research, drafting and hearing preparation" },
  { id: "judge", label: "Judge", blurb: "Case briefs, evidence maps and decision support" },
  { id: "student", label: "Law student", blurb: "Learn the law with sources and cases" },
  { id: "admin", label: "Court admin", blurb: "Case readiness and backlog analytics" },
];

export const LANGUAGES = [
  "auto", "English", "Hindi", "Marathi", "Bengali", "Tamil", "Telugu", "Kannada", "Malayalam", "Gujarati", "Punjabi", "Odia", "Urdu", "Assamese",
];

const SettingsContext = createContext(null);

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(() => ({ persona: null, language: "auto", theme: "system", ...read(KEY, {}) }));

  useEffect(() => {
    write(KEY, settings);
    const root = document.documentElement;
    if (settings.theme === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", settings.theme);
  }, [settings]);

  const update = useCallback((patch) => setSettings((s) => ({ ...s, ...patch })), []);
  const value = useMemo(() => ({ ...settings, update }), [settings, update]);
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings() {
  return useContext(SettingsContext);
}

export function usePersisted(key, initial) {
  const [value, setValue] = useState(() => read(`ns.${key}`, initial));
  useEffect(() => {
    write(`ns.${key}`, value);
  }, [key, value]);
  return [value, setValue];
}

/** Minimal hash router: returns [path, navigate]. */
export function useHashRoute() {
  const get = () => window.location.hash.replace(/^#/, "") || "/";
  const [path, setPath] = useState(get);
  useEffect(() => {
    const onChange = () => {
      setPath(get());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return path;
}

export function navigate(to) {
  window.location.hash = to;
}
