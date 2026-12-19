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

const eligibilitySource = inlineScript.match(/function isScoredQuestion\(q\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(eligibilitySource, "scored-question eligibility guard should exist");
const isScoredQuestion = vm.runInNewContext("(" + eligibilitySource + ")");
const matcherSource = inlineScript.match(/function matchScoredQuestions\(loaded,\s*ids\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(matcherSource, "strict scored-question matcher should exist");
const matchScoredQuestions = vm.runInNewContext("(" + matcherSource.replace("isScoredQuestion(q)","eligible(q)") + ")",{eligible:isScoredQuestion});

test("strict question matching reports unavailable and non-scored IDs",()=>{
  const loaded=[
    {id:"p#1",a:["A"],o:["x","y"]},
    {id:"p#2",a:["ALL"],o:["x","y"]},
    {id:"p#3",a:["B"],o:["x","y"]}
  ];
  const result=matchScoredQuestions(loaded,["p#1","p#2","p#4"]);
  assert.deepEqual(Array.from(result.questions,q=>q.id),["p#1"]);
  assert.equal(result.unavailableCount,2);
});

test("only valid single-answer scored questions enter practice", () => {
  assert.equal(isScoredQuestion({a:["A"],o:["a","b","c","d"],scoring_status:"scored"}), true);
  assert.equal(isScoredQuestion({a:["A","B"],o:["a","b","c","d"]}), false);
  assert.equal(isScoredQuestion({a:["ALL"],o:["a","b","c","d"]}), false);
  assert.equal(isScoredQuestion({a:["A"],o:["a","b"],scoring_status:"special_credit_browse_only"}), false);
  assert.equal(isScoredQuestion({a:["A"],o:["a","b"],scoring_status:"excluded"}), false);
  assert.equal(isScoredQuestion({a:["Z"],o:["a","b","c","d"]}), false);
  assert.equal(isScoredQuestion({a:["C"],o:["a","b"]}), false);
  assert.equal(isScoredQuestion({a:["A"]}), false);
});

test("homepage has no stale paper selector reference and exposes honest account placeholders", () => {
  assert.doesNotMatch(inlineScript, /\$\("#fp"\)/, "removed paper selector must not be referenced");
  assert.match(html, /登入／註冊/);
  assert.match(html, /會員方案/);
  assert.match(inlineScript, /function showPlannedFeature\(kind\)/);
  assert.match(inlineScript, /帳戶功能尚未開放/);
  assert.match(inlineScript, /會員方案尚未開放/);
  assert.match(inlineScript, /不會要求你輸入 Google 密碼/);
});

test("homepage can clear combined filters and reports an empty filter result", () => {
  assert.match(html, /id="clearFilters"/);
  assert.match(html, /id="fy" aria-label="依年度篩選"/);
  assert.match(html, /id="fl" aria-label="依考試等級篩選"/);
  assert.match(html, /id="fs" aria-label="依科目篩選"/);
  assert.match(html, /id="fq" type="search" aria-label="搜尋考試名稱、科目、試卷代碼或題目內容"/);
  assert.match(inlineScript, /\$\("#clearFilters"\)\.onclick/);
  assert.match(inlineScript, /\$\("#fy"\)\.value = ""/);
  assert.match(inlineScript, /\$\("#fl"\)\.value = ""/);
  assert.match(inlineScript, /\$\("#fs"\)\.value = ""/);
  assert.match(inlineScript, /\$\("#fq"\)\.value = ""/);
  assert.match(inlineScript, /沒有符合目前篩選條件的試卷或題目/);
});

const randomCandidateSource = inlineScript.match(/function randomQuestionCandidates\(index,paperIndex,filters=\{\}\)\s*\{[\s\S]*?\n\}/)?.[0];
assert.ok(randomCandidateSource, "random candidate filtering helper should exist");
const randomQuestionCandidates = vm.runInNewContext("(" + randomCandidateSource + ")");

test("random practice candidates respect question text and paper metadata filters", () => {
  const paperIndex = [{k:"paper-a",year:"110",level:"三等",subject:"法學"},{k:"paper-b",year:"110",level:"三等",subject:"英文"}];
  const searchIndex = [
    {k:"paper-a",n:1,year:"110",level:"三等",subject:"法學",exam:"司法考試",s:"行政法題目",p:""},
    {k:"paper-a",n:2,year:"110",level:"三等",subject:"法學",exam:"司法考試",s:"民法題目",p:""},
    {k:"paper-b",n:1,year:"110",level:"三等",subject:"英文",exam:"司法考試",s:"English question",p:""}
  ];
  assert.deepEqual(Array.from(randomQuestionCandidates(searchIndex,paperIndex,{query:"行政法"}),x=>x.k+"#"+x.n),["paper-a#1"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(searchIndex,paperIndex,{query:"司法考試"}),x=>x.k+"#"+x.n),["paper-a#1","paper-a#2","paper-b#1"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(searchIndex,paperIndex,{subject:"法學",query:""}),x=>x.k+"#"+x.n),["paper-a#1","paper-a#2"]);
});
test("random candidate filtering handles compound filters, empty results, and metadata query fallback", () => {
  const papers = [
    {k:"a",year:"110",level:"三等",subject:"法學"},
    {k:"b",year:"111",level:"四等",subject:"英文"},
    {k:"c",year:"110",level:"三等",subject:"法學"}
  ];
  const questions = [
    {k:"a",n:1,year:"110",level:"三等",subject:"法學",exam:"司法考試",s:"行政法原則",p:"閱讀材料甲"},
    {k:"a",n:2,year:"110",level:"三等",subject:"法學",exam:"司法考試",s:"民法原則",p:""},
    {k:"b",n:1,year:"111",level:"四等",subject:"英文",exam:"司法考試",s:"English",p:""},
    {k:"c",n:1,year:"110",level:"三等",subject:"法學",exam:"地方考試",s:"行政程序",p:""}
  ];
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{
    year:"110",level:"三等",subject:"法學",query:"行政"
  }),q=>q.k+"#"+q.n),["a#1","c#1"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{
    year:"110",level:"三等",subject:"法學",query:"司法"
  }),q=>q.k+"#"+q.n),["a#1","a#2"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{
    year:"110",level:"三等",subject:"法學",query:""
  }),q=>q.k+"#"+q.n),["a#1","a#2","c#1"]);
  assert.equal(randomQuestionCandidates(questions,papers,{
    year:"110",level:"三等",subject:"法學",query:"no-such-question"
  }).length,0);
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{
    query:"司"
  }),q=>q.k+"#"+q.n),["a#1","a#2","b#1"]);
  assert.deepEqual(Array.from(randomQuestionCandidates(questions,papers,{
    subject:"法學"
  }),q=>q.k+"#"+q.n),["a#1","a#2","c#1"]);
});

test("homepage supports searchable question text and direct single-question practice", () => {
  assert.match(html, /id="fsearchresults"/);
  assert.match(html, /搜尋考試名稱、科目、試卷代碼或題目內容/);
  assert.match(html, /data\/search_index\.json/);
  assert.match(inlineScript, /HOME_RANDOM_CANDIDATES=randomQuestionCandidates/);
  assert.match(inlineScript, /const candidates=HOME_RANDOM_CANDIDATES\.slice\(\)/);
  assert.match(inlineScript, /隨機題目索引與試卷內容不一致/);
  assert.match(html, /function loadSearchIndex/);
  assert.match(html, /async function startSearchQuestion/);
  assert.match(inlineScript, /"search",\{paper_id:/);
  assert.match(html, /題幹搜尋找到/);
  assert.match(inlineScript, /questionMatches=index\.filter\(item=>\(!y\|\|item\.year==y\)&&\(!l\|\|item\.level==l\)&&\(!s\|\|item\.subject===s\)/);
});

test("learning backup restore requires preview, validation, and explicit replacement confirmation", () => {
  assert.match(html, /id="learningImportFile" type="file"/);
  assert.match(html, /accept="\.json,application\/json"/);
  assert.match(inlineScript, /async function previewLearningImport\(input\)/);
  assert.match(inlineScript, /ExamStorageV2\.validateImportPayload\(payload\)/);
  assert.match(inlineScript, /function downloadCurrentDataBeforeImport\(\)/);
  assert.match(inlineScript, /downloadLearningData\(DATA,"before-import"\)/);
  assert.match(inlineScript, /if\(!pendingLearningImport \|\| !learningImportBackupReady\)return/);
  assert.match(inlineScript, /function confirmLearningImport\(\)/);
  assert.match(inlineScript, /ExamStorageV2\.saveV2\(localStorage,imported\)/);
  assert.match(inlineScript, /file\.size > 5\*1024\*1024/);
  assert.match(inlineScript, /ExamStorageV2\.validateV2\(persisted\)/);
  assert.match(inlineScript, /JSON\.stringify\(persisted\)!==JSON\.stringify\(imported\)/);
  assert.match(inlineScript, /寫入後讀回驗證失敗/);
  assert.doesNotMatch(inlineScript.slice(inlineScript.indexOf("async function confirmLearningImport"), inlineScript.indexOf("function renderTaxonomyOutline")), /downloadLearningData/);
  assert.match(inlineScript, /完整覆蓋目前紀錄/);
  assert.match(html, /aria-live="polite"/);
  assert.match(inlineScript, /目前紀錄未變更/);
});

test("about page does not promise unavailable cloud or premium features", () => {
  assert.match(inlineScript, /目前尚未提供逐題詳解/);
  assert.match(inlineScript, /學習紀錄只保存在目前瀏覽器/);
  assert.doesNotMatch(inlineScript, /即將推出：.*雲端同步/);
});

test("completed practice renders a result summary and supports wrong-answer retry", () => {
  assert.match(inlineScript, /function vResult\(\)/);
  assert.match(inlineScript, /LAST_RESULT = \{/);
  assert.match(inlineScript, /本次練習完成/);
  assert.match(inlineScript, /正確率/);
  assert.match(inlineScript, /function startResultWrongRetry/);
  assert.match(inlineScript, /wrongQuestions:r\.qs\.filter/);
  assert.match(inlineScript, /view = "result"/);
});

const resultStart = inlineScript.indexOf("function vResult(){");
const resultEnd = inlineScript.indexOf("function startResultWrongRetry()", resultStart);
assert.ok(resultStart >= 0 && resultEnd > resultStart, "result renderer should be extractable");
const resultRenderer = inlineScript.slice(resultStart, resultEnd);

test("result page renders score, accuracy, duration, and missed questions", () => {
  const app = {innerHTML:""};
  const context = {
    app,
    LAST_RESULT: {
      sourceMode:"search",total:2,right:1,wrong:1,durationMs:65000,
      wrongQuestions:[{id:"paper#7",s:"測試題幹",a:["B"]}]
    },
    esc: value => String(value ?? "").replace(/[&<>"']/g, ch => ({
      "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
    }[ch]))
  };
  vm.runInNewContext(resultRenderer, context);
  context.vResult();
  assert.match(app.innerHTML, /本次練習完成/);
  assert.match(app.innerHTML, /50%/);
  assert.match(app.innerHTML, /1 分 5 秒/);
  assert.match(app.innerHTML, /paper#7/);
  assert.ok(app.innerHTML.includes("正確答案：</b>B"));
});

test("range practice samples the requested count from the active filters", () => {
  assert.match(html, /id="fn"/);
  assert.match(html, /id="frangeinfo"/);
  assert.match(html, /從範圍抽題作答/);
  assert.ok(inlineScript.includes('const requested=Number($("#fn").value)'));
  assert.ok(inlineScript.includes("slice(0,requested)"));
  assert.ok(inlineScript.includes("requested_count:requested,candidate_count:candidates.length"));
  assert.ok(inlineScript.includes("new Set(qs.map(q=>q.id)).size!==qs.length"));
  assert.match(inlineScript, /availableSubjects=\[\.\.\.new Set\(INDEX\.filter/);
});

test("practice flow refuses partial question sets and checks persisted attempt lifecycle", () => {
  assert.ok(inlineScript.includes("const eligibleQuestions=qs.filter(isScoredQuestion)"));
  assert.ok(inlineScript.includes("eligibleQuestions.length!==qs.length"));
  assert.ok(inlineScript.includes("const recorded=ExamStorageV2.appendAttempt(DATA,event)"));
  assert.ok(inlineScript.includes("if(!recorded.added)"));
  assert.ok(inlineScript.includes('if(!closeActiveSession("completed"))'));
  assert.ok(inlineScript.includes("if(!sess || sess.picked===null)return"));
});

test("site records answer events and session lifecycle through storage v2", () => {
  assert.match(html, /ExamStorageV2\.appendAttempt\(DATA,event\)/);
  assert.match(html, /ExamStorageV2\.createSession/);
  assert.match(html, /closeActiveSession\("completed"\)/);
  assert.match(html, /closeActiveSession\("abandoned"\)/);
  assert.match(html, /closeActiveSession\("interrupted"\)/);
  assert.match(html, /wrong_retry/);
  assert.match(html, /function isScoredQuestion\(q\)[^{]*\{[^}]*q\.a\.length !== 1/);
  assert.match(html, /q\.scoring_status && q\.scoring_status !== "scored"/);
  assert.match(html, /return Array\.isArray\(q\.o\) && answerIndex < q\.o\.length/);
  assert.match(html, /\/\^\[A-E\]\$\//);
  assert.match(inlineScript, /const eligibleQuestions=qs\.filter\(isScoredQuestion\)/);
  assert.match(inlineScript, /eligibleQuestions\.length!==qs\.length/);
  assert.match(html, /紀錄儲存提醒/);
  assert.doesNotMatch(html, /localStorage\.setItem\(["']exam_v1["']/);
  assert.match(html, /LearningAnalytics\.summarize\(DATA\)/);
  assert.match(html, /LearningAnalytics\.progressSeries\(DATA,30\)/);
  assert.match(html, /LearningAnalytics\.weakQuestionCandidates/);
  assert.match(html, /LearningAnalytics\.verifiedTopicAnalysis/);
  assert.match(html, /exportLearningData/);
  assert.match(html, /function startRecommended/);
  assert.match(inlineScript, /matchScoredQuestions\(loaded,\s*ids\)/);
  assert.match(inlineScript, /matched\.unavailableCount/);
  assert.match(inlineScript, /papersStrict\(candidatePapers\)/);
  assert.doesNotMatch(inlineScript, /candidateQuestions=\(await papers\(candidatePapers\)\)/);
  assert.match(html, /const weakIds=weak\.map/);
  assert.match(html, /data\/taxonomy\.json/);
  assert.match(html, /function renderTaxonomyOutline/);
  assert.match(html, /TAXONOMY\.subjects/);
});
