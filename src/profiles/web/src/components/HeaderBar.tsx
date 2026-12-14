import { useEffect, useRef, useState } from "react";
import { ArrowRight, ChevronRight, Folder, FolderOpen, Home, Terminal } from "lucide-react";
import { EditableCombobox } from "./EditableCombobox";
import Tooltip from "./Tooltip";
import { shortVersion } from "../utils/version";

interface HeaderBarProps {
  title: string;
  release: string;
  directories: string[];
  activeDirectory: string;
  onDirectoryChange: (dir: string) => void;
  /**
   * Display-only dressing of the option list (#255): groups render as
   * "📁 <name> — N folders" while the committed values stay the bare
   * round-trippable strings. Forwarded to the combobox's optionLabel;
   * omit it (older servers) and the options show bare.
   */
  directoryOptionLabel?: (value: string) => string;
  onBrowseDirectory?: () => void;
  onGoToParentDirectory?: () => void;
  onGoToHomeDirectory?: () => void;
  onOpenActiveDirectory?: () => void;
  /**
   * Open the active directory in a terminal. The parent closes over WHICH
   * directory (#255: the primary filesystem path, not a group-name echo) —
   * the button carries no argument.
   */
  onOpenTerminal?: () => void;
}

export function HeaderBar({
  title,
  release,
  directories,
  activeDirectory,
  onDirectoryChange,
  directoryOptionLabel,
  onBrowseDirectory,
  onGoToParentDirectory,
  onGoToHomeDirectory,
  onOpenActiveDirectory,
  onOpenTerminal,
}: HeaderBarProps) {
  // Unfolded directory list — the tooltip yields to it (issue #53).
  const [dirListOpen, setDirListOpen] = useState(false);
  // Full version from hatch-vcs (issue #175) — only the short form is displayed.
  const fullVersion = release || __APP_VERSION__;
  // Click-to-copy feedback (issue #175): flash "Copied!" in the tooltip.
  const [copied, setCopied] = useState(false);
  const copyTimerRef = useRef<number | null>(null);

  const copyFullVersion = async (): Promise<void> => {
    try {
      await navigator.clipboard.writeText(fullVersion);
      setCopied(true);
      if (copyTimerRef.current !== null) window.clearTimeout(copyTimerRef.current);
      copyTimerRef.current = window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard unavailable (permissions, non-secure context): no feedback.
    }
  };

  useEffect(() => () => {
    if (copyTimerRef.current !== null) window.clearTimeout(copyTimerRef.current);
  }, []);
  return (
    <header className="relative z-30 flex flex-wrap items-center gap-3 border-b border-line bg-app/90 px-5 py-2 text-xs backdrop-blur-xl shadow-xs transition-colors duration-200">
      <div className="flex shrink-0 items-center gap-3">
        <div className="flex items-center gap-3.5">
          {/* App logo from img/ (issue #173) — keep the status dot overlay. */}
          <div className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-chip-indigo-border shadow-xs">
            <img src="/profiles-128.png" alt="ProFiles logo" className="h-9 w-9 rounded-xl object-cover" />
            <span className="absolute -bottom-0.5 -right-0.5 flex h-2.5 w-2.5 items-center justify-center rounded-full bg-emerald-500 ring-2 ring-app" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-bold tracking-tight text-ink font-heading">
                ProFiles
              </h1>
              {title && (
                <>
                  <span className="text-ink-faint">/</span>
                  <span className="text-xs font-medium text-chip-indigo-text bg-chip-indigo-bg px-2 py-0.5 rounded-md border border-chip-indigo-border/50">
                    {title}
                  </span>
                </>
              )}
            </div>
            <p className="text-[11px] font-medium text-ink-muted tracking-wide mt-0.5">
              Crafted by <span className="text-ink font-semibold">Florent ALBANY</span> •{" "}
              {/* hatch-vcs dev builds carry a long local version (issue #175):
                  show only the release part, the full string lives in the tooltip;
                  clicking copies the full version to the clipboard. */}
              <Tooltip text={copied ? "Copied!" : `v${fullVersion}`} block={false} placement="bottom">
                <button
                  type="button"
                  onClick={() => void copyFullVersion()}
                  aria-label={`Copy full version ${fullVersion}`}
                  className="cursor-pointer font-mono text-chip-indigo-text hover:text-chip-indigo-text/80"
                >
                  v{shortVersion(fullVersion)}
                </button>
              </Tooltip>
            </p>
          </div>
        </div>
      </div>

      {/* Directory selection — inline after the brand, fills the remaining space.
          The systemInfo pill moved to the StatusBar to free this room. */}
      <div className="flex min-w-0 flex-1 items-center gap-2">
        <label className="flex shrink-0 items-center gap-1.5 font-medium text-ink-secondary text-xs">
          <Folder className="h-3.5 w-3.5 text-chip-indigo-text" />
          <span>Directory:</span>
        </label>
        <Tooltip text="Select or type a directory path to scan files from." suppress={dirListOpen}>
          <EditableCombobox
            id="directory-combobox"
            ariaLabel="Directory"
            value={activeDirectory}
            options={directories}
            onChange={onDirectoryChange}
            // Display-only group dressing (#255): the list shows
            // "📁 <name> — N folders" but commits the bare value.
            optionLabel={directoryOptionLabel}
            // Typing a path must not fire a server round-trip per keystroke
            // (issue #121): commit on Enter / blur / option pick instead.
            commitOn="deferred"
            onOpenChange={setDirListOpen}
            placeholder="/path/to/directory"
            className="w-full"
            inputClassName="font-mono"
          />
        </Tooltip>

        {/* Open active directory in OS file manager (left of Browse) */}
        {onOpenActiveDirectory && (
          <Tooltip text="Open the active directory in the OS file manager" block={false}>
            <button
              type="button"
              onClick={onOpenActiveDirectory}
              aria-label="Open active directory"
              className="btn btn-secondary shrink-0 p-1.5"
            >
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </Tooltip>
        )}

        {/* Go to parent directory (left of Browse) */}
        {onGoToParentDirectory && (
          <Tooltip text="Go to parent directory" block={false}>
            <button
              type="button"
              onClick={onGoToParentDirectory}
              aria-label="Go to parent directory"
              className="btn btn-secondary shrink-0 p-1.5"
            >
              <ChevronRight className="h-3.5 w-3.5 rotate-180" />
            </button>
          </Tooltip>
        )}

        {/* Browse for folder */}
        {onBrowseDirectory && (
          <Tooltip text="Browse for a folder on this system" block={false}>
            <button
              type="button"
              onClick={onBrowseDirectory}
              aria-label="Browse directory"
              className="btn btn-secondary shrink-0 p-1.5"
            >
              <FolderOpen className="h-3.5 w-3.5" />
            </button>
          </Tooltip>
        )}

        {/* Open active directory in terminal (right of Browse) */}
        {onOpenTerminal && (
          <Tooltip text="Open the active directory in a terminal" block={false}>
            <button
              type="button"
              onClick={onOpenTerminal}
              aria-label="Open directory in terminal"
              className="btn btn-secondary shrink-0 p-1.5"
            >
              <Terminal className="h-3.5 w-3.5" />
            </button>
          </Tooltip>
        )}

        {/* Go to user home directory (right of Terminal) */}
        {onGoToHomeDirectory && (
          <Tooltip text="Set directory to your home folder" block={false}>
            <button
              type="button"
              onClick={onGoToHomeDirectory}
              aria-label="Go to home directory"
              className="btn btn-secondary shrink-0 p-1.5"
            >
              <Home className="h-3.5 w-3.5" />
            </button>
          </Tooltip>
        )}
      </div>
    </header>
  );
}
