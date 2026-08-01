/**
 * Dependency-free Markdown renderer for the AruviX documentation build.
 *
 * Generalised from boards/usb-c-5v-breakout/generate_review_html.mjs, which
 * proved the approach on the review guides. The board-specific hard-coded SVG
 * figures are gone; everything here works for any document. Supports the subset
 * the repo's Markdown actually uses: ATX headings, fenced code, pipe tables,
 * ordered/unordered lists with continuation lines, blockquotes, horizontal
 * rules, images, and inline code/links/bold/italic.
 */

export function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

/**
 * Inline formatting. Code spans are extracted first so their contents are never
 * re-processed as emphasis or links — otherwise `a*b*c` inside backticks would
 * sprout <em> tags.
 */
export function inline(text) {
  const codeTokens = [];
  let value = String(text).replace(/`([^`]+)`/g, (_, code) => {
    const token = `@@CODE_${codeTokens.length}@@`;
    codeTokens.push(`<code>${escapeHtml(code)}</code>`);
    return token;
  });

  value = escapeHtml(value);

  // Images before links: ![alt](src) would otherwise match the link pattern.
  value = value.replace(
    /!\[([^\]]*)\]\(([^)\s]+)\)/g,
    (_, alt, src) => `<img src="${src}" alt="${alt}" loading="lazy">`,
  );
  value = value.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, href) => {
    const external = /^https?:/.test(href);
    const attrs = external ? ' target="_blank" rel="noopener noreferrer"' : "";
    return `<a href="${href}"${attrs}>${label}</a>`;
  });
  value = value.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  value = value.replace(/(^|[^*])\*([^*]+)\*/g, "$1<em>$2</em>");

  // Restore code spans. The replacement is a function so that `$&`, `$1` and
  // friends occurring inside real code are treated literally, not as
  // String.replace substitution patterns.
  codeTokens.forEach((html, index) => {
    value = value.replace(`@@CODE_${index}@@`, () => html);
  });
  return value;
}

export function makeSlugger() {
  const counts = new Map();
  return function slugify(text) {
    const base =
      String(text)
        .toLowerCase()
        .replace(/<[^>]+>/g, "")
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-|-$/g, "") || "section";
    const count = counts.get(base) || 0;
    counts.set(base, count + 1);
    return count === 0 ? base : `${base}-${count + 1}`;
  };
}

function isTableDivider(line) {
  return /^\s*\|?\s*:?-{3,}/.test(line) && line.includes("|");
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

/**
 * @returns {{html: string, headings: Array<{level:number,title:string,id:string}>}}
 */
export function renderMarkdown(markdown, options = {}) {
  const { headingOffset = 0, dropFirstH1 = true } = options;
  const slugify = makeSlugger();
  const lines = String(markdown).split(/\r?\n/);
  const output = [];
  const headings = [];
  let index = 0;
  let seenH1 = false;

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    if (/^(---|\*\*\*|___)\s*$/.test(line)) {
      output.push("<hr>");
      index += 1;
      continue;
    }

    const heading = /^(#{1,6})\s+(.+?)\s*#*$/.exec(line);
    if (heading) {
      const rawLevel = heading[1].length;
      const title = heading[2];
      index += 1;
      // The page shell already prints the document title as an <h1>.
      if (rawLevel === 1 && dropFirstH1 && !seenH1) {
        seenH1 = true;
        continue;
      }
      const level = Math.min(6, rawLevel + headingOffset);
      const id = slugify(title);
      headings.push({ level, title, id });
      output.push(
        `<h${level} id="${id}">${inline(title)}` +
          `<a class="anchor" href="#${id}" aria-label="Link to this section">#</a></h${level}>`,
      );
      continue;
    }

    if (line.startsWith("```")) {
      const language = line.slice(3).trim();
      const code = [];
      index += 1;
      while (index < lines.length && !lines[index].startsWith("```")) {
        code.push(lines[index]);
        index += 1;
      }
      index += 1;
      output.push(
        `<pre><code class="language-${escapeHtml(language)}">` +
          `${escapeHtml(code.join("\n"))}</code></pre>`,
      );
      continue;
    }

    if (line.includes("|") && index + 1 < lines.length && isTableDivider(lines[index + 1])) {
      const headers = splitTableRow(line);
      index += 2;
      const rows = [];
      while (index < lines.length && lines[index].includes("|") && lines[index].trim()) {
        rows.push(splitTableRow(lines[index]));
        index += 1;
      }
      output.push(
        `<div class="table-wrap"><table><thead><tr>` +
          `${headers.map((cell) => `<th>${inline(cell)}</th>`).join("")}` +
          `</tr></thead><tbody>` +
          `${rows
            .map((row) => `<tr>${row.map((cell) => `<td>${inline(cell)}</td>`).join("")}</tr>`)
            .join("")}` +
          `</tbody></table></div>`,
      );
      continue;
    }

    if (/^\s*>\s?/.test(line)) {
      const quote = [];
      while (index < lines.length && /^\s*>\s?/.test(lines[index])) {
        quote.push(lines[index].replace(/^\s*>\s?/, ""));
        index += 1;
      }
      output.push(`<blockquote>${renderMarkdown(quote.join("\n"), { dropFirstH1: false }).html}</blockquote>`);
      continue;
    }

    const listMatch = /^\s*([-*])\s+(.+)$/.exec(line);
    const orderedMatch = /^\s*(\d+)\.\s+(.+)$/.exec(line);
    if (listMatch || orderedMatch) {
      const ordered = Boolean(orderedMatch);
      const tag = ordered ? "ol" : "ul";
      const items = [];
      while (index < lines.length) {
        const current = ordered
          ? /^\s*(\d+)\.\s+(.+)$/.exec(lines[index])
          : /^\s*[-*]\s+(.+)$/.exec(lines[index]);
        if (!current) break;
        let item = ordered ? current[2] : current[1];
        index += 1;
        // Fold indented continuation lines into the same list item.
        while (
          index < lines.length &&
          lines[index].trim() &&
          /^\s{2,}\S/.test(lines[index]) &&
          !/^\s*[-*]\s+/.test(lines[index]) &&
          !/^\s*\d+\.\s+/.test(lines[index])
        ) {
          item += ` ${lines[index].trim()}`;
          index += 1;
        }
        items.push(`<li>${inline(item)}</li>`);
        while (index < lines.length && !lines[index].trim()) index += 1;
      }
      output.push(`<${tag}>${items.join("")}</${tag}>`);
      continue;
    }

    const paragraph = [line.trim()];
    index += 1;
    while (
      index < lines.length &&
      lines[index].trim() &&
      !/^(#{1,6})\s+/.test(lines[index]) &&
      !lines[index].startsWith("```") &&
      !/^\s*>\s?/.test(lines[index]) &&
      !/^(---|\*\*\*|___)\s*$/.test(lines[index]) &&
      !/^\s*[-*]\s+/.test(lines[index]) &&
      !/^\s*\d+\.\s+/.test(lines[index]) &&
      !(lines[index].includes("|") && index + 1 < lines.length && isTableDivider(lines[index + 1]))
    ) {
      paragraph.push(lines[index].trim());
      index += 1;
    }

    const text = paragraph.join(" ");
    // Bold-lead paragraphs that read as warnings become callouts, which is how
    // the review guides already signal findings.
    const callout = /^\*\*(Important|Critical|Warning|Caution|Release blocker|Safety)/i.test(text);
    output.push(
      callout
        ? `<aside class="callout critical"><p>${inline(text)}</p></aside>`
        : `<p>${inline(text)}</p>`,
    );
  }

  return { html: output.join("\n"), headings };
}

/** Strip Markdown to plain text — for search indexes and meta descriptions. */
export function toPlainText(markdown, limit = 0) {
  let text = String(markdown)
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/[*_>|]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (limit && text.length > limit) text = `${text.slice(0, limit - 1).trimEnd()}…`;
  return text;
}
