import React from "react";
import ReactMarkdown from "react-markdown";
import { FileText } from "lucide-react";

interface MessageContentProps {
  content: string;
}

/**
 * Strip raw LaTeX delimiters/commands (e.g. $$...$$, \text{...}) so older or
 * occasional LaTeX output renders as clean readable text.
 */
function normalizeMath(text: string): string {
  return text
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, inner) =>
      `\n\`${inner.replace(/\\text\{([^}]*)\}/g, "$1").trim()}\`\n`
    )
    .replace(/\\text\{([^}]*)\}/g, "$1");
}

const CITATION_RE =
  /(\[[^\]]+\.(?:pdf|txt|docx|md)(?:\s*[,—-]\s*Page\s*\d+)?\]|\([^)]+\.(?:pdf|txt|docx|md)(?:\s*[,—-]\s*Page\s*\d+)?\))/gi;

function renderWithCitations(node: React.ReactNode): React.ReactNode {
  if (typeof node === "string") {
    const parts = node.split(CITATION_RE);
    if (parts.length === 1) return node;
    return parts.map((part, idx) => {
      if (CITATION_RE.test(part)) {
        CITATION_RE.lastIndex = 0;
        const clean = part.slice(1, -1).replace(/\*/g, "").trim();
        return (
          <span
            key={idx}
            className="inline-flex items-center gap-1 mx-0.5 px-1.5 py-0.5 rounded bg-sky-950/60 border border-sky-800/60 text-sky-300 text-[11px] font-medium align-baseline"
          >
            <FileText className="w-2.5 h-2.5 shrink-0 opacity-80" />
            {clean}
          </span>
        );
      }
      CITATION_RE.lastIndex = 0;
      return part;
    });
  }
  if (Array.isArray(node)) {
    return node.map((child, idx) => (
      <React.Fragment key={idx}>{renderWithCitations(child)}</React.Fragment>
    ));
  }
  return node;
}

export function MessageContent({ content }: MessageContentProps) {
  const cleaned = normalizeMath(content);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-zinc-200">
      <ReactMarkdown
        components={{
          p: ({ children }) => (
            <p className="leading-relaxed">{renderWithCitations(children)}</p>
          ),
          ul: ({ children }) => (
            <ul className="list-disc pl-5 space-y-1">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="list-decimal pl-5 space-y-1.5">{children}</ol>
          ),
          li: ({ children }) => (
            <li className="leading-relaxed">{renderWithCitations(children)}</li>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-zinc-100">
              {renderWithCitations(children)}
            </strong>
          ),
          em: ({ children }) => (
            <em className="italic text-zinc-300">
              {renderWithCitations(children)}
            </em>
          ),
          h1: ({ children }) => (
            <h1 className="text-base font-semibold text-zinc-100 pt-1">
              {children}
            </h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-sm font-semibold text-zinc-100 pt-1">
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-sm font-medium text-zinc-100 pt-1">
              {children}
            </h3>
          ),
          code: ({ children }) => (
            <code className="px-1.5 py-0.5 rounded bg-zinc-800/90 border border-zinc-700/60 text-zinc-100 text-xs font-mono">
              {children}
            </code>
          ),
          pre: ({ children }) => (
            <pre className="p-3 rounded-lg bg-zinc-950 border border-zinc-800 overflow-x-auto text-xs font-mono">
              {children}
            </pre>
          ),
        }}
      >
        {cleaned}
      </ReactMarkdown>
    </div>
  );
}
