const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export async function sendChat(messages) {
  const res = await fetch(`${API_BASE}/flows/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail);
  }
  return (await res.json()).answer;
}
