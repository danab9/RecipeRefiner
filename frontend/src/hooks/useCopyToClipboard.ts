import { useCallback, useEffect, useRef, useState } from "react";

export type CopyStatus = "idle" | "copied" | "error";

/** How long the "Copied" / "Copy failed" feedback stays before resetting. */
const RESET_DELAY_MS = 2000;

/**
 * Copy text to the clipboard and report the outcome. `status` shows
 * "copied" or "error" for a short time, then goes back to "idle", so a button
 * can use it as its own feedback (the app has no toast system).
 */
export function useCopyToClipboard() {
  const [status, setStatus] = useState<CopyStatus>("idle");
  const resetTimer = useRef<ReturnType<typeof setTimeout> | undefined>(
    undefined,
  );

  useEffect(() => () => clearTimeout(resetTimer.current), []);

  const copy = useCallback(async (text: string) => {
    clearTimeout(resetTimer.current);
    try {
      await navigator.clipboard.writeText(text);
      setStatus("copied");
    } catch (error) {
      console.error("Clipboard write failed", error);
      setStatus("error");
    }
    resetTimer.current = setTimeout(() => setStatus("idle"), RESET_DELAY_MS);
  }, []);

  return { copy, status };
}
