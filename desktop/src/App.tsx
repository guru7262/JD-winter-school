import { useCallback, useEffect, useState } from "react";
import { api } from "./services/api";
import { Sidebar } from "./components/Sidebar";
import { ChatView } from "./components/ChatView";
import { SettingsView } from "./components/SettingsView";
import type {
  ChatMessage,
  Conversation,
  IndexStatus,
  SettingsData,
} from "./types";

export default function App() {
  const [view, setView] = useState<"chat" | "settings">("chat");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [indexStatus, setIndexStatus] = useState<IndexStatus | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshAll = useCallback(async () => {
    try {
      const [convs, sett, idx] = await Promise.all([
        api.listConversations(),
        api.getSettings(),
        api.getIndexStatus(),
      ]);
      setConversations(convs);
      setSettings(sett);
      setIndexStatus(idx);
    } catch {
      // Backend might still be booting
    }
  }, []);

  useEffect(() => {
    refreshAll();
    const timer = setInterval(async () => {
      try {
        const idx = await api.getIndexStatus();
        setIndexStatus(idx);
      } catch {
        // ignore while booting
      }
    }, 2500);
    return () => clearInterval(timer);
  }, [refreshAll]);

  const handleSelectConversation = async (id: number) => {
    setView("chat");
    setActiveConvId(id);
    setError(null);
    try {
      const data = await api.getConversation(id);
      setMessages(data.messages);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load conversation");
    }
  };

  const handleNewChat = () => {
    setView("chat");
    setActiveConvId(null);
    setMessages([]);
    setError(null);
  };

  const handleDeleteConversation = async (id: number) => {
    await api.deleteConversation(id);
    if (activeConvId === id) {
      setActiveConvId(null);
      setMessages([]);
    }
    setConversations((prev) => prev.filter((c) => c.id !== id));
  };

  const handleSelectFolder = async () => {
    if (window.electronAPI) {
      const folder = await window.electronAPI.selectFolder();
      if (folder) {
        await api.selectFolder(folder);
        await refreshAll();
      }
    } else {
      setView("settings");
    }
  };

  const handleManualFolderPath = async (path: string) => {
    await api.selectFolder(path);
    await refreshAll();
  };

  const handleRescan = async () => {
    await api.rescanFolder();
    const idx = await api.getIndexStatus();
    setIndexStatus(idx);
  };

  const handleSend = async (question: string) => {
    setSending(true);
    setError(null);

    const tempUserMsg: ChatMessage = {
      id: Date.now(),
      role: "user",
      content: question,
      sources: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await api.sendChat(activeConvId, question);
      setActiveConvId(res.conversation_id);
      const convData = await api.getConversation(res.conversation_id);
      setMessages(convData.messages);
      const convs = await api.listConversations();
      setConversations(convs);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to send message");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-zinc-950 text-zinc-100">
      <Sidebar
        conversations={conversations}
        activeId={activeConvId}
        view={view}
        rootFolder={settings?.root_folder ?? null}
        indexStatus={indexStatus}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
        onDeleteConversation={handleDeleteConversation}
        onOpenSettings={() => setView("settings")}
        onSelectFolder={handleSelectFolder}
        onRescan={handleRescan}
      />

      {view === "settings" ? (
        <SettingsView
          settings={settings}
          indexStatus={indexStatus}
          onSelectFolder={handleSelectFolder}
          onManualFolderPath={handleManualFolderPath}
          onRescan={handleRescan}
          onAddKey={async (name, keyVal) => {
            await api.addApiKey(name, keyVal);
            await refreshAll();
          }}
          onDeleteKey={async (id) => {
            await api.deleteApiKey(id);
            await refreshAll();
          }}
          onSelectKey={async (id) => {
            await api.setActiveApiKey(id);
            await refreshAll();
          }}
        />
      ) : (
        <ChatView
          messages={messages}
          sending={sending}
          error={error}
          hasFolder={Boolean(settings?.root_folder)}
          hasApiKey={Boolean(settings?.active_api_key_id)}
          onSend={handleSend}
          onOpenSettings={() => setView("settings")}
        />
      )}
    </div>
  );
}
