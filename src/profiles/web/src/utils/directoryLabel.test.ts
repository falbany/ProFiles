import { describe, expect, it } from "vitest";
import { makeDirectoryLabel } from "./directoryLabel";

/**
 * Directory combobox display labels (#255): group entries (config with
 * several scan paths) are dressed as "📁 <name> — N folders" for DISPLAY
 * only, while the committed combobox values stay the bare round-trippable
 * strings (config name or path). Unknown values pass through untouched so
 * hand-typed paths keep their identity.
 */
describe("makeDirectoryLabel", () => {
  it("dresses group entries and leaves paths bare", () => {
    const label = makeDirectoryLabel([
      { label: "prod", icon: "📁", paths: ["/a", "/b", "/c"] },
      { label: "/only", icon: "📄", paths: ["/only"] },
    ]);
    expect(label("prod")).toBe("📁 prod — 3 folders");
    expect(label("/only")).toBe("/only");
    expect(label("/typed/by/hand")).toBe("/typed/by/hand");
    expect(makeDirectoryLabel(undefined)("/x")).toBe("/x");
  });
});
