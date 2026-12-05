// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LogViewerModal } from "./LogViewerModal";
import { fetchLogEntries } from "../api/client";
import type { LogEntry, LogResponse } from "../api/types";

vi.mock("../api/client", () => ({
  fetchLogEntries: vi.fn(),
}));

const fetchSpy = vi.mocked(fetchLogEntries);

function makeEntry(message: string): LogEntry {
  return {
    timestamp: "2026-11-07 10:00:00",
    level: "INFO",
    source: "test",
    message,
    event: "",
    raw: "",
  };
}

function makeResponse(message: string, overrides?: Partial<LogResponse>): LogResponse {
  return {
    path: "profiles.log",
    size_bytes: 128,
    unchanged: false,
    total_returned: 1,
    entries: [makeEntry(message)],
    ...overrides,
  };
}

/** Wait out the modal's 250 ms filter debounce. */
const settleDebounce = () => new Promise((resolve) => setTimeout(resolve, 320));

function renderModal() {
  return render(<LogViewerModal isOpen onClose={() => {}} />);
}

beforeEach(() => {
  vi.clearAllMocks();
  fetchSpy.mockResolvedValue(makeResponse("fresh"));
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  document.body.innerHTML = "";
});

describe("LogViewerModal", () => {
  it("test_single_fetch_on_open", async () => {
    renderModal();
    await screen.findByText("fresh");

    // Opening must load once: the debounced filter effect re-fires 250 ms
    // after open, but must skip its first run (issue #139).
    await settleDebounce();
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  it("test_filter_change_refetches_after_debounce", async () => {
    const user = userEvent.setup();
    fetchSpy
      .mockResolvedValueOnce(makeResponse("fresh"))
      .mockResolvedValueOnce(makeResponse("filtered"));
    renderModal();
    await screen.findByText("fresh");

    await user.type(screen.getByLabelText("Filter log lines"), "abc");
    await waitFor(
      () => expect(screen.getByText("filtered")).toBeTruthy(),
      { timeout: 3000 },
    );
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });

  it("test_stale_response_never_overwrites_newer_results", async () => {
    const user = userEvent.setup();

    // The initial open load stalls; a filter change resolves first.
    let resolveInitial: (value: LogResponse) => void = () => {};
    fetchSpy
      .mockImplementationOnce(() => new Promise<LogResponse>((resolve) => { resolveInitial = resolve; }))
      .mockResolvedValueOnce(makeResponse("filtered results"));

    renderModal();
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));

    await user.type(screen.getByLabelText("Filter log lines"), "x");
    // Generous timeout: CI runners juggle 17 workers and the real-timer
    // 250 ms debounce can slip past the 1 s default.
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(2), { timeout: 3000 });
    await screen.findByText("filtered results");

    // The stale response for the *initial* filter lands last — it must be
    // dropped instead of overwriting the newer results (issue #139).
    resolveInitial(makeResponse("stale initial results"));
    await settleDebounce();
    expect(screen.queryByText("stale initial results")).toBeNull();
    expect(screen.getByText("filtered results")).toBeTruthy();
  });

  it("test_shortcut_hint_matches_binding", async () => {
    renderModal();
    // Generous timeout: on loaded CI runners the initial fetch render can
    // slip past the 1 s default.
    await screen.findByText("fresh", {}, { timeout: 3000 });
    // Ctrl+Shift+L toggles the viewer in App — the footer must say so
    // (issue #139), not claim it opens the file externally.
    expect(screen.getByText("toggles this viewer")).toBeTruthy();
    expect(screen.queryByText("opens externally")).toBeNull();
  });

  it("test_live_poll_passes_since_bytes_and_skips_unchanged", async () => {
    vi.useFakeTimers();
    try {
      fetchSpy
        .mockResolvedValueOnce(makeResponse("first"))
        .mockResolvedValueOnce(makeResponse("", { unchanged: true, total_returned: 0, entries: [] }))
        .mockResolvedValueOnce(makeResponse("second", { size_bytes: 999 }));

      renderModal();
      // Flush the initial fetch (no since_bytes — full read).
      await act(async () => {
        await vi.advanceTimersByTimeAsync(0);
      });
      expect(screen.getByText("first")).toBeTruthy();
      expect(fetchSpy.mock.calls[0]?.[0]?.sinceBytes).toBe(0);

      // Poll 1: the server reports unchanged — the entries stay as they were.
      await act(async () => {
        await vi.advanceTimersByTimeAsync(2000);
      });
      expect(fetchSpy.mock.calls[1]?.[0]?.sinceBytes).toBe(128);
      expect(screen.getByText("first")).toBeTruthy();

      // Poll 2: the size moved — a full read refreshes the entries.
      await act(async () => {
        await vi.advanceTimersByTimeAsync(2000);
      });
      expect(fetchSpy.mock.calls[2]?.[0]?.sinceBytes).toBe(128);
      expect(screen.getByText("second")).toBeTruthy();
    } finally {
      vi.useRealTimers();
    }
  });

  it("test_copy_uses_reconstructed_raw_for_parsed_entries", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(navigator.clipboard, "writeText").mockImplementation(writeText);

    // Parsed fixture entries carry raw="" — copy must reconstruct them.
    fetchSpy.mockResolvedValue(makeResponse('SCAN_COMPLETE dir="base" files=284'));
    renderModal();
    await screen.findByText('SCAN_COMPLETE dir="base" files=284');

    await user.click(screen.getByLabelText("Copy visible lines"));

    expect(writeText).toHaveBeenCalledWith(
      "2026-11-07 10:00:00 - INFO - test: SCAN_COMPLETE dir=\"base\" files=284",
    );
  });

  it("reports failed copies and confirms a successful retry", async () => {
    const user = userEvent.setup();
    vi.spyOn(navigator.clipboard, "writeText")
      .mockRejectedValueOnce(new DOMException("Clipboard unavailable", "NotAllowedError"))
      .mockResolvedValueOnce(undefined);
    renderModal();
    await screen.findByText("fresh");

    const copy = screen.getByRole("button", { name: "Copy visible lines" });
    await user.click(copy);
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not copy the visible lines");
    await user.click(copy);
    expect(await screen.findByText("Visible lines copied.")).toHaveAttribute("role", "status");
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
