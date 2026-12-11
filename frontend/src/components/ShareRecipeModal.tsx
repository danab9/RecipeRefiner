import { Check, Copy, Share2 } from "lucide-react";
import Modal from "@/components/Modal";
import Button from "@/components/ui/Button";
import TextField from "@/components/ui/TextField";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { buildShareLink } from "@/lib/shareLink";
import type { Recipe } from "@/types/recipe";

type ShareRecipeModalProps = {
  recipe: Recipe;
  open: boolean;
  onClose: () => void;
};

/**
 * Lets the user share a recipe as a RecipeRefiner link: copy it, or hand it to
 * the device's share sheet where the browser supports `navigator.share`.
 */
export default function ShareRecipeModal({
  recipe,
  open,
  onClose,
}: ShareRecipeModalProps) {
  const { copy, status } = useCopyToClipboard();
  const canUseShareSheet = typeof navigator.share === "function";

  // Only build the link while open: it is not needed otherwise.
  const shareLink = open ? buildShareLink(recipe.url) : "";

  async function handleShareSheet() {
    try {
      await navigator.share({ title: recipe.title, url: shareLink });
    } catch (error) {
      // AbortError means the user closed the share sheet: not a failure.
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        console.error("Share failed", error);
      }
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Share recipe"
      footer={
        <Button variant="ghost" onClick={onClose}>
          Close
        </Button>
      }
    >
      <div className="flex flex-col gap-4">
        <TextField
          label="Recipe link"
          value={shareLink}
          readOnly
          onFocus={(event) => event.currentTarget.select()}
        />
        <div className="flex flex-col gap-2 sm:flex-row">
          <Button
            variant="primary"
            className="sm:flex-1"
            onClick={() => copy(shareLink)}
          >
            {status === "copied" ? (
              <Check size={16} aria-hidden="true" />
            ) : (
              <Copy size={16} aria-hidden="true" />
            )}
            <span aria-live="polite">
              {status === "copied"
                ? "Copied"
                : status === "error"
                  ? "Copy failed"
                  : "Copy link"}
            </span>
          </Button>
          {canUseShareSheet && (
            <Button
              variant="ghost"
              className="sm:flex-1"
              onClick={handleShareSheet}
            >
              <Share2 size={16} aria-hidden="true" />
              Share…
            </Button>
          )}
        </div>
      </div>
    </Modal>
  );
}
