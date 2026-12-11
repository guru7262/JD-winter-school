import { app, BrowserWindow, dialog, ipcMain, shell } from "electron";
import { spawn, ChildProcess } from "child_process";
import * as http from "http";
import * as path from "path";

let mainWindow: BrowserWindow | null = null;
let backendProcess: ChildProcess | null = null;

function isBackendHealthy(): Promise<boolean> {
  return new Promise((resolve) => {
    const req = http.get("http://127.0.0.1:8000/api/health", (res) => {
      resolve(res.statusCode === 200);
      res.resume();
    });
    req.on("error", () => resolve(false));
    req.setTimeout(800, () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function startBackend(): Promise<void> {
  if (await isBackendHealthy()) {
    return;
  }
  const repoRoot = path.resolve(__dirname, "..", "..");
  const env = { ...process.env };
  if (app.isPackaged) {
    env.RAG_DATA_DIR = path.join(app.getPath("userData"), "data");
  }

  backendProcess = spawn(
    "python",
    ["-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"],
    {
      cwd: repoRoot,
      env,
      stdio: "pipe",
      windowsHide: true,
    }
  );

  backendProcess.on("error", (err) => {
    console.error("Failed to start Python backend:", err);
  });
}

function stopBackend(): void {
  if (backendProcess) {
    if (process.platform === "win32" && backendProcess.pid) {
      spawn("taskkill", ["/pid", String(backendProcess.pid), "/t", "/f"], {
        windowsHide: true,
      });
    } else {
      backendProcess.kill();
    }
    backendProcess = null;
  }
}

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 780,
    minWidth: 900,
    minHeight: 600,
    backgroundColor: "#09090b",
    titleBarStyle: "default",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  const devUrl = process.env.VITE_DEV_SERVER_URL || "http://localhost:5173";
  if (!app.isPackaged && process.env.ELECTRON_USE_DIST !== "1") {
    mainWindow.loadURL(devUrl).catch(() => {
      mainWindow?.loadFile(path.join(__dirname, "..", "dist", "index.html"));
    });
  } else {
    mainWindow.loadFile(path.join(__dirname, "..", "dist", "index.html"));
  }
}

ipcMain.handle("dialog:selectFolder", async () => {
  if (!mainWindow) return null;
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ["openDirectory"],
    title: "Select Document Folder",
  });
  if (result.canceled || result.filePaths.length === 0) {
    return null;
  }
  return result.filePaths[0];
});

ipcMain.handle("shell:openPath", async (_event, filePath: string) => {
  if (!filePath) return "No file path provided";
  return shell.openPath(filePath);
});

app.whenReady().then(async () => {
  await startBackend();
  createWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("before-quit", () => {
  stopBackend();
});

app.on("window-all-closed", () => {
  stopBackend();
  if (process.platform !== "darwin") app.quit();
});
