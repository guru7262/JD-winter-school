import {
  FolderOpen,
  MessageSquare,
  Plus,
  RefreshCw,
  Settings,
  Trash2,
} from "lucide-react";
import type { Conversation, IndexStatus } from "../types";

interface SidebarProps {
  conversations: Conversation[];
  activeId: number | null;
  view: "chat" | "settings";
  rootFolder: string | null;
  indexStatus: IndexStatus | null;
  onSelectConversation: (id: number) => void;
  onNewChat: () => void;
  onDeleteConversation: (id: number) => void;
  onOpenSettings: () => void;
  onSelectFolder: () => void;
  onRescan: () => void;
}

export function Sidebar({
  conversations,
  activeId,
  view,
  rootFolder,
  indexStatus,
  onSelectConversation,
  onNewChat,
  onDeleteConversation,
  onOpenSettings,
  onSelectFolder,
  onRescan,
}: SidebarProps) {
  const isIndexing = indexStatus?.status === "indexing";

  return (
    <aside className="w-64 shrink-0 border-r border-zinc-800/80 bg-zinc-950 flex flex-col h-screen">
      {/* Header */}
      <div className="p-3 border-b border-zinc-800/80 flex items-center justify-between">
        <span className="text-sm font-semibold tracking-tight text-zinc-100 px-1">
          Knowledge Base
        </span>
        <button
          onClick={onNewChat}
          title="New Chat"
          className="p-1.5 rounded-md text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800/70 transition-colors"
        >
          <Plus className="w-4 h-4" />
        </button>
      </div>

      {/* Folder Status Bar */}
      <div className="p-3 border-b border-zinc-800/80 space-y-2">
        <div className="flex items-center gap-1.5">
          <button
            onClick={onSelectFolder}
            className="flex-1 flex items-center gap-2 px-2.5 py-1.5 rounded-md bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs text-zinc-300 transition-colors truncate"
            title={rootFolder || "Select document folder"}
          >
            <FolderOpen className="w-3.5 h-3.5 shrink-0 text-zinc-400" />
            <span className="truncate">
              {rootFolder
                ? rootFolder.split(/[\\/]/).filter(Boolean).pop() || rootFolder
                : "Select folder..."}
            </span>
          </button>
          {rootFolder && (
            <button
              onClick={onRescan}
              disabled={isIndexing}
              title="Rescan folder"
              className="p-1.5 rounded-md bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-400 hover:text-zinc-100 disabled:opacity-50 transition-colors"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 ${isIndexing ? "animate-spin" : ""}`}
              />
            </button>
          )}
        </div>
        {indexStatus && (
          <div className="text-[11px] text-zinc-500 px-0.5 flex items-center justify-between">
            <span className="truncate">
              {isIndexing
                ? indexStatus.message
                : `${indexStatus.document_count} docs indexed`}
            </span>
            {indexStatus.status === "error" && (
              <span className="text-red-400">Error</span>
            )}
          </div>
        )}
      </div>

      {/* Conversations */}
      <div className="flex-1 overflow-y-auto p-2 space-y-0.5">
        {conversations.length === 0 ? (
          <p className="text-xs text-zinc-600 px-2 py-4 text-center">
            No conversations yet
          </p>
        ) : (
          conversations.map((conv) => {
            const isActive = view === "chat" && conv.id === activeId;
            return (
              <div
                key={conv.id}
                onClick={() => onSelectConversation(conv.id)}
                className={`group flex items-center justify-between gap-2 px-2.5 py-2 rounded-md text-xs cursor-pointer transition-colors ${
                  isActive
                    ? "bg-zinc-800/90 text-zinc-100"
                    : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MessageSquare className="w-3.5 h-3.5 shrink-0 opacity-60" />
                  <span className="truncate">{conv.title}</span>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                  title="Delete chat"
                  className="opacity-0 group-hover:opacity-100 p-0.5 text-zinc-500 hover:text-red-400 transition-opacity"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* Footer Settings */}
      <div className="p-2 border-t border-zinc-800/80">
        <button
          onClick={onOpenSettings}
          className={`w-full flex items-center gap-2 px-2.5 py-2 rounded-md text-xs transition-colors ${
            view === "settings"
              ? "bg-zinc-800/90 text-zinc-100"
              : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
          }`}
        >
          <Settings className="w-3.5 h-3.5" />
          <span>Settings</span>
        </button>
      </div>
    </aside>
  );
}
