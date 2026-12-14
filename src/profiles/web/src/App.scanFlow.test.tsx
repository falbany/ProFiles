// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

/**
 * Characterization safety net for the App scan flow (issue #148, PR 1):
 * these tests pin the CURRENT scan behavior of `App.tsx` — the init scan
 * derived from the loaded config, a 200-with-warning surfaced as an error
 * toast, the "Scan failed:" error prefix, the deferred auto-rescan after
 * filter typing (and how an explicit scan cancels it), the directory-change
 * preference merge with its empty-site fallback, the sort-triggered page-1
 * reload, the silent no-op scan without an active directory, and the
 * config-handoff notification poll driving a full config re-apply + rescan
 * (pinned before the PR 3 global-shortcuts rewire touches `App.tsx`) — so
 * the scan-controller extraction in later tasks can be verified
 * behavior-preserving. They must stay green throughout the refactor; a red
 * result means the test misread current behavior, not that `App.tsx` changed.
 *
 * PR 4 adds the two barcode pins — the wedge-scanner key=value apply with
 * its 50 ms rescan, and the camera-detection path with its single-match
 * prompt — ahead of the useBarcodeMode extraction.
 *
 * PR 5 adds four theme pins: two always-green characterizations of the
 * persisting paths (init persists the config theme; the status-bar toggle
 * persists the user's choice) and two RED-before pins for the issue #129
 * fixes (a stored preference is restored at mount and then overridden by
 * the config theme; a config_applied trial theme changes the session but
 * never persists). The RED pins turn green when App.tsx routes its theme
 * handling through the useTheme hook.
 *
 * The whole `App` tree is rendered against a fully mocked API client —
 * heavier than a component test, but it pins the actual user-facing wiring
 * (init → scan → results, Scan button → toast) instead of a prop-level
 * approximation. Pattern: App.configEditor.test.tsx.
 *
 * The CameraBarcodeModal stub below is the file's first component mock:
 * the real modal needs getUserMedia/BarcodeDetector, unreachable in jsdom.
 * The stub honors `isOpen` and renders a detection trigger; it renders null
 * while closed, so the barcode-free scenarios are unaffected.
 */
import App from "./App";
import {
  executeScan,
  fetchConfig,
  fetchNotifications,
  fetchScanResults,
  fetchSystemInfo,
  openFolder,
  openTerminal,
  selectDirectory,
} from "./api/client";
import type { AppConfigData, ScannedFileItem, SystemInfo } from "./api/types";

vi.mock("./api/client", async (importOriginal) => ({
  ...(await importOriginal<Record<string, unknown>>()),
  fetchSystemInfo: vi.fn(),
  fetchConfig: vi.fn(),
  fetchScanResults: vi.fn(),
  fetchNotifications: vi.fn(),
  executeScan: vi.fn(),
  selectDirectory: vi.fn(),
  // #255 failure-path pins: the primary-path consumers are asserted through
  // these spies (the real implementations would fetch unmocked endpoints).
  openFolder: vi.fn(),
  openTerminal: vi.fn(),
}));

// The camera modal's real body needs getUserMedia + BarcodeDetector, which
// jsdom cannot provide. The stub honors `isOpen` (null while closed, so the
// barcode-free scenarios above are unaffected) and exposes a button that
// delivers a fixed detection payload through `onDetected`.
vi.mock("./components/CameraBarcodeModal", () => ({
  CameraBarcodeModal: ({ isOpen, onDetected }: { isOpen: boolean; onDetected: (code: string) => void }) =>
    isOpen ? (
      <button type="button" onClick={() => onDetected("filter=cam;ext=.yaml")}>
        Detect test code
      </button>
    ) : null,
}));

// `__APP_VERSION__` is injected by vite.config's `define` at build time;
// vitest.config carries no define, so HeaderBar's bare reference must be
// backed by a global before the first render.
(globalThis as unknown as Record<string, unknown>).__APP_VERSION__ ??= "0.0.0-test";

const systemInfoSpy = vi.mocked(fetchSystemInfo);
const fetchConfigSpy = vi.mocked(fetchConfig);
const scanResultsSpy = vi.mocked(fetchScanResults);
const notificationsSpy = vi.mocked(fetchNotifications);
const executeScanSpy = vi.mocked(executeScan);
const selectDirectorySpy = vi.mocked(selectDirectory);
const openFolderSpy = vi.mocked(openFolder);
const openTerminalSpy = vi.mocked(openTerminal);

// jsdom gaps (same treatment as App.configEditor.test.tsx):
// - CodeMirror's measurement code calls Range geometry APIs jsdom lacks.
const rangeProto = Range.prototype as unknown as {
  getClientRects?: () => DOMRect[];
  getBoundingClientRect?: () => DOMRect;
};
rangeProto.getClientRects ??= () => [];
rangeProto.getBoundingClientRect ??= () => new DOMRect(0, 0, 0, 0);
// - FileListTable's virtualizer observes its scroller with ResizeObserver.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
(globalThis as unknown as { ResizeObserver?: unknown }).ResizeObserver ??= ResizeObserverStub;

function makeSystemInfo(): SystemInfo {
  return {
    hostname: "workstation",
    ip: "192.168.1.10",
    username: "operator",
    os_release: "Windows 11",
    lan_enabled: false,
  };
}

function makeAppConfig(overrides: Partial<AppConfigData> = {}): AppConfigData {
  return {
    title: "machine",
    release: "1.0",
    search_dir: "C:/data",
    max_search_depth: 10,
    theme: "dark",
    directories: ["C:/data"],
    extensions: [".mttl"],
    filters: [],
    active_directory: "C:/data",
    config_path: "C:/configs/machine.profiles",
    config_exists: true,
    column_headers: [],
    column_names: [],
    row_colors: [],
    ...overrides,
  };
}

function makeFile(name: string, path?: string): ScannedFileItem {
  // column_values is part of ScannedFileItem and FileListTable reads it
  // unguarded while rendering cells — the rows crash without it.
  return {
    column_values: {},
    filename: name,
    rel_path: name,
    path: path ?? `C:/data/${name}`,
  } as ScannedFileItem;
}

beforeEach(() => {
  vi.clearAllMocks();
  systemInfoSpy.mockResolvedValue(makeSystemInfo());
  fetchConfigSpy.mockResolvedValue(makeAppConfig());
  notificationsSpy.mockResolvedValue({ events: [] });
  executeScanSpy.mockResolvedValue({ count: 0, directory: "C:/data" });
  scanResultsSpy.mockResolvedValue({ count: 0, in_progress: false, items: [] });
  selectDirectorySpy.mockResolvedValue(makeAppConfig());
});

afterEach(() => {
  cleanup();
  document.body.innerHTML = "";
  window.localStorage.clear();
  // Scenario "typing schedules a deferred rescan" runs under fake timers;
  // restore real ones so the other scenarios are unaffected.
  if (vi.isFakeTimers()) vi.useRealTimers();
});

describe("App scan flow (characterization)", () => {
  it("shows and clears the timer's static active status", async () => {
    render(<App />);
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole("button", { name: "Configure timer / auto-rescan" }));
    fireEvent.click(screen.getByRole("button", { name: "5 minutes" }));

    const dialog = screen.getByRole("dialog", { name: "Auto-Rescan Timer" });
    expect(screen.getByText("Auto-rescan every 300s")).toBeVisible();
    expect(dialog.querySelector(".animate-pulse")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Stop Auto-Rescan" }));
    expect(screen.getByText("Auto-rescan is disabled")).toBeVisible();
  });

  it("initial load scans with config-derived params and renders results", async () => {
    fetchConfigSpy.mockResolvedValue(makeAppConfig({ filters: ["all"] }));
    scanResultsSpy.mockResolvedValue({
      count: 2,
      in_progress: false,
      items: [makeFile("a.txt"), makeFile("b.txt")],
    });

    render(<App />);
    await screen.findByText("a.txt");

    // The init scan used the config-derived values (first merged extension,
    // first filter, server-resolved active directory), not the raw defaults.
    expect(executeScanSpy).toHaveBeenCalledTimes(1);
    expect(executeScanSpy.mock.calls[0][0]).toEqual({
      directory: "C:/data",
      extension: ".mttl",
      filter_text: "all",
      max_depth: 10,
    });
  });

  it("init syncs the depth state from the payload: config 40 stays 40 (#240)", async () => {
    // Dedicated fixture override (not the shared one): every other scenario
    // pins the default-depth scan bodies above, so a non-10 depth proves
    // the App-level sync (depth read from the payload, never re-defaulted).
    fetchConfigSpy.mockResolvedValue(makeAppConfig({ max_search_depth: 40 }));
    render(<App />);
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    // The post-load scan body carries the config depth verbatim — 40 from
    // the payload, not the 10 the default fixture carries.
    expect(executeScanSpy.mock.calls[0][0]).toEqual({
      directory: "C:/data",
      extension: ".mttl",
      filter_text: "",
      max_depth: 40,
    });

    // The SearchBar mirrors the synced depth state: the option list extends
    // to the configured depth (buildDepthOptions(40)) plus unlimited, and
    // the select shows 40 as the current pick. The controlled commit may
    // land a microtask after the scan call the wait above resolves on, so
    // the select value is poll-waited (same treatment as the theme
    // attribute in the theme pins below).
    await waitFor(() => expect(screen.getByLabelText("Scan depth")).toHaveValue("40"));
    const depthSelect = screen.getByLabelText("Scan depth") as HTMLSelectElement;
    const values = Array.from(depthSelect.options).map((option) => option.value);
    // Index 39 pins the list ENDING at the configured depth — under the
    // default 25-entry cap this slot would not exist (list + unlimited ends
    // at index 25).
    expect(values[39]).toBe("40");
    expect(values).toContain("unlimited");
  });

  it("scan 200-with-warning surfaces the warning as an error toast", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    // A 200 response may carry a machine-readable `warning` (issue #130).
    executeScanSpy.mockResolvedValue({
      count: 0,
      directory: "C:/data",
      warning: "Directory does not exist",
    });
    await user.click(screen.getByRole("button", { name: "Scan" }));

    // The warning is surfaced as a toast (rendered in ActionBar with
    // role="status"), NOT silently swallowed as a bare empty list.
    expect((await screen.findByRole("status")).textContent).toContain("Directory does not exist");
  });

  it("scan failure shows the site's error prefix", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    executeScanSpy.mockRejectedValueOnce(new Error("boom"));
    await user.click(screen.getByRole("button", { name: "Scan" }));

    expect((await screen.findByRole("status")).textContent).toContain("Scan failed: boom");
  });

  it("typing schedules a deferred rescan; an explicit scan inside the window wins", async () => {
    // Fake timers drive the 800ms deferred-rescan window. `shouldAdvanceTime`
    // keeps RTL's waitFor polling alive under vitest fake timers (testing
    // library only auto-detects the `jest` global, which vitest lacks).
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();

    // Each keystroke (re)schedules the 800ms deferred auto-rescan; only the
    // last one fires — with the full typed filter.
    await user.type(screen.getByLabelText("File filter"), "ab");
    act(() => vi.advanceTimersByTime(800));
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));
    expect(executeScanSpy).toHaveBeenCalledTimes(1);
    // The deferred rescan is machine-issued: attributed trigger=auto (#268 §2).
    expect(executeScanSpy.mock.calls[0][0]).toEqual({
      directory: "C:/data",
      extension: ".mttl",
      filter_text: "ab",
      max_depth: 10,
      trigger: "auto",
    });

    // Fresh render: typing "a" schedules the deferred rescan, but pressing
    // Enter inside the window runs the explicit scan, whose beginScan()
    // cancels the pending one — the explicit scan wins, the deferred timer
    // adds nothing.
    cleanup();
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();
    render(<App />);
    // The clears above wipe phase-1 residue, so this gate genuinely waits
    // for the fresh init scan; the second wait covers its page-1 load, and
    // the clears below give the explicit-scan window a clean slate.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();

    await user.type(screen.getByLabelText("File filter"), "a");
    await user.keyboard("{Enter}");
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));
    act(() => vi.advanceTimersByTime(800));
    // Exactly one call — the explicit Enter scan; the deferred timer added none.
    expect(executeScanSpy).toHaveBeenCalledTimes(1);
    expect(executeScanSpy.mock.calls[0][0]).toEqual({
      directory: "C:/data",
      extension: ".mttl",
      filter_text: "a",
      max_depth: 10,
    });
  });

  it("directory change merges preferences with the changed-site empty fallback", async () => {
    const user = userEvent.setup();
    fetchConfigSpy.mockResolvedValue(makeAppConfig({ filters: ["all"] }));
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();

    // The new site lists ".mttl" → current extension kept; its filters don't
    // contain "all" → current filter replaced by the site's first one.
    selectDirectorySpy.mockResolvedValueOnce(
      makeAppConfig({ active_directory: "C:/other", extensions: [".py", ".mttl"], filters: ["prod"] }),
    );
    const directoryInput = screen.getByLabelText("Directory");
    await user.clear(directoryInput);
    await user.type(directoryInput, "C:/other{Enter}");
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));
    expect(executeScanSpy).toHaveBeenCalledTimes(1);
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/other",
      extension: ".mttl",
      filter_text: "prod",
      max_depth: 10,
    });

    // The changed site's empty extension/filter lists fall back to "" —
    // NOT keep-current (an empty site resets both search criteria).
    selectDirectorySpy.mockResolvedValueOnce(
      makeAppConfig({ active_directory: "C:/empty", extensions: [], filters: [] }),
    );
    await user.clear(screen.getByLabelText("Directory"));
    await user.type(screen.getByLabelText("Directory"), "C:/empty{Enter}");
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(2));
    expect(executeScanSpy).toHaveBeenCalledTimes(2);
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/empty",
      extension: "",
      filter_text: "",
      max_depth: 10,
    });
  });

  it("directory change re-resolves the depth from the new directory's config (#240)", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();

    // The new directory's machine entry carries a different depth — the
    // select-directory response resolves it for that directory.
    selectDirectorySpy.mockResolvedValueOnce(
      makeAppConfig({ active_directory: "C:/deep", max_search_depth: 4 }),
    );
    const directoryInput = screen.getByLabelText("Directory");
    await user.clear(directoryInput);
    await user.type(directoryInput, "C:/deep{Enter}");
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));

    // The scan used the NEW directory's depth, not the stale one the
    // dropdown was showing before the switch.
    expect(executeScanSpy).toHaveBeenCalledTimes(1);
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/deep",
      extension: ".mttl",
      filter_text: "",
      max_depth: 4,
    });

    // The dropdown mirrors the synced state: value 4 and an option list
    // sized by the new config (buildDepthOptions(4) + unlimited — index 3
    // pins the list ENDING at 4; under the default 25-entry cap that slot
    // would hold "4" at index 3 only if the list itself ends there).
    await waitFor(() => expect(screen.getByLabelText("Scan depth")).toHaveValue("4"));
    const values = Array.from(
      (screen.getByLabelText("Scan depth") as HTMLSelectElement).options,
    ).map((option) => option.value);
    expect(values[3]).toBe("4");
    expect(values).toContain("unlimited");
  });

  it("failed select-directory falls back to the applied directory for path consumers (#255)", async () => {
    const user = userEvent.setup();
    // Start on a config GROUP: the field echoes the config NAME while the
    // filesystem anchor (primary root) lives in active_directory_path.
    fetchConfigSpy.mockResolvedValue(
      makeAppConfig({ active_directory: "prod", active_directory_path: "C:/data" }),
    );
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();

    // The directory change applies the new value optimistically, then the
    // selection request fails: no scan, one error toast.
    selectDirectorySpy.mockRejectedValueOnce(new Error("Directory does not exist"));
    const directoryInput = screen.getByLabelText("Directory");
    await user.clear(directoryInput);
    await user.type(directoryInput, "C:/other{Enter}");
    // The toast only renders after the catch block settled the state resets,
    // so waiting on it pins the ordering the consumers below rely on.
    await screen.findByText(/Directory change failed/);
    expect(executeScanSpy).not.toHaveBeenCalled();

    // The field shows "C:/other" while no primary path is known: open-in-OS
    // and terminal must target the APPLIED value — never the previous
    // selection's stale primary root ("C:/data").
    await user.click(screen.getByRole("button", { name: "Open active directory" }));
    expect(openFolderSpy).toHaveBeenCalledWith("C:/other");
    await user.click(screen.getByRole("button", { name: "Open directory in terminal" }));
    expect(openTerminalSpy).toHaveBeenCalledWith("C:/other");
  });

  it("sort change reloads page 1 with sort params", async () => {
    const user = userEvent.setup();
    fetchConfigSpy.mockResolvedValue(
      makeAppConfig({ column_names: ["filename"], column_headers: ["Name"] }),
    );
    scanResultsSpy.mockResolvedValue({
      count: 2,
      in_progress: false,
      items: [makeFile("a.txt"), makeFile("b.txt")],
    });
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    executeScanSpy.mockClear();
    scanResultsSpy.mockClear();

    // Click the "Name" columnheader. Its computed accessible name also
    // carries the inline resize handle's aria-label ("Name Resize Name
    // column"), so the match is anchored at the start instead of exact.
    await user.click(screen.getByRole("columnheader", { name: /^Name/ }));
    await waitFor(() => expect(scanResultsSpy).toHaveBeenCalledTimes(1));

    // A sort reloads the first page from the server cache — it never
    // re-runs the scan itself.
    expect(executeScanSpy).not.toHaveBeenCalled();
    expect(scanResultsSpy.mock.calls[0][0]).toMatchObject({
      offset: 0,
      sort_by: "filename",
      sort_dir: "asc",
    });
  });

  it("no active directory: scan is a silent no-op", async () => {
    const user = userEvent.setup();
    fetchConfigSpy.mockResolvedValue(makeAppConfig({ active_directory: "", directories: [] }));
    render(<App />);

    // Init settled: without an active directory no config-derived scan ran.
    await waitFor(() => expect(fetchConfigSpy).toHaveBeenCalledTimes(1));
    expect(executeScanSpy).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Scan" }));

    // The scan is refused silently — no request, no error toast.
    expect(executeScanSpy).not.toHaveBeenCalled();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("config_applied notification re-applies config and rescans", async () => {
    // Fake timers drive the 4s notification poll (same treatment as the
    // deferred-rescan scenario above; `shouldAdvanceTime` keeps RTL's
    // waitFor polling alive under vitest fake timers). No pointer/keyboard
    // interaction happens here, so no userEvent advanceTimers wiring is set.
    vi.useFakeTimers({ shouldAdvanceTime: true });
    render(<App />);

    // Init settled: the config-derived scan already ran once, and the init
    // itself only polls from t=4000 — the mocks below are in place first.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    // The next poll tick delivers a config-handoff event (issue #4), and
    // the config it must re-fetch now describes the second launch's machine.
    // One-shot: this scenario drives exactly one poll tick, so only that
    // tick may see the event (the default empty mock covers any later poll).
    notificationsSpy.mockResolvedValueOnce({
      events: [
        {
          id: 1,
          kind: "config_handoff",
          message: "Config applied by second launch.",
          config_applied: true,
        },
      ],
    });
    fetchConfigSpy.mockResolvedValueOnce(
      makeAppConfig({ filters: ["handoff"], extensions: [".yaml"], active_directory: "C:/handoff" }),
    );

    // One poll tick — which also passes the 3.5s auto-dismiss of the init
    // "Loaded config: …" info toast, so the status toast visible after this
    // tick is the event's message, not init residue.
    act(() => vi.advanceTimersByTime(4000));

    // Poll → event consumed → config re-fetched (init + apply) →
    // handleConfigLoaded re-applied it → fresh scan with the NEW config's
    // derived params.
    await waitFor(() => expect(fetchConfigSpy).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(2));

    // The first tick polls from event id 0 — nothing seen before it.
    expect(notificationsSpy).toHaveBeenCalledWith(0);
    // The handoff rescan is machine-issued: attributed trigger=auto (#268 §2).
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/handoff",
      extension: ".yaml",
      filter_text: "handoff",
      max_depth: 10,
      trigger: "auto",
    });

    // The event's message toasts via the action bar's status role.
    expect((await screen.findByRole("status")).textContent).toContain(
      "Config applied by second launch.",
    );
  });

  it("wedge scanner input applies barcode values and rescans after 50 ms", async () => {
    // Fake timers drive the barcode apply path's 50ms rescan timeout (same
    // treatment as the deferred-rescan scenario above; `shouldAdvanceTime`
    // keeps RTL's waitFor polling alive under vitest fake timers).
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    render(<App />);

    // Init settled: the config-derived scan already ran once.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    // USB/wedge scanners type the barcode as keystrokes terminated by Enter.
    // Enable the capture mode, then "type" the payload on body — a
    // non-editable target so the document-level capture listener accumulates
    // it (editable targets are skipped, issue #58), and plain letters hit no
    // shortcut on the empty list.
    await user.click(screen.getByRole("button", { name: "Enable barcode mode" }));
    for (const ch of "filter=.py") {
      fireEvent.keyDown(document.body, { key: ch });
    }
    // NOTE (issue #187): the wedge path consumes this Enter (preventDefault
    // + stopPropagation), so it no longer reaches the global-shortcuts
    // listener's `onExecute` branch — fixed from the pre-#187 behavior
    // where a consumed Enter also executed the selected file.
    fireEvent.keyDown(document.body, { key: "Enter" });

    // The parsed key=value pair applies and the rescan runs after the
    // barcode path's 50ms state-commit timeout.
    act(() => vi.advanceTimersByTime(50));

    // Toast lookup by text, not role: earlier info toasts from this scenario
    // ("Barcode mode ON…") are still inside their 3.5s auto-dismiss at
    // t=50ms, so text pins the exact message rather than whichever toast
    // holds the status role.
    await screen.findByText("Barcode applied: filter=.py");
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(2));
    // The rescan used the NEW filter (issue #34: the barcode hook's depsRef
    // reads the latest deps at fire time — the same guarantee the old
    // handleScanRef read-at-fire gave, now living in useBarcodeMode).
    // Barcode-driven scans are attributed trigger=barcode (#268 §2).
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/data",
      extension: ".mttl",
      filter_text: ".py",
      max_depth: 10,
      trigger: "barcode",
    });
  });

  it("camera detection applies values and prompts on single match", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Init settled: the config-derived scan already ran once (empty page).
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));

    // The scan the camera detection triggers will land on exactly one file —
    // the single-match prompt condition.
    scanResultsSpy.mockResolvedValue({
      count: 1,
      in_progress: false,
      items: [makeFile("only.mttl")],
    });

    // Open the camera modal (stubbed at the top of this file: jsdom has no
    // getUserMedia/BarcodeDetector) and fire its synthetic detection.
    await user.click(screen.getByRole("button", { name: "Scan barcode with camera" }));
    await user.click(screen.getByRole("button", { name: "Detect test code" }));

    // Detection closes the modal…
    expect(screen.queryByText("Detect test code")).not.toBeInTheDocument();
    // …toasts (by text — same toast-slot reasoning as the wedge scenario)…
    await screen.findByText("Barcode detected!");
    // …and rescans with the barcode's parsed values.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(2));
    // Barcode-driven scans are attributed trigger=barcode (#268 §2).
    expect(executeScanSpy.mock.lastCall?.[0]).toEqual({
      directory: "C:/data",
      extension: ".yaml",
      filter_text: "cam",
      max_depth: 10,
      trigger: "barcode",
    });

    // Exactly one match → the launch-confirmation prompt names the file.
    await screen.findByRole("dialog", { name: "1 file matched: only.mttl" });
  });

  it("init persists the config theme to localStorage", async () => {
    fetchConfigSpy.mockResolvedValue(makeAppConfig({ theme: "light" }));
    render(<App />);

    // Init settled: the config-derived scan already ran once. The storage
    // write happens at applyTheme call time (before the scan), while the
    // attribute lands on the next React commit — so storage is asserted
    // directly and the attribute is poll-waited.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    expect(localStorage.getItem("profiles-theme")).toBe("light");
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe("light"));
  });

  it("status bar toggle persists the new theme", async () => {
    const user = userEvent.setup();
    render(<App />);

    // Init settled (the default fixture theme is dark).
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    expect(document.documentElement.dataset.theme).toBe("dark");

    // The toggle shows the mode it switches to — "Light" while dark. A user
    // choice is a preference: attribute and storage both flip to light.
    await user.click(screen.getByRole("button", { name: /light/i }));

    expect(document.documentElement.dataset.theme).toBe("light");
    expect(localStorage.getItem("profiles-theme")).toBe("light");
  });

  it("stored preference is restored at mount and overridden by the config theme after init", async () => {
    // Seed a stored preference that disagrees with the default fixture's
    // config theme (dark) — the #129 restore window sits between the two.
    localStorage.setItem("profiles-theme", "light");
    render(<App />);

    // At mount, BEFORE init settles, the stored preference is already
    // applied (RED before the rewire: every mount started dark and the
    // mount effect even overwrote the stored value with "dark").
    expect(document.documentElement.dataset.theme).toBe("light");

    // After init settles, the config theme wins both the attribute and the
    // persisted value — the config stays source of truth AFTER load. The
    // storage write happens at applyTheme call time (before the scan),
    // while the attribute lands on the next React commit.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    expect(localStorage.getItem("profiles-theme")).toBe("dark");
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe("dark"));
  });

  it("config_applied trial theme changes the session but never persists", async () => {
    // Fake timers drive the 4s notification poll (same treatment as the
    // config_applied scenario above; `shouldAdvanceTime` keeps RTL's
    // waitFor polling alive under vitest fake timers).
    vi.useFakeTimers({ shouldAdvanceTime: true });
    render(<App />);

    // Init settled: the config-derived scan already ran once, and the init
    // itself only polls from t=4000 — the mocks below are in place first.
    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    // Init persisted the default fixture's dark theme.
    expect(localStorage.getItem("profiles-theme")).toBe("dark");

    // The next poll tick delivers a config-handoff event whose config uses
    // a light theme — a session trial per the handleConfigLoaded contract.
    notificationsSpy.mockResolvedValueOnce({
      events: [
        {
          id: 1,
          kind: "config_handoff",
          message: "Config applied by second launch.",
          config_applied: true,
        },
      ],
    });
    fetchConfigSpy.mockResolvedValueOnce(makeAppConfig({ theme: "light" }));

    // One poll tick.
    act(() => vi.advanceTimersByTime(4000));

    // Poll → event consumed → config re-fetched → handleConfigLoaded
    // applied the trial: the running session flips to light…
    await waitFor(() => expect(fetchConfigSpy).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe("light"));

    // …but the stored preference kept the init value (#129: a session
    // trial must not steal the stored preference).
    expect(localStorage.getItem("profiles-theme")).toBe("dark");
  });

  it("shows the scan strip during the initial load and removes it after (#152)", async () => {
    // The hook reads the SSE stream only for counts; the strip's visibility
    // is client state (initialScanActive). A bare inert stub satisfies the
    // EventSource existence check without asserting on stream traffic here.
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (window as any).EventSource = class {
      close() {}
      addEventListener() {}
    };

    // Defer the initial scan so `initialScanActive` is provably true while
    // it is in flight.
    let resolveScan!: (v: { count: number; directory: string }) => void;
    executeScanSpy.mockImplementationOnce(
      () =>
        new Promise((res) => {
          resolveScan = res;
        }),
    );

    render(<App />);

    await waitFor(() => expect(executeScanSpy).toHaveBeenCalledTimes(1));
    // `scanning` stays false during the initial load — only the new
    // initialScanActive gate makes the strip visible here.
    expect(screen.getByTestId("scan-status-strip")).toBeTruthy();

    await act(async () => {
      resolveScan({ count: 0, directory: "C:/data" });
    });
    await waitFor(() => expect(screen.queryByTestId("scan-status-strip")).toBeNull());
  });
});
