import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useDocViewer } from "./DocViewer.jsx";

/** Markdown renderer that turns [n] citations into clickable source chips. */
export default function Markdown({ children, sources = [] }) {
  const { open } = useDocViewer();
  const text = String(children || "").replace(/\[(\d{1,2})\](?!\()/g, (m, n) =>
    sources[Number(n) - 1] ? `[${n}](#cite-${n})` : m,
  );
  return (
    <div className="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a({ href, children: label, ...rest }) {
            if (href?.startsWith("#cite-")) {
              const source = sources[Number(href.slice(6)) - 1];
              return (
                <button
                  type="button"
                  className="cite"
                  title={source ? `${source.label} — ${source.title}` : ""}
                  onClick={() => source && open(source.id)}
                >
                  {label}
                </button>
              );
            }
            return (
              <a href={href} target="_blank" rel="noreferrer" {...rest}>
                {label}
              </a>
            );
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
