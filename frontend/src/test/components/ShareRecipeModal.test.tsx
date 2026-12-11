import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ShareRecipeModal from "@/components/ShareRecipeModal";
import type { Recipe } from "@/types/recipe";

const recipe: Recipe = {
  id: 1,
  title: "Test Recipe",
  ingredients: ["1 egg"],
  instructions: "Cook it well.",
  url: "https://example.com/recipe",
};

const expectedLink = `${window.location.origin}/?url=${encodeURIComponent(recipe.url)}`;

function renderModal() {
  return render(
    <ShareRecipeModal recipe={recipe} open onClose={vi.fn()} />,
  );
}

describe("ShareRecipeModal", () => {
  afterEach(() => {
    // jsdom has no navigator.share; remove any stub a test added.
    delete (navigator as { share?: unknown }).share;
  });

  it("shows the share link", () => {
    renderModal();

    expect(screen.getByLabelText("Recipe link")).toHaveValue(expectedLink);
  });

  it("copies the link and confirms", async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, "writeText");
    renderModal();

    await user.click(screen.getByRole("button", { name: "Copy link" }));

    expect(writeText).toHaveBeenCalledWith(expectedLink);
    expect(
      await screen.findByRole("button", { name: "Copied" }),
    ).toBeInTheDocument();
  });

  it("hides Share… when the browser has no share sheet", () => {
    renderModal();

    expect(
      screen.queryByRole("button", { name: "Share…" }),
    ).not.toBeInTheDocument();
  });

  it("opens the share sheet with the title and link", async () => {
    const user = userEvent.setup();
    const share = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "share", {
      value: share,
      configurable: true,
    });
    renderModal();

    await user.click(screen.getByRole("button", { name: "Share…" }));

    expect(share).toHaveBeenCalledWith({
      title: "Test Recipe",
      url: expectedLink,
    });
  });
});
