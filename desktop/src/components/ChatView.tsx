import { useState, useRef, useEffect } from "react";
import { ArrowUp, FileText, Loader2, Sparkles } from "lucide-react";
import type { ChatMessage } from "../types";
import { MessageContent } from "./MessageContent";
import { api } from "../services/api";

interface ChatViewProps {
  messages: ChatMessage[];
  sending: boolean;
  error: string | null;
  hasFolder: boolean;
  hasApiKey: boolean;
  onSend: (question: string) => void;
  onOpenSettings: () => void;
}

export function ChatView({
  messages,
  sending,
  error,
  hasFolder,
  hasApiKey,
  onSend,
  onOpenSettings,
}: ChatViewProps) {
  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    setInput("");
    onSend(trimmed);
  };

  return (
    <div className="flex-1 flex flex-col h-screen bg-zinc-950">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center px-6 text-center max-w-lg mx-auto">
            <div className="w-10 h-10 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-center mb-4">
              <Sparkles className="w-5 h-5 text-zinc-300" />
            </div>
            <h1 className="text-lg font-medium text-zinc-100 mb-1.5">
              Ask your documents
            </h1>
            <p className="text-sm text-zinc-500 mb-6">
              Select a folder of PDF, TXT, DOCX, or Markdown files and ask
              questions grounded in your local knowledge base.
            </p>
            {(!hasApiKey || !hasFolder) && (
              <button
                onClick={onOpenSettings}
                className="px-3.5 py-2 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs text-zinc-200 transition-colors"
              >
                {!hasApiKey
                  ? "Configure Gemini API Key in Settings"
                  : "Select Document Folder in Settings"}
              </button>
            )}
          </div>
        ) : (
          <div className="max-w-3xl mx-auto px-6 py-8 space-y-6">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-zinc-800 text-zinc-100 whitespace-pre-wrap"
                      : "bg-zinc-900/70 border border-zinc-800/80 text-zinc-200"
                  }`}
                >
                  {msg.role === "user" ? (
                    msg.content
                  ) : (
                    <MessageContent content={msg.content} sources={msg.sources} />
                  )}
                </div>
                {msg.role === "assistant" && msg.sources?.length > 0 && (
                  <div className="mt-2 flex flex-wrap items-center gap-1.5 max-w-[85%]">
                    <span className="text-[11px] text-zinc-500 mr-0.5">
                      Sources:
                    </span>
                    {msg.sources.map((src, idx) => {
                      const canOpen = Boolean(src.file_path);
                      const handleOpen = async () => {
                        if (!src.file_path) return;
                        if (window.electronAPI?.openFile) {
                          const err = await window.electronAPI.openFile(src.file_path);
                          if (!err) return;
                        }
                        await api.openFile(src.file_path).catch(() => {});
                      };
                      return (
                        <button
                          key={idx}
                          type="button"
                          disabled={!canOpen}
                          onClick={() => void handleOpen()}
                          title={canOpen ? `Open ${src.file_path}` : src.label}
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-950/40 border border-sky-800/50 text-[11px] text-sky-300 ${
                            canOpen
                              ? "hover:bg-sky-900/60 hover:border-sky-700 cursor-pointer transition-colors"
                              : "cursor-default"
                          }`}
                        >
                          <FileText className="w-3 h-3 text-sky-400/80" />
                          {src.label}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="flex items-center gap-2 text-xs text-zinc-500">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Searching documents and generating answer...</span>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}
      </div>

      {/* Error banner */}
      {error && (
        <div className="max-w-3xl w-full mx-auto px-6 pb-2">
          <div className="px-3 py-2 rounded-lg bg-red-950/40 border border-red-900/60 text-xs text-red-300">
            {error}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="p-4 border-t border-zinc-800/60">
        <form
          onSubmit={handleSubmit}
          className="max-w-3xl mx-auto flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-xl px-3.5 py-2 focus-within:border-zinc-700 transition-colors"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about your documents..."
            className="flex-1 bg-transparent text-sm text-zinc-100 placeholder:text-zinc-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="p-1.5 rounded-lg bg-zinc-100 text-zinc-950 hover:bg-white disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            <ArrowUp className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
