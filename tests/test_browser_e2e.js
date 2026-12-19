"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:8765";

async function clickAnswer(page, letter) {
  const confidenceButtonsBeforeAnswer = await page.getByRole("button", { name: "確定", exact: true }).count();
  assert.equal(confidenceButtonsBeforeAnswer, 0, "confidence must not be requested before options are answered");
  const attemptsBeforeAnswer = await page.evaluate(() => DATA.attempts.length);
  await page.getByRole("button", { name: new RegExp("^" + letter + "\\.") }).click();
  await page.getByText(/請評估你對這個答案的把握/).waitFor();
  assert.equal(await page.evaluate(() => sess.picked), letter.charCodeAt(0)-65);
  assert.equal(await page.evaluate(() => DATA.attempts.length), attemptsBeforeAnswer, "answer selection alone must not submit the attempt");
  await page.getByRole("button", { name: "確定", exact: true }).click();
}

async function finishOneQuestion(page) {
  await page.getByRole("button", { name: "完成", exact: true }).click();
  await page.getByText("本次練習完成", { exact: true }).waitFor();
}

async function assertNoHorizontalOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth
  }));
  assert.ok(
    dimensions.document <= dimensions.viewport + 1,
    label + " has horizontal overflow: " + JSON.stringify(dimensions)
  );
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const index = JSON.parse(fs.readFileSync(path.join(__dirname, "../site/data/index.json"), "utf8"));
    const paperMeta = index[0];
    const paperQuestions = JSON.parse(fs.readFileSync(
      path.join(__dirname, "../site/data/papers/" + paperMeta.k + ".json"), "utf8"
    ));
    const question = paperQuestions.find(q =>
      q.scoring_status === "scored" &&
      Array.isArray(q.a) && q.a.length === 1 &&
      /^[A-E]$/.test(q.a[0]) &&
      Array.isArray(q.o) && q.o.length >= q.a[0].charCodeAt(0) - 64
    );
    assert.ok(question, "fixture paper should contain a valid scored question");

    const context = await browser.newContext({ viewport: { width: 1365, height: 900 }, acceptDownloads: true });
    const page = await context.newPage();
    const browserErrors=[];
    page.on("pageerror", error => browserErrors.push(String(error.stack||error)));
    page.on("console", message => { if(message.type()==="error")browserErrors.push(message.text()); });
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.waitForFunction(() => document.querySelector("#fn") && document.querySelector("#frangeinfo")?.textContent.includes("符合"));
    // Reserved account and membership entry points must not collect credentials or payment details.
    await page.getByRole("button", { name: "登入／註冊", exact: true }).click();
    await page.getByRole("heading", { name: "帳戶功能尚未開放", exact: true }).waitFor();
    assert.equal(await page.locator("input[type=password]").count(), 0, "placeholder must not collect credentials");
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();
    await page.getByRole("button", { name: "會員方案", exact: true }).click();
    await page.getByRole("heading", { name: "會員方案尚未開放", exact: true }).waitFor();
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();

    // Subject options must react to the selected exam level, and range practice samples the requested count.
    await page.selectOption("#fl", paperMeta.level);
    const expectedSubjects=[...new Set(index.filter(item=>item.level===paperMeta.level).map(item=>item.subject).filter(Boolean))].sort();
    const visibleSubjects=await page.locator("#fs option").evaluateAll(options=>options.slice(1).map(option=>option.value).sort());
    assert.deepEqual(visibleSubjects,expectedSubjects,"subject selector should only show subjects available at the selected level");

    // Composite filters must constrain individual question candidates, not just paper cards.
    await page.selectOption("#fy", String(paperMeta.year));
    await page.locator("#fs").selectOption(paperMeta.subject);
    await page.locator("#fq").fill(question.s.slice(0, 7));
    await page.waitForFunction(() => document.querySelector("#frangeinfo")?.textContent.includes("目前範圍符合"));
    const composite = await page.evaluate(() => ({
      candidates: HOME_RANDOM_CANDIDATES.map(item => ({...item})),
      displayed: document.querySelector("#frangeinfo").textContent,
      year: document.querySelector("#fy").value,
      level: document.querySelector("#fl").value,
      subject: document.querySelector("#fs").value
    }));
    assert.ok(composite.candidates.length > 0, "composite filters should retain the known matching question");
    assert.ok(composite.candidates.every(item =>
      String(item.year) === String(composite.year) &&
      item.level === composite.level &&
      item.subject === composite.subject &&
      ([item.s, item.p, item.exam, item.subject, item.k].some(value => String(value || "").toLowerCase().includes(question.s.slice(0, 7).toLowerCase())))
    ), "every random candidate should satisfy all active filters");
    assert.equal(new Set(composite.candidates.map(item => item.k + "#" + item.n)).size, composite.candidates.length,
      "candidate pool must not contain duplicate question IDs");
    assert.match(composite.displayed, new RegExp("符合 " + composite.candidates.length + " 題"));

    // Broaden to the complete year/level/subject range so the exact-total case is tested above one.
    await page.locator("#fq").fill("");
    await page.waitForFunction(() => document.querySelector("#frangeinfo")?.textContent.includes("目前範圍符合"));
    const boundaryCandidateCount=await page.evaluate(()=>HOME_RANDOM_CANDIDATES.length);
    assert.ok(boundaryCandidateCount>1, "boundary fixture should contain multiple questions");

    // Exercise the requested-count boundaries through real sessions and actual paper loading.
    await page.locator("#fn").fill("1");
    await page.getByRole("button", { name: "從範圍抽題作答", exact: true }).click();
    await page.waitForFunction(() => sess && sess.qs.length === 1);
    const oneQuestionCount = await page.evaluate(() => sess.qs.length);
    assert.equal(oneQuestionCount, 1, "requesting one question should start exactly one question");
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();
    await page.selectOption("#fy", String(paperMeta.year));
    await page.selectOption("#fl", paperMeta.level);
    await page.locator("#fs").selectOption(paperMeta.subject);
    assert.equal(await page.evaluate(async () => { await HOME_FILTER_PROMISE; return HOME_RANDOM_CANDIDATES.length; }), boundaryCandidateCount);

    await page.locator("#fn").fill(String(boundaryCandidateCount));
    await page.getByRole("button", { name: "從範圍抽題作答", exact: true }).click();
    await page.waitForFunction(count => sess && sess.qs.length === count, boundaryCandidateCount);
    const fullRangeIds = await page.evaluate(() => sess.qs.map(item => item.id));
    assert.equal(fullRangeIds.length, boundaryCandidateCount,
      "requesting the complete candidate count should include the entire filtered range");
    assert.equal(new Set(fullRangeIds).size, fullRangeIds.length,
      "one session must not contain duplicate questions");
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();
    await page.selectOption("#fy", String(paperMeta.year));
    await page.selectOption("#fl", paperMeta.level);
    await page.locator("#fs").selectOption(paperMeta.subject);
    assert.equal(await page.evaluate(async () => { await HOME_FILTER_PROMISE; return HOME_RANDOM_CANDIDATES.length; }), boundaryCandidateCount);

    await page.locator("#fn").fill(String(boundaryCandidateCount + 1));
    await page.getByRole("button", { name: "從範圍抽題作答", exact: true }).click();
    await page.getByText(new RegExp("目前範圍只有 " + boundaryCandidateCount + " 題")).waitFor();
    assert.equal(await page.evaluate(() => sess), null,
      "requesting more than the candidate count must not start a session");

    // Changing level must clear a subject that is genuinely unavailable at the new level.
    const transition = await page.evaluate(currentLevel => {
      const levels=[...new Set(INDEX.map(item=>item.level).filter(Boolean))];
      for(const subject of [...new Set(INDEX.filter(item=>item.level===currentLevel).map(item=>item.subject).filter(Boolean))]){
        const target=levels.find(level=>level!==currentLevel &&
          !INDEX.some(item=>item.level===level && item.subject===subject));
        if(target)return {currentLevel,target,subject};
      }
      return null;
    }, paperMeta.level);
    assert.ok(transition, "fixture data should contain a subject unavailable at another level");
    await page.selectOption("#fy", "");
    await page.selectOption("#fl", transition.currentLevel);
    await page.evaluate(async () => { await HOME_FILTER_PROMISE; });
    await page.locator("#fs").selectOption(transition.subject);
    await page.evaluate(async () => { await HOME_FILTER_PROMISE; });
    assert.equal(await page.locator("#fs").inputValue(), transition.subject);
    await page.selectOption("#fl", transition.target);
    await page.evaluate(async () => { await HOME_FILTER_PROMISE; });
    assert.equal(await page.locator("#fs").inputValue(), "",
      "a subject unavailable at the newly selected level must be cleared");
    const alternateSubjects=await page.locator("#fs option").evaluateAll(options=>options.slice(1).map(option=>option.value).sort());
    const expectedAlternateSubjects=await page.evaluate(level=>[...new Set(INDEX.filter(item=>item.level===level).map(item=>item.subject).filter(Boolean))].sort(),transition.target);
    assert.deepEqual(alternateSubjects,expectedAlternateSubjects);

    // An impossible query must show an empty range and disable the start action.
    await page.locator("#fq").fill("zzq_no_matching_question_938271");
    await page.waitForFunction(() => document.querySelector("#frangeinfo")?.textContent.includes("符合 0 題"));
    assert.equal(await page.getByRole("button", { name: "從範圍抽題作答", exact: true }).isDisabled(), true);
    await page.getByRole("button", { name: "清除篩選", exact: true }).click();
    await page.waitForFunction(() => document.querySelector("#frangeinfo")?.textContent.includes("符合"));
    assert.equal(await page.locator("#fy").inputValue(), "");
    assert.equal(await page.locator("#fl").inputValue(), "");
    assert.equal(await page.locator("#fs").inputValue(), "");
    assert.equal(await page.locator("#fq").inputValue(), "");

    await page.selectOption("#fl", paperMeta.level);
    await page.locator("#fn").fill("5");
    await page.getByRole("button", { name: "從範圍抽題作答", exact: true }).click();
    await page.getByText("第 1 / 5 題").waitFor();
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();

    // Search -> single question -> wrong result -> retry correctly.
    await page.locator("#fq").fill(question.s.slice(0, 7));
    const desktopTarget=page.locator("#fsearchresults .card").filter({ hasText: question.s }).first();
    await desktopTarget.getByRole("button", { name: "練習這一題" }).waitFor();
    await desktopTarget.getByRole("button", { name: "練習這一題" }).click();
    await page.getByText(question.s, { exact: true }).waitFor();
    const selectedCorrectLetter=await page.evaluate(()=>sess.qs[sess.i].a[0]);
    assert.ok(["A","B","C","D","E"].includes(selectedCorrectLetter));
    const wrongLetter=selectedCorrectLetter==="A"?"B":"A";
    await clickAnswer(page, wrongLetter);
    assert.equal(await page.evaluate(() => sess.picked), wrongLetter.charCodeAt(0)-65);
    assert.deepEqual(browserErrors, [], "browser runtime should load without JavaScript errors");
    await page.getByText("答錯了", { exact: false }).waitFor();
    await finishOneQuestion(page);
    await page.getByRole("button", { name: "重做本次錯題", exact: true }).click();
    await clickAnswer(page, selectedCorrectLetter);
    await finishOneQuestion(page);

    // Wrong-book retry and due-review flow.
    await page.locator("#nav button").filter({ hasText: "錯題本" }).click();
    await page.getByRole("button", { name: "重做全部錯題", exact: true }).click();
    await clickAnswer(page, selectedCorrectLetter);
    await finishOneQuestion(page);

    const questionId = paperMeta.k + "#" + question.n;
    await page.evaluate(({ questionId }) => {
      if (!STATE[questionId]) throw new Error("question state missing");
      STATE[questionId].due = 0;
      DATA.question_state = STATE;
      if (!save()) throw new Error("could not persist due-review fixture");
    }, { questionId });
    await page.locator("#nav button").filter({ hasText: "首頁" }).click();
    await page.getByRole("button", { name: "開始複習", exact: true }).click();
    await page.getByText(question.s, { exact: true }).waitFor();
    await clickAnswer(page, selectedCorrectLetter);
    await finishOneQuestion(page);

    // Statistics and backup export.
    await page.locator("#nav button").filter({ hasText: "統計" }).click();
    await page.getByRole("heading", { name: "資料備份", exact: true }).waitFor();
    const [exportDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "匯出學習紀錄 JSON", exact: true }).click()
    ]);
    const exportPath = await exportDownload.path();
    assert.ok(exportPath, "export should produce a downloadable JSON file");
    const exported = JSON.parse(fs.readFileSync(exportPath, "utf8"));
    assert.equal(exported.schema_version, 2);
    assert.ok(exported.data.attempts.length >= 4);
    const expectedAttempts = exported.data.attempts.length;

    // Add a sentinel to current storage, then restore the exported backup.
    await page.evaluate(() => {
      STATE["e2e-sentinel#999"] = { box: 0, due: 0, w: 0, r: 0 };
      DATA.question_state = STATE;
      if (!save()) throw new Error("could not persist restore sentinel");
    });
    await page.locator("#learningImportFile").setInputFiles({
      name:"exam-learning-data-e2e.json",
      mimeType:"application/json",
      buffer:fs.readFileSync(exportPath)
    });
    await page.waitForFunction(() => {
      const text=document.querySelector("#learningImportPreview")?.textContent||"";
      return !text.includes("選擇備份檔後會先檢查");
    });
    const importPreviewText=await page.locator("#learningImportPreview").innerText();
    assert.match(importPreviewText,/檔案檢查通過/);
    const [beforeImportDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "先下載目前紀錄備份", exact: true }).click()
    ]);
    assert.ok(await beforeImportDownload.path(), "pre-import backup should download");
    page.once("dialog", dialog => dialog.accept());
    await page.getByRole("button", { name: "我已保存備份，繼續匯入", exact: true }).click();
    await page.getByText("匯入完成", { exact: true }).waitFor();
    const restored = await page.evaluate(() => JSON.parse(localStorage.getItem("exam_v2")));
    assert.equal(restored.question_state["e2e-sentinel#999"], undefined);
    assert.equal(restored.attempts.length, expectedAttempts);

    await assertNoHorizontalOverflow(page, "desktop statistics page");
    await context.close();

    // Mobile viewport smoke test for home, question, and statistics.
    const mobileContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      deviceScaleFactor: 2,
      isMobile: true,
      hasTouch: true
    });
    const mobile = await mobileContext.newPage();
    await mobile.goto(BASE_URL, { waitUntil: "networkidle" });
    await assertNoHorizontalOverflow(mobile, "mobile home page");
    await mobile.locator("#fq").fill(question.s.slice(0, 7));
    const mobileTarget=mobile.locator("#fsearchresults .card").filter({ hasText: question.s }).first();
    await mobileTarget.getByRole("button", { name: "練習這一題" }).waitFor();
    await mobileTarget.getByRole("button", { name: "練習這一題" }).click();
    await mobile.getByText(question.s, { exact: true }).waitFor();
    await assertNoHorizontalOverflow(mobile, "mobile question page");
    await mobile.locator("#nav button").filter({ hasText: "統計" }).click();
    await mobile.getByRole("heading", { name: "資料備份", exact: true }).waitFor();
    await assertNoHorizontalOverflow(mobile, "mobile statistics page");
    await mobileContext.close();

    console.log("Browser E2E: dynamic subject filters, range-based random practice, search, answer/result, wrong retry, due review, stats, backup export/restore, desktop and mobile overflow checks passed.");
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
