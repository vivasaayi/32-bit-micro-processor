/**
 * Shared presentation helpers for turning repo Markdown into web copy.
 * Used by both gen_docs.mjs and gen_www.mjs so the two sites describe the same
 * board the same way.
 */

import { toPlainText } from "./markdown.mjs";

/**
 * README ledes carry in-repo cross references like "(`../README.md`)" that are
 * meaningless on the web. Strip those parentheticals; keep the sentence.
 */
export function cleanSummary(text) {
  return (
    String(text || "")
      // "(`../README.md`)" — a parenthesised repo cross-reference.
      .replace(/\s*\(\s*`[^`]*\.(md|py|csv|json)`\s*\)/g, "")
      .replace(/\s*\(\s*`[^`]*\/`?\s*`?\s*\)/g, "")
      // "…the shared generator in `../common/sensor_module_lib.py`" — an inline
      // one. Drop the preposition with it so the sentence still reads.
      .replace(/\s*\b(?:in|at|see|from|under)\s+`[^`]*[/.][^`]*`/gi, "")
      .replace(/\s*`[^`]*\/[^`]*`/g, "")
      // Tidy the punctuation the removals leave behind.
      .replace(/\s+([,.;:])/g, "$1")
      .replace(/([,;:])\s*\./g, ".")
      .replace(/\s{2,}/g, " ")
      .trim()
  );
}

/** Board title with the AXS-007-style code prefix removed. */
export function shortTitle(board) {
  return board.title.replace(/^AX[SAOCL]-\d+\s*[—-]\s*/i, "").trim();
}

/**
 * Catalog-card copy: the sentence that describes the board, without the
 * "Catalog #7 in the AruviX actuator line, level L5" preamble — the code and
 * level are already rendered as their own elements on the card.
 *
 * Some ledes are *nothing but* that preamble. Stripping those leaves an empty
 * string, so fall back to the board's "What it teaches" section rather than
 * reinstating the boilerplate we just removed.
 */
export function cardBlurb(board, limit = 150) {
  const full = cleanSummary(board.summary);
  let s = full
    .replace(/^Catalog\s*#\d+[^.]*\.\s*/i, "")
    .replace(/^level\s*\*{0,2}L\d\*{0,2}[^.]*\.\s*/i, "")
    .replace(/^[,\s—–-]+/, "")
    .trim();

  if (s.length < 25 && board.teaches) {
    const teaches = toPlainText(board.teaches, 0);
    if (teaches.length >= 25) s = teaches;
  }
  if (s.length < 25) s = full;

  return toPlainText(s, limit);
}
