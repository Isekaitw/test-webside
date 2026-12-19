"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const taxonomy = JSON.parse(fs.readFileSync("site/data/taxonomy.json", "utf8"));
const index = JSON.parse(fs.readFileSync("site/data/index.json", "utf8"));

function allTopicIds(nodes, out=[]) {
  for (const node of nodes || []) {
    out.push(node.id);
    allTopicIds(node.children, out);
  }
  return out;
}

test("official taxonomy covers every indexed paper subject",()=>{
  assert.equal(index.length,183);
  assert.equal(index.filter(p=>p.subject_id==="law_knowledge_english").length,159);
  assert.equal(index.filter(p=>p.subject_id==="law_knowledge_english_indigenous").length,24);
  assert.ok(index.every(p=>p.subject && p.subject_id!=="unmapped"));
});

test("taxonomy topic IDs are unique and source-backed",()=>{
  const ids=[];
  for(const subject of taxonomy.subjects){
    for(const component of subject.components){
      ids.push(...allTopicIds(component.topics));
      if(component.outline_status==="official_outline"){
        assert.ok(component.source_ids.length>0);
        for(const sourceId of component.source_ids){
          assert.ok(taxonomy.sources.some(source=>source.id===sourceId));
        }
      }
    }
  }
  assert.equal(ids.length,new Set(ids).size);
});

test("English has no invented official topic list",()=>{
  for(const subject of taxonomy.subjects){
    const english=subject.components.find(c=>c.id==="english");
    assert.equal(english.outline_status,"no_official_outline_found");
    assert.deepEqual(english.topics,[]);
  }
});

test("unverified question labels are excluded from analytics by policy",()=>{
  assert.equal(taxonomy.assignment_policy.default_status,"unclassified");
  assert.match(taxonomy.assignment_policy.analytics_rule,/topic_status=verified/);
  assert.equal(taxonomy.rollout.question_topic_assignment,"not_started");
});
