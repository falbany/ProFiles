import type { BundledDoc } from "../utils/docsBundle";

let cache: BundledDoc[] | null = null;

/**
 * The bundled documentation, loaded lazily: the dynamic import keeps the
 * bundle in its own chunk (first modal open pays the fetch, the startup
 * bundle never does), and the module-level memo makes repeat opens and
 * concurrent callers share one import.
 */
export async function loadDocs(): Promise<BundledDoc[]> {
  if (!cache) {
    const mod = await import("virtual:docs-bundle");
    cache = mod.default;
  }
  return cache;
}
