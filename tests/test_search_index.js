"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const papers = JSON.parse(fs.readFileSync("site/data/index.json", "utf8"));
const manifestPath = "site/data/search_index_manifest.json";
const search = fs.existsSync(manifestPath)
  ? (() => {
      const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
      return manifest.years.flatMap(year =>
        JSON.parse(fs.readFileSync(`site/data/search_index/${year}.json`, "utf8"))
      );
    })()
  : JSON.parse(fs.readFileSync("site/data/search_index.json", "utf8"));
const special = JSON.parse(fs.readFileSync("site/data/special_questions.json", "utf8"));

test("question search index covers exactly the ordinary practice bank", () => {
  const ordinaryCount = papers.reduce((sum, paper) => sum + paper.n, 0);
  assert.equal(search.length, ordinaryCount);
  const ids = search.map(item => item.k + "#" + item.n);
  assert.equal(new Set(ids).size, ids.length, "search question IDs must be unique");

  const byPaper = new Map(papers.map(paper => [paper.k, paper]));
  for (const item of search) {
    const paper = byPaper.get(item.k);
    assert.ok(paper, "search entry must reference an indexed paper");
    // Original question numbers can have gaps because special-credit items are removed from the scored bank.
    assert.ok(Number.isInteger(item.n) && item.n >= 1);
    assert.equal(item.year, paper.year);
    assert.equal(item.level, paper.level);
    assert.equal(item.subject, paper.subject);
    assert.equal(typeof item.s, "string");
    assert.equal(typeof item.p, "string");
    assert.ok(!("a" in item) && !("answer" in item) && !("o" in item),
      "search index must not expose answers or options");
  }

  const specialIds = new Set(special.map(item => item.k + "#" + item.n));
  assert.equal(ids.some(id => specialIds.has(id)), false,
    "browse-only special-credit questions must stay out of ordinary question search");
});
