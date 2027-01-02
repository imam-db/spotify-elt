// Link preview: WhatsApp, LinkedIn and others read these tags without running JavaScript.
const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");

const SITE = join(__dirname, "../../site");
const ORIGIN = "https://listening.vvizh.com/";

for (const page of ["index", "chart", "artists", "artist", "year", "sessions", "pipeline"]) {
  test(`${page}.html has a link preview picture`, () => {
    const html = readFileSync(join(SITE, `${page}.html`), "utf8");
    const tag = (name) => html.match(new RegExp(`<meta (?:property|name)="${name}" content="([^"]*)"`))?.[1];
    assert.equal(tag("twitter:card"), "summary_large_image");
    assert.ok(tag("og:image").startsWith(ORIGIN));
    const png = readFileSync(join(SITE, tag("og:image").slice(ORIGIN.length)));
    assert.equal(png.readUInt32BE(16), Number(tag("og:image:width")));
    assert.equal(png.readUInt32BE(20), Number(tag("og:image:height")));
    assert.ok(png.length < 300_000, "WhatsApp skips heavy pictures");
  });
}
