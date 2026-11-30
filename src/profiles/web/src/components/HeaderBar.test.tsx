// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { HeaderBar } from "./HeaderBar";

beforeEach(() => {
  // jsdom does not implement scrollIntoView (combobox keep-in-view effect).
  Element.prototype.scrollIntoView = vi.fn();
});

afterEach(() => cleanup());

describe("HeaderBar directory combobox", () => {
  it("renders group labels in the directory list while committing bare values", () => {
    const onDirectoryChange = vi.fn();
    render(
      <HeaderBar
        title="demo"
        release="1.2.3"
        directories={["prod", "/only/path"]}
        activeDirectory="/only/path"
        onDirectoryChange={onDirectoryChange}
        directoryOptionLabel={(value) => (value === "prod" ? "📁 prod — 2 folders" : value)}
      />,
    );

    // Unfold the list: the group entry shows its DRESSED label…
    fireEvent.click(screen.getByRole("button", { name: "Show directory options" }));
    const option = screen.getByRole("option", { name: "📁 prod — 2 folders" });

    // …but the commit carries the bare round-trippable value (#255).
    fireEvent.click(option);
    expect(onDirectoryChange).toHaveBeenCalledTimes(1);
    expect(onDirectoryChange).toHaveBeenCalledWith("prod");
  });
});
