/**
 * Minimal, dependency-free S-expression reader for KiCad files.
 *
 * KiCad's .kicad_sch / .kicad_pcb formats are plain S-expressions with
 * double-quoted strings and backslash escapes. Regex-scraping them is what
 * everyone tries first and it breaks the moment a Description field contains a
 * parenthesis or an escaped quote — both of which occur in this repo. So we
 * tokenize properly.
 *
 * A node is either a string (atom) or an array whose first element is the tag.
 */

export function parseSexpr(text) {
  const len = text.length;
  let i = 0;

  function skipTrivia() {
    while (i < len) {
      const c = text[i];
      if (c === " " || c === "\t" || c === "\n" || c === "\r") i++;
      else break;
    }
  }

  function readString() {
    // Assumes text[i] === '"'.
    i++;
    let out = "";
    while (i < len) {
      const c = text[i];
      if (c === "\\") {
        const next = text[i + 1];
        if (next === "n") out += "\n";
        else if (next === "t") out += "\t";
        else if (next === "r") out += "\r";
        else out += next;
        i += 2;
        continue;
      }
      if (c === '"') {
        i++;
        return out;
      }
      out += c;
      i++;
    }
    throw new Error("unterminated string in S-expression");
  }

  function readAtom() {
    const start = i;
    while (i < len) {
      const c = text[i];
      if (c === " " || c === "\t" || c === "\n" || c === "\r" || c === "(" || c === ")") break;
      i++;
    }
    return text.slice(start, i);
  }

  function readNode() {
    skipTrivia();
    const c = text[i];
    if (c === "(") {
      i++;
      const list = [];
      for (;;) {
        skipTrivia();
        if (i >= len) throw new Error("unterminated list in S-expression");
        if (text[i] === ")") {
          i++;
          return list;
        }
        list.push(readNode());
      }
    }
    if (c === '"') return readString();
    return readAtom();
  }

  skipTrivia();
  const root = readNode();
  return root;
}

/** Direct children of `node` whose tag is `tag`. */
export function children(node, tag) {
  if (!Array.isArray(node)) return [];
  return node.filter((child) => Array.isArray(child) && child[0] === tag);
}

/** First direct child with the given tag, or undefined. */
export function child(node, tag) {
  if (!Array.isArray(node)) return undefined;
  return node.find((c) => Array.isArray(c) && c[0] === tag);
}

/** Value of `(tag value)` as a string, or `fallback`. */
export function value(node, tag, fallback = "") {
  const found = child(node, tag);
  if (!found || typeof found[1] !== "string") return fallback;
  return found[1];
}

/**
 * Collect `(property "Name" "Value" ...)` pairs into a plain object.
 * KiCad stores component metadata — Reference, Value, Footprint, Datasheet,
 * Description, and any custom fields such as MPN — uniformly as properties.
 */
export function properties(node) {
  const out = {};
  for (const prop of children(node, "property")) {
    if (typeof prop[1] === "string" && typeof prop[2] === "string") {
      out[prop[1]] = prop[2];
    }
  }
  return out;
}

/** Walk every list node in the tree, depth-first. */
export function* walk(node) {
  if (!Array.isArray(node)) return;
  yield node;
  for (const c of node) {
    if (Array.isArray(c)) yield* walk(c);
  }
}
