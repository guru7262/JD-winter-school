import type {
  Conversation,
  ChatMessage,
  SettingsData,
  IndexStatus,
  SourceRef,
} from "../types";

const BASE_URL = "http://127.0.0.1:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

export const api = {
  health: () => request<{ status: string; model: string }>("/api/health"),

  getSettings: () => request<SettingsData>("/api/settings"),

  addApiKey: (name: string, key_value: string) =>
    request<{ id: number; name: string; created_at: string }>(
      "/api/settings/api-keys",
      {
        method: "POST",
        body: JSON.stringify({ name, key_value }),
      }
    ),

  deleteApiKey: (id: number) =>
    request<{ deleted: number }>(`/api/settings/api-keys/${id}`, {
      method: "DELETE",
    }),

  setActiveApiKey: (key_id: number) =>
    request<{ active_api_key_id: number }>("/api/settings/active-api-key", {
      method: "POST",
      body: JSON.stringify({ key_id }),
    }),

  selectFolder: (path: string) =>
    request<{ root_folder: string; indexing: string }>("/api/folders/select", {
      method: "POST",
      body: JSON.stringify({ path }),
    }),

  rescanFolder: () =>
    request<{ status: string }>("/api/index/scan", { method: "POST" }),

  getIndexStatus: () => request<IndexStatus>("/api/index/status"),

  listConversations: () => request<Conversation[]>("/api/conversations"),

  createConversation: (title = "New Chat") =>
    request<Conversation>("/api/conversations", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),

  getConversation: (id: number) =>
    request<Conversation & { messages: ChatMessage[] }>(
      `/api/conversations/${id}`
    ),

  deleteConversation: (id: number) =>
    request<{ deleted: number }>(`/api/conversations/${id}`, {
      method: "DELETE",
    }),

  sendChat: (conversation_id: number | null, question: string) =>
    request<{ conversation_id: number; answer: string; sources: SourceRef[] }>(
      "/api/chat",
      {
        method: "POST",
        body: JSON.stringify({ conversation_id, question }),
      }
    ),

  openFile: (file_path: string) =>
    request<{ opened: string }>("/api/files/open", {
      method: "POST",
      body: JSON.stringify({ file_path }),
    }),
};
