"use strict";

(function(){

const LEGACY_KEY = "exam_v1";
const BACKUP_KEY = "exam_v1_backup";
const V2_KEY = "exam_v2";

function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function createV2(legacyState = null, migratedAt = new Date().toISOString()) {
  if (legacyState !== null && !isRecord(legacyState)) {
    throw new TypeError("Legacy state must be an object");
  }
  const hasLegacy = legacyState !== null;
  const source = hasLegacy ? legacyState : {};
  // Keep the archived aggregate immutable when active question state changes.
  const activeState = JSON.parse(JSON.stringify(source));
  const archivedSummary = JSON.parse(JSON.stringify(source));
  return {
    schema_version: 2,
    created_at: migratedAt,
    updated_at: migratedAt,
    user_key: null,
    question_state: activeState,
    attempts: [],
    sessions: [],
    legacy_summary: archivedSummary,
    migration: {
      source_key: hasLegacy ? LEGACY_KEY : null,
      source_version: hasLegacy ? 1 : null,
      migrated_at: hasLegacy ? migratedAt : null,
      legacy_backup_key: BACKUP_KEY
    }
  };
}

function validateV2(value) {
  return isRecord(value) &&
    value.schema_version === 2 &&
    typeof value.created_at === "string" &&
    typeof value.updated_at === "string" &&
    isRecord(value.question_state) &&
    Array.isArray(value.attempts) &&
    Array.isArray(value.sessions) &&
    isRecord(value.legacy_summary) &&
    isRecord(value.migration) &&
    ((value.migration.source_key === LEGACY_KEY && value.migration.source_version === 1) ||
     (value.migration.source_key === null && value.migration.source_version === null));
}

/**
 * Safely copies exam_v1 into exam_v2.
 * The exact raw exam_v1 string is backed up before writing exam_v2.
 * exam_v1 is intentionally never removed or modified.
 */
function migrateStorage(storage, migratedAt = new Date().toISOString()) {
  if (!storage || typeof storage.getItem !== "function" ||
      typeof storage.setItem !== "function") {
    return { status: "invalid_storage" };
  }

  const existingV2 = storage.getItem(V2_KEY);
  if (existingV2 !== null) {
    try {
      const parsed = JSON.parse(existingV2);
      return validateV2(parsed)
        ? { status: "already_migrated", data: parsed }
        : { status: "invalid_v2" };
    } catch (_) {
      return { status: "invalid_v2" };
    }
  }

  const rawLegacy = storage.getItem(LEGACY_KEY);
  if (rawLegacy === null) return { status: "no_legacy_data" };

  let legacy;
  try {
    legacy = JSON.parse(rawLegacy);
  } catch (_) {
    return { status: "invalid_legacy_json" };
  }
  if (!isRecord(legacy)) return { status: "invalid_legacy_shape" };

  try {
    if (storage.getItem(BACKUP_KEY) === null) {
      storage.setItem(BACKUP_KEY, rawLegacy);
    }
  } catch (_) {
    return { status: "backup_failed" };
  }

  const next = createV2(legacy, migratedAt);
  try {
    storage.setItem(V2_KEY, JSON.stringify(next));
  } catch (_) {
    return { status: "v2_write_failed", backup_created: true };
  }

  return { status: "migrated", data: next, backup_created: true };
}

function createSession({
  sessionId, userKey = null, sourceMode, questionIds,
  filters = {}, startedAt = new Date().toISOString()
}) {
  const modes = ["paper","random","review","wrong_retry","recommended","search"];
  if (typeof sessionId !== "string" || !sessionId ||
      !modes.includes(sourceMode) || !Array.isArray(questionIds) ||
      questionIds.some(id => typeof id !== "string" || !id) ||
      new Set(questionIds).size !== questionIds.length ||
      !isRecord(filters) || !Number.isFinite(Date.parse(startedAt))) {
    throw new TypeError("Session requires a unique ID, supported source mode, unique question IDs, valid filters, and timestamp");
  }
  return {
    session_id: sessionId,
    user_key: userKey,
    source_mode: sourceMode,
    filters,
    question_ids: [...questionIds],
    question_count: questionIds.length,
    completed_count: 0,
    started_at: startedAt,
    completed_at: null,
    status: "active"
  };
}

function appendAttempt(data, event) {
  if (!validateV2(data)) throw new TypeError("Invalid exam_v2 data");
  const modes = ["paper","random","review","wrong_retry","recommended","search"];
  if (!isRecord(event) ||
      typeof event.attempt_id !== "string" || !event.attempt_id ||
      typeof event.question_id !== "string" || !event.question_id ||
      typeof event.session_id !== "string" || !event.session_id ||
      typeof event.is_correct !== "boolean" ||
      !["A","B","C","D","E"].includes(event.selected_answer) ||
      !["sure","guess"].includes(event.confidence) ||
      event.scoring_status !== "scored" ||
      !modes.includes(event.source_mode) ||
      !event.session_id || !Number.isFinite(Date.parse(event.answered_at)) ||
      !(event.duration_ms === null ||
        (Number.isFinite(event.duration_ms) && event.duration_ms >= 0))) {
    throw new TypeError("Attempt is missing required or valid fields");
  }
  if (data.attempts.some(item => item.attempt_id === event.attempt_id)) {
    return { added: false, reason: "duplicate" };
  }
  const session = data.sessions.find(item => item.session_id === event.session_id);
  if (!session || session.status !== "active" ||
      session.source_mode !== event.source_mode ||
      !Array.isArray(session.question_ids) ||
      !Number.isInteger(session.question_count) ||
      !Number.isInteger(session.completed_count) ||
      session.question_count !== session.question_ids.length ||
      !session.question_ids.includes(event.question_id) ||
      session.completed_count >= session.question_count) {
    return { added: false, reason: "invalid_session" };
  }
  data.attempts.push(event);
  session.completed_count += 1;
  data.updated_at = event.answered_at;
  return { added: true };
}

function closeSession(data, sessionId, status, closedAt = new Date().toISOString()) {
  if (!validateV2(data)) throw new TypeError("Invalid exam_v2 data");
  if (!["completed", "abandoned", "interrupted"].includes(status)) {
    throw new TypeError("Invalid session status");
  }
  const session = data.sessions.find(item => item.session_id === sessionId);
  if (!session || session.status !== "active") return false;
  if (status === "completed" &&
      (!Number.isInteger(session.question_count) ||
       session.completed_count !== session.question_count)) return false;
  session.status = status;
  session.completed_at = closedAt;
  data.updated_at = closedAt;
  return true;
}

function saveV2(storage, data) {
  if (!validateV2(data)) return { status: "invalid_v2" };
  try {
    storage.setItem(V2_KEY, JSON.stringify(data));
    return { status: "saved" };
  } catch (_) {
    return { status: "write_failed" };
  }
}

function validateImportPayload(payload) {
  if (!isRecord(payload) || payload.schema_version !== 2 ||
      typeof payload.exported_at !== "string" ||
      !Number.isFinite(Date.parse(payload.exported_at)) ||
      !isRecord(payload.data) || !validateV2(payload.data)) {
    return { valid: false, reason: "invalid_envelope" };
  }
  const data = payload.data;
  if (Object.values(data.question_state).some(value => !isRecord(value))) {
    return { valid: false, reason: "invalid_question_state" };
  }

  const sessions = new Map();
  const attemptIds = new Set();
  const attemptCounts = new Map();
  const attemptedQuestions = new Map();
  const modes = ["paper","random","review","wrong_retry","recommended","search"];
  for (const session of data.sessions) {
    if (!isRecord(session) ||
        typeof session.session_id !== "string" || !session.session_id ||
        sessions.has(session.session_id) ||
        !(session.user_key === null || typeof session.user_key === "string") ||
        !modes.includes(session.source_mode) || !isRecord(session.filters) ||
        !Array.isArray(session.question_ids) ||
        session.question_ids.some(id => typeof id !== "string" || !id) ||
        new Set(session.question_ids).size !== session.question_ids.length ||
        !Number.isInteger(session.question_count) ||
        session.question_count !== session.question_ids.length ||
        !Number.isInteger(session.completed_count) ||
        session.completed_count < 0 || session.completed_count > session.question_count ||
        !Number.isFinite(Date.parse(session.started_at)) ||
        !["active","completed","abandoned","interrupted"].includes(session.status) ||
        (session.status === "active" ? session.completed_at !== null :
          !Number.isFinite(Date.parse(session.completed_at))) ||
        (session.status === "completed" && session.completed_count !== session.question_count)) {
      return { valid: false, reason: "invalid_sessions" };
    }
    sessions.set(session.session_id, session);
    attemptCounts.set(session.session_id, 0);
    attemptedQuestions.set(session.session_id, new Set());
  }

  for (const attempt of data.attempts) {
    if (!isRecord(attempt) ||
        typeof attempt.attempt_id !== "string" || !attempt.attempt_id ||
        attemptIds.has(attempt.attempt_id) ||
        typeof attempt.question_id !== "string" || !attempt.question_id ||
        typeof attempt.session_id !== "string" || !attempt.session_id ||
        !["A","B","C","D","E"].includes(attempt.selected_answer) ||
        typeof attempt.is_correct !== "boolean" ||
        !["sure","guess"].includes(attempt.confidence) ||
        attempt.scoring_status !== "scored" ||
        !modes.includes(attempt.source_mode) ||
        !Number.isFinite(Date.parse(attempt.answered_at)) ||
        !(attempt.duration_ms === null ||
          (Number.isFinite(attempt.duration_ms) && attempt.duration_ms >= 0))) {
      return { valid: false, reason: "invalid_attempts" };
    }
    const session = sessions.get(attempt.session_id);
    if (!session || session.source_mode !== attempt.source_mode ||
        !session.question_ids.includes(attempt.question_id)) {
      return { valid: false, reason: "invalid_attempt_session" };
    }
    const sessionQuestions = attemptedQuestions.get(attempt.session_id);
    if (sessionQuestions.has(attempt.question_id)) {
      return { valid: false, reason: "duplicate_session_question_attempt" };
    }
    sessionQuestions.add(attempt.question_id);
    attemptIds.add(attempt.attempt_id);
    attemptCounts.set(attempt.session_id, attemptCounts.get(attempt.session_id) + 1);
  }
  for (const session of data.sessions) {
    if (attemptCounts.get(session.session_id) !== session.completed_count) {
      return { valid: false, reason: "session_count_mismatch" };
    }
  }
  return {
    valid: true,
    data,
    counts: {
      questionStates: Object.keys(data.question_state).length,
      attempts: data.attempts.length,
      sessions: data.sessions.length
    }
  };
}


const api = {
  LEGACY_KEY, BACKUP_KEY, V2_KEY, createV2, validateV2, migrateStorage,
  createSession, appendAttempt, closeSession, saveV2, validateImportPayload
};
if (typeof module !== "undefined" && module.exports) module.exports = api;
if (typeof globalThis !== "undefined") globalThis.ExamStorageV2 = api;

})();
