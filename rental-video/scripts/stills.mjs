// node scripts/stills.mjs <props.json> <publicDir> <outDir> <frame...>
// Bundles once and renders the given frames as JPGs (much cheaper than one `remotion still` per frame).
import fs from "node:fs";
import path from "node:path";
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";

const [, , propsPath, publicDir, outDir, ...frames] = process.argv;
const inputProps = JSON.parse(fs.readFileSync(propsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve(publicDir) });
const composition = await selectComposition({ serveUrl, id: "Listing", inputProps });
for (const f of frames) {
  await renderStill({ composition, serveUrl, inputProps, frame: Number(f), output: path.join(outDir, `f${f}.jpg`), imageFormat: "jpeg", jpegQuality: 85 });
}
console.log(`stills: ${frames.length}`);
