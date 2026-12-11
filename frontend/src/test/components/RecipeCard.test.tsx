import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import RecipeCard from "@/components/RecipeCard";
import { renderWithProviders } from "@/test/renderWithProviders";
import type { Recipe } from "@/types/recipe";

const { deleteRecipe, updateRecipe } = vi.hoisted(() => ({
  deleteRecipe: vi.fn(),
  updateRecipe: vi.fn(),
}));

vi.mock("@/api/recipes", () => ({
  scrapeRecipe: vi.fn(),
  getHistory: vi.fn(),
  deleteRecipe,
  updateRecipe,
}));

// Sign the user in so `useMe` resolves to a User and the Edit action can appear.
vi.mock("@/api/auth", () => ({
  getMe: vi.fn().mockResolvedValue({ userId: 1, username: "test" }),
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
}));

const recipe: Recipe = {
  id: 1,
  title: "Test Recipe",
  ingredients: ["1 egg"],
  instructions: "Cook it well.",
  url: "https://example.com/recipe",
};

describe("RecipeCard", () => {
  it("starts collapsed in the history variant and expands on toggle", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RecipeCard recipe={recipe} variant="history" />);

    expect(screen.queryByText("Ingredients")).not.toBeInTheDocument();
    expect(screen.queryByText("Instructions")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Expand recipe" }));

    expect(screen.getByText("Ingredients")).toBeInTheDocument();
    expect(screen.getByText("Instructions")).toBeInTheDocument();
    expect(screen.getByText("1 egg")).toBeInTheDocument();
  });

  it("opens the delete confirmation modal when Delete is clicked", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RecipeCard recipe={recipe} variant="history" />);

    // Delete now lives in the header and only shows once the card is expanded.
    await user.click(screen.getByRole("button", { name: "Expand recipe" }));
    await user.click(screen.getByRole("button", { name: "Delete" }));

    expect(
      screen.getByRole("dialog", { name: "Delete recipe?" }),
    ).toBeInTheDocument();
  });

  it("shows the Edit action for a signed-in user with a saved recipe", async () => {
    renderWithProviders(<RecipeCard recipe={recipe} variant="result" />);

    // `useMe` resolves async, so wait for the Edit button to appear.
    expect(
      await screen.findByRole("button", { name: "Edit" }),
    ).toBeInTheDocument();
  });

  it("hides the Edit action when the recipe has no backend id", async () => {
    renderWithProviders(
      <RecipeCard recipe={{ ...recipe, id: 0 }} variant="result" />,
    );

    // Give `useMe` time to resolve, then confirm Edit still never appears.
    await waitFor(() =>
      expect(screen.queryByText("Instructions")).toBeInTheDocument(),
    );
    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
  });

  it("renders the editor when Edit is clicked and returns to read view on Cancel", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RecipeCard recipe={recipe} variant="result" />);

    await user.click(await screen.findByRole("button", { name: "Edit" }));

    expect(screen.getByLabelText("Recipe title")).toHaveValue("Test Recipe");
    expect(screen.getByRole("button", { name: "Update" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Cancel" }));

    expect(screen.queryByLabelText("Recipe title")).not.toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Test Recipe" }),
    ).toBeInTheDocument();
  });

  it("sends the edited recipe on Update and returns to read view on success", async () => {
    const user = userEvent.setup();
    updateRecipe.mockResolvedValue({ ...recipe, title: "Edited Recipe" });
    renderWithProviders(<RecipeCard recipe={recipe} variant="result" />);

    await user.click(await screen.findByRole("button", { name: "Edit" }));
    const titleInput = screen.getByLabelText("Recipe title");
    await user.clear(titleInput);
    await user.type(titleInput, "Edited Recipe");
    await user.click(screen.getByRole("button", { name: "Update" }));

    await waitFor(() =>
      expect(screen.queryByLabelText("Recipe title")).not.toBeInTheDocument(),
    );
    expect(updateRecipe.mock.calls[0][0]).toEqual({
      ...recipe,
      title: "Edited Recipe",
    });
  });

  it("stays in edit mode when the update fails", async () => {
    const user = userEvent.setup();
    updateRecipe.mockRejectedValue(new Error("Network error"));
    renderWithProviders(<RecipeCard recipe={recipe} variant="result" />);

    await user.click(await screen.findByRole("button", { name: "Edit" }));
    await user.click(screen.getByRole("button", { name: "Update" }));

    await waitFor(() => expect(updateRecipe).toHaveBeenCalled());
    expect(screen.getByLabelText("Recipe title")).toBeInTheDocument();
  });

  it("collapsing the chevron while editing returns to the collapsed read view", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RecipeCard recipe={recipe} variant="history" />);

    await user.click(screen.getByRole("button", { name: "Expand recipe" }));
    await user.click(await screen.findByRole("button", { name: "Edit" }));

    expect(screen.getByLabelText("Recipe title")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Collapse recipe" }));

    expect(screen.queryByLabelText("Recipe title")).not.toBeInTheDocument();
    expect(screen.queryByText("Ingredients")).not.toBeInTheDocument();
  });

  it("copies the ingredients one per line and confirms", async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, "writeText");
    renderWithProviders(
      <RecipeCard
        recipe={{ ...recipe, ingredients: ["1 egg", "2 cups flour"] }}
        variant="result"
      />,
    );

    await user.click(screen.getByRole("button", { name: "Copy" }));

    expect(writeText).toHaveBeenCalledWith("1 egg\n2 cups flour");
    expect(
      await screen.findByRole("button", { name: "Copied" }),
    ).toBeInTheDocument();
  });

  it("tells the user when copying fails", async () => {
    const user = userEvent.setup();
    vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(
      new Error("denied"),
    );
    vi.spyOn(console, "error").mockImplementation(() => {});
    renderWithProviders(<RecipeCard recipe={recipe} variant="result" />);

    await user.click(screen.getByRole("button", { name: "Copy" }));

    expect(
      await screen.findByRole("button", { name: "Copy failed" }),
    ).toBeInTheDocument();
  });

  it("disables Copy when there are no ingredients", () => {
    renderWithProviders(
      <RecipeCard recipe={{ ...recipe, ingredients: [] }} variant="result" />,
    );

    expect(screen.getByRole("button", { name: "Copy" })).toBeDisabled();
  });

  it("hides Copy and Share on a collapsed history card", () => {
    renderWithProviders(<RecipeCard recipe={recipe} variant="history" />);

    expect(
      screen.queryByRole("button", { name: "Copy" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Share" }),
    ).not.toBeInTheDocument();
  });

  it("opens the share modal without collapsing a history card", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RecipeCard recipe={recipe} variant="history" />);

    await user.click(screen.getByRole("button", { name: "Expand recipe" }));
    await user.click(screen.getByRole("button", { name: "Copy" }));
    await user.click(screen.getByRole("button", { name: "Share" }));

    expect(
      screen.getByRole("dialog", { name: "Share recipe" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Ingredients")).toBeInTheDocument();
  });
});
