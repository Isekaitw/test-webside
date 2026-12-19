"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const A = require("../site/answer_logic.js");

const alternateSingles = { a:["B","D"], accepted_patterns:["B","D"] };
assert.equal(A.isMultiSelect(alternateSingles), false);
assert.equal(A.isCorrect(alternateSingles, ["B"]), true);
assert.equal(A.isCorrect(alternateSingles, ["D"]), true);
assert.equal(A.isCorrect(alternateSingles, ["B","D"]), false);

const singleOrPair = { a:["A","D"], accepted_patterns:["A","D","AD"] };
assert.equal(A.isMultiSelect(singleOrPair), false);
assert.equal(A.isCorrect(singleOrPair, ["A"]), true);
assert.equal(A.isCorrect(singleOrPair, ["D"]), true);
assert.equal(A.isCorrect(singleOrPair, ["D","A"]), false);
assert.equal(A.isCorrect(singleOrPair, ["A","B"]), false);

const threeOptionPatterns = { a:["A","B","C"], accepted_patterns:["A","B","C","AB","AC","BC","ABC"] };
assert.equal(A.isMultiSelect(threeOptionPatterns), false);
for (const letter of ["A","B","C"]) assert.equal(A.isCorrect(threeOptionPatterns, [letter]), true);
for (const combo of ["AB","AC","BC","ABC"]) assert.equal(A.isCorrect(threeOptionPatterns, [...combo]), false);
assert.deepEqual([...A.acceptedLetters(threeOptionPatterns)].sort(), ["A","B","C"]);

const legacy = { a:["A","C"] };
assert.equal(A.isMultiSelect(legacy), false);
assert.equal(A.isCorrect(legacy, ["C"]), true);
assert.equal(A.isCorrect(legacy, ["A","C"]), false);

const allAccepted = { a:[], accepted_patterns:["ALL"] };
assert.equal(A.isMultiSelect(allAccepted), false);
assert.equal(A.isCorrect(allAccepted, ["A"]), false);

const html = fs.readFileSync(require("node:path").join(__dirname, "../site/index.html"), "utf8");
assert.match(html, /勘誤題目/);
assert.match(html, /special_questions\.json/);
assert.doesNotMatch(html, /official_answer_url|official_question_url/);
assert.match(html, /official_correction_reason/);
assert.match(html, /特殊題目資料目前無法載入/);
assert.match(html, /尚無可用的官方修正原因原文/);
assert.match(html, /id="fl"/);\nassert.match(html, /id="classOptions"/);\nassert.match(html, /class="classChoice"/);\nassert.match(html, /全部類科/);\nassert.match(html, /data\/exam_catalog\.json/);
assert.match(html, /id="fyAll"/);
assert.match(html, /class="fyYear"/);
assert.match(html, /HOME_SELECTED_YEARS/);
assert.match(html, /請至少勾選一個年度/);
assert.doesNotMatch(html, /id="fq"/);
assert.doesNotMatch(html, /HOME_SEARCH_LIMIT|showMoreSearchResults/);
assert.match(html, /Sample the requested number of individual questions from the complete filtered range/);
assert.match(html, /randomQuestionCandidates\(index,paperIndex,filters=\{\}\)/);
assert.match(html, /HOME_RANDOM_CANDIDATES=randomQuestionCandidates/);
assert.match(html, /隨機題目索引與試卷內容不一致/);
assert.match(html, /async function papersStrict\(keys\)/);
assert.match(html, /const attempts=LearningAnalytics\.getAttempts\(DATA\),wrongAttempts=attempts\.filter\(a=>!a\.is_correct\)/);
assert.match(html, /依照實際答題日期篩選曾答錯的紀錄/);\nassert.match(html, /id="wrongDateFrom"/);\nassert.match(html, /id="wrongDateTo"/);\nassert.match(html, /function localDateKey\(value\)/);\nassert.match(html, /錯題本暫時無法完整載入/);
assert.match(html, /const selected=wrongAttempts\.filter\(a=>\{const day=localDateKey\(a\.answered_at\)/);
assert.match(html, /推薦題目載入不完整，為避免漏題/);
assert.match(html, /請評估你對這個答案的把握/);
assert.match(html, /function pick\(i\)\{ if\(!sess \|\| sess\.picked!==null\)return; sess\.picked=i; render\(\); \}/);
assert.match(html, /function setSure\(v\).*submitAnswer\(\)/);
assert.match(html, /confidence:sess\.sure===true\?"sure":"guess"/);

assert.match(html, /new Set\(selected\.map\(item=>item\.k\)\)/);
assert.match(html, /id="fn"/);
assert.match(html, /id="frangeinfo"/);
assert.match(html, /從範圍抽題作答/);
assert.match(html, /availableSubjects=\[\.\.\.new Set\(INDEX\.filter\(paperMatches\)\.map\(p=>normalizeSubjectName\(p\.subject\)\)/);
assert.match(html, /function normalizeSubjectName\(value\)/);
assert.match(html, /normalizeSubjectName\(item\.subject\)!==filters\.subject/);
assert.match(html, /requested_count:requested,candidate_count:candidates\.length/);
assert.doesNotMatch(html, /id="fp"/);
assert.doesNotMatch(html, /function startPaper\(/);
assert.match(html, /selected\.map\(item=>byId\.get\(item\.k\+"#"\+item\.n\)\)/);
assert.match(html, /目前原始題庫沒有提供逐題解析/);
const inlineScripts = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)]
  .map(match => match[1]).filter(source => source.trim());
assert.ok(inlineScripts.length);
assert.doesNotThrow(() => new vm.Script(inlineScripts[inlineScripts.length - 1]));
console.log("Single-choice contract, correction archive, and multi-year practice filter tests: all tests passed.");
