(function(root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.AnswerLogic = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function() {
  "use strict";
  function patternsOf(question) {
    return Array.isArray(question && question.accepted_patterns)
      ? question.accepted_patterns
      : (question && Array.isArray(question.a) ? question.a : []);
  }
  function normalizeSelection(letters) {
    return Array.from(new Set((letters || []).map(x => String(x).toUpperCase())))
      .sort().join("");
  }
  // Original exam items remain single-choice; multi-credit patterns are archived.
  function isMultiSelect() {
    return false;
  }
  function isCorrect(question, letters) {
    const selected = normalizeSelection(letters);
    if (!selected) return false;
    const patterns = patternsOf(question);
    return selected.length === 1 && patterns.includes(selected);
  }
  function acceptedLetters(question) {
    return new Set(patternsOf(question).filter(p => p.length === 1));
  }
  return { patternsOf, normalizeSelection, isMultiSelect, isCorrect, acceptedLetters };
});
