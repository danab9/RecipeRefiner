import { useState } from "react";
import {
  Check,
  ChefHat,
  ChevronDown,
  Copy,
  FileText,
  ListChecks,
  Pencil,
  Share2,
  Trash2,
} from "lucide-react";
import IngredientList from "@/components/IngredientList";
import Modal from "@/components/Modal";
import RecipeCardEditor from "@/components/RecipeCardEditor";
import ShareRecipeModal from "@/components/ShareRecipeModal";
import Button from "@/components/ui/Button";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useDeleteRecipe } from "@/hooks/useDeleteRecipe";
import { useMe } from "@/hooks/useMe";
import { useUpdateRecipe } from "@/hooks/useUpdateRecipe";
import type { Recipe } from "@/types/recipe";

export type RecipeCardVariant = "result" | "history";

type RecipeCardProps = {
  recipe: Recipe;
  variant?: RecipeCardVariant;
};

/**
 * Displays a refined recipe. The 'result' variant (fresh scrape) is always
 * expanded; the 'history' variant starts collapsed and adds a delete action.
 * Both offer Copy (ingredients, one per line) and Share (a link that refines
 * the source page again).
 * Signed-in users with a saved recipe can switch the card into inline edit mode
 * (rendered by RecipeCardEditor).
 */
export default function RecipeCard({
  recipe,
  variant = "result",
}: RecipeCardProps) {
  const isHistory = variant === "history";
  const [expanded, setExpanded] = useState(!isHistory);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const copyIngredients = useCopyToClipboard();
  const deleteRecipe = useDeleteRecipe();
  const updateRecipe = useUpdateRecipe();
  // Edit is gated on auth plus a real backend id — an unsaved scrape has none.
  // Skip the /api/me/ probe entirely when there's no id (fresh scrape): edit is
  // impossible either way, so the request is pure waste. This also keeps the
  // extension popup from calling /api/me/ at all, matching its privacy policy.
  const me = useMe({ enabled: Boolean(recipe.id) });
  const canEdit = Boolean(me.data) && Boolean(recipe.id);

  function handleConfirmDelete() {
    deleteRecipe.mutate(recipe.id, {
      onSuccess: () => setConfirmOpen(false),
    });
  }

  function handleUpdate(edited: Recipe) {
    updateRecipe.mutate(edited, {
      onSuccess: () => setIsEditing(false),
    });
  }

  function handleCancel() {
    setIsEditing(false);
  }

  function handleCollapse() {
    setIsEditing(false);
    setExpanded(false);
  }

  return (
    <div className="mx-auto max-w-7xl overflow-hidden rounded-card border border-line bg-surface shadow-sm">
      {isEditing ? (
        <RecipeCardEditor
          recipe={recipe}
          variant={variant}
          onUpdate={handleUpdate}
          onCancel={handleCancel}
          onCollapse={handleCollapse}
        />
      ) : (
        <>
          <div
            className="flex cursor-pointer flex-wrap items-center gap-3 p-4 sm:p-6"
            onClick={() => setExpanded((previous) => !previous)}
          >
            <ChefHat
              size={24}
              className="shrink-0 text-accent"
              aria-hidden="true"
            />
            <h2 className="min-w-0 flex-1 text-xl font-semibold wrap-break-word text-content sm:text-2xl">
              {recipe.title}
            </h2>
            {(!isHistory || expanded) && (
              <>
                {/* stopPropagation: the header row toggles expand on click. */}
                <Button
                  variant="ghost"
                  size="sm"
                  disabled={recipe.ingredients.length === 0}
                  onClick={(event) => {
                    event.stopPropagation();
                    copyIngredients.copy(recipe.ingredients.join("\n"));
                  }}
                >
                  {copyIngredients.status === "copied" ? (
                    <Check size={16} aria-hidden="true" />
                  ) : (
                    <Copy size={16} aria-hidden="true" />
                  )}
                  <span aria-live="polite">
                    {copyIngredients.status === "copied"
                      ? "Copied"
                      : copyIngredients.status === "error"
                        ? "Copy failed"
                        : "Copy"}
                  </span>
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={(event) => {
                    event.stopPropagation();
                    setShareOpen(true);
                  }}
                >
                  <Share2 size={16} aria-hidden="true" />
                  Share
                </Button>
              </>
            )}
            {canEdit && (!isHistory || expanded) && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsEditing(true)}
              >
                <Pencil size={16} aria-hidden="true" />
                Edit
              </Button>
            )}
            {isHistory && expanded && (
              <Button
                variant="danger"
                size="sm"
                onClick={() => setConfirmOpen(true)}
              >
                <Trash2 size={16} aria-hidden="true" />
                Delete
              </Button>
            )}
            {isHistory && (
              <Button
                variant="ghost"
                size="sm"
                aria-expanded={expanded}
                aria-label={expanded ? "Collapse recipe" : "Expand recipe"}
                onClick={(e) => {
                  e.stopPropagation();
                  setExpanded((previous) => !previous);
                }}
              >
                <ChevronDown
                  size={18}
                  className={`transition-transform ${expanded ? "rotate-180" : ""}`}
                  aria-hidden="true"
                />
              </Button>
            )}
          </div>

          {expanded && (
            <div className="grid gap-6 border-t border-line p-4 sm:p-6 md:grid-cols-[5fr_7fr]">
              <div>
                <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-content">
                  <ListChecks
                    size={18}
                    className="text-accent"
                    aria-hidden="true"
                  />
                  Ingredients
                </h3>
                <IngredientList ingredients={recipe.ingredients} />
              </div>
              <div className="border-t border-line pt-6 md:border-t-0 md:border-l md:pt-0 md:pl-6">
                <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-content">
                  <FileText
                    size={18}
                    className="text-accent"
                    aria-hidden="true"
                  />
                  Instructions
                </h3>
                <p className="leading-relaxed whitespace-pre-line text-content">
                  {recipe.instructions}
                </p>
              </div>
            </div>
          )}
        </>
      )}

      <ShareRecipeModal
        recipe={recipe}
        open={shareOpen}
        onClose={() => setShareOpen(false)}
      />

      {isHistory && (
        <Modal
          open={confirmOpen}
          onClose={() => setConfirmOpen(false)}
          title="Delete recipe?"
          footer={
            <>
              <Button variant="ghost" onClick={() => setConfirmOpen(false)}>
                Cancel
              </Button>
              <Button
                variant="danger"
                loading={deleteRecipe.isPending}
                onClick={handleConfirmDelete}
              >
                Delete
              </Button>
            </>
          }
        >
          <p className="text-content">
            Are you sure you want to delete &ldquo;{recipe.title}&rdquo; from
            your history? This cannot be undone.
          </p>
        </Modal>
      )}
    </div>
  );
}
