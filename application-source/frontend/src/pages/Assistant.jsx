import { useEffect, useRef, useState } from "react";
import { Copy, Mic, MicOff, MessageSquare, Plus, RotateCcw, Send, Square, Trash2, Volume2 } from "lucide-react";
import { stream } from "../api.js";
import Markdown from "../components/Markdown.jsx";
import Sources from "../components/Sources.jsx";
import { Disclaimer, ErrorBox, PrivacyNotice, useCopy } from "../components/ui.jsx";
import { usePersisted, useSettings } from "../lib/store.jsx";

const SUGGESTIONS = [
  "What is the punishment for theft under BNS?",
  "How do I file an FIR, and what if police refuse?",
  "What are my rights if arrested?",
  "मेरे पति दहेज के लिए परेशान करते हैं, मैं क्या करूँ?",
  "Explain Article 21 of the Constitution",
  "Cheque bounce: what is the notice period?",
];

const newSession = () => ({ id: crypto.randomUUID?.() || String(Date.now()), title: "New conversation", messages: [], updated: Date.now() });

const SPEECH_LANG = { Hindi: "hi-IN", Marathi: "mr-IN", Bengali: "bn-IN", Tamil: "ta-IN", Telugu: "te-IN", Kannada: "kn-IN", Malayalam: "ml-IN", Gujarati: "gu-IN", Punjabi: "pa-IN", Urdu: "ur-IN" };

export default function Assistant({ query }) {
  const { persona, language } = useSettings();
  const [sessions, setSessions] = usePersisted("chats", [newSession()]);
  const [activeId, setActiveId] = usePersisted("chat.active", null);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [listening, setListening] = useState(false);
  const abortRef = useRef(null);
  const endRef = useRef(null);
  const recRef = useRef(null);
  const copy = useCopy();
  const autoSent = useRef(false);

  const active = sessions.find((s) => s.id === activeId) || sessions[0];
  const messages = active?.messages || [];

  const saveMessages = (id, updater) =>
    setSessions((all) =>
      all.map((s) => {
        if (s.id !== id) return s;
        const msgs = typeof updater === "function" ? updater(s.messages) : updater;
        const firstUser = msgs.find((m) => m.role === "user");
        return { ...s, messages: msgs, updated: Date.now(), title: firstUser ? firstUser.content.slice(0, 60) : s.title };
      }),
    );

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, messages[messages.length - 1]?.content]);

  useEffect(() => {
    const q = query.get("q");
    if (q && !autoSent.current) {
      autoSent.current = true;
      const fresh = newSession();
      setSessions((all) => [fresh, ...all]);
      setActiveId(fresh.id);
      setTimeout(() => submit(q, fresh.id, []), 0);
      window.history.replaceState(null, "", "#/assistant");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submit(text, sessionId = active.id, base = messages) {
    const content = text.trim();
    if (!content || busy) return;
    const history = [...base, { role: "user", content }];
    const pending = { role: "assistant", content: "", sources: [], pending: true };
    saveMessages(sessionId, [...history, pending]);
    setInput("");
    setError(null);
    setNotice(null);
    setBusy(true);
    const controller = new AbortController();
    abortRef.current = controller;
    let answer = "";
    let sources = [];
    const update = (patch) =>
      saveMessages(sessionId, (msgs) => [...msgs.slice(0, -1), { ...msgs[msgs.length - 1], ...patch }]);
    try {
      await stream(
        "/flows/chat/stream",
        { messages: history.map(({ role, content }) => ({ role, content })), persona, language },
        {
          privacy: (d) => setNotice(d.message),
          sources: (d) => {
            sources = d;
            update({ sources: d });
          },
          delta: (d) => {
            answer += d.text;
            update({ content: answer });
          },
          error: (d) => {
            throw new Error(d.message);
          },
          done: () => update({ pending: false }),
        },
        controller.signal,
      );
      update({ pending: false, content: answer || "_No answer was returned._", sources });
    } catch (e) {
      if (e.name === "AbortError") {
        update({ pending: false, content: answer + "\n\n_(stopped)_" });
      } else {
        setError(e);
        saveMessages(sessionId, (msgs) => (msgs[msgs.length - 1]?.content ? msgs.map((m, i) => (i === msgs.length - 1 ? { ...m, pending: false } : m)) : msgs.slice(0, -1)));
      }
    } finally {
      setBusy(false);
      abortRef.current = null;
    }
  }

  function regenerate() {
    const lastUser = [...messages].reverse().findIndex((m) => m.role === "user");
    if (lastUser < 0) return;
    const idx = messages.length - 1 - lastUser;
    submit(messages[idx].content, active.id, messages.slice(0, idx));
  }

  function toggleVoice() {
    const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Rec) {
      setError(new Error("Voice input is not supported in this browser."));
      return;
    }
    if (listening) {
      recRef.current?.stop();
      return;
    }
    const rec = new Rec();
    rec.lang = SPEECH_LANG[language] || "en-IN";
    rec.interimResults = true;
    rec.onresult = (e) => setInput(Array.from(e.results).map((r) => r[0].transcript).join(""));
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    recRef.current = rec;
    setListening(true);
    rec.start();
  }

  function speak(text) {
    if (!window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/[#*_`>[\]()]/g, "").replace(/\s\d{1,2}\s/g, " "));
    u.lang = SPEECH_LANG[language] || (/[ऀ-ॿ]/.test(text) ? "hi-IN" : "en-IN");
    window.speechSynthesis.speak(u);
  }

  const startNew = () => {
    const fresh = newSession();
    setSessions((all) => [fresh, ...all.filter((s) => s.messages.length)]);
    setActiveId(fresh.id);
  };

  const remove = (id) => {
    setSessions((all) => {
      const rest = all.filter((s) => s.id !== id);
      return rest.length ? rest : [newSession()];
    });
    if (id === active.id) setActiveId(null);
  };

  return (
    <div className="chat-layout">
      <aside className="chat-history">
        <button className="btn btn-primary btn-block" onClick={startNew}>
          <Plus size={16} /> New conversation
        </button>
        <div className="chat-list">
          {sessions
            .slice()
            .sort((a, b) => b.updated - a.updated)
            .map((s) => (
              <div key={s.id} className={s.id === active.id ? "chat-item active" : "chat-item"}>
                <button onClick={() => setActiveId(s.id)}>
                  <MessageSquare size={14} /> <span>{s.title}</span>
                </button>
                <button className="icon-btn" aria-label="Delete conversation" onClick={() => remove(s.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
        </div>
        <p className="muted small">Conversations are saved only in this browser.</p>
      </aside>

      <section className="chat-main">
        <div className="chat-scroll">
          {messages.length === 0 && (
            <div className="chat-empty">
              <img src="/logo.png" alt="" />
              <h2>Ask about Indian law</h2>
              <p className="muted">Answers cite the exact sections they rely on — click a number to read the source.</p>
              <div className="suggestions">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="suggestion" onClick={() => submit(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`msg msg-${m.role}`}>
              {m.role === "assistant" ? (
                <>
                  {m.pending && !m.content ? (
                    <div className="typing">
                      <span />
                      <span />
                      <span />
                      <em>{m.sources?.length ? `Reading ${m.sources.length} sources…` : "Searching the law…"}</em>
                    </div>
                  ) : (
                    <Markdown sources={m.sources}>{m.content}</Markdown>
                  )}
                  {!m.pending && m.content && (
                    <div className="msg-actions">
                      <button className="icon-btn" title="Copy" onClick={() => copy(m.content)}>
                        <Copy size={14} />
                      </button>
                      <button className="icon-btn" title="Read aloud" onClick={() => speak(m.content)}>
                        <Volume2 size={14} />
                      </button>
                      {i === messages.length - 1 && (
                        <button className="icon-btn" title="Regenerate" onClick={regenerate}>
                          <RotateCcw size={14} />
                        </button>
                      )}
                    </div>
                  )}
                  {m.sources?.length > 0 && <Sources sources={m.sources} compact />}
                </>
              ) : (
                <div className="bubble">{m.content}</div>
              )}
            </div>
          ))}
          <ErrorBox error={error} onRetry={regenerate} />
          <div ref={endRef} />
        </div>

        <div className="composer-wrap">
          <PrivacyNotice notice={notice} />
          <div className="composer">
            <textarea
              rows={1}
              value={input}
              placeholder="Type your legal question… (Enter to send, Shift+Enter for a new line)"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  submit(input);
                }
              }}
            />
            <button className={`icon-btn ${listening ? "recording" : ""}`} onClick={toggleVoice} aria-label="Voice input" title="Voice input">
              {listening ? <MicOff size={18} /> : <Mic size={18} />}
            </button>
            {busy ? (
              <button className="btn btn-ghost" onClick={() => abortRef.current?.abort()}>
                <Square size={15} /> Stop
              </button>
            ) : (
              <button className="btn btn-primary" onClick={() => submit(input)} disabled={!input.trim()}>
                <Send size={15} /> Send
              </button>
            )}
          </div>
          <Disclaimer />
        </div>
      </section>
    </div>
  );
}
