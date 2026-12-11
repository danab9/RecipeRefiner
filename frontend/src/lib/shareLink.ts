/**
 * The origin of the RecipeRefiner site. The web app is served from it, so the
 * page origin is right. The extension popup runs on a `moz-extension://` or
 * `chrome-extension://` origin, so there the site is derived from the API base
 * (`…/api` → root), set in `.env.extension`.
 */
export function getSiteOrigin(): string {
  const { protocol, origin } = window.location;
  if (protocol === "http:" || protocol === "https:") {
    return origin;
  }

  const apiUrl: string | undefined = import.meta.env.VITE_API_URL;
  if (!apiUrl) {
    throw new Error(
      "VITE_API_URL must be set to build site links outside the web app.",
    );
  }
  return apiUrl.replace(/\/api\/?$/, "");
}

/**
 * A link that opens RecipeRefiner and refines `sourceUrl` on load (the index
 * route reads `?url=`). Anyone can open it; no account is needed.
 */
export function buildShareLink(sourceUrl: string): string {
  return `${getSiteOrigin()}/?url=${encodeURIComponent(sourceUrl)}`;
}
