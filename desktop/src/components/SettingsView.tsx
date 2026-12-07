import { useState } from "react";
import { Check, FolderOpen, Key, Plus, RefreshCw, Trash2 } from "lucide-react";
import type { IndexStatus, SettingsData } from "../types";

interface SettingsViewProps {
  settings: SettingsData | null;
  indexStatus: IndexStatus | null;
  onSelectFolder: () => void;
  onManualFolderPath: (path: string) => Promise<void>;
  onRescan: () => void;
  onAddKey: (name: string, keyValue: string) => Promise<void>;
  onDeleteKey: (id: number) => Promise<void>;
  onSelectKey: (id: number) => Promise<void>;
}

export function SettingsView({
  settings,
  indexStatus,
  onSelectFolder,
  onManualFolderPath,
  onRescan,
  onAddKey,
  onDeleteKey,
  onSelectKey,
}: SettingsViewProps) {
  const [keyName, setKeyName] = useState("");
  const [keyValue, setKeyValue] = useState("");
  const [manualPath, setManualPath] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const handleAddKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!keyName.trim() || !keyValue.trim()) return;
    setSaving(true);
    setErr(null);
    try {
      await onAddKey(keyName.trim(), keyValue.trim());
      setKeyName("");
      setKeyValue("");
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Failed to save key");
    } finally {
      setSaving(false);
    }
  };

  const handleManualFolder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualPath.trim()) return;
    setErr(null);
    try {
      await onManualFolderPath(manualPath.trim());
      setManualPath("");
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Failed to set folder");
    }
  };

  return (
    <div className="flex-1 overflow-y-auto bg-zinc-950 p-8">
      <div className="max-w-2xl mx-auto space-y-8">
        <div>
          <h1 className="text-lg font-semibold text-zinc-100">Settings</h1>
          <p className="text-xs text-zinc-500 mt-0.5">
            Configure your local document folder and Gemini API keys.
          </p>
        </div>

        {err && (
          <div className="px-3 py-2 rounded-lg bg-red-950/40 border border-red-900/60 text-xs text-red-300">
            {err}
          </div>
        )}

        {/* Document Folder */}
        <section className="rounded-xl border border-zinc-800/80 bg-zinc-900/40 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-medium text-zinc-100">
                Document Folder
              </h2>
              <p className="text-xs text-zinc-500 mt-0.5">
                Recursively indexes PDF, TXT, DOCX, and Markdown files.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={onSelectFolder}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-100 text-zinc-950 hover:bg-white text-xs font-medium transition-colors"
              >
                <FolderOpen className="w-3.5 h-3.5" />
                Browse
              </button>
              {settings?.root_folder && (
                <button
                  onClick={onRescan}
                  disabled={indexStatus?.status === "indexing"}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs transition-colors disabled:opacity-50"
                >
                  <RefreshCw
                    className={`w-3.5 h-3.5 ${
                      indexStatus?.status === "indexing" ? "animate-spin" : ""
                    }`}
                  />
                  Rescan
                </button>
              )}
            </div>
          </div>

          <div className="px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-300 font-mono truncate">
            {settings?.root_folder || "No folder selected"}
          </div>

          {!window.electronAPI && (
            <form onSubmit={handleManualFolder} className="flex gap-2">
              <input
                type="text"
                value={manualPath}
                onChange={(e) => setManualPath(e.target.value)}
                placeholder="Or paste folder path (e.g. C:\Docs)"
                className="flex-1 px-3 py-1.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-zinc-700"
              />
              <button
                type="submit"
                className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-200"
              >
                Set Path
              </button>
            </form>
          )}

          {indexStatus && (
            <div className="text-xs text-zinc-500 flex items-center justify-between">
              <span>Status: {indexStatus.message}</span>
              <span>{indexStatus.document_count} files indexed</span>
            </div>
          )}
        </section>

        {/* Gemini API Keys */}
        <section className="rounded-xl border border-zinc-800/80 bg-zinc-900/40 p-5 space-y-4">
          <div>
            <h2 className="text-sm font-medium text-zinc-100">
              Gemini API Keys
            </h2>
            <p className="text-xs text-zinc-500 mt-0.5">
              Keys are stored locally in SQLite and never displayed after saving.
              Model: <span className="text-zinc-300">{settings?.model || "gemini-3.5-flash-lite"}</span>
            </p>
          </div>

          <form onSubmit={handleAddKey} className="flex gap-2">
            <input
              type="text"
              value={keyName}
              onChange={(e) => setKeyName(e.target.value)}
              placeholder="Key name (e.g. Personal)"
              className="w-40 px-3 py-1.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-zinc-700"
            />
            <input
              type="password"
              value={keyValue}
              onChange={(e) => setKeyValue(e.target.value)}
              placeholder="AIza..."
              className="flex-1 px-3 py-1.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-zinc-700"
            />
            <button
              type="submit"
              disabled={saving || !keyName.trim() || !keyValue.trim()}
              className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-zinc-100 text-zinc-950 hover:bg-white text-xs font-medium disabled:opacity-40 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              Add
            </button>
          </form>

          <div className="space-y-1.5">
            {settings?.api_keys.length === 0 ? (
              <p className="text-xs text-zinc-600 py-2">No API keys saved.</p>
            ) : (
              settings?.api_keys.map((k) => {
                const isActive = settings.active_api_key_id === k.id;
                return (
                  <div
                    key={k.id}
                    className={`flex items-center justify-between px-3 py-2 rounded-lg border text-xs ${
                      isActive
                        ? "bg-zinc-800/60 border-zinc-700 text-zinc-100"
                        : "bg-zinc-950/60 border-zinc-800/80 text-zinc-400"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Key className="w-3.5 h-3.5 text-zinc-500" />
                      <span className="font-medium">{k.name}</span>
                      <span className="text-zinc-600">••••••••</span>
                    </div>
                    <div className="flex items-center gap-2">
                      {isActive ? (
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                          <Check className="w-3 h-3" /> Active
                        </span>
                      ) : (
                        <button
                          onClick={() => onSelectKey(k.id)}
                          className="text-[11px] text-zinc-400 hover:text-zinc-100 px-2 py-0.5 rounded bg-zinc-800/80"
                        >
                          Use
                        </button>
                      )}
                      <button
                        onClick={() => onDeleteKey(k.id)}
                        className="p-1 text-zinc-500 hover:text-red-400 transition-colors"
                        title="Delete key"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
