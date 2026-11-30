const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

function headers() {
  let persona = "citizen";
  try {
    persona = JSON.parse(localStorage.getItem("ns.settings") || "{}").persona || "citizen";
  } catch {
    /* storage unavailable */
  }
  return { "Content-Type": "application/json", "X-Persona": persona };
}

async function errorFrom(res) {
  let detail = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail)) detail = body.detail.map((d) => d.msg).join("; ");
  } catch {
    /* non-JSON error body */
  }
  return new Error(detail);
}

export async function get(path, params) {
  const query = params
    ? "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")).toString()
    : "";
  const res = await fetch(`${API_BASE}${path}${query}`, { headers: headers() });
  if (!res.ok) throw await errorFrom(res);
  return res.json();
}

export async function post(path, body, method = "POST") {
  const res = await fetch(`${API_BASE}${path}`, { method, headers: headers(), body: body === undefined ? undefined : JSON.stringify(body) });
  if (!res.ok) throw await errorFrom(res);
  if (res.status === 204) return null;
  return res.json();
}

export const patch = (path, body) => post(path, body, "PATCH");
export const del = (path) => post(path, undefined, "DELETE");

export async function upload(file) {
  const form = new FormData();
  form.append("file", file);
  const h = headers();
  delete h["Content-Type"];
  const res = await fetch(`${API_BASE}/documents/extract`, { method: "POST", headers: h, body: form });
  if (!res.ok) throw await errorFrom(res);
  return res.json();
}

/**
 * POST and consume a server-sent-event stream.
 * handlers: { [eventName]: (data) => void }. Resolves when the stream ends.
 */
export async function stream(path, body, handlers, signal) {
  const res = await fetch(`${API_BASE}${path}`, { method: "POST", headers: headers(), body: JSON.stringify(body), signal });
  if (!res.ok) throw await errorFrom(res);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let index;
    while ((index = buffer.indexOf("\n\n")) >= 0) {
      const block = buffer.slice(0, index);
      buffer = buffer.slice(index + 2);
      let event = "message";
      let data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event: ")) event = line.slice(7).trim();
        else if (line.startsWith("data: ")) data += line.slice(6);
      }
      if (!data) continue;
      let parsed;
      try {
        parsed = JSON.parse(data);
      } catch {
        parsed = data;
      }
      handlers[event]?.(parsed);
    }
  }
}

// Kept for backwards compatibility with the original chat client.
export async function sendChat(messages) {
  return (await post("/flows/chat", { messages })).answer;
}
