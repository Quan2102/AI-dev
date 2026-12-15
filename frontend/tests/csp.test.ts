import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import { connectSources, withPolicy } from "../scripts/csp.mjs";

const page = '<html><head><title>x</title></head><body><script>run()</script><script src="/a.js"></script></body></html>';

describe("content security policy", () => {
  it("allows exactly the inline scripts in the page, before any other head content", () => {
    const html = withPolicy(page, ["https://api.example.com"]);
    const hash = createHash("sha256").update("run()").digest("base64");
    expect(html).toContain(`script-src 'self' 'sha256-${hash}';`);
    expect(html).toContain("connect-src 'self' https://api.example.com");
    expect(html).not.toMatch(/script-src[^;]*unsafe/);
    expect(html.indexOf("http-equiv")).toBeLessThan(html.indexOf("<title>"));
  });

  it("connects only to the configured origins", () => {
    expect(
      connectSources({
        NEXT_PUBLIC_API_BASE_URL: "https://api.example.com/base",
        NEXT_PUBLIC_SUPABASE_URL: "https://p.supabase.co",
      }),
    ).toEqual(["https://api.example.com", "https://p.supabase.co"]);
  });
});
