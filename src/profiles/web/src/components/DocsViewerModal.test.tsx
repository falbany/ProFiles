// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { BundledDoc } from "../utils/docsBundle";

vi.mock("../api/docs", () => ({
  loadDocs: vi.fn(),
}));

import { loadDocs } from "../api/docs";
import { DocsViewerModal } from "./DocsViewerModal";

const mockLoadDocs = vi.mocked(loadDocs);

const FIXTURE_DOCS: BundledDoc[] = [
  {
    path: "README.md",
    group: "guides",
    pairId: "docs-home",
    lang: null,
    title: "ProFiles Documentation",
    label: "Documentation home",
    content: "# ProFiles Documentation\n\nWelcome to the docs home page.",
  },
  {
    path: "hooks-guide.en.md",
    group: "guides",
    pairId: "hooks-guide",
    lang: "en",
    title: "Hooks Guide",
    content: "# Hooks Guide\n\nHook steps run around launches.",
  },
  {
    path: "hooks-guide.fr.md",
    group: "guides",
    pairId: "hooks-guide",
    lang: "fr",
    title: "Guide des Hooks",
    content: "# Guide des Hooks\n\nLes étapes hook s'exécutent autour des lancements.",
  },
  {
    path: "performance-metrics-guide.md",
    group: "operations",
    pairId: "performance-metrics-guide",
    lang: null,
    title: "Performance Metrics",
    content: "# Performance Metrics\n\nhook metrics reference.",
  },
];

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function renderModal(overrides: Partial<Parameters<typeof DocsViewerModal>[0]> = {}) {
  const onClose = vi.fn();
  const view = render(
    <DocsViewerModal isOpen language="en" onClose={onClose} {...overrides} />,
  );
  return { onClose, view };
}

describe("DocsViewerModal", () => {
  it("renders nothing when closed", () => {
    render(<DocsViewerModal isOpen={false} language="en" onClose={vi.fn()} />);
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("shows a loading state, then the loaded documentation", async () => {
    let resolve!: (docs: BundledDoc[]) => void;
    mockLoadDocs.mockReturnValue(new Promise((r) => (resolve = r)));
    renderModal();
    expect(screen.getByText(/loading documentation/i)).toBeTruthy();
    resolve(FIXTURE_DOCS);
    await waitFor(() => expect(screen.getByRole("dialog")).toBeTruthy());
    expect(screen.getByText("Welcome to the docs home page.")).toBeTruthy();
  });

  it("opens on the documentation home doc", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    renderModal();
    const dialog = await screen.findByRole("dialog");
    // Landing doc per ruled call 3: the README's "Documentation home".
    const sidebar = within(within(dialog).getByLabelText("Documentation contents"));
    const active = sidebar.getByText("Documentation home").closest("button")!;
    expect(active.className).toContain("bg-rail-active");
    // The reading pane shows the home content, not the raw markdown source.
    expect(within(dialog).getByText("Welcome to the docs home page.")).toBeTruthy();
  });

  it("opens a doc from the sidebar", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    renderModal();
    const dialog = await screen.findByRole("dialog");
    const sidebar = within(within(dialog).getByLabelText("Documentation contents"));
    await userEvent.click(sidebar.getByRole("button", { name: /Hooks Guide/ }));
    // Pane re-renders with the selected document's content; crumb follows.
    expect(within(dialog).getByText("Hook steps run around launches.")).toBeTruthy();
    expect(within(dialog).getAllByText("Hooks Guide").length).toBeGreaterThanOrEqual(2);
  });

  it("switches the sidebar to ranked results on query", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    renderModal();
    const dialog = await screen.findByRole("dialog");
    const input = within(dialog).getByLabelText("Search documentation");
    await userEvent.type(input, "hook");
    // Results replace the groups; title matches first.
    expect(within(dialog).getByText("Title matches")).toBeTruthy();
    expect(within(dialog).queryByText(/documentation index|guides$/i)).toBeNull();
    await userEvent.clear(input);
    // Empty query restores the grouped list.
    expect(within(dialog).getByText("Guides")).toBeTruthy();
  });

  it("re-resolves variants when the UI language flips", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    const { view, onClose } = renderModal();
    await screen.findByRole("dialog");
    // FR UI resolves the FR variant of the hooks pair.
    view.rerender(<DocsViewerModal isOpen language="fr" onClose={onClose} />);
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText("Guide des Hooks")).toBeTruthy();
    // Language-neutral docs stay put in both languages.
    expect(within(dialog).getByText("Performance Metrics")).toBeTruthy();
  });

  it("escape closes the modal (Review Focus #5)", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    const { onClose } = renderModal();
    const dialog = await screen.findByRole("dialog");
    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe("DocsViewerModal reading pane scroll (final review fix)", () => {
  it("opens a switched document at the top of the reading pane", async () => {
    mockLoadDocs.mockResolvedValue(FIXTURE_DOCS);
    renderModal();
    const dialog = await screen.findByRole("dialog");
    const sidebar = within(within(dialog).getByLabelText("Documentation contents"));
    await userEvent.click(sidebar.getByRole("button", { name: /Hooks Guide/ }));
    const pane = within(dialog).getByTestId("docs-pane");
    pane.scrollTop = 500; // read halfway down (jsdom: direct property)
    await userEvent.click(sidebar.getByRole("button", { name: /Performance Metrics/ }));
    await waitFor(() => expect(pane.scrollTop).toBe(0));
  });
});
