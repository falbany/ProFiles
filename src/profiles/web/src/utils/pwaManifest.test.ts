import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { pwaIncludeAssets, pwaManifest } from "./pwaManifest";

const webRoot = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const publicDir = join(webRoot, "public");

/** Read the IHDR dimensions of a PNG file. */
function pngSize(file: string): [number, number] {
  const buf = readFileSync(file);
  return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
}

describe("PWA manifest assets (issue #275)", () => {
  it("every manifest icon exists in public/ with its declared size", () => {
    for (const icon of pwaManifest.icons) {
      const file = join(publicDir, icon.src.replace(/^\//, ""));
      expect(existsSync(file), `${icon.src} is missing from public/`).toBe(
        true,
      );
      const [w, h] = pngSize(file);
      const [dw, dh] = icon.sizes.split("x").map(Number);
      expect([w, h], `${icon.src} is ${w}x${h}, declared ${icon.sizes}`).toEqual(
        [dw, dh],
      );
    }
  });

  it("manifest declares a maskable icon so the app stays installable", () => {
    expect(
      pwaManifest.icons.some((icon) => icon.purpose?.includes("maskable")),
    ).toBe(true);
  });

  it("every includeAssets entry exists in public/", () => {
    for (const asset of pwaIncludeAssets) {
      expect(
        existsSync(join(publicDir, asset)),
        `${asset} is missing from public/`,
      ).toBe(true);
    }
  });

  it("index.html declares an apple-touch-icon that exists in public/", () => {
    const html = readFileSync(join(webRoot, "index.html"), "utf-8");
    const match =
      /<link[^>]*rel=["']apple-touch-icon["'][^>]*href=["']([^"']+)["']/i.exec(
        html,
      );
    expect(match, "no apple-touch-icon link in index.html").not.toBeNull();
    const file = join(publicDir, match![1].replace(/^\//, ""));
    expect(existsSync(file), `${match![1]} is missing from public/`).toBe(
      true,
    );
  });
});
