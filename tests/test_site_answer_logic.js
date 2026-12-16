"use strict";
const assert = require("node:assert/strict");
const A = require("../site/answer_logic.js");

const alternateSingles = { a:["B","D"], accepted_patterns:["B","D"] };
assert.equal(A.isMultiSelect(alternateSingles), false);
assert.equal(A.isCorrect(alternateSingles, ["B"]), true);
assert.equal(A.isCorrect(alternateSingles, ["D"]), true);
assert.equal(A.isCorrect(alternateSingles, ["B","D"]), false);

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
assert.equal(A.isMultiSelect(legacy), false);
assert.equal(A.isCorrect(legacy, ["C"]), true);
assert.equal(A.isCorrect(legacy, ["A","C"]), false);

const allAccepted = { a:[], accepted_patterns:["ALL"] };
assert.equal(A.isMultiSelect(allAccepted), false);
assert.equal(A.isCorrect(allAccepted, ["A"]), false);

console.log("Site answer logic: all tests passed.");
