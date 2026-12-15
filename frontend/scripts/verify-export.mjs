// Fails when an app/**/page.tsx has no exported HTML file, or a page has no script policy.
import { access, readdir, readFile } from "node:fs/promises";
import { join, sep } from "node:path";

const root = join(import.meta.dirname, "..");
const files = await readdir(join(root, "app"), { recursive: true });
const routes = files
  .filter((name) => name.split(sep).at(-1) === "page.tsx")
  .map((name) => name.split(sep).slice(0, -1).join("/"));
if (!routes.includes("")) throw new Error("the home page is missing");

for (const route of routes) {
  const file = join(root, "out", route, "index.html");
  await access(file);
  const html = await readFile(file, "utf8");
  if (!html.includes('http-equiv="Content-Security-Policy"')) {
    throw new Error(`no Content-Security-Policy in /${route}`);
  }
}
console.log(`verified ${routes.length} routes: ${routes.map((route) => `/${route}`).join(" ")}`);
