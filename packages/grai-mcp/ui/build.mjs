import { build } from "esbuild";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const templatePath = path.join(__dirname, "template.html");
const outPath = path.resolve(__dirname, "../src/grai_mcp/app.html");

const result = await build({
  entryPoints: [path.join(__dirname, "src/app.ts")],
  bundle: true,
  minify: true,
  format: "iife",
  target: ["es2020"],
  write: false,
});

const js = result.outputFiles[0].text;
const template = fs.readFileSync(templatePath, "utf8");
const html = template.replace("<!--__APP_SCRIPT__-->", () => `<script>${js}</script>`);

fs.writeFileSync(outPath, html, "utf8");
console.log(`Built ${outPath} (${Buffer.byteLength(html, "utf8")} bytes)`);
