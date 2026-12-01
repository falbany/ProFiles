import Tooltip from "./Tooltip";
import { Activity, BookOpen, Command, Download, FileText, Globe, Moon, Network, RefreshCw, Settings, Sun, User } from "lucide-react";
import type { SystemInfo } from "../api/types";

type Language = "en" | "fr";

interface StatusBarProps {
  systemInfo: SystemInfo | null;
  fileCount: number;
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onOpenLog: () => void;
  onOpenConfig: () => void;
  /** Open the command palette; renders the button only when set. */
  onOpenCommandPalette?: () => void;
  /** Open the in-app documentation viewer (#241); renders the button only when set. */
  onOpenDocs?: () => void;
  onReloadConfig?: () => void;
  /** Export the current results as CSV; the button renders only when set. */
  onExport?: () => void;
  /** Disable export while a scan runs or nothing is loaded yet. */
  exportDisabled?: boolean;
  language?: Language;
  onLanguageChange?: (lang: Language) => void;
  /** Current bind state from /api/system; null while unknown. */
  lanEnabled?: boolean | null;
  /** Request a bind change; renders the LAN switch only when set. */
  onToggleLan?: (next: boolean) => void;
}

export function StatusBar({
  systemInfo,
  fileCount,
  theme,
  onToggleTheme,
  onOpenLog,
  onOpenConfig,
  onOpenCommandPalette,
  onOpenDocs,
  onReloadConfig,
  onExport,
  exportDisabled = false,
  language = "en",
  onLanguageChange,
  lanEnabled,
  onToggleLan,
}: StatusBarProps) {
  return (
    <footer className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1.5 border-t border-line bg-app px-4 py-2 text-[11px] text-ink-muted transition-colors duration-200">
      <div className="flex min-w-0 flex-wrap items-center gap-x-4 gap-y-1">
        {/* Identity pill — hostname / IP links plus the session user. */}
        {systemInfo && (
          <div className="flex min-w-0 max-w-full flex-wrap items-center gap-x-1.5 gap-y-1 rounded-full border border-line bg-surface px-2.5 py-0.5 text-ink-secondary">
            <Activity className="h-3 w-3 text-status-success-text" />
            <a
              href={`http://${systemInfo.hostname}:${window.location.port}`}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={`Open ProFiles on ${systemInfo.hostname}`}
              className="min-w-0 truncate rounded px-1 py-0.5 font-mono hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              {systemInfo.hostname}
            </a>
            <span className="shrink-0 text-ink-faint">|</span>
            <a
              href={`http://${systemInfo.ip}:${window.location.port}`}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={`Open ProFiles on ${systemInfo.ip}`}
              className="min-w-0 truncate rounded px-1 py-0.5 font-mono hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              {systemInfo.ip}
            </a>
            <span className="shrink-0 text-ink-faint">|</span>
            <span className="flex min-w-0 items-center gap-1" title="Session user">
              <User className="h-3 w-3 shrink-0 text-ink-faint" />
              <span className="min-w-0 truncate">{systemInfo.username || "operator"}</span>
            </span>
            {onToggleLan !== undefined && (
              <>
                <span className="shrink-0 text-ink-faint">|</span>
                <Tooltip text="LAN access" block={false}>
                  <button
                    onClick={() => onToggleLan(lanEnabled !== true)}
                    disabled={lanEnabled === null}
                    aria-pressed={lanEnabled === true}
                    className={`focus-ring flex items-center gap-1 rounded px-1 py-0.5 text-[10px] ${
                      lanEnabled === null
                        ? "text-ink-faint cursor-not-allowed"
                        : lanEnabled === true
                        ? "text-status-success-text"
                        : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    <Network className="h-3 w-3" />
                    <span>LAN</span>
                  </button>
                </Tooltip>
              </>
            )}
          </div>
        )}
      </div>

      <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className="whitespace-nowrap">
          <strong className="text-ink">{fileCount}</strong> files found
        </span>

        <span className="shrink-0 text-ink-faint">|</span>

        {/* Command Palette Button — every action is reachable from here (#224) */}
        {onOpenCommandPalette && (
          <Tooltip text="Command palette (Ctrl+Shift+P)" block={false}>
          <button
            onClick={onOpenCommandPalette}
            aria-keyshortcuts="Control+Shift+P"
            className="focus-ring flex items-center gap-1 whitespace-nowrap text-ink-muted hover:text-ink"
          >
            <Command className="h-3 w-3" />
            <span>Commands</span>
          </button>
          </Tooltip>
        )}

        {/* Documentation Button — in-app docs viewer (#241), renders only when set */}
        {onOpenDocs && (
          <Tooltip text="Documentation (Ctrl+Shift+D)" block={false}>
          <button
            onClick={onOpenDocs}
            aria-keyshortcuts="Control+Shift+D"
            className="focus-ring flex items-center gap-1 whitespace-nowrap text-ink-muted hover:text-ink"
          >
            <BookOpen className="h-3 w-3" />
            <span>Docs</span>
          </button>
          </Tooltip>
        )}

        {/* Log Viewer Button */}
        <Tooltip text="Open the application log viewer" block={false}>
        <button
          onClick={onOpenLog}

          className="focus-ring flex items-center gap-1 whitespace-nowrap text-ink-muted hover:text-ink"
        >
          <FileText className="h-3 w-3" />
          <span>Logs</span>
        </button>
        </Tooltip>

        <span className="shrink-0 text-ink-faint">|</span>

        {/* Reload Config Button */}
        {onReloadConfig && (
          <Tooltip text="Reload configuration from disk" block={false}>
          <button
            onClick={onReloadConfig}

            className="focus-ring flex items-center gap-1 whitespace-nowrap text-ink-muted hover:text-ink"
          >
            <RefreshCw className="h-3 w-3" />
            <span>Reload</span>
          </button>
          </Tooltip>
        )}

        {/* Export CSV Button (advanced feature relocated from the action bar) */}
        {onExport && (
          <Tooltip text="Export the current results as CSV" block={false}>
          <button
            onClick={onExport}
            disabled={exportDisabled}

            className="focus-ring flex items-center gap-1 whitespace-nowrap rounded text-ink-muted hover:text-ink disabled:opacity-40 disabled:hover:text-ink-muted"
          >
            <Download className="h-3 w-3" />
            <span>Export CSV</span>
          </button>
          </Tooltip>
        )}

        {/* Language Switcher */}
        {onLanguageChange && (
          <div className="flex shrink-0 items-center overflow-hidden rounded border border-line text-[10px]">
            <Tooltip text="English" block={false}>
            <button
              onClick={() => onLanguageChange("en")}

              className={`flex items-center gap-1 px-1.5 py-0.5 transition-colors ${
                language === "en" ? "bg-indigo-600 text-white focus-ring" : "text-ink-muted hover:text-ink focus-ring"
              }`}
            >
              <Globe className="h-3 w-3" />
              <span>EN</span>
            </button>
            </Tooltip>
            <Tooltip text="Français" block={false}>
            <button
              onClick={() => onLanguageChange("fr")}

              className={`flex items-center gap-1 px-1.5 py-0.5 transition-colors ${
                language === "fr" ? "bg-indigo-600 text-white focus-ring" : "text-ink-muted hover:text-ink focus-ring"
              }`}
            >
              <span>FR</span>
            </button>
            </Tooltip>
          </div>
        )}

        {/* Config Button */}
        <Tooltip text="Open the configuration editor" block={false}>
        <button
          onClick={onOpenConfig}

          className="focus-ring flex items-center gap-1 whitespace-nowrap text-ink-muted hover:text-ink"
        >
          <Settings className="h-3 w-3" />
          <span>Config</span>
        </button>
        </Tooltip>

        {/* Theme Toggle Button */}
        <Tooltip text={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} block={false}>
        <button
          onClick={onToggleTheme}
          className="focus-ring flex items-center gap-1 whitespace-nowrap rounded px-1.5 py-0.5 text-ink-muted hover:bg-elevated hover:text-status-warning-text"
        >
          {theme === "dark" ? <Sun className="h-3 w-3 text-status-warning-text" /> : <Moon className="h-3 w-3 text-chip-indigo-text" />}
          <span>{theme === "dark" ? "Light" : "Dark"}</span>
        </button>
        </Tooltip>
      </div>
    </footer>
  );
}
