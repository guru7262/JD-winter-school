import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("electronAPI", {
  selectFolder: (): Promise<string | null> =>
    ipcRenderer.invoke("dialog:selectFolder"),
  openFile: (filePath: string): Promise<string> =>
    ipcRenderer.invoke("shell:openPath", filePath),
});
