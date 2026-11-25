import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { sendChat } from "./api.js";

const SUGGESTIONS = [
  "What is the punishment for theft under BNS?",
  "How do I file an FIR?",
  "What are my rights if arrested?",
  "Explain Article 21 of the Constitution",
];

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function submit(text) {
    const content = text.trim();
    if (!content || loading) return;
    const next = [...messages, { role: "user", content }];
    setMessages(next);
    setInput("");
    setError("");
    setLoading(true);
    try {
      const answer = await sendChat(next);
      setMessages([...next, { role: "assistant", content: answer }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit(input);
    }
  }

  return (
    <div className="app">
      <header>
        <img className="logo" src="/logo.png" alt="Nyay Sahayak logo" />
        <div>
          <h1>Nyay Sahayak</h1>
          <p>Ask questions about Indian law</p>
        </div>
      </header>

      <main>
        {messages.length === 0 && (
          <div className="empty">
            <p>Try asking:</p>
            {SUGGESTIONS.map((s) => (
              <button key={s} onClick={() => submit(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.role === "assistant" ? (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
            ) : (
              m.content
            )}
          </div>
        ))}
        {loading && <div className="msg assistant typing">Thinking…</div>}
        {error && <div className="error">{error}</div>}
        <div ref={endRef} />
      </main>

      <footer>
        <div className="composer">
          <textarea
            rows={1}
            value={input}
            placeholder="Type your legal question…"
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
          />
          <button onClick={() => submit(input)} disabled={loading || !input.trim()}>
            Send
          </button>
        </div>
        <small>
          General information only, not legal advice. Consult a qualified advocate for your case.
        </small>
      </footer>
    </div>
  );
}
