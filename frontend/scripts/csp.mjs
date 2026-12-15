// Writes a Content-Security-Policy into every exported page.
// A static export has no server to issue nonces, so each inline script is allowed by its hash.
import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const INLINE_SCRIPT = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g;

export function connectSources(env) {
  return [env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000", env.NEXT_PUBLIC_SUPABASE_URL]
    .filter(Boolean)
    .map((url) => new URL(url).origin);
}

export function withPolicy(html, connect) {
  const hashes = new Set(
    [...html.matchAll(INLINE_SCRIPT)].map(
      ([, code]) => `'sha256-${createHash("sha256").update(code).digest("base64")}'`,
    ),
  );
  const policy = [
    "default-src 'none'",
    `script-src 'self' ${[...hashes].join(" ")}`.trim(),
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    "img-src 'self' data:",
    `connect-src 'self' ${connect.join(" ")}`,
    "manifest-src 'self'",
    "base-uri 'none'",
    "form-action 'self'",
  ].join("; ");
  const head = /<head[^>]*>/.exec(html);
  if (!head) throw new Error("page has no <head>");
  const at = head.index + head[0].length;
  const tag = `<meta http-equiv="Content-Security-Policy" content="${policy}"/>`;
  return html.slice(0, at) + tag + html.slice(at);
}

async function main() {
  const out = join(import.meta.dirname, "..", "out");
  const connect = connectSources(process.env);
  const pages = (await readdir(out, { recursive: true })).filter((name) => name.endsWith(".html"));
  for (const page of pages) {
    const path = join(out, page);
    await writeFile(path, withPolicy(await readFile(path, "utf8"), connect));
  }
  console.log(`CSP written to ${pages.length} pages`);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) await main();
