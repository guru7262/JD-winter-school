import React from "react";
import ReactMarkdown from "react-markdown";
import { FileText } from "lucide-react";
import type { SourceRef } from "../types";
import { api } from "../services/api";

interface MessageContentProps {
  content: string;
  sources?: SourceRef[];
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

function findFilePath(cleanCitation: string, sources?: SourceRef[]): string | undefined {
  if (!sources?.length) return undefined;
  const lower = cleanCitation.toLowerCase();
  const match = sources.find(
    (s) => s.file_path && lower.includes(s.filename.toLowerCase())
  );
  return match?.file_path;
}

async function openSourceFile(filePath: string): Promise<void> {
  if (window.electronAPI?.openFile) {
    const err = await window.electronAPI.openFile(filePath);
    if (!err) return;
  }
  await api.openFile(filePath).catch(() => {});
}

function renderWithCitations(
  node: React.ReactNode,
  sources?: SourceRef[]
): React.ReactNode {
  if (typeof node === "string") {
    const parts = node.split(CITATION_RE);
    if (parts.length === 1) return node;
    return parts.map((part, idx) => {
      if (CITATION_RE.test(part)) {
        CITATION_RE.lastIndex = 0;
        const clean = part.slice(1, -1).replace(/\*/g, "").trim();
        const filePath = findFilePath(clean, sources);
        const canOpen = Boolean(filePath);
        return (
          <button
            key={idx}
            type="button"
            disabled={!canOpen}
            onClick={() => filePath && void openSourceFile(filePath)}
            title={canOpen ? `Open ${filePath}` : clean}
            className={`inline-flex items-center gap-1 mx-0.5 px-1.5 py-0.5 rounded bg-sky-950/60 border border-sky-800/60 text-sky-300 text-[11px] font-medium align-baseline ${
              canOpen
                ? "hover:bg-sky-900/70 hover:border-sky-700 cursor-pointer transition-colors"
                : "cursor-default"
            }`}
          >
            <FileText className="w-2.5 h-2.5 shrink-0 opacity-80" />
            {clean}
          </button>
        );
      }
      CITATION_RE.lastIndex = 0;
      return part;
    });
  }
  if (Array.isArray(node)) {
    return node.map((child, idx) => (
      <React.Fragment key={idx}>
        {renderWithCitations(child, sources)}
      </React.Fragment>
    ));
  }
  return node;
}

export function MessageContent({ content, sources }: MessageContentProps) {
  const cleaned = normalizeMath(content);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-zinc-200">
      <ReactMarkdown
        components={{
          p: ({ children }) => (
            <p className="leading-relaxed">
              {renderWithCitations(children, sources)}
            </p>
          ),
          ul: ({ children }) => (
            <ul className="list-disc pl-5 space-y-1">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="list-decimal pl-5 space-y-1.5">{children}</ol>
          ),
          li: ({ children }) => (
            <li className="leading-relaxed">
              {renderWithCitations(children, sources)}
            </li>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-zinc-100">
              {renderWithCitations(children, sources)}
            </strong>
          ),
          em: ({ children }) => (
            <em className="italic text-zinc-300">
              {renderWithCitations(children, sources)}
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
