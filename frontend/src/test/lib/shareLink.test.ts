import { afterEach, describe, expect, it, vi } from "vitest";
import { buildShareLink, getSiteOrigin } from "@/lib/shareLink";

const SOURCE = "https://example.com/recipes/soup?id=1&x=y";

describe("shareLink", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("uses the page origin in the web app", () => {
    expect(getSiteOrigin()).toBe(window.location.origin);
    expect(buildShareLink(SOURCE)).toBe(
      `${window.location.origin}/?url=${encodeURIComponent(SOURCE)}`,
    );
  });

  it("derives the site from VITE_API_URL on an extension page", () => {
    vi.stubGlobal("location", {
      protocol: "moz-extension:",
      origin: "moz-extension://abc",
    });
    vi.stubEnv("VITE_API_URL", "https://reciperefiner.onrender.com/api");

    expect(buildShareLink(SOURCE)).toBe(
      `https://reciperefiner.onrender.com/?url=${encodeURIComponent(SOURCE)}`,
    );
  });

  it("fails fast on an extension page without VITE_API_URL", () => {
    vi.stubGlobal("location", {
      protocol: "chrome-extension:",
      origin: "chrome-extension://abc",
    });
    vi.stubEnv("VITE_API_URL", "");

    expect(() => getSiteOrigin()).toThrow(/VITE_API_URL/);
  });
});
