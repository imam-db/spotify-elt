// The typeface comes from the site itself: no page may ask another server for it.
const test = require("node:test");
const assert = require("node:assert/strict");
const { existsSync, readFileSync } = require("node:fs");
const { join } = require("node:path");

const SITE = join(__dirname, "../../site");
const read = (file) => readFileSync(join(SITE, file), "utf8");

test("every font file in the stylesheet exists", () => {
  const files = [...read("styles.css").matchAll(/url\("(\/fonts\/[^"]+)"\)/g)].map((m) => m[1]);
  assert.equal(files.length, 3);
  for (const file of files) assert.ok(existsSync(join(SITE, file)), file);
  assert.ok(existsSync(join(SITE, "fonts/OFL.txt")), "the licence travels with the font");
});

for (const page of ["index", "chart", "artists", "artist", "year", "sessions", "pipeline", "404"]) {
  test(`${page}.html loads the font from the site`, () => {
    const html = read(`${page}.html`);
    assert.doesNotMatch(html, /fonts\.(googleapis|gstatic)\.com/);
    const preload = html.match(/<link rel="preload" href="(\/fonts\/[^"]+)" as="font" type="font\/woff2" crossorigin/)?.[1];
    assert.ok(preload && read("styles.css").includes(preload), "the preloaded file is the one the stylesheet uses");
  });
}
