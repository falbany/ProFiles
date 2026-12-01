import type { LogEntry } from "../api/types";

/**
 * The original log line for an entry.
 *
 * The server omits `raw` for parsed entries (it is a near-duplicate of
 * the structured fields — issue #268 audit); reconstruct it exactly from
 * the documented grammar `%(asctime)s - %(levelname)-4s - %(source)s:
 * %(message)s` (`%-4s` = minimum width 4, so longer level names are
 * unchanged). Torn lines carry their raw text verbatim.
 */
export function rawOf(entry: LogEntry): string {
  if (entry.raw) return entry.raw;
  return `${entry.timestamp} - ${entry.level.padEnd(4, " ")} - ${entry.source}: ${entry.message}`;
}
