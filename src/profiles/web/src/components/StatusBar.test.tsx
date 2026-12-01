// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StatusBar } from "./StatusBar";
import type { SystemInfo } from "../api/types";

const systemInfo: SystemInfo = {
  hostname: "st-465",
  ip: "172.16.41.65",
  username: "operator",
  os_release: "Windows 11",
  lan_enabled: false,
};

/** Build minimal StatusBar props for each scenario. */
function baseProps() {
  return {
    systemInfo,
    fileCount: 1,
    theme: "dark" as const,
    onToggleTheme: vi.fn(),
    onOpenLog: vi.fn(),
    onOpenConfig: vi.fn(),
    onShowShortcuts: vi.fn(),
  };
}

afterEach(() => cleanup());

describe("StatusBar LAN toggle", () => {
  it("shows the LAN switch and forwards the requested next state", async () => {
    const onToggleLan = vi.fn();
    render(<StatusBar {...baseProps()} lanEnabled={false} onToggleLan={onToggleLan} />);
    const sw = screen.getByRole("button", { name: /lan/i });
    expect(sw).not.toBeDisabled();
    await userEvent.click(sw);
    expect(onToggleLan).toHaveBeenCalledWith(true);
  });

  it("does not offer config loading any more (issue #101)", () => {
    // "Load config…" moved into the config editor's header; the StatusBar
    // must not carry a loading entry point (or the prop that fed it).
    render(<StatusBar {...baseProps()} />);
    expect(screen.queryByText(/load config/i)).toBeNull();
  });

  it("reflects the enabled state via aria-pressed", () => {
    render(<StatusBar {...baseProps()} lanEnabled={true} onToggleLan={vi.fn()} />);
    expect(screen.getByRole("button", { name: /lan/i })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
  });

  it("disables the switch while the bind state is unknown", () => {
    render(<StatusBar {...baseProps()} lanEnabled={null} onToggleLan={vi.fn()} />);
    expect(screen.getByRole("button", { name: /lan/i })).toBeDisabled();
  });

  it("renders no LAN switch without a toggle handler", () => {
    render(<StatusBar {...baseProps()} lanEnabled={false} />);
    expect(screen.queryByRole("button", { name: /lan/i })).toBeNull();
  });
});

describe("StatusBar command palette button", () => {
  it("forwards the click and advertises the shortcut", async () => {
    const onOpenCommandPalette = vi.fn();
    render(<StatusBar {...baseProps()} onOpenCommandPalette={onOpenCommandPalette} />);

    const button = screen.getByRole("button", { name: /commands/i });
    expect(button).toHaveAttribute("aria-keyshortcuts", "Control+Shift+P");
    await userEvent.click(button);
    expect(onOpenCommandPalette).toHaveBeenCalledTimes(1);
  });

  it("renders no button without a handler", () => {
    render(<StatusBar {...baseProps()} />);
    expect(screen.queryByRole("button", { name: /commands/i })).toBeNull();
  });
});

describe("StatusBar narrow layout (#276)", () => {
  it("lets the footer row wrap instead of clipping its controls", () => {
    const { container } = render(<StatusBar {...baseProps()} />);
    const footer = container.querySelector("footer");
    expect(footer).not.toBeNull();
    expect(footer!.className).toContain("flex-wrap");
    expect(footer!.className).toContain("gap-y-1.5");
  });

  it("lets the right-side control group wrap too", () => {
    render(<StatusBar {...baseProps()} fileCount={26188} />);
    // The count must not collapse into a vertical stack of one word per line.
    expect(screen.getByText(/files found/i).className).toContain("whitespace-nowrap");
  });

  it("truncates long identity anchors instead of pushing the row wide", () => {
    render(<StatusBar {...baseProps()} />);
    for (const name of [/st-465/i, /172\.16\.41\.65/i]) {
      const link = screen.getByRole("link", { name });
      expect(link.className).toContain("min-w-0");
      expect(link.className).toContain("truncate");
    }
  });
});

describe("StatusBar documentation button", () => {
  it("forwards the click and advertises the shortcut", async () => {
    const onOpenDocs = vi.fn();
    render(<StatusBar {...baseProps()} onOpenDocs={onOpenDocs} />);

    const button = screen.getByRole("button", { name: /docs/i });
    expect(button).toHaveAttribute("aria-keyshortcuts", "Control+Shift+D");
    await userEvent.click(button);
    expect(onOpenDocs).toHaveBeenCalledTimes(1);
  });

  it("renders no button without a handler", () => {
    render(<StatusBar {...baseProps()} />);
    expect(screen.queryByRole("button", { name: /docs/i })).toBeNull();
  });
});
