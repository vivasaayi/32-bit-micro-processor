#!/usr/bin/env node

/**
 * Generate a dependency-free, self-contained, print-oriented HTML edition of
 * CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const sourcePath = path.join(here, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md");
const outputPath = path.join(here, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.html");
const source = fs.readFileSync(sourcePath, "utf8");

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function inline(text) {
  const codeTokens = [];
  let value = text.replace(/`([^`]+)`/g, (_, code) => {
    const token = `@@CODE_${codeTokens.length}@@`;
    codeTokens.push(`<code>${escapeHtml(code)}</code>`);
    return token;
  });
  value = escapeHtml(value);
  value = value.replace(
    /\[([^\]]+)\]\(([^)]+)\)/g,
    (_, label, href) => `<a href="${href}" rel="noopener">${label}</a>`,
  );
  value = value.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  value = value.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  codeTokens.forEach((token, index) => {
    value = value.replace(`@@CODE_${index}@@`, token);
  });
  return value;
}

const slugCounts = new Map();
function slugify(text) {
  const base = text
    .toLowerCase()
    .replace(/<[^>]+>/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "") || "section";
  const count = slugCounts.get(base) || 0;
  slugCounts.set(base, count + 1);
  return count === 0 ? base : `${base}-${count + 1}`;
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableDivider(line) {
  return /^\s*\|?\s*:?-{3,}/.test(line) && line.includes("|");
}

function architectureDiagram() {
  return `
<figure class="diagram architecture" aria-labelledby="architecture-title">
  <svg viewBox="0 0 1000 470" role="img">
    <title id="architecture-title">USB-C breakout functional architecture</title>
    <defs>
      <marker id="arrow-power" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#b13b2e"/></marker>
      <marker id="arrow-signal" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#246a73"/></marker>
      <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-opacity=".16"/></filter>
    </defs>
    <rect x="20" y="125" width="170" height="210" rx="18" fill="#eef5f4" stroke="#246a73" stroke-width="3" filter="url(#shadow)"/>
    <text x="105" y="165" text-anchor="middle" class="svg-h">J1 USB-C</text>
    <text x="105" y="193" text-anchor="middle" class="svg-s">Power-only sink</text>
    <text x="55" y="242" class="svg-pin">VBUS</text><circle cx="168" cy="237" r="5" fill="#b13b2e"/>
    <text x="55" y="279" class="svg-pin">CC1 / CC2</text><circle cx="168" cy="274" r="5" fill="#246a73"/>
    <text x="55" y="316" class="svg-pin">GND / shell</text>

    <path d="M190 237H315" stroke="#b13b2e" stroke-width="7" marker-end="url(#arrow-power)"/>
    <text x="250" y="222" text-anchor="middle" class="svg-net">VBUS_RAW</text>
    <rect x="318" y="177" width="190" height="120" rx="16" fill="#fff4e8" stroke="#b13b2e" stroke-width="3" filter="url(#shadow)"/>
    <text x="413" y="215" text-anchor="middle" class="svg-h">Input protection</text>
    <text x="413" y="245" text-anchor="middle" class="svg-s">D5 TVS + C1</text>
    <text x="413" y="271" text-anchor="middle" class="svg-s">UVLO / OVLO sense</text>

    <path d="M508 237H595" stroke="#b13b2e" stroke-width="7" marker-end="url(#arrow-power)"/>
    <rect x="598" y="164" width="190" height="146" rx="16" fill="#fff0ed" stroke="#b13b2e" stroke-width="3" filter="url(#shadow)"/>
    <text x="693" y="205" text-anchor="middle" class="svg-h">U2 eFuse</text>
    <text x="693" y="235" text-anchor="middle" class="svg-s">TPS259470A</text>
    <text x="693" y="263" text-anchor="middle" class="svg-s">Slew • limit • RCB</text>
    <text x="693" y="288" text-anchor="middle" class="svg-s">FLT • auto-retry</text>

    <path d="M788 237H855" stroke="#b13b2e" stroke-width="7" marker-end="url(#arrow-power)"/>
    <rect x="858" y="177" width="122" height="120" rx="16" fill="#f7f2e8" stroke="#8b6b2e" stroke-width="3" filter="url(#shadow)"/>
    <text x="919" y="216" text-anchor="middle" class="svg-h">VOUT</text>
    <text x="919" y="245" text-anchor="middle" class="svg-s">J2 main</text>
    <text x="919" y="272" text-anchor="middle" class="svg-s">J3 light load</text>

    <path d="M190 274H300V72H422" fill="none" stroke="#246a73" stroke-width="5" marker-end="url(#arrow-signal)"/>
    <rect x="425" y="22" width="250" height="100" rx="16" fill="#e9f4f8" stroke="#246a73" stroke-width="3" filter="url(#shadow)"/>
    <text x="550" y="59" text-anchor="middle" class="svg-h">U1 Type-C controller</text>
    <text x="550" y="88" text-anchor="middle" class="svg-s">Rd • attach • current decode</text>
    <path d="M675 72H858" stroke="#246a73" stroke-width="5" marker-end="url(#arrow-signal)"/>
    <rect x="858" y="22" width="122" height="100" rx="16" fill="#eef5f4" stroke="#246a73" stroke-width="3"/>
    <text x="919" y="59" text-anchor="middle" class="svg-h">Status</text>
    <text x="919" y="87" text-anchor="middle" class="svg-s">LEDs + J4</text>

    <path d="M355 177V135H470V122" fill="none" stroke="#6c7780" stroke-width="4" marker-end="url(#arrow-signal)"/>
    <text x="377" y="151" class="svg-net">D1 → VDD</text>
    <path d="M693 310V370" stroke="#8b2445" stroke-width="4" marker-end="url(#arrow-signal)"/>
    <rect x="598" y="372" width="190" height="70" rx="14" fill="#f8eaf0" stroke="#8b2445" stroke-width="3"/>
    <text x="693" y="402" text-anchor="middle" class="svg-h">Fault indication</text>
    <text x="693" y="428" text-anchor="middle" class="svg-s">R11 / R12 / D4</text>
    <rect x="20" y="382" width="430" height="60" rx="14" fill="#f4f5f6" stroke="#6c7780" stroke-width="2"/>
    <text x="235" y="407" text-anchor="middle" class="svg-s">No USB data • No Power Delivery negotiation</text>
    <text x="235" y="431" text-anchor="middle" class="svg-s">5 V only • load must obey OUT1 / OUT2</text>
  </svg>
  <figcaption>Power and Type-C status are parallel functions. The eFuse protects the power path, but it does not enforce the current advertisement decoded by U1.</figcaption>
</figure>`;
}

function startupDiagram() {
  const stages = [
    ["1", "Cable inserted", "Board initially unpowered"],
    ["2", "Rd detected", "Source sees sink on CC"],
    ["3", "5 V applied", "VBUS_RAW rises"],
    ["4", "Controllers wake", "U1 decodes; U2 checks window"],
    ["5", "Output ramps", "C3 controls VOUT slew"],
    ["6", "Load enabled", "Obey decoded entitlement"],
  ];
  const boxes = stages.map(([n, title, sub], index) => {
    const x = 22 + index * 163;
    return `<g><rect x="${x}" y="50" width="140" height="120" rx="15" fill="${index < 3 ? "#e9f4f8" : "#fff4e8"}" stroke="${index < 3 ? "#246a73" : "#b13b2e"}" stroke-width="2.5"/><circle cx="${x + 24}" cy="76" r="15" fill="${index < 3 ? "#246a73" : "#b13b2e"}"/><text x="${x + 24}" y="82" text-anchor="middle" class="svg-num">${n}</text><text x="${x + 70}" y="112" text-anchor="middle" class="svg-h">${title}</text><text x="${x + 70}" y="140" text-anchor="middle" class="svg-s"><tspan x="${x + 70}" dy="0">${sub.split(" ").slice(0, 3).join(" ")}</tspan><tspan x="${x + 70}" dy="20">${sub.split(" ").slice(3).join(" ")}</tspan></text></g>`;
  }).join("");
  const arrows = Array.from({ length: 5 }, (_, index) => {
    const x = 163 + index * 163;
    return `<path d="M${x} 110H${x + 20}" stroke="#5f6870" stroke-width="3" marker-end="url(#startup-arrow)"/>`;
  }).join("");
  return `<figure class="diagram compact" aria-labelledby="startup-title"><svg viewBox="0 0 1000 215" role="img"><title id="startup-title">USB-C attachment and output startup sequence</title><defs><marker id="startup-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#5f6870"/></marker></defs>${boxes}${arrows}</svg><figcaption>Normal attachment sequence. U1 reports entitlement; U2 independently decides whether and how the protected path turns on.</figcaption></figure>`;
}

function thresholdDiagram() {
  const scale = (volts) => 88 + (volts / 6.2) * 820;
  return `<figure class="diagram compact" aria-labelledby="threshold-title"><svg viewBox="0 0 1000 275" role="img"><title id="threshold-title">Calculated input operating window</title>
    <rect x="${scale(0)}" y="80" width="${scale(3.676) - scale(0)}" height="54" fill="#eef0f2"/>
    <rect x="${scale(3.676)}" y="80" width="${scale(3.906) - scale(3.676)}" height="54" fill="#f4d89e"/>
    <rect x="${scale(3.906)}" y="80" width="${scale(5.25) - scale(3.906)}" height="54" fill="#a9d7c8"/>
    <rect x="${scale(5.25)}" y="80" width="${scale(5.52) - scale(5.25)}" height="54" fill="#f4d89e"/>
    <rect x="${scale(5.52)}" y="80" width="${scale(5.889) - scale(5.52)}" height="54" fill="#e6a69e"/>
    <rect x="${scale(5.889)}" y="80" width="${scale(6.2) - scale(5.889)}" height="54" fill="#d2776b"/>
    <line x1="88" y1="144" x2="908" y2="144" stroke="#333" stroke-width="2"/>
    ${[0,1,2,3,4,5,6].map((v) => `<line x1="${scale(v)}" y1="139" x2="${scale(v)}" y2="151" stroke="#333"/><text x="${scale(v)}" y="174" text-anchor="middle" class="svg-s">${v} V</text>`).join("")}
    <text x="${(scale(3.906) + scale(5.25)) / 2}" y="112" text-anchor="middle" class="svg-h">Normal enabled window</text>
    <path d="M${scale(3.78)} 65V145" stroke="#8b6b2e" stroke-width="3"/><text x="${scale(3.78)}" y="46" text-anchor="middle" class="svg-s">UVLO 3.78 V nominal</text>
    <path d="M${scale(5.688)} 65V145" stroke="#8b2445" stroke-width="3"/><text x="${scale(5.688)}" y="46" text-anchor="middle" class="svg-s">OVLO 5.688 V nominal</text>
    <path d="M${scale(5.25)} 190V78" stroke="#246a73" stroke-width="3"/><text x="${scale(5.25)}" y="216" text-anchor="middle" class="svg-s">USB 5 V high limit</text>
    <rect x="178" y="230" width="650" height="34" rx="10" fill="#fff0ed" stroke="#b13b2e"/><text x="503" y="252" text-anchor="middle" class="svg-s">Caution: U1 is upstream of U2; verify VDD_5V separately during high-input and transient tests.</text>
  </svg><figcaption>Calculated rising thresholds including the nominal points. Bench-test both rising and falling behavior; do not treat absolute maximum ratings as operating targets.</figcaption></figure>`;
}

function benchFlowDiagram() {
  const items = [
    ["A", "Inspect"], ["B", "Raw power"], ["C", "Type-C modes"],
    ["D", "Load sweep"], ["E", "Load step"], ["F", "UV/OV"],
    ["G", "Hot-plug"], ["H", "Overload"], ["I", "Backfeed"],
    ["J", "Thermal"], ["K", "Immunity lab"],
  ];
  const nodes = items.map(([letter, label], index) => {
    const row = index < 6 ? 0 : 1;
    const col = row === 0 ? index : index - 6;
    const x = row === 0 ? 25 + col * 160 : 105 + col * 160;
    const y = row === 0 ? 34 : 164;
    return `<g><rect x="${x}" y="${y}" width="130" height="78" rx="14" fill="${index < 3 ? "#e9f4f8" : index < 9 ? "#fff4e8" : "#f8eaf0"}" stroke="${index < 3 ? "#246a73" : index < 9 ? "#b13b2e" : "#8b2445"}" stroke-width="2.5"/><text x="${x + 21}" y="${y + 30}" class="svg-step">${letter}</text><text x="${x + 65}" y="${y + 55}" text-anchor="middle" class="svg-s">${label}</text></g>`;
  }).join("");
  const topLines = Array.from({length: 5}, (_, i) => `<path d="M${155 + i * 160} 73H${178 + i * 160}" stroke="#5f6870" stroke-width="3" marker-end="url(#bench-arrow)"/>`).join("");
  const bottomLines = Array.from({length: 4}, (_, i) => `<path d="M${235 + i * 160} 203H${258 + i * 160}" stroke="#5f6870" stroke-width="3" marker-end="url(#bench-arrow)"/>`).join("");
  return `<figure class="diagram compact" aria-labelledby="bench-title"><svg viewBox="0 0 1000 285" role="img"><title id="bench-title">Ordered bench validation stages</title><defs><marker id="bench-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#5f6870"/></marker></defs>${nodes}${topLines}${bottomLines}<path d="M955 73V135H85V203H105" fill="none" stroke="#5f6870" stroke-width="3" stroke-dasharray="8 6" marker-end="url(#bench-arrow)"/></svg><figcaption>Stop at the first failed stage. Do not continue into higher-current or destructive testing until the cause is understood.</figcaption></figure>`;
}

function collectHeadings(markdown) {
  const counts = new Map();
  return markdown.split(/\r?\n/).flatMap((line) => {
    const match = /^(#{2,3})\s+(.+)$/.exec(line);
    if (!match) return [];
    const title = match[2];
    const base = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "section";
    const count = counts.get(base) || 0;
    counts.set(base, count + 1);
    return [{ level: match[1].length, title, id: count === 0 ? base : `${base}-${count + 1}` }];
  });
}

function renderMarkdown(markdown) {
  const lines = markdown.split(/\r?\n/);
  const output = [];
  let index = 0;
  let previousHeading = "";

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    const heading = /^(#{1,4})\s+(.+)$/.exec(line);
    if (heading) {
      const level = heading[1].length;
      const title = heading[2];
      previousHeading = title;
      index += 1;
      if (level === 1) continue;
      const id = slugify(title);
      output.push(`<h${level} id="${id}">${inline(title)}<a class="anchor" href="#${id}" aria-label="Link to this section">#</a></h${level}>`);
      if (title === "4. How attachment and startup work") output.push(startupDiagram());
      if (title === "8. Expected analytical and simulated values") output.push(thresholdDiagram());
      if (title === "10. Ordered bench-test procedure") output.push(benchFlowDiagram());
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
      if (previousHeading === "Functional block diagram") {
        output.push(architectureDiagram());
      } else {
        output.push(`<pre><code class="language-${escapeHtml(language)}">${escapeHtml(code.join("\n"))}</code></pre>`);
      }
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
      output.push(`<div class="table-wrap"><table><thead><tr>${headers.map((cell) => `<th>${inline(cell)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${inline(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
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
      !/^(#{1,4})\s+/.test(lines[index]) &&
      !lines[index].startsWith("```") &&
      !/^\s*[-*]\s+/.test(lines[index]) &&
      !/^\s*\d+\.\s+/.test(lines[index]) &&
      !(lines[index].includes("|") && index + 1 < lines.length && isTableDivider(lines[index + 1]))
    ) {
      paragraph.push(lines[index].trim());
      index += 1;
    }
    const text = paragraph.join(" ");
    const callout = /^\*\*(Important review finding|Supply-margin review finding|Critical limits):\*\*/.test(text);
    output.push(callout ? `<aside class="callout critical"><p>${inline(text)}</p></aside>` : `<p>${inline(text)}</p>`);
  }
  return output.join("\n");
}

const headings = collectHeadings(source);
const toc = headings
  .filter((heading) => heading.level === 2)
  .map((heading) => `<li><a href="#${heading.id}">${inline(heading.title)}</a></li>`)
  .join("");
const content = renderMarkdown(source);
const generatedDate = new Date().toISOString().slice(0, 10);

const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>USB-C 5 V Breakout — Circuit Review and Bench-Test Guide</title>
  <style>
    :root { --ink:#20282e; --muted:#5f6870; --line:#cfd5d8; --paper:#fff; --wash:#f4f6f7; --signal:#246a73; --power:#b13b2e; --fault:#8b2445; --gold:#8b6b2e; }
    * { box-sizing:border-box; }
    html { scroll-behavior:smooth; background:#e8ecee; }
    body { margin:0; color:var(--ink); background:var(--paper); font:16px/1.56 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    .page { max-width:1120px; margin:24px auto; background:#fff; box-shadow:0 12px 44px rgba(24,34,40,.15); }
    .print-controls { position:sticky; top:0; z-index:10; display:flex; justify-content:flex-end; gap:10px; padding:10px 24px; background:rgba(32,40,46,.95); }
    .print-controls button, .print-controls a { border:1px solid rgba(255,255,255,.5); border-radius:8px; padding:8px 13px; color:#fff; background:transparent; font:600 13px/1.2 inherit; text-decoration:none; cursor:pointer; }
    .print-controls button { background:#fff; color:var(--ink); }
    .cover { min-height:88vh; padding:90px 8% 64px; display:flex; flex-direction:column; justify-content:space-between; background:linear-gradient(145deg,#f7faf9 0%,#fff 55%,#fbf3ef 100%); border-bottom:8px solid var(--power); }
    .eyebrow { color:var(--signal); font-size:14px; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
    h1 { max-width:830px; margin:18px 0 26px; font-family:Georgia,"Times New Roman",serif; font-size:clamp(44px,7vw,80px); line-height:1.02; letter-spacing:-.035em; color:#182126; }
    .deck { max-width:760px; font-size:21px; line-height:1.45; color:#49545b; }
    .cover-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin-top:50px; }
    .cover-card { padding:18px; border:1px solid var(--line); border-top:4px solid var(--signal); background:rgba(255,255,255,.78); }
    .cover-card strong { display:block; font-size:13px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); }
    .cover-card span { display:block; margin-top:6px; font:700 19px/1.25 Georgia,serif; }
    .doc-meta { display:flex; flex-wrap:wrap; justify-content:space-between; gap:12px; margin-top:48px; color:var(--muted); font-size:13px; }
    main { padding:54px 7.5% 90px; }
    .toc { margin:0 0 72px; padding:30px 36px; background:#f1f6f5; border-left:5px solid var(--signal); }
    .toc h2 { margin-top:0; border:0; padding:0; font-size:28px; }
    .toc ol { columns:2; column-gap:52px; margin:20px 0 0; padding-left:22px; }
    .toc li { break-inside:avoid; margin:0 0 9px; padding-left:4px; color:var(--signal); }
    .toc a { color:var(--ink); text-decoration:none; }
    h2 { margin:74px 0 24px; padding-top:16px; border-top:3px solid var(--ink); font:700 34px/1.15 Georgia,"Times New Roman",serif; letter-spacing:-.02em; }
    h3 { margin:42px 0 14px; color:#24333a; font:700 24px/1.25 Georgia,"Times New Roman",serif; }
    h4 { margin:28px 0 12px; font-size:18px; }
    .anchor { margin-left:8px; color:#a9b1b6; text-decoration:none; font:500 14px/1 sans-serif; opacity:0; }
    h2:hover .anchor, h3:hover .anchor { opacity:1; }
    p { margin:0 0 14px; }
    ul, ol { margin:10px 0 20px; padding-left:27px; }
    li { margin:6px 0; }
    strong { color:#172126; }
    a { color:#155f70; text-decoration-thickness:1px; text-underline-offset:2px; }
    code { padding:.1em .34em; border-radius:4px; background:#edf0f2; color:#6e2634; font:90%/1.3 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; }
    pre { margin:18px 0 24px; padding:18px 20px; overflow:auto; border:1px solid #d4dadd; border-left:5px solid var(--signal); background:#f5f7f8; white-space:pre-wrap; }
    pre code { padding:0; color:#243039; background:transparent; }
    .table-wrap { margin:20px 0 30px; overflow-x:auto; border:1px solid var(--line); }
    table { width:100%; border-collapse:collapse; font-size:13.5px; line-height:1.42; }
    th { padding:10px 11px; color:#fff; background:#28343a; text-align:left; vertical-align:bottom; }
    td { padding:9px 11px; border-top:1px solid #d8dde0; vertical-align:top; }
    tbody tr:nth-child(even) td { background:#f7f8f9; }
    td:first-child { font-weight:650; }
    .callout { margin:20px 0 28px; padding:16px 20px; border-radius:2px; }
    .callout p { margin:0; }
    .callout.critical { border:1px solid #d59a92; border-left:7px solid var(--power); background:#fff0ed; }
    .diagram { margin:28px 0 38px; padding:16px; border:1px solid var(--line); background:#fff; break-inside:avoid; }
    .diagram svg { display:block; width:100%; height:auto; }
    .diagram figcaption { margin:10px 18px 2px; color:var(--muted); font-size:13px; line-height:1.4; }
    .svg-h { fill:#20282e; font:700 17px/1.2 Inter,Arial,sans-serif; }
    .svg-s, .svg-pin, .svg-net { fill:#46545c; font:14px/1.2 Inter,Arial,sans-serif; }
    .svg-net { font-weight:700; }
    .svg-num { fill:#fff; font:800 14px/1 Inter,Arial,sans-serif; }
    .svg-step { fill:#20282e; font:800 22px/1 Inter,Arial,sans-serif; }
    .source-note { margin-top:70px; padding:20px; border:1px dashed #aeb7bc; color:var(--muted); font-size:13px; }
    @media (max-width:760px) { .page{margin:0;box-shadow:none}.cover{padding:64px 6% 48px}.cover-grid{grid-template-columns:1fr}.doc-meta{display:block}.doc-meta span{display:block;margin:6px 0}main{padding:40px 6% 70px}.toc ol{columns:1}.diagram{padding:4px}table{font-size:12px} }
    @page { size:A4 portrait; margin:14mm 13mm 16mm; }
    @media print {
      :root { --ink:#111; --muted:#444; }
      html, body { background:#fff; }
      body { font-size:9.5pt; line-height:1.42; print-color-adjust:exact; -webkit-print-color-adjust:exact; }
      .page { max-width:none; margin:0; box-shadow:none; }
      .print-controls { display:none !important; }
      .cover { min-height:0; height:252mm; padding:28mm 13mm 18mm; break-after:page; }
      h1 { font-size:39pt; }
      .deck { font-size:14pt; }
      .cover-grid { margin-top:25mm; }
      main { padding:0; }
      .toc { break-after:page; margin:0; padding:12mm 10mm; }
      .toc ol { columns:2; }
      h2 { margin:0 0 6mm; padding-top:5mm; font-size:22pt; break-before:page; }
      .toc h2 { break-before:auto; font-size:20pt; }
      h3 { margin:8mm 0 3mm; font-size:15pt; break-after:avoid-page; }
      p, li { orphans:3; widows:3; }
      ul, ol { margin:2mm 0 4mm; }
      a { color:#111; text-decoration:none; }
      .anchor { display:none; }
      .diagram { margin:5mm 0 7mm; padding:2mm; }
      .diagram.compact { max-height:92mm; }
      .diagram figcaption { font-size:8pt; }
      .table-wrap { overflow:visible; margin:4mm 0 6mm; }
      table { font-size:7.7pt; line-height:1.3; }
      thead { display:table-header-group; }
      tr, td, th { break-inside:avoid; }
      th, td { padding:1.6mm 1.8mm; }
      pre, .callout, figure { break-inside:avoid; }
      pre { font-size:7.7pt; }
      .source-note { margin-top:10mm; }
    }
  </style>
</head>
<body>
  <div class="page">
    <div class="print-controls"><a href="CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md">View Markdown source</a><button type="button" onclick="window.print()">Print / Save as PDF</button></div>
    <header class="cover">
      <div>
        <div class="eyebrow">AruviX Platform • Hardware Engineering</div>
        <h1>USB-C 5 V Breakout</h1>
        <p class="deck">Circuit review, component rationale, failure behavior, datasheet summary, and ordered bench-validation procedures.</p>
        <div class="cover-grid">
          <div class="cover-card"><strong>Input</strong><span>USB Type-C<br>5 V sink</span></div>
          <div class="cover-card"><strong>Protected path</strong><span>Up to 3 A<br>design target</span></div>
          <div class="cover-card"><strong>Release state</strong><span>Prototype<br>physical gates open</span></div>
        </div>
      </div>
      <div class="doc-meta"><span>Document generated ${generatedDate}</span><span>Source: CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md</span><span>Print format: A4 portrait</span></div>
    </header>
    <main>
      <nav class="toc" aria-label="Table of contents"><h2>Contents</h2><ol>${toc}</ol></nav>
      ${content}
      <div class="source-note"><strong>Document control:</strong> This HTML file is generated from the adjacent Markdown source by <code>generate_review_html.mjs</code>. Regenerate after technical edits so the printable edition remains synchronized.</div>
    </main>
  </div>
</body>
</html>
`;

fs.writeFileSync(outputPath, html, "utf8");
console.log(`Generated ${path.relative(process.cwd(), outputPath)} (${html.length.toLocaleString()} bytes)`);
