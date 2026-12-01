import { describe, expect, it } from "vitest";
import { rawOf } from "./logRaw";
import type { LogEntry } from "../api/types";

function parsedEntry(level: LogEntry["level"], message: string): LogEntry {
  return {
    timestamp: "2026-08-29 13:01:15",
    level,
    source: "MACBOOKFA.LOCAL",
    message,
    event: "SCAN_COMPLETE",
    raw: "", // the server omits raw for parsed entries
  };
}

describe("rawOf", () => {
  it("reconstructs a parsed line byte-exactly against the LOG_FORMAT grammar", () => {
    const entry = parsedEntry("INFO", 'SCAN_COMPLETE dir="base" files=284');
    expect(rawOf(entry)).toBe(
      '2026-08-29 13:01:15 - INFO - MACBOOKFA.LOCAL: SCAN_COMPLETE dir="base" files=284',
    );
  });

  it("pads short level names to the %-4s width (DEBUG stays 5, INFO stays 4)", () => {
    expect(rawOf(parsedEntry("DEBUG", "EVENT x")).endsWith(" - DEBUG - MACBOOKFA.LOCAL: EVENT x")).toBe(true);
    expect(rawOf(parsedEntry("WARNING", "EVENT x")).endsWith(" - WARNING - MACBOOKFA.LOCAL: EVENT x")).toBe(
      true,
    );
  });

  it("returns the torn line verbatim when raw is present", () => {
    const torn: LogEntry = {
      timestamp: "",
      level: "UNKNOWN",
      source: "",
      message: "Traceback (most recent call last):",
      event: "",
      raw: "Traceback (most recent call last):",
    };
    expect(rawOf(torn)).toBe("Traceback (most recent call last):");
  });
});
