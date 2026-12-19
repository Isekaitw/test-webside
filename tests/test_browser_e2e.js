"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:8765";

async function clickAnswer(page, letter) {
  assert.equal(await page.getByRole("button", { name: "確定", exact: true }).count(), 0);
  const before = await page.evaluate(() => DATA.attempts.length);
  await page.getByRole("button", { name: new RegExp("^" + letter + "\\.") }).click();
  await page.getByText(/請評估你對這個答案的把握/).waitFor();
  assert.equal(await page.evaluate(() => sess.picked), letter.charCodeAt(0)-65);
  assert.equal(await page.evaluate(() => DATA.attempts.length), before);
  await page.getByRole("button", { name: "確定", exact: true }).click();
}
async function finishOneQuestion(page) {
  await page.getByRole("button", { name: "完成", exact: true }).click();
  await page.getByText("本次練習完成", { exact: true }).waitFor();
}
async function assertNoHorizontalOverflow(page, label) {
  const d=await page.evaluate(()=>{const content=document.querySelector("#app");return {viewport:document.documentElement.clientWidth,document:document.documentElement.scrollWidth,contentViewport:content?.clientWidth??0,content:content?.scrollWidth??0};});
  assert.ok(d.document<=d.viewport+1&&d.content<=d.contentViewport+1,label+" horizontal overflow: "+JSON.stringify(d));
}
async function openPractice(page) {
  await page.locator("#nav button").filter({hasText:"練習"}).click();
}

(async()=>{
  const browser=await chromium.launch({headless:true});
  try{
    const index=JSON.parse(fs.readFileSync(path.join(__dirname,"../site/data/index.json"),"utf8"));
    const catalog=JSON.parse(fs.readFileSync(path.join(__dirname,"../site/data/exam_catalog.json"),"utf8"));
    const paperMeta=index.find(p=>p.k==="101090_0401");
    assert.ok(paperMeta,"known high-exam paper fixture should exist");
    const paperCatalog=catalog.papers.find(p=>p.k===paperMeta.k);
    const examLevel="高考三級",className="一般行政";
    assert.ok(paperCatalog.groups.some(g=>g.level===examLevel&&g.classes.some(c=>c.name===className)));
    const eligibleYears=catalog.papers.filter(p=>p.groups.some(g=>g.level===examLevel&&g.classes.some(c=>c.name===className))).map(p=>index.find(x=>x.k===p.k)?.year).filter(Boolean).map(String);
    const context=await browser.newContext({viewport:{width:1365,height:900},acceptDownloads:true});
    const page=await context.newPage();
    const browserErrors=[];
    page.on("pageerror",e=>browserErrors.push(String(e.stack||e)));
    page.on("console",m=>{if(m.type()==="error")browserErrors.push(m.text());});
    await page.goto(BASE_URL,{waitUntil:"networkidle"});
    await page.waitForFunction(()=>document.querySelector("#fn")&&document.querySelector("#frangeinfo")?.textContent.includes("請至少勾選一個年度"));
    const navLabels=await page.locator("#nav button").allTextContents();
    assert.deepEqual(navLabels,["練習","錯題總覽","個人化","關於"]);
    assert.equal(await page.locator("#fyAll").isChecked(),false);
    assert.equal(await page.locator(".fyYear:checked").count(),0);
    assert.equal(await page.getByRole("button",{name:"從範圍抽題作答",exact:true}).isDisabled(),true);
    assert.ok(await page.locator("input[type=search]").count()>=1);
    assert.equal(await page.locator("#app").evaluate(el=>getComputedStyle(el).overflowY),"auto");
    assert.equal(await page.locator("header").evaluate(el=>getComputedStyle(el).position),"relative");

    // Account and membership are honest placeholders, not credential or payment forms.
    await page.getByRole("button",{name:"登入／註冊",exact:true}).click();
    await page.getByRole("heading",{name:"帳戶功能尚未開放",exact:true}).waitFor();
    assert.equal(await page.locator("input[type=password]").count(),0);
    await openPractice(page);
    const tabAlignment=await page.evaluate(()=>{const tabs=document.querySelector(".practice-tabs").getBoundingClientRect();const filter=document.querySelector("#yearOptions").closest("fieldset").getBoundingClientRect();return Math.abs(tabs.left-filter.left);});
    assert.ok(tabAlignment<2,"practice tabs should align with the year filter left edge, offset="+tabAlignment);
    await page.getByRole("button",{name:"會員方案",exact:true}).click();
    await page.getByRole("heading",{name:"會員方案尚未開放",exact:true}).waitFor();
    await openPractice(page);

    // All years and individual years are mutually exclusive; multiple individual years are allowed.
    await page.locator("#fyAll").uncheck();
    const yearValues=await page.locator(".fyYear").evaluateAll(xs=>xs.map(x=>x.value));
    assert.ok(yearValues.includes(String(paperMeta.year)));
    const secondYear=eligibleYears.find(y=>y!==String(paperMeta.year)&&yearValues.includes(y));
    assert.ok(secondYear,"fixture needs at least two distinct years");
    await page.locator('.fyYear[value="'+paperMeta.year+'"]').check();
    assert.equal(await page.locator("#fyAll").isDisabled(),true);
    await page.locator('.fyYear[value="'+secondYear+'"]').check();
    const selectedYears=await page.locator(".fyYear:checked").evaluateAll(xs=>xs.map(x=>x.value));
    assert.deepEqual(new Set(selectedYears),new Set([String(paperMeta.year),secondYear]));
    assert.equal(await page.locator(".fyYear:disabled").count(),0);
    assert.equal(await page.locator("#fyAll").isDisabled(),true);

    // Exam/grade options and class checkboxes come from the official CSV mapping.
    await page.locator("#fl").selectOption(examLevel);
    await page.locator("#classSearch").fill("一般行");
    const visibleClasses=await page.locator("#classSelect option").evaluateAll(xs=>xs.map(x=>x.value));
    assert.ok(visibleClasses.includes(className));
    assert.ok(!visibleClasses.includes("教育行政"));
    await page.locator("#classSelect").selectOption(className);
    const selectedSubject=paperMeta.subject_id;
    assert.ok(await page.locator('#subjectOptions .subjectChoice[value="'+selectedSubject+'"]').count());
    await page.locator('#subjectOptions .subjectChoice[value="'+selectedSubject+'"]').check();
    await page.waitForFunction(()=>document.querySelector("#frangeinfo")?.textContent.includes("目前範圍符合"));
    const composite=await page.evaluate(()=>({candidates:HOME_RANDOM_CANDIDATES.map(x=>({...x})),years:HOME_SELECTED_YEARS.slice(),level:document.querySelector("#fl").value,className:HOME_SELECTED_CLASS,subjects:HOME_SELECTED_SUBJECTS.slice()}));
    assert.ok(composite.candidates.length>0);
    assert.equal(composite.level,examLevel);
    assert.equal(composite.className,className);
    assert.deepEqual(composite.subjects,[selectedSubject]);
    const catalogByKey=new Map(catalog.papers.map(p=>[p.k,p]));
    const paperByKey=new Map(index.map(p=>[p.k,p]));
    assert.ok(composite.candidates.every(x=>composite.years.includes(String(x.year))&&(catalogByKey.get(x.k)?.groups||[]).some(g=>g.level===composite.level&&g.classes.some(c=>c.name===className))&&paperByKey.get(x.k)?.subject_id===selectedSubject));
    assert.equal(new Set(composite.candidates.map(x=>x.k+"#"+x.n)).size,composite.candidates.length);

    // No selected years is an explicit empty range; clearing restores all-years mode.
    for(const y of await page.locator(".fyYear:checked").evaluateAll(xs=>xs.map(x=>x.value)))await page.locator('.fyYear[value="'+y+'"]').uncheck();
    await page.waitForFunction(()=>document.querySelector("#frangeinfo")?.textContent.includes("請至少勾選一個年度"));
    assert.equal(await page.getByRole("button",{name:"從範圍抽題作答",exact:true}).isDisabled(),true);
    await page.locator("#clearFilters").click();
    await page.waitForFunction(()=>document.querySelector("#frangeinfo")?.textContent.includes("請至少勾選一個年度"));
    assert.equal(await page.locator("#fyAll").isChecked(),false);
    assert.equal(await page.locator(".fyYear:checked").count(),0);
    assert.equal(await page.locator("#fl").inputValue(),"");
    assert.equal(await page.locator("#classSelect").inputValue(),"");
    assert.equal(await page.locator("#subjectOptions .subjectChoice:checked").count(),0);

    // Re-select one known year/exam/class for the question-count boundary and answer lifecycle.
    await page.locator("#fyAll").uncheck();
    await page.locator('.fyYear[value="'+paperMeta.year+'"]').check();
    await page.locator("#fl").selectOption(examLevel);
    await page.locator("#classSearch").fill(className);
    await page.locator("#classSelect").selectOption(className);
    await page.locator('#subjectOptions .subjectChoice[value="'+paperMeta.subject_id+'"]').check();
    await page.waitForFunction(()=>document.querySelector("#frangeinfo")?.textContent.includes("目前範圍符合"));
    const candidateCount=await page.evaluate(()=>HOME_RANDOM_CANDIDATES.length);
    assert.ok(candidateCount>1,"fixture range should contain multiple questions");
    await page.locator("#fn").fill("1");
    await page.getByRole("button",{name:"從範圍抽題作答",exact:true}).click();
    await page.waitForFunction(()=>sess&&sess.qs.length===1);
    const fixture=await page.evaluate(()=>({q:sess.qs[0],id:sess.qs[0].id,answer:sess.qs[0].a[0],optionCount:sess.qs[0].o.length}));
    assert.ok(fixture.q);
    const wrong=fixture.answer==="A"?"B":"A";
    assert.ok(fixture.optionCount>1);
    await clickAnswer(page,wrong);
    await page.getByText("答錯了",{exact:false}).waitFor();
    assert.deepEqual(browserErrors,[],"browser runtime should load without JavaScript errors");
    await finishOneQuestion(page);
    await page.getByRole("button",{name:"重做本次錯題",exact:true}).click();
    await clickAnswer(page,fixture.answer);
    await finishOneQuestion(page);

    // Wrong overview filters by the actual answer date, not the source paper year.
    await page.locator("#nav button").filter({hasText:"錯題總覽"}).click();
    await page.getByRole("heading",{name:"錯題總覽",exact:true}).waitFor();
    assert.equal(await page.locator("#wrongBrowser #scopeAll").count(),0);
    const wrongDate=await page.evaluate(()=>{const a=LearningAnalytics.getAttempts(DATA).find(x=>!x.is_correct);if(!a)throw new Error("wrong attempt missing");const d=new Date(a.answered_at);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");});
    await page.locator("#wrongDateFrom").fill(wrongDate);
    await page.locator("#wrongDateTo").fill(wrongDate);
    await page.getByText(/1 次答錯紀錄 · 1 道不重複錯題/).waitFor();
    assert.equal(await page.locator("#wrongBrowser .stem").count(),1);
    const centerCheck=await page.locator("#app > .card").first().evaluate(el=>{const r=el.getBoundingClientRect();return Math.abs((r.left+r.right)/2-window.innerWidth/2);});
    assert.ok(centerCheck<3,"wrong overview content should be centered, offset="+centerCheck);
    const assertMainCentered=async(label)=>{
      const box=await page.locator("#app").evaluate(el=>{const r=el.getBoundingClientRect();return {offset:Math.abs((r.left+r.right)/2-document.documentElement.clientWidth/2),width:r.width};});
      assert.ok(box.offset<2,label+" main container should be centered, offset="+box.offset);
      assert.ok(box.width<=1152,label+" main container should respect max width, width="+box.width);
    };
    await assertMainCentered("wrong overview");
    await page.locator("#nav button").filter({hasText:"個人化"}).click();
    await page.getByRole("heading",{name:"學習統計",exact:true}).waitFor();
    await assertMainCentered("personalization");
    await page.locator("#nav button").filter({hasText:"關於"}).click();
    await page.getByRole("heading",{name:"關於",exact:true}).waitFor();
    await assertMainCentered("about");
    await page.locator("#nav button").filter({hasText:"錯題總覽"}).click();
    await page.getByRole("heading",{name:"錯題總覽",exact:true}).waitFor();
    await page.getByRole("button",{name:"重做範圍內錯題",exact:true}).waitFor();
    await page.getByRole("button",{name:"重做範圍內錯題",exact:true}).click();
    await clickAnswer(page,fixture.answer);
    await finishOneQuestion(page);

    // Review is a practice sub-tab and includes only due scored questions.
    await page.evaluate(({id})=>{if(!STATE[id])throw new Error("question state missing");STATE[id].due=0;DATA.question_state=STATE;if(!save())throw new Error("could not persist due fixture");},{id:fixture.id});
    await openPractice(page);
    await page.getByRole("tab",{name:"複習"}).click();
    await page.locator("#dueBrowser #scopeAll").check();
    await page.getByRole("button",{name:"開始複習",exact:true}).click();
    await page.getByText(fixture.q.s,{exact:true}).waitFor();
    const dueAnswer=await page.evaluate(()=>sess.qs[sess.i].a[0]);
    await clickAnswer(page,dueAnswer);
    await finishOneQuestion(page);

    // Correction archive and statute-change placeholder are integrated under Practice.
    await openPractice(page);
    await page.getByRole("tab",{name:"勘誤題目"}).click();
    await page.getByRole("heading",{name:"勘誤題目",exact:true}).waitFor();
    assert.ok(await page.locator("#correctionBrowser #scopeYearOptions").count());
    await page.locator("#correctionBrowser #scopeAll").check();
    await page.getByRole("tab",{name:"相關法條修正"}).click();
    await page.getByRole("heading",{name:"相關法條修正",exact:true}).waitFor();
    assert.ok(await page.locator("#statuteBrowser #scopeYearOptions").count());
    await page.locator("#statuteBrowser #scopeAll").check();
    const scopeExamOptions=await page.locator("#statuteBrowser #scopeExam option").evaluateAll(xs=>xs.map(x=>x.value));
    assert.ok(scopeExamOptions.includes(examLevel));
    await page.locator("#statuteBrowser #scopeExam").selectOption(examLevel);
    await page.locator("#statuteBrowser #scopeClassSearch").fill(className);
    await page.locator("#statuteBrowser #scopeClass").selectOption(className);
    assert.equal(await page.locator("#statuteBrowser .scopeSubjectChoice:checked").count(),0);
    await page.locator('#statuteBrowser .scopeSubjectChoice[value="'+paperMeta.subject_id+'"]').check();
    assert.equal(await page.locator("#statuteBrowser .scopeSubjectChoice:checked").count(),1);

    // Personalization retains statistics and safe backup/restore.
    await page.locator("#nav button").filter({hasText:"個人化"}).click();
    await page.getByRole("heading",{name:"資料備份",exact:true}).waitFor();
    const [download]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name:"匯出學習紀錄 JSON",exact:true}).click()]);
    const exportPath=await download.path();
    assert.ok(exportPath);
    const exported=JSON.parse(fs.readFileSync(exportPath,"utf8"));
    assert.equal(exported.schema_version,2);
    assert.ok(exported.data.attempts.length>=4);
    const expectedAttempts=exported.data.attempts.length;
    await page.evaluate(()=>{STATE["e2e-sentinel#999"]={box:0,due:0,w:0,r:0};DATA.question_state=STATE;if(!save())throw new Error("could not save sentinel");});
    await page.locator("#learningImportFile").setInputFiles({name:"exam-learning-data-e2e.json",mimeType:"application/json",buffer:fs.readFileSync(exportPath)});
    await page.waitForFunction(()=>!(document.querySelector("#learningImportPreview")?.textContent||"").includes("選擇備份檔後會先檢查"));
    assert.match(await page.locator("#learningImportPreview").innerText(),/檔案檢查通過/);
    const [backup]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name:"先下載目前紀錄備份",exact:true}).click()]);
    assert.ok(await backup.path());
    page.once("dialog",d=>d.accept());
    await page.getByRole("button",{name:"我已保存備份，繼續匯入",exact:true}).click();
    await page.getByText("匯入完成",{exact:true}).waitFor();
    const restored=await page.evaluate(()=>JSON.parse(localStorage.getItem("exam_v2")));
    assert.equal(restored.question_state["e2e-sentinel#999"],undefined);
    assert.equal(restored.attempts.length,expectedAttempts);
    await assertNoHorizontalOverflow(page,"desktop personalization");
    await context.close();

    // Mobile layout: filter, tab, question, and page-scroll boundaries remain usable.
    const mobileContext=await browser.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});
    const mobile=await mobileContext.newPage();
    await mobile.goto(BASE_URL,{waitUntil:"networkidle"});
    await mobile.waitForFunction(()=>document.querySelector("#fn")&&document.querySelector("#frangeinfo")?.textContent.includes("請至少勾選一個年度"));
    await assertNoHorizontalOverflow(mobile,"mobile practice");
    assert.equal(await mobile.locator("#app").evaluate(el=>getComputedStyle(el).overflowY),"auto");
    await mobile.getByRole("tab",{name:"勘誤題目"}).click();
    await mobile.getByRole("heading",{name:"勘誤題目",exact:true}).waitFor();
    await mobile.locator("#nav button").filter({hasText:"個人化"}).click();
    await mobile.getByRole("heading",{name:"資料備份",exact:true}).waitFor();
    await assertNoHorizontalOverflow(mobile,"mobile personalization");
    await mobileContext.close();
    console.log("Browser E2E: multi-year filters, searchable single-class selection, multi-subject selection, exam/class/subject filters, practice tabs, answer/result, wrong overview, due review, personalization, backup/restore, desktop/mobile and header scroll boundary passed.");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
