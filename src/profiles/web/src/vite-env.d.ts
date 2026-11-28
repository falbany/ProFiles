/// <reference types="vite/client" />

// Injected at build time by vite.config.ts from [project].version in the
// repo-root pyproject.toml (single source of truth for the app version).
declare const __APP_VERSION__: string;

// The build-time documentation bundle (issue #241): emitted by
// docsBundlePlugin in vite.config.ts from the repo's docs/ tree. The JSON
// array literal default export is the BundledDoc[] itself.
declare module "virtual:docs-bundle" {
  const docs: import("./utils/docsBundle").BundledDoc[];
  export default docs;
}
