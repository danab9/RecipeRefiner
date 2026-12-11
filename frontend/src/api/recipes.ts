import api from "@/lib/axios";
import type { Recipe } from "@/types/recipe";

/** Scrape and refine a recipe from a URL. Saves to history when logged in. */
export async function scrapeRecipe(url: string): Promise<Recipe> {
  const { data } = await api.post<{ recipe: Recipe }>("/", { url });
  return data.recipe;
}

/** The logged-in user's saved recipes (backend caps at 20). */
export async function getHistory(): Promise<Recipe[]> {
  const { data } = await api.get<{ recipes: Recipe[] }>("/history/");
  return data.recipes;
}

/** Remove a saved recipe by id. */
export async function deleteRecipe(id: number): Promise<void> {
  await api.delete(`/delete/${id}`);
}

/**
 * Overwrite a saved recipe's title, ingredients, and instructions. The backend
 * echoes only the edited fields, so the result has no `url`.
 */
export async function updateRecipe(
  recipe: Recipe,
): Promise<Omit<Recipe, "url">> {
  const { id, title, ingredients, instructions } = recipe;
  const { data } = await api.put<{ recipe: Omit<Recipe, "url"> }>(`/update/${id}`, {
    title,
    ingredients,
    instructions,
  });
  return data.recipe;
}
