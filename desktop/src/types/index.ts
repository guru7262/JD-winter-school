export interface SourceRef {
  filename: string;
  file_path?: string;
  page_number?: number | null;
  label: string;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  sources: SourceRef[];
  created_at: string;
}

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ApiKeyMeta {
  id: number;
  name: string;
  created_at: string;
}

export interface SettingsData {
  root_folder: string | null;
  active_api_key_id: number | null;
  api_keys: ApiKeyMeta[];
  model: string;
}

export interface IndexStatus {
  status: "idle" | "indexing" | "completed" | "error";
  message: string;
  total_files: number;
  processed_files: number;
  last_indexed_at: string | null;
  document_count: number;
}

declare global {
  interface Window {
    electronAPI?: {
      selectFolder: () => Promise<string | null>;
      openFile?: (filePath: string) => Promise<string>;
    };
  }
}
