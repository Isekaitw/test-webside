"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("site/index.html", "utf8");
const match = html.match(/<script>([\\s\\S]*?)<\\/script>/);
assert.ok(match, "main inline application script should exist");

test("main site application script has valid JavaScript syntax", () => {
  assert.doesNotThrow(() => new vm.Script(match[1]));
});

test("site loads the versioned storage module before the application", () => {
  assert.ok(html.indexOf('<script src="storage-v2.js"></script>') < html.indexOf("<script>"));
});

test("site records answer events and session lifecycle through storage v2", () => {
  assert.match(html, /ExamStorageV2\.appendAttempt\(DATA,event\)/);
  assert.match(html, /ExamStorageV2\.createSession/);
  assert.match(html, /closeActiveSession\("completed"\)/);
  assert.match(html, /closeActiveSession\("abandoned"\)/);
  assert.match(html, /closeActiveSession\("interrupted"\)/);
  assert.match(html, /wrong_retry/);
  assert.doesNotMatch(html, /localStorage\.setItem\(["']exam_v1["']/);
});
