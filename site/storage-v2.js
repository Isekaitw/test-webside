"use strict";

const LEGACY_KEY = "exam_v1";
const BACKUP_KEY = "exam_v1_backup";
const V2_KEY = "exam_v2";

function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function createV2(legacyState = {}, migratedAt = new Date().toISOString()) {
  if (!isRecord(legacyState)) throw new TypeError("Legacy state must be an object");
  return {
    schema_version: 2,
    created_at: migratedAt,
    updated_at: migratedAt,
    user_key: null,
    question_state: {},
    attempts: [],
    sessions: [],
    legacy_summary: legacyState,
    migration: {
      source_key: LEGACY_KEY,
      source_version: 1,
      migrated_at: migratedAt,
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
    value.migration.source_key === LEGACY_KEY &&
    value.migration.source_version === 1;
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

const api = { LEGACY_KEY, BACKUP_KEY, V2_KEY, createV2, validateV2, migrateStorage };
if (typeof module !== "undefined" && module.exports) module.exports = api;
if (typeof globalThis !== "undefined") globalThis.ExamStorageV2 = api;
