"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const A = require("../site/learning-analytics.js");

function data(attempts=[],legacy_summary={},sessions=[]) {
  return {attempts,legacy_summary,sessions,question_state:{}};
}
function event(id,q,ok,at) {
  return {attempt_id:id,question_id:q,is_correct:ok,answered_at:at,scoring_status:"scored"};
}

test("combines legacy aggregates and new events without double counting",()=>{
  const d=data([event("a1","p#1",true,"2026-12-16T12:00:00Z")],{
    "p#1":{r:3,w:2},"p#2":{r:0,w:1}
  });
  assert.deepEqual(A.summarize(d),{
    correct:4,wrong:3,total:7,uniqueQuestions:2,accuracy:4/7,newAttempts:1,legacyQuestions:2
  });
});

test("ignores non-scored, malformed and duplicate events",()=>{
  const d=data([
    event("a1","p#1",true,"2026-12-16T12:00:00Z"),
    event("a1","p#2",false,"2026-12-16T12:01:00Z"),
    {...event("a2","p#3",false,"2026-12-16T12:02:00Z"),scoring_status:"excluded"},
    event("a3","p#4",false,"bad-date")
  ]);
  assert.equal(A.getAttempts(d).length,1);
});

test("does not invent a progress curve from legacy aggregates",()=>{
  const rows=A.progressSeries(data([] ,{"p#1":{r:10,w:4}}),7,Date.parse("2026-12-17T12:00:00Z"));
  assert.equal(rows.length,7);
  assert.equal(rows.reduce((n,x)=>n+x.total,0),0);
  assert.ok(rows.every(x=>x.accuracy===null));
});

test("daily and weekly progress aggregate only dated attempts",()=>{
  const d=data([
    event("a1","p#1",true,"2026-12-14T01:00:00Z"),
    event("a2","p#1",false,"2026-12-14T12:00:00Z"),
    event("a3","p#2",true,"2026-12-16T12:00:00Z")
  ]);
  const days=A.progressSeries(d,7,Date.parse("2026-12-17T12:00:00Z")).filter(x=>x.total);
  assert.equal(days.length,2);
  assert.equal(days[0].total,2);
  assert.equal(days[0].accuracy,0.5);
  const weeks=A.weeklySeries(d,2,Date.parse("2026-12-17T12:00:00Z")).filter(x=>x.total);
  assert.equal(weeks.length,1);
  assert.equal(weeks[0].total,3);
  assert.equal(weeks[0].accuracy,2/3);
});

test("counts unique question IDs separately from repeated attempts",()=>{
  const d=data([
    event("a1","p#1",true,"2026-12-16T10:00:00Z"),
    event("a2","p#1",false,"2026-12-16T11:00:00Z"),
    event("a3","p#2",true,"2026-12-16T12:00:00Z")
  ]);
  const s=A.summarize(d);
  assert.equal(s.newAttempts,3);
  assert.equal(s.uniqueQuestions,2);
});

test("weak question hints require enough recent event samples",()=>{
  const few=data(Array.from({length:4},(_,i)=>event("a"+i,"p#1",false,`2026-12-${String(10+i).padStart(2,"0")}T10:00:00Z`)));
  assert.equal(A.weakQuestionCandidates(few).length,0);
  const enough=data(Array.from({length:6},(_,i)=>event("b"+i,"p#1",i===5,`2026-12-${String(10+i).padStart(2,"0")}T10:00:00Z`)));
  const result=A.weakQuestionCandidates(enough);
  assert.equal(result.length,1);
  assert.equal(result[0].recentAttempts,6);
  assert.equal(result[0].recentAccuracy,1/6);
});

test("topic analysis excludes draft and unclassified questions",()=>{
  const attempts=[
    event("a1","p#1",false,"2026-12-16T10:00:00Z"),
    event("a2","p#2",true,"2026-12-16T11:00:00Z")
  ];
  const result=A.verifiedTopicAnalysis(attempts,{
    "p#1":{topic_status:"draft",topic_ids:["law"]},
    "p#2":{topic_status:"verified",topic_ids:["law","law"]}
  });
  assert.deepEqual(result,[{topic_id:"law",attempts:1,correct:1,accuracy:1}]);
});

test("topic analysis independently rejects non-scored and malformed attempts",()=>{
  const attempts=[
    event("a1","p#1",false,"2026-12-16T10:00:00Z"),
    {...event("a2","p#2",false,"2026-12-16T11:00:00Z"),scoring_status:"special_credit_browse_only"},
    {...event("a3","p#3",true,"bad-date")}
  ];
  const result=A.verifiedTopicAnalysis(attempts,{
    "p#1":{topic_status:"verified",topic_ids:["law",""]},
    "p#2":{topic_status:"verified",topic_ids:["law"]},
    "p#3":{topic_status:"verified",topic_ids:["law"]}
  });
  assert.deepEqual(result,[{topic_id:"law",attempts:1,correct:0,accuracy:0}]);
});

test("priority candidates include due and unresolved wrong IDs",()=>{
  const d=data([
    event("a1","p#2",false,"2026-12-16T10:00:00Z"),
    event("a2","p#3",true,"2026-12-16T11:00:00Z")
  ]);
  assert.deepEqual(A.priorityCandidates(d,{"p#1":{due:100}},101).sort(),["p#1","p#2"]);
});

test("recommendations prioritize due, then unresolved wrong, then unseen",()=>{
  const d=data([
    event("a1","p#2",false,"2026-12-16T10:00:00Z"),
    event("a2","p#2",false,"2026-12-16T11:00:00Z"),
    event("a3","p#3",true,"2026-12-16T12:00:00Z")
  ]);
  const rec=A.recommend(d,["p#1","p#2","p#3"],{"p#1":{due:100}},10,101);
  assert.deepEqual(rec.map(x=>x.question_id),["p#1","p#2"]);
  assert.equal(rec[0].reason,"已到複習時間");
});

test("SRS schedule distinguishes confident correct, guessed correct and wrong",()=>{
  const state={box:1,due:10,w:2,r:4,last:123};
  const sure=A.nextReview(state,true,"sure",100,[1,3,7]);
  assert.deepEqual(sure,{box:2,due:103,w:2,r:5});
  const guess=A.nextReview(state,true,"guess",100,[1,3,7]);
  assert.equal(guess.due,101);
  assert.equal(guess.box,1);
  const wrong=A.nextReview(state,false,"sure",100,[1,3,7]);
  assert.deepEqual(wrong,{box:0,due:100,w:3,r:4});
  assert.equal(state.box,1,"input state must not be mutated");
});

test("empty data returns safe null accuracy and empty weak-point results",()=>{
  assert.equal(A.summarize(data()).accuracy,null);
  assert.deepEqual(A.weakQuestionCandidates(data()),[]);
  assert.deepEqual(A.recommend(data(),[],{},10),[]);
});
