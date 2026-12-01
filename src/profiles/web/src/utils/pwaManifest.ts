/**
 * PWA manifest definition shared between the Vite build config and the test
 * suite (issue #275).
 *
 * Keeping the icon list and the precached asset list in one module means a
 * missing `public/` asset fails the test run instead of surfacing as 404s
 * and a broken install prompt in the browser.
 */

export interface PwaIcon {
  /** URL path of the icon, relative to the site root. */
  src: string;
  /** Declared dimensions, e.g. "192x192". */
  sizes: string;
  type: "image/png";
  /** Optional icon purpose; "maskable" variants fill the safe zone. */
  purpose?: "any" | "maskable" | "any maskable";
}

export interface PwaManifestConfig {
  name: string;
  short_name: string;
  description: string;
  theme_color: string;
  background_color: string;
  display: "standalone";
  icons: PwaIcon[];
}

/** Files in `public/` that vite-plugin-pwa must precache. */
export const pwaIncludeAssets: readonly string[] = [
  "favicon.svg",
  "profiles-128.png",
];

export const pwaManifest: PwaManifestConfig = {
  name: "ProFiles Launcher",
  short_name: "ProFiles",
  description: "Modern desktop & test bench file launcher",
  theme_color: "#0f172a",
  background_color: "#020617",
  display: "standalone",
  icons: [
    {
      src: "/icon-192.png",
      sizes: "192x192",
      type: "image/png",
    },
    {
      src: "/icon-512.png",
      sizes: "512x512",
      type: "image/png",
    },
    {
      src: "/icon-192-maskable.png",
      sizes: "192x192",
      type: "image/png",
      purpose: "maskable",
    },
    {
      src: "/icon-512-maskable.png",
      sizes: "512x512",
      type: "image/png",
      purpose: "maskable",
    },
  ],
};
