import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { imageMetadata } from "astro/assets/utils";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const inventory = JSON.parse(await readFile(path.join(root, "examples/provenance.json"), "utf8"));
const ids = new Set();
for (const example of inventory.examples) {
  assert.ok(!ids.has(example.id), "Duplicate example ID");
  ids.add(example.id);
  assert.ok(inventory.runs[example.run], "Missing run");
  const video = example.format === "fireship-walkthrough";
  assert.match(
    example.src,
    video ? /^\/examples\/[a-z-]+\/walkthrough\.mp4$/ : /^\/examples\/[a-z-]+\/index\.html$/,
  );
  const bytes = await readFile(path.join(root, "public", example.src));
  assert.equal(bytes.length, example.bytes, example.id + " byte count");
  assert.equal(
    createHash("sha256").update(bytes).digest("hex"),
    example.sha256,
    example.id + " hash",
  );
  assert.ok(
    bytes.includes(Buffer.from(inventory.runs[example.run].sourceHead)),
    example.id + " source revision",
  );
  if (example.presentationFix) {
    const css = (
      await readFile(path.join(root, "examples/mobile-fixes", example.id + ".css"), "utf8")
    ).trim();
    const patch = '<style data-website-mobile-fix="' + example.id + '">' + css + "</style>";
    assert.equal(
      bytes.toString().split(patch).length,
      2,
      example.id + " has one recorded layout patch",
    );
    const original = bytes.toString().replace(patch, "");
    assert.equal(
      createHash("sha256").update(original).digest("hex"),
      example.originalSha256,
      example.id + " content is unchanged outside the CSS patch",
    );
  }
  if (video) {
    const sidecar = (file) => readFile(path.join(root, "public", file));
    assert.ok((await sidecar(example.poster)).length > 0);
    assert.match((await sidecar(example.captions)).toString(), /^WEBVTT/);
    assert.ok(
      (await sidecar(example.transcript)).includes(
        Buffer.from(inventory.runs[example.run].sourceHead),
      ),
    );
  } else if (["react", "vue"].includes(example.run)) {
    const repo = inventory.runs[example.run].repository;
    assert.ok(example.originalArtifact.startsWith("https://github.com/" + repo + "/raw/"));
  }
}
for (const [id, repo] of [
  ["react", "sandoche/react"],
  ["vue", "sandoche/core"],
  ["silk", "silk-lang/silk"],
]) {
  assert.equal(inventory.runs[id].repository, repo);
  assert.ok(inventory.runs[id].prUrl.startsWith("https://github.com/" + repo + "/pull/"));
  assert.equal(Object.keys(inventory.runs[id].artifacts).length, 5);
}
const map = JSON.parse(await readFile(path.join(root, "examples/inputs/react-map.json"), "utf8"));
assert.equal(map.originalRun.changedFiles, 3669);
assert.equal(map.context.files.length, 8);
assert.equal(map.context.files.filter((file) => typeof file.content === "string").length, 8);
assert.equal(map.context.source.head, inventory.runs.react.sourceHead);
for (const name of ["home", "showcase", "react-compiler", "vue-vapor", "silk-gzip"]) {
  const image = await readFile(path.join(root, "public/og", name + "-v2.jpg"));
  const metadata = await imageMetadata(image);
  assert.equal(metadata.format, "jpg");
  assert.equal(metadata.width, 1200);
  assert.equal(metadata.height, 630);
  assert.ok(image.length < 200_000, name + " sharing image stays below 200 KB");
}
console.log(
  "Verified " +
    ids.size +
    " real viewers, source pins, fork URLs, excerpt scope and five social images.",
);
