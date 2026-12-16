"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const A = require("../site/answer_logic.js");

const alternateSingles = { a:["B","D"], accepted_patterns:["B","D"] };
assert.equal(A.isMultiSelect(alternateSingles), true, "multiple accepted single-letter alternatives use multi-select controls");
assert.equal(A.isCorrect(alternateSingles, ["B"]), true);
assert.equal(A.isCorrect(alternateSingles, ["D"]), true);
assert.equal(A.isCorrect(alternateSingles, ["B","D"]), false, "selecting both is wrong unless the exact combination is officially accepted");

const singleOrPair = { a:["A","D"], accepted_patterns:["A","D","AD"] };
assert.equal(A.isMultiSelect(singleOrPair), true);
assert.equal(A.isCorrect(singleOrPair, ["A"]), true);
assert.equal(A.isCorrect(singleOrPair, ["D"]), true);
assert.equal(A.isCorrect(singleOrPair, ["D","A"]), true);
assert.equal(A.isCorrect(singleOrPair, ["A","B"]), false);
assert.equal(A.isCorrect(singleOrPair, []), false);

const threeOptionPatterns = {
  a:["A","B","C"],
  accepted_patterns:["A","B","C","AB","AC","BC","ABC"]
};
for (const pattern of threeOptionPatterns.accepted_patterns) {
  assert.equal(A.isCorrect(threeOptionPatterns, [...pattern]), true, pattern);
}
assert.equal(A.isCorrect(threeOptionPatterns, ["A","D"]), false);
assert.equal(A.acceptedLetters(threeOptionPatterns).size, 3);

const legacy = { a:["A","C"] };
assert.equal(A.isMultiSelect(legacy), true, "legacy records with multiple accepted answers also use multi-select controls");
assert.equal(A.isCorrect(legacy, ["C"]), true);
assert.equal(A.isCorrect(legacy, ["A","C"]), false);

const allAccepted = { a:[], accepted_patterns:["ALL"] };
assert.equal(A.isMultiSelect(allAccepted), false);
assert.equal(A.isCorrect(allAccepted, ["A"]), false);

const html = fs.readFileSync(require("node:path").join(__dirname, "../site/index.html"), "utf8");
const inlineScripts = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)]
  .map(match => match[1]).filter(source => source.trim());
assert.ok(inlineScripts.length, "site should contain an inline application script");
assert.doesNotThrow(() => new vm.Script(inlineScripts[inlineScripts.length - 1]), "site inline JavaScript must parse");

console.log("Site answer logic and inline syntax: all tests passed.");
