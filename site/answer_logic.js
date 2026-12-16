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
  function isMultiSelect(question) {
    const patterns = patternsOf(question).filter(p => p !== "ALL");
    return patterns.length > 1;
  }
  function isCorrect(question, letters) {
    const selected = normalizeSelection(letters);
    if (!selected) return false;
    const patterns = patternsOf(question);
    if (Array.isArray(question && question.accepted_patterns)) {
      return patterns.includes(selected);
    }
    return selected.length === 1 && patterns.includes(selected);
  }
  function acceptedLetters(question) {
    const out = new Set();
    for (const pattern of patternsOf(question)) {
      if (pattern !== "ALL") for (const letter of pattern) out.add(letter);
    }
    return out;
  }
  return { patternsOf, normalizeSelection, isMultiSelect, isCorrect, acceptedLetters };
});
