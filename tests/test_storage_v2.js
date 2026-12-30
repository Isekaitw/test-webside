"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const {
  LEGACY_KEY, BACKUP_KEY, V2_KEY, createV2, validateV2, migrateStorage,
  createSession, appendAttempt, closeSession, saveV2, validateImportPayload
} = require("../site/storage-v2.js");

function memoryStorage(seed = {}, failOn = null) {
  const data = new Map(Object.entries(seed));
  return {
    getItem(key) { return data.has(key) ? data.get(key) : null; },
    setItem(key, value) {
      if (key === failOn) throw new Error("quota");
      data.set(key, String(value));
    },
    snapshot() { return Object.fromEntries(data); }
  };
}

const legacyFixture = {
  "113080_0112#14": { box: 2, due: 21000, w: 3, r: 5, last: 1700000000000 },
  "114120_0204#18": { box: 0, due: 0, w: 1, r: 0, last: 1700000001000 }
};

test("creates the documented empty v2 schema", () => {
  const value = createV2(null, "2026-12-17T00:00:00.000Z");
  assert.equal(value.schema_version, 2);
  assert.deepEqual(value.attempts, []);
  assert.deepEqual(value.sessions, []);
  assert.deepEqual(value.question_state, {});
  assert.equal(value.migration.source_key, null);
  assert.equal(value.migration.source_version, null);
  assert.equal(validateV2(value), true);
});

test("migrates legacy aggregate state without fabricating attempts", () => {
  const raw = JSON.stringify(legacyFixture);
  const storage = memoryStorage({ [LEGACY_KEY]: raw });
  const result = migrateStorage(storage, "2026-12-17T00:00:00.000Z");
  const saved = storage.snapshot();

  assert.equal(result.status, "migrated");
  assert.equal(saved[BACKUP_KEY], raw);
  assert.equal(saved[LEGACY_KEY], raw);
  const v2 = JSON.parse(saved[V2_KEY]);
  assert.deepEqual(v2.legacy_summary, legacyFixture);
  assert.deepEqual(v2.question_state, legacyFixture);
  v2.question_state["113080_0112#14"].r += 1;
  assert.equal(v2.legacy_summary["113080_0112#14"].r, 5,
    "active state changes must not mutate the archived legacy summary");
  assert.deepEqual(v2.attempts, []);
  assert.deepEqual(v2.sessions, []);
  assert.equal(validateV2(v2), true);
});

test("is idempotent and never overwrites existing v2 data", () => {
  const storage = memoryStorage({ [LEGACY_KEY]: JSON.stringify(legacyFixture) });
  assert.equal(migrateStorage(storage).status, "migrated");
  const before = storage.getItem(V2_KEY);
  assert.equal(migrateStorage(storage, "2030-01-01T00:00:00.000Z").status, "already_migrated");
  assert.equal(storage.getItem(V2_KEY), before);
});

test("does not overwrite an existing raw backup", () => {
  const storage = memoryStorage({
    [LEGACY_KEY]: JSON.stringify(legacyFixture),
    [BACKUP_KEY]: "older-backup"
  });
  assert.equal(migrateStorage(storage).status, "migrated");
  assert.equal(storage.getItem(BACKUP_KEY), "older-backup");
});

test("refuses malformed legacy JSON without writing v2", () => {
  const storage = memoryStorage({ [LEGACY_KEY]: "{broken" });
  assert.equal(migrateStorage(storage).status, "invalid_legacy_json");
  assert.equal(storage.getItem(V2_KEY), null);
});

test("refuses non-object legacy data", () => {
  const storage = memoryStorage({ [LEGACY_KEY]: "[]" });
  assert.equal(migrateStorage(storage).status, "invalid_legacy_shape");
  assert.equal(storage.getItem(V2_KEY), null);
});

test("does not migrate if exact legacy backup cannot be written", () => {
  const raw = JSON.stringify(legacyFixture);
  const storage = memoryStorage({ [LEGACY_KEY]: raw }, BACKUP_KEY);
  assert.equal(migrateStorage(storage).status, "backup_failed");
  assert.equal(storage.getItem(V2_KEY), null);
  assert.equal(storage.getItem(LEGACY_KEY), raw);
});

test("keeps the backup if writing v2 fails and leaves legacy untouched", () => {
  const raw = JSON.stringify(legacyFixture);
  const storage = memoryStorage({ [LEGACY_KEY]: raw }, V2_KEY);
  const result = migrateStorage(storage);
  assert.equal(result.status, "v2_write_failed");
  assert.equal(storage.getItem(BACKUP_KEY), raw);
  assert.equal(storage.getItem(LEGACY_KEY), raw);
  assert.equal(storage.getItem(V2_KEY), null);
});

test("does not overwrite malformed or incompatible existing v2", () => {
  const storage = memoryStorage({
    [LEGACY_KEY]: JSON.stringify(legacyFixture),
    [V2_KEY]: "{bad"
  });
  assert.equal(migrateStorage(storage).status, "invalid_v2");
  assert.equal(storage.getItem(LEGACY_KEY), JSON.stringify(legacyFixture));
});

test("does not invent a migration when no legacy key exists", () => {
  const storage = memoryStorage();
  assert.equal(migrateStorage(storage).status, "no_legacy_data");
  assert.equal(storage.getItem(V2_KEY), null);
});


test("creates a session with a planned question list and active status", () => {
  const session = createSession({
    sessionId: "s-1", sourceMode: "random",
    questionIds: ["paper#1", "paper#2"],
    filters: { year: "114" },
    startedAt: "2026-12-17T01:00:00.000Z"
  });
  assert.equal(session.session_id, "s-1");
  assert.equal(session.status, "active");
  assert.equal(session.question_count, 2);
  assert.equal(session.completed_count, 0);
  assert.equal(session.completed_at, null);
  assert.deepEqual(session.question_ids, ["paper#1", "paper#2"]);
});

test("validates session source modes and unique planned question IDs", () => {
  assert.throws(() => createSession({
    sessionId:"s-duplicate",sourceMode:"paper",questionIds:["p#1","p#1"]
  }), /unique question IDs/);
  assert.throws(() => createSession({
    sessionId:"s-mode",sourceMode:"unknown",questionIds:["p#1"]
  }), /supported source mode/);
  assert.equal(createSession({
    sessionId:"s-search",sourceMode:"search",questionIds:["p#1"]
  }).source_mode, "search");
});

test("appends an attempt once and updates its active session count", () => {
  const data = createV2({}, "2026-12-17T00:00:00.000Z");
  data.sessions.push(createSession({
    sessionId: "s-2", sourceMode: "paper",
    questionIds: ["paper#1"]
  }));
  const event = {
    attempt_id: "a-1", user_key: null, session_id: "s-2",
    question_id: "paper#1", selected_answer: "B",
    is_correct: true, confidence: "sure",
    answered_at: "2026-12-17T01:01:00.000Z",
    answer_version: null, scoring_status: "scored",
    source_mode: "paper", duration_ms: 12000
  };
  assert.deepEqual(appendAttempt(data, event), { added: true });
  assert.deepEqual(appendAttempt(data, event), { added: false, reason: "duplicate" });
  assert.equal(data.attempts.length, 1);
  assert.equal(data.sessions[0].completed_count, 1);
});

test("accepts attempts from a search-origin session", () => {
  const data = createV2();
  data.sessions.push(createSession({
    sessionId:"s-search-attempt",sourceMode:"search",questionIds:["paper#7"],
    filters:{query:"憲法"}
  }));
  const event = {
    attempt_id:"a-search",session_id:"s-search-attempt",question_id:"paper#7",
    selected_answer:"C",is_correct:true,confidence:"sure",
    answered_at:"2026-12-17T01:01:00.000Z",scoring_status:"scored",
    source_mode:"search",duration_ms:9000
  };
  assert.deepEqual(appendAttempt(data,event),{added:true});
  assert.equal(data.sessions[0].completed_count,1);
});

test("rejects attempts outside the session plan and attempts beyond its question count", () => {
  const data = createV2();
  data.sessions.push(createSession({
    sessionId: "s-guard", sourceMode: "paper", questionIds: ["paper#1"]
  }));
  const base = {
    attempt_id: "a-guard", session_id: "s-guard", question_id: "paper#2",
    selected_answer: "A", is_correct: true, confidence: "sure",
    answered_at: "2026-12-17T01:01:00.000Z", scoring_status: "scored",
    source_mode: "paper", duration_ms: 1000
  };
  assert.deepEqual(appendAttempt(data, base), {added:false,reason:"invalid_session"});
  assert.equal(data.attempts.length, 0);
  const valid = {...base, question_id:"paper#1"};
  assert.deepEqual(appendAttempt(data, valid), {added:true});
  assert.deepEqual(appendAttempt(data, {...valid,attempt_id:"a-guard-2"}), {
    added:false,reason:"invalid_session"
  });
  assert.equal(data.attempts.length, 1);
  assert.throws(() => appendAttempt(data, {...valid,attempt_id:42}), /required or valid fields/);
});

test("closes sessions once with a supported terminal status", () => {
  const data = createV2();
  data.sessions.push(createSession({
    sessionId: "s-3", sourceMode: "review", questionIds: ["paper#1"]
  }));
  assert.equal(closeSession(data, "s-3", "completed"), false,
    "a session with unanswered planned questions cannot be marked completed");
  assert.equal(closeSession(data, "s-3", "abandoned", "2026-12-17T02:00:00.000Z"), true);
  assert.equal(data.sessions[0].status, "abandoned");
  assert.equal(data.sessions[0].completed_at, "2026-12-17T02:00:00.000Z");
  assert.equal(closeSession(data, "s-3", "completed"), false);
  assert.throws(() => closeSession(data, "s-3", "active"), /Invalid session status/);
});

test("refuses malformed attempts and persists a valid v2 document", () => {
  const data = createV2();
  assert.throws(() => appendAttempt(data, { attempt_id: "missing-fields" }), /required or valid fields/);
  const event = {
    attempt_id:"a-invalid-session",session_id:"missing",question_id:"p#1",
    selected_answer:"A",is_correct:true,confidence:"sure",
    answered_at:"2026-12-17T01:01:00.000Z",scoring_status:"scored",
    source_mode:"paper",duration_ms:1000
  };
  assert.deepEqual(appendAttempt(data,event),{added:false,reason:"invalid_session"});
  assert.equal(data.attempts.length,0);
  const storage = memoryStorage();
  assert.deepEqual(saveV2(storage, data), { status: "saved" });
  assert.equal(validateV2(JSON.parse(storage.getItem(V2_KEY))), true);
});


test("validates a complete versioned learning backup and reports its contents", () => {
  const data = createV2({}, "2026-12-17T00:00:00.000Z");
  data.sessions.push(createSession({
    sessionId: "backup-session", sourceMode: "paper",
    questionIds: ["paper#1"],
    startedAt: "2026-12-17T01:00:00.000Z"
  }));
  appendAttempt(data, {
    attempt_id: "backup-attempt", user_key: null,
    session_id: "backup-session", question_id: "paper#1",
    selected_answer: "B", is_correct: true, confidence: "sure",
    answered_at: "2026-12-17T01:01:00.000Z",
    answer_version: null, scoring_status: "scored",
    source_mode: "paper", duration_ms: 12000
  });
  const result = validateImportPayload({
    exported_at: "2026-12-17T02:00:00.000Z",
    schema_version: 2, data
  });
  assert.equal(result.valid, true);
  assert.deepEqual(result.counts, {
    questionStates: 0, attempts: 1, sessions: 1
  });
});

test("rejects unknown backup versions, duplicate session IDs, and inconsistent attempt history", () => {
  const empty = createV2({}, "2026-12-17T00:00:00.000Z");
  assert.equal(validateImportPayload({
    exported_at: "2026-12-17T02:00:00.000Z", schema_version: 99, data: empty
  }).valid, false);

  const duplicate = createV2();
  const session = createSession({
    sessionId: "same-id", sourceMode: "paper", questionIds: ["paper#1"]
  });
  duplicate.sessions.push(session, {...session});
  assert.equal(validateImportPayload({
    exported_at: new Date().toISOString(), schema_version: 2, data: duplicate
  }).reason, "invalid_sessions");

  const inconsistent = createV2();
  inconsistent.attempts.push({
    attempt_id: "orphan", question_id: "paper#1", session_id: "missing",
    selected_answer: "A", is_correct: true, confidence: "sure",
    answered_at: "2026-12-17T01:00:00.000Z",
    scoring_status: "scored", source_mode: "paper", duration_ms: 1000
  });
  assert.equal(validateImportPayload({
    exported_at: "2026-12-17T02:00:00.000Z", schema_version: 2, data: inconsistent
  }).reason, "invalid_attempt_session");
});

test("completed practice session round-trips with its full answer history", () => {
  const data=createV2({}, "2026-12-17T00:00:00.000Z");
  data.sessions.push(createSession({
    sessionId:"roundtrip-session",sourceMode:"paper",
    questionIds:["paper#1","paper#2"],
    startedAt:"2026-12-17T01:00:00.000Z"
  }));
  for(const [index,questionId] of ["paper#1","paper#2"].entries()){
    assert.deepEqual(appendAttempt(data,{
      attempt_id:"roundtrip-attempt-"+index,user_key:null,
      session_id:"roundtrip-session",question_id:questionId,
      selected_answer:"A",is_correct:index===0,confidence:"sure",
      answered_at:"2026-12-17T01:0"+(index+1)+":00.000Z",
      answer_version:null,scoring_status:"scored",source_mode:"paper",
      duration_ms:1200
    }),{added:true});
  }
  assert.equal(closeSession(data,"roundtrip-session","completed","2026-12-17T01:03:00.000Z"),true);
  const result=validateImportPayload({
    exported_at:"2026-12-17T01:04:00.000Z",schema_version:2,data
  });
  assert.equal(result.valid,true);
  assert.deepEqual(result.counts,{questionStates:0,attempts:2,sessions:1});
});

test("rejects duplicate question attempts inside one restored session", () => {
  const data=createV2({}, "2026-12-17T00:00:00.000Z");
  data.sessions.push({
    ...createSession({
      sessionId:"duplicate-question-session",sourceMode:"paper",
      questionIds:["paper#1","paper#2"],
      startedAt:"2026-12-17T01:00:00.000Z"
    }),
    completed_count:2,status:"completed",
    completed_at:"2026-12-17T01:03:00.000Z"
  });
  const base={
    user_key:null,session_id:"duplicate-question-session",
    question_id:"paper#1",selected_answer:"A",is_correct:true,
    confidence:"sure",scoring_status:"scored",source_mode:"paper",
    duration_ms:1000
  };
  data.attempts.push(
    {...base,attempt_id:"duplicate-question-a",answered_at:"2026-12-17T01:01:00.000Z"},
    {...base,attempt_id:"duplicate-question-b",answered_at:"2026-12-17T01:02:00.000Z"}
  );
  assert.equal(validateImportPayload({
    exported_at:"2026-12-17T01:04:00.000Z",schema_version:2,data
  }).reason,"duplicate_session_question_attempt");
});

test("rejects invalid question-state records before restore", () => {
  const data = createV2();
  data.question_state["paper#1"] = "not-an-object";
  assert.equal(validateImportPayload({
    exported_at: new Date().toISOString(), schema_version: 2, data
  }).reason, "invalid_question_state");
});
