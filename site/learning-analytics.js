"use strict";

(function(){

const DAY_MS = 86400000;
const LETTERS = "ABCDE";

function validAttempt(a) {
  return a && a.scoring_status === "scored" &&
    typeof a.is_correct === "boolean" &&
    typeof a.question_id === "string" &&
    Number.isFinite(Date.parse(a.answered_at));
}

function getAttempts(data) {
  const seen = new Set();
  return (Array.isArray(data?.attempts) ? data.attempts : []).filter(a => {
    if (!validAttempt(a) || !a.attempt_id || seen.has(a.attempt_id)) return false;
    seen.add(a.attempt_id);
    return true;
  }).slice().sort((a,b) => Date.parse(a.answered_at)-Date.parse(b.answered_at));
}

function legacyTotals(data) {
  const values = Object.values(data?.legacy_summary || {});
  return values.reduce((sum, s) => {
    sum.correct += Number.isFinite(s?.r) ? Math.max(0,s.r) : 0;
    sum.wrong += Number.isFinite(s?.w) ? Math.max(0,s.w) : 0;
    sum.questions += 1;
    return sum;
  }, {correct:0,wrong:0,questions:0});
}

function summarize(data) {
  const legacy = legacyTotals(data), attempts = getAttempts(data);
  const correct = legacy.correct + attempts.filter(a=>a.is_correct).length;
  const wrong = legacy.wrong + attempts.filter(a=>!a.is_correct).length;
  const attemptedIds = new Set(attempts.map(a=>a.question_id));
  Object.keys(data?.legacy_summary || {}).forEach(id=>attemptedIds.add(id));
  return {
    correct, wrong, total:correct+wrong,
    uniqueQuestions:attemptedIds.size,
    accuracy:correct+wrong ? correct/(correct+wrong) : null,
    newAttempts:attempts.length,
    legacyQuestions:legacy.questions
  };
}

function questionSummaries(data) {
  const out = {};
  for (const [id,s] of Object.entries(data?.legacy_summary || {})) {
    out[id] = {question_id:id,correct:Number(s?.r)||0,wrong:Number(s?.w)||0,last_at:null,attempts:0,last_result:null};
  }
  for (const a of getAttempts(data)) {
    const s = out[a.question_id] ||= {question_id:a.question_id,correct:0,wrong:0,last_at:null,attempts:0,last_result:null};
    if (a.is_correct) s.correct++; else s.wrong++;
    s.attempts++;
    s.last_at = a.answered_at;
    s.last_result = a.is_correct;
  }
  return Object.values(out).map(s=>({...s,total:s.correct+s.wrong,
    accuracy:s.correct+s.wrong?s.correct/(s.correct+s.wrong):null}));
}

function dateKey(iso) {
  const d = new Date(iso);
  return [d.getUTCFullYear(),String(d.getUTCMonth()+1).padStart(2,"0"),String(d.getUTCDate()).padStart(2,"0")].join("-");
}

function progressSeries(data, days=30, now=Date.now()) {
  const counts = new Map();
  for (const a of getAttempts(data)) {
    const key = dateKey(a.answered_at), item = counts.get(key)||{date:key,correct:0,wrong:0,total:0};
    item.total++; if(a.is_correct)item.correct++;else item.wrong++;
    counts.set(key,item);
  }
  const end = Date.UTC(new Date(now).getUTCFullYear(),new Date(now).getUTCMonth(),new Date(now).getUTCDate());
  const rows=[];
  for(let i=days-1;i>=0;i--){
    const d=new Date(end-i*DAY_MS), key=dateKey(d.toISOString());
    const item=counts.get(key)||{date:key,correct:0,wrong:0,total:0};
    rows.push({...item,accuracy:item.total?item.correct/item.total:null});
  }
  return rows;
}

function weeklySeries(data, weeks=12, now=Date.now()) {
  const counts=new Map();
  for(const a of getAttempts(data)){
    const d=new Date(a.answered_at), day=(d.getUTCDay()+6)%7;
    const monday=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate()-day));
    const key=dateKey(monday.toISOString());
    const item=counts.get(key)||{week:key,correct:0,wrong:0,total:0};
    item.total++; if(a.is_correct)item.correct++;else item.wrong++;
    counts.set(key,item);
  }
  const today=new Date(now), offset=(today.getUTCDay()+6)%7;
  const end=Date.UTC(today.getUTCFullYear(),today.getUTCMonth(),today.getUTCDate()-offset);
  const rows=[];
  for(let i=weeks-1;i>=0;i--){
    const key=dateKey(new Date(end-i*7*DAY_MS).toISOString());
    const item=counts.get(key)||{week:key,correct:0,wrong:0,total:0};
    rows.push({...item,accuracy:item.total?item.correct/item.total:null});
  }
  return rows;
}

function weakQuestionCandidates(data, minAttempts=5, recentWindow=10) {
  const attemptsByQuestion = new Map();
  for (const attempt of getAttempts(data)) {
    const rows = attemptsByQuestion.get(attempt.question_id) || [];
    rows.push(attempt);
    attemptsByQuestion.set(attempt.question_id, rows);
  }
  return questionSummaries(data).filter(s=>s.attempts>=minAttempts && s.last_at)
    .map(s=>{
      const recent=(attemptsByQuestion.get(s.question_id)||[]).slice(-recentWindow);
      const recentCorrect=recent.filter(a=>a.is_correct).length;
      return {...s,recentAttempts:recent.length,recentAccuracy:recent.length?recentCorrect/recent.length:null};
    })
    .filter(s=>s.recentAttempts>=Math.min(5,recentWindow) && s.recentAccuracy<0.6)
    .sort((a,b)=>a.recentAccuracy-b.recentAccuracy || b.recentAttempts-a.recentAttempts);
}

function verifiedTopicAnalysis(attempts, questionMetadata) {
  const groups=new Map();
  for(const a of attempts){
    if(!validAttempt(a)) continue;
    const meta=questionMetadata?.[a.question_id];
    if(!meta || meta.topic_status!=="verified" || !Array.isArray(meta.topic_ids)) continue;
    for(const topicId of new Set(meta.topic_ids.filter(id=>typeof id==="string" && id.length>0))){
      const g=groups.get(topicId)||{topic_id:topicId,attempts:0,correct:0};
      g.attempts++; if(a.is_correct)g.correct++;
      groups.set(topicId,g);
    }
  }
  return [...groups.values()].map(g=>({...g,accuracy:g.correct/g.attempts}));
}

function priorityCandidates(data, questionState={}, nowDay=Math.floor(Date.now()/DAY_MS)) {
  const ids=new Set();
  for(const [id,state] of Object.entries(questionState||{})){
    if(state && Number.isFinite(state.due) && state.due<=nowDay) ids.add(id);
  }
  for(const item of questionSummaries(data)){
    if(item.wrong>0 && (!item.last_at || item.last_result===false)) ids.add(item.question_id);
  }
  return [...ids];
}

function recommend(data, questionIds, questionState={}, limit=10, nowDay=Math.floor(Date.now()/DAY_MS)) {
  const attempts=getAttempts(data), summaries=questionSummaries(data);
  const summaryById=new Map(summaries.map(s=>[s.question_id,s]));
  const due=[], wrong=[], unseen=[];
  for(const id of questionIds){
    const state=questionState[id];
    const summary=summaryById.get(id);
    if(state && Number.isFinite(state.due) && state.due<=nowDay) due.push({id,reason:"已到複習時間",rank:0,due:state.due});
    else if(summary && summary.wrong>0 && (!summary.last_at || summary.last_result===false)) wrong.push({id,reason:"曾答錯，最近尚未答對",rank:1,wrong:summary.wrong});
    else if(!summary || summary.total===0) unseen.push({id,reason:"尚未作答",rank:2});
  }
  return [...due.sort((a,b)=>a.due-b.due),...wrong.sort((a,b)=>b.wrong-a.wrong),...unseen]
    .slice(0,limit).map(({id,reason})=>({question_id:id,reason}));
}

function nextReview(state, isCorrect, confidence, nowDay, intervals=[1,3,7,14,21]) {
  const current={box:Math.max(0,Number(state?.box)||0),due:Number(state?.due)||0,
    w:Math.max(0,Number(state?.w)||0),r:Math.max(0,Number(state?.r)||0)};
  if(isCorrect){
    current.r++;
    if(confidence==="sure"){
      current.box=Math.min(current.box+1,intervals.length);
      current.due=nowDay+intervals[Math.max(0,current.box-1)];
    } else current.due=nowDay+1;
  } else {
    current.w++; current.box=0; current.due=nowDay;
  }
  return current;
}

const api={getAttempts,legacyTotals,summarize,questionSummaries,progressSeries,weeklySeries,
  weakQuestionCandidates,verifiedTopicAnalysis,priorityCandidates,recommend,nextReview};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
if(typeof globalThis!=="undefined")globalThis.LearningAnalytics=api;

})();
