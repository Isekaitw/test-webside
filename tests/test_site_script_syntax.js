"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("site/index.html", "utf8");
const scriptStart = html.indexOf("<script>") + "<script>".length;
const scriptEnd = html.indexOf("</script>", scriptStart);
assert.ok(scriptStart >= "<script>".length && scriptEnd > scriptStart);
const inlineScript = html.slice(scriptStart, scriptEnd);

test("main site script parses and loads versioned storage modules first", () => {
  assert.doesNotThrow(() => new vm.Script(inlineScript));
  assert.ok(html.indexOf('<script src="storage-v2.js"></script>') < html.indexOf("<script>"));
  assert.ok(html.indexOf('<script src="learning-analytics.js"></script>') < html.indexOf("<script>"));
});

const eligibilitySource = inlineScript.match(/function isScoredQuestion\(q\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(eligibilitySource);
const isScoredQuestion = vm.runInNewContext("(" + eligibilitySource + ")");
test("only valid single-answer scored questions enter practice", () => {
  assert.equal(isScoredQuestion({a:["A"],o:["a","b","c","d"],scoring_status:"scored"}), true);
  assert.equal(isScoredQuestion({a:["A","B"],o:["a","b","c","d"]}), false);
  assert.equal(isScoredQuestion({a:["ALL"],o:["a","b","c","d"]}), false);
  assert.equal(isScoredQuestion({a:["A"],o:["a","b"],scoring_status:"special_credit_browse_only"}), false);
  assert.equal(isScoredQuestion({a:["Z"],o:["a","b","c","d"]}), false);
});

test("header navigation and practice sub-tabs follow the requested order", () => {
  for (const label of ["練習","錯題總覽","個人化","關於","登入／註冊","會員方案"]) assert.ok(html.includes(label));
  for (const label of ["開始練習","勘誤題目","相關法條修正","複習"]) assert.ok(html.includes(label));
  assert.match(inlineScript,/const t = \{home:"練習",wrong:"錯題總覽",stats:"個人化",about:"關於"\}/);
  assert.doesNotMatch(inlineScript,/special:vSpecial/);
});

test("year filters support all-years exclusivity and multiple selected years", () => {
  assert.match(html,/id="fyAll"/);
  assert.match(html,/class="fyYear"/);
  assert.match(inlineScript,/if\(allYears\)selectedYears=\[\]/);
  assert.match(inlineScript,/input\.disabled=allYears/);
  assert.match(inlineScript,/HOME_SELECTED_YEARS=selectedYears\.slice\(\)/);
  assert.match(inlineScript,/請至少勾選一個年度/);
  assert.match(inlineScript,/function randomQuestionCandidates/);
  assert.doesNotMatch(html,/id="fq"/);
  assert.doesNotMatch(inlineScript,/HOME_SEARCH/);
});

const normalizerSource = inlineScript.match(/function normalizeSubjectName\(value\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(normalizerSource);
const normalizeSubjectName = vm.runInNewContext("(" + normalizerSource + ")");
const randomSource = inlineScript.match(/function randomQuestionCandidates\(index,paperIndex,filters=\{\}\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(randomSource);
const randomQuestionCandidates = vm.runInNewContext("(" + randomSource + ")",{normalizeSubjectName});

test("random candidates use exam subject metadata and combine multiple years", () => {
  const papers=[
    {k:"a",year:"110",level:"三等",subject:"法學（憲法）"},
    {k:"b",year:"111",level:"三等",subject:"法學(憲法)"},
    {k:"c",year:"112",level:"四等",subject:"英文"}
  ];
  const questions=[
    {k:"a",n:1,year:"110",level:"三等",subject:"法學（憲法）"},
    {k:"b",n:1,year:"111",level:"三等",subject:"法學(憲法)"},
    {k:"c",n:1,year:"112",level:"四等",subject:"英文"}
  ];
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{allYears:false,years:["110","111"],level:"三等",subject:"法學(憲法)"}),q=>q.k),["a","b"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{allYears:true,years:[],subject:""}),q=>q.k),["a","b","c"]);
  assert.equal(randomQuestionCandidates(questions,papers,{allYears:false,years:[],subject:""}).length,0);
  assert.equal(normalizeSubjectName("法學（憲法）"),normalizeSubjectName("法學(憲法)"));
});

test("keyword search and taxonomy classification are no longer part of practice navigation", () => {
  assert.doesNotMatch(html,/type="search"/);
  assert.doesNotMatch(inlineScript,/renderTaxonomyOutline|TAXONOMY|data\/taxonomy\.json/);
  assert.match(inlineScript,/map\(p=>normalizeSubjectName\(p\.subject\)\)/);
  assert.match(inlineScript,/normalizeSubjectName\(item\.subject\)!==filters\.subject/);
});

test("page scrolling is confined to the content area below the header", () => {
  assert.match(html,/html,body\{height:100%;overflow:hidden\}/);
  assert.match(html,/header\{[^}]*flex:0 0 auto/);
  assert.match(html,/main\{[^}]*overflow-y:auto/);
});

test("account and membership placeholders do not collect credentials or payments", () => {
  assert.match(html,/登入／註冊/);
  assert.match(html,/會員方案/);
  assert.match(inlineScript,/function showPlannedFeature\(kind\)/);
  assert.match(inlineScript,/不會要求你輸入 Google 密碼/);
  assert.match(inlineScript,/沒有訂閱、付款或付費解鎖功能/);
});

test("backup restore requires validation, backup, confirmation, and read-back verification", () => {
  assert.match(html,/id="learningImportFile" type="file"/);
  assert.match(inlineScript,/ExamStorageV2\.validateImportPayload\(payload\)/);
  assert.match(inlineScript,/function downloadCurrentDataBeforeImport\(\)/);
  assert.match(inlineScript,/function confirmLearningImport\(\)/);
  assert.match(inlineScript,/ExamStorageV2\.validateV2\(persisted\)/);
  assert.match(inlineScript,/寫入後讀回驗證失敗/);
});

test("completed practice renders a result summary and supports wrong-answer retry", () => {
  assert.match(inlineScript,/function vResult\(\)/);
  assert.match(inlineScript,/本次練習完成/);
  assert.match(inlineScript,/正確率/);
  assert.match(inlineScript,/function startResultWrongRetry/);
  assert.match(inlineScript,/view = "result"/);
});
