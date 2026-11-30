import type { DirectoryEntryData } from "../api/types";

/**
 * Build the display-label mapper for the directory combobox (#255).
 *
 * The combobox commits bare round-trippable values (config name or path —
 * what `POST /api/config/select-directory` and `/api/scan` accept), while
 * the unfolded list DRESSES group entries as `"<icon> <label> — N folders"`.
 * Everything else — 📄 path entries and hand-typed paths — passes through
 * untouched, so the committed and displayed strings stay identical for them.
 *
 * Args:
 *     entries: the config response's `directory_entries`, when the server
 *         provides it. An entry is a group iff it has more than one path.
 *
 * Returns:
 *     A pure value → display-label function; identity for non-group values
 *     and safe to call with values absent from `entries` (hand-typed).
 */
export function makeDirectoryLabel(
  entries?: DirectoryEntryData[],
): (value: string) => string {
  const groupLabels = new Map<string, string>();
  for (const entry of entries ?? []) {
    if (entry.paths.length > 1) {
      groupLabels.set(
        entry.label,
        `${entry.icon} ${entry.label} — ${entry.paths.length} folders`,
      );
    }
  }
  return (value: string) => groupLabels.get(value) ?? value;
}
