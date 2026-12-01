export interface SystemInfo {
  hostname: string;
  ip: string;
  username: string;
  os_release: string;
  /** Current bind state; null when the server object is unknown. */
  lan_enabled: boolean | null;
}

/** One directory-combobox entry served by `GET /api/config` (#255): a
 *  config group (📁, emitted only for configs with more than one non-empty
 *  scan path) or an individual scan path (📄). */
export interface DirectoryEntryData {
  /** Committed combobox value: the config NAME for a group, the path string otherwise. */
  label: string;
  /** Visual prefix: "📁" for a config group, "📄" for a single path. */
  icon: string;
  /** Filesystem roots scanned when this entry is selected. */
  paths: string[];
}

export interface AppConfigData {
  title: string;
  /** True when the config came from a dropped file (session-only, not persisted). */
  session_trial?: boolean;
  release: string;
  search_dir: string;
  /** Maximum scan depth the server resolved for this config (1 = selected directory only, #240). */
  max_search_depth: number;
  theme: "light" | "dark" | "auto";
  directories: string[];
  extensions: string[];
  filters: string[];
  search_exclude_dirs?: string[];
  search_exclude_files?: string[];
  active_directory: string;
  /**
   * Structured combobox payload (#255): 📁 group entries for multi-folder
   * configs plus 📄 path entries. Optional — older servers omit it and the
   * UI falls back to the flat `directories` list.
   */
  directory_entries?: DirectoryEntryData[];
  /**
   * Primary filesystem path of the committed selection (#255): the group's
   * first existing scan root while a group is active, else the active
   * directory itself; "" when none. Filesystem consumers (open, parent,
   * terminal) must use this, never the `active_directory` echo, which is
   * the config NAME while a group is selected.
   */
  active_directory_path?: string;
  config_path: string;
  config_exists: boolean;
  /** POST /api/config/reload only: False when the config file vanished from disk. */
  reloaded?: boolean;
  column_headers: string[];
  column_names: string[];
  row_colors: [string, string][];
}

/** A validation problem reported by the config editor endpoints. */
export interface ValidationIssue {
  severity: "error" | "warning";
  message: string;
}

/** Response of `GET /api/config/content` — the YAML editor payload. */
export interface ConfigContentData {
  /** Display name of the backing file (config title for a session trial). */
  filename: string;
  /** Raw file text; empty for a session trial (config applied from dropped content). */
  content: string;
  /** Absolute path of the backing file; null when there is no disk anchor. */
  config_path: string | null;
  /** True when the active config came from a dropped file — Save is refused, use Save As. */
  session_trial: boolean;
  /**
   * SHA-256 hex of the served text (issue #116): echoed back on save as
   * the baseline so an external edit between load and Save 409s instead
   * of clobbering. Never null from the server; optional keeps older
   * mocks/servers compatible.
   */
  content_hash?: string | null;
}

export interface BrowseEntry {
  name: string;
  path: string;
  is_dir: boolean;
  is_config?: boolean;
  extension?: string;
}

export interface BrowseResult {
  current_path: string;
  parent_path: string | null;
  items: BrowseEntry[];
}

/** Per-file stat snapshot served with scan results (mirrors the Python `FileAttrs` NamedTuple). */
export interface FileAttrsInfo {
  /** File size in bytes. */
  size_bytes: number;
  /** Last modification time (epoch seconds). */
  mtime: number;
  /** Creation time (epoch seconds). */
  birthtime: number;
}

export interface ScannedFileItem {
  filename: string;
  path: string;
  column_values: Record<string, string>;
  rel_path: string;
  has_hook?: boolean;
  hook_pattern?: string | null;
  /** Stat attributes backing the `size:` / `modified:` filter operators; null when unavailable. */
  attrs?: FileAttrsInfo | null;
}

export interface WorkflowStepRecord {
  index: number;
  action: "run" | "run_after" | "replace" | "notify" | "check" | string;
  command: string;
  message?: string;
  ask?: string | null;
  wait?: boolean;
  status: "pending" | "running" | "completed" | "skipped" | "failed";
  /** Execution phase relative to the OS launch (server default: pre). */
  phase?: "pre" | "post";
  note?: string;
  /** Captured stdout+stderr of a blocking command step, if any. */
  output?: string;
}

export interface WorkflowSessionState {
  session_id: string;
  filename: string;
  pattern: string;
  status:
    | "idle"
    | "running"
    | "waiting_ask"
    | "waiting_notify"
    | "waiting_notice"
    | "completed"
    | "aborted"
    | "failed";
  current_index: number;
  ask_prompt?: string | null;
  ask_message?: string | null;
  notify_message?: string | null;
  notice_message?: string | null;
  final_message?: string | null;
  /** Output of the most recent completed blocking command step. */
  last_output?: string | null;
  steps: WorkflowStepRecord[];
}

export interface ScanResultsResponse {
  count: number;
  in_progress: boolean;
  items: ScannedFileItem[];
  offset?: number;
  limit?: number;
  has_more?: boolean;
  /** Column name the result set was sorted by, when a sort is active. */
  sort_by?: string;
  /** Direction the result set was sorted in, when a sort is active. */
  sort_dir?: "asc" | "desc";
}

/** Which column the list is sorted by, and in which direction. */
export interface ScanSort {
  column: string;
  direction: "asc" | "desc";
}

/** Response of `POST /api/scan/watch` (#223) — the resulting watch state. */
export interface ScanWatchResponse {
  /** Whether the server now watches the active directory for changes. */
  watching: boolean;
  /** The watcher's adaptive poll interval in seconds; null when not watching. */
  interval_s: number | null;
  /**
   * Informational only (#255): the group-partial message naming the roots
   * that could not be watched. The user-facing toast rides the SSE
   * `watch_error` stream instead — the client does not act on this field.
   */
  warning?: string;
}

/** Severity levels accepted by the log viewer, most verbose first. */
export type LogLevel = "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL";

/** A single parsed `profiles.log` line. */
export interface LogEntry {
  /** `YYYY-MM-DD HH:MM:SS`; empty for unparsed lines. */
  timestamp: string;
  /** One of the `LogLevel` values, or `"UNKNOWN"` for unparsed lines. */
  level: LogLevel | "UNKNOWN";
  /** Machine/source identifier emitted by the logger. */
  source: string;
  /** Event name plus any structured `key=value` payload. */
  message: string;
  /** Leading UPPER_SNAKE_CASE event name, empty when absent. */
  event: string;
  /** The original line for unparsed (torn) entries; empty for parsed
   *  entries — reconstruct with `rawOf()` (utils/logRaw). */
  raw: string;
}

export interface LogResponse {
  path: string;
  size_bytes: number;
  /** True when the request's since_bytes matched — nothing was re-read. */
  unchanged: boolean;
  total_returned: number;
  entries: LogEntry[];
}

/** Attributes payload attached to metadata endpoint responses. */
export interface FileMetadataAttributes {
  is_file?: boolean;
  is_dir?: boolean;
  extension?: string;
  stem?: string;
  permissions?: string;
  is_readonly?: boolean;
  is_hidden?: boolean;
  is_symlink?: boolean;
  owner_uid?: number;
  group_gid?: number;
}

/** Response of `POST /api/actions/metadata` for a single file. */
export interface FileMetadata {
  name: string;
  path: string;
  size_bytes: number;
  modified: string;
  created: string;
  type: string;
  md5: string;
  sha256: string;
  attributes: FileMetadataAttributes;
}

/** UI event recorded server-side by an external actor (e.g. config handoff). */
export interface ExternalEvent {
  id: number;
  kind: string;
  message: string;
  /** True when the server swapped its configuration — the UI must re-fetch and rescan. */
  config_applied: boolean;
}
