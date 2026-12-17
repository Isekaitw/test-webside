"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("site/index.html", "utf8");
const scriptStart = html.indexOf("<script>") + "<script>".length;
const scriptEnd = html.indexOf("</script>", scriptStart);
assert.ok(scriptStart >= "<script>".length && scriptEnd > scriptStart,
  "main inline application script should exist");
const inlineScript = html.slice(scriptStart, scriptEnd);

test("main site application script has valid JavaScript syntax", () => {
  assert.doesNotThrow(() => new vm.Script(inlineScript));
});

test("site loads the versioned storage module before the application", () => {
  assert.ok(html.indexOf('<script src="storage-v2.js"></script>') < html.indexOf("<script>"));
  assert.ok(html.indexOf('<script src="learning-analytics.js"></script>') < html.indexOf("<script>"));
});

test("site records answer events and session lifecycle through storage v2", () => {
  assert.match(html, /ExamStorageV2\.appendAttempt\(DATA,event\)/);
  assert.match(html, /ExamStorageV2\.createSession/);
  assert.match(html, /closeActiveSession\("completed"\)/);
  assert.match(html, /closeActiveSession\("abandoned"\)/);
  assert.match(html, /closeActiveSession\("interrupted"\)/);
  assert.match(html, /wrong_retry/);
  assert.match(html, /function isScoredQuestion\(q\)[^{]*\{[^}]*q\.a\.length === 1/);
  assert.match(html, /q\.scoring_status && q\.scoring_status !== "scored"/);
  assert.match(html, /return Array\.isArray\(q\.o\) && answerIndex < q\.o\.length/);
  assert.match(html, /\/\^\[A-E\]\$\//);
  assert.match(html, /qs = qs\.filter\(isScoredQuestion\)/);
  assert.match(html, /紀錄儲存提醒/);
  assert.doesNotMatch(html, /localStorage\.setItem\(["']exam_v1["']/);
  assert.match(html, /LearningAnalytics\.summarize\(DATA\)/);
  assert.match(html, /LearningAnalytics\.progressSeries\(DATA,30\)/);
  assert.match(html, /LearningAnalytics\.weakQuestionCandidates/);
  assert.match(html, /LearningAnalytics\.verifiedTopicAnalysis/);
  assert.match(html, /exportLearningData/);
  assert.match(html, /function startRecommended/);
  assert.match(html, /candidateQuestions=\(await papers\(candidatePapers\)\)\.filter\(isScoredQuestion\)/);
  assert.match(html, /const weakIds=weak\.map/);
  assert.match(html, /data\/taxonomy\.json/);
  assert.match(html, /function renderTaxonomyOutline/);
  assert.match(html, /TAXONOMY\.subjects/);
});
