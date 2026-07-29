#!/usr/bin/env node

/** Generate self-contained print HTML from a board review Markdown file. */

import fs from "node:fs";
import path from "node:path";

const boardDir = path.resolve(process.argv[2] || "");
if (!process.argv[2] || !fs.existsSync(boardDir)) {
  throw new Error("Usage: node boards/generate_review_html.mjs <board-directory>");
}

const sourcePath = path.join(boardDir, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md");
const outputPath = path.join(boardDir, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.html");
const source = fs.readFileSync(sourcePath, "utf8");
const kind = path.basename(boardDir).includes("multi-rail") ? "multi" : "trigger";

function escapeHtml(value) {
  return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

function inline(text) {
  const tokens = [];
  let value = text.replace(/`([^`]+)`/g, (_, code) => {
    const token = `@@CODE${tokens.length}@@`;
    tokens.push(`<code>${escapeHtml(code)}</code>`);
    return token;
  });
  value = escapeHtml(value)
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" rel="noopener">$1</a>')
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>");
  tokens.forEach((token, index) => { value = value.replace(`@@CODE${index}@@`, token); });
  return value;
}

function baseSlug(text) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "section";
}

const slugCounts = new Map();
function slugify(text) {
  const base = baseSlug(text);
  const count = slugCounts.get(base) || 0;
  slugCounts.set(base, count + 1);
  return count ? `${base}-${count + 1}` : base;
}

function splitTableRow(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
}

function isDivider(line) {
  return /^\s*\|?\s*:?-{3,}/.test(line) && line.includes("|");
}

function triggerArchitecture() {
  return `<figure class="diagram"><svg viewBox="0 0 1100 450" role="img" aria-labelledby="arch-title"><title id="arch-title">PD trigger functional architecture</title><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#b23a2b"/></marker><marker id="sa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#216b75"/></marker></defs>
  <rect x="25" y="145" width="150" height="150" rx="18" class="usb"/><text x="100" y="190" text-anchor="middle" class="dh">J1 USB-C</text><text x="100" y="220" text-anchor="middle" class="ds">CC1 / CC2</text><text x="100" y="251" text-anchor="middle" class="ds">VBUS_RAW</text>
  <path d="M175 245H280" class="power" marker-end="url(#pa)"/><text x="225" y="225" text-anchor="middle" class="dn">raw VBUS</text>
  <rect x="285" y="175" width="175" height="140" rx="18" class="protect"/><text x="372" y="211" text-anchor="middle" class="dh">D1 + D2</text><text x="372" y="241" text-anchor="middle" class="ds">positive / negative</text><text x="372" y="267" text-anchor="middle" class="ds">transient clamps</text>
  <path d="M460 245H530" class="power" marker-end="url(#pa)"/><rect x="535" y="165" width="180" height="160" rx="18" class="switch"/><text x="625" y="205" text-anchor="middle" class="dh">Q1 P-MOSFET</text><text x="625" y="237" text-anchor="middle" class="ds">contract switch</text><text x="625" y="268" text-anchor="middle" class="ds">D3 VGS clamp</text><text x="625" y="296" text-anchor="middle" class="dn">PD_VBUS</text>
  <path d="M715 245H785" class="power" marker-end="url(#pa)"/><rect x="790" y="150" width="190" height="190" rx="18" class="fuse"/><text x="885" y="190" text-anchor="middle" class="dh">U2 eFuse</text><text x="885" y="221" text-anchor="middle" class="ds">slew • ILIM • timer</text><text x="885" y="249" text-anchor="middle" class="ds">OVLO • fault • RCB</text><text x="885" y="281" text-anchor="middle" class="ds">TPS259470A</text><text x="885" y="313" text-anchor="middle" class="dn">VOUT</text>
  <path d="M980 245H1040" class="power" marker-end="url(#pa)"/><text x="1060" y="239" text-anchor="middle" class="dh">J4</text><text x="1060" y="266" text-anchor="middle" class="ds">load</text>
  <path d="M100 145V78H335" class="signal" marker-end="url(#sa)"/><rect x="340" y="25" width="245" height="105" rx="18" class="control"/><text x="462" y="63" text-anchor="middle" class="dh">U1 HUSB238A</text><text x="462" y="93" text-anchor="middle" class="ds">negotiate fixed PDO • GATE</text>
  <rect x="655" y="25" width="250" height="105" rx="18" class="selector"/><text x="780" y="61" text-anchor="middle" class="dh">Two-pole selector</text><text x="780" y="90" text-anchor="middle" class="ds">VSET + EN_N interlock</text><path d="M655 78H585" class="signal" marker-end="url(#sa)"/><path d="M535 112L625 165" class="signal" marker-end="url(#sa)"/>
  <rect x="160" y="370" width="770" height="55" rx="14" class="note"/><text x="545" y="394" text-anchor="middle" class="ds">Q1 authorizes the negotiated contract; U2 independently protects the delivered power.</text><text x="545" y="416" text-anchor="middle" class="ds">Open VSET can mean highest voltage, therefore the EN_N interlock is safety-critical.</text></svg><figcaption>Power path and control ownership. The selector does not directly switch output voltage; it programs the PD request and disables negotiation between detents.</figcaption></figure>`;
}

function multiArchitecture() {
  const rails = [["U2", "1.1 V", 315], ["U3", "1.8 V", 500], ["U4", "3.3 V", 685], ["U5", "5.0 V", 870]];
  return `<figure class="diagram"><svg viewBox="0 0 1100 520" role="img" aria-labelledby="arch-title"><title id="arch-title">Multi-rail power architecture</title><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#a33c24"/></marker><marker id="sa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#296976"/></marker></defs>
  <rect x="25" y="125" width="150" height="160" rx="18" class="usb"/><text x="100" y="173" text-anchor="middle" class="dh">J1 USB-C</text><text x="100" y="204" text-anchor="middle" class="ds">CC1 / CC2</text><text x="100" y="238" text-anchor="middle" class="ds">VBUS_RAW</text>
  <path d="M175 225H285" class="power" marker-end="url(#pa)"/><rect x="290" y="125" width="250" height="185" rx="18" class="control"/><text x="415" y="165" text-anchor="middle" class="dh">U1 TPS25730AD</text><text x="415" y="198" text-anchor="middle" class="ds">exact 15 V / 3 A PD straps</text><text x="415" y="228" text-anchor="middle" class="ds">mismatch → sink path OFF</text><text x="415" y="258" text-anchor="middle" class="ds">integrated OVP • RCP • slew</text><text x="415" y="286" text-anchor="middle" class="dn">protected PD_15V</text>
  <rect x="60" y="350" width="245" height="105" rx="18" class="protect"/><text x="182" y="386" text-anchor="middle" class="dh">Input protection</text><text x="182" y="416" text-anchor="middle" class="ds">D1 TVS • D2 clamp</text><text x="182" y="442" text-anchor="middle" class="ds">C1 + CC filters</text><path d="M182 350V285" class="signal" marker-end="url(#sa)"/>
  <path d="M540 225H1010" class="power"/><text x="760" y="205" text-anchor="middle" class="dn">15 V distribution spine</text>
  ${rails.map(([u, v, x]) => `<path d="M${x + 75} 225V330" class="power" marker-end="url(#pa)"/><rect x="${x}" y="335" width="150" height="130" rx="17" class="switch"/><text x="${x + 75}" y="371" text-anchor="middle" class="dh">${u} TPSM63603</text><text x="${x + 75}" y="405" text-anchor="middle" class="ds">${v} / 3 A</text><text x="${x + 75}" y="435" text-anchor="middle" class="ds">EN • PG • COUT</text>`).join("")}
  <rect x="600" y="30" width="360" height="105" rx="18" class="selector"/><text x="780" y="68" text-anchor="middle" class="dh">Control / sequencing interface</text><text x="780" y="99" text-anchor="middle" class="ds">four EN + four open-drain PG</text><path d="M780 135V195" class="signal" marker-end="url(#sa)"/>
  <text x="550" y="500" text-anchor="middle" class="ds">All four channels default on together. Output sequencing and secondary OVP are downstream-system responsibilities.</text></svg><figcaption>The protected bus only rises after a valid 15 V/3 A contract. Four independent converters then share the same input-power and thermal budget.</figcaption></figure>`;
}

function startupDiagram() {
  const trigger = [["1", "Select", "valid detent"], ["2", "Attach", "CC detected"], ["3", "Negotiate", "fixed PDO"], ["4", "Q1 on", "contract path"], ["5", "eFuse ramp", "protect VOUT"], ["6", "Load", "verify contract"]];
  const multi = [["1", "Attach", "CC detected"], ["2", "Decode", "15 V / 3 A"], ["3", "Contract", "or mismatch"], ["4", "PD_15V", "protected ramp"], ["5", "Bucks start", "four EN high"], ["6", "PG / load", "verify rails"]];
  const stages = kind === "multi" ? multi : trigger;
  return `<figure class="diagram compact"><svg viewBox="0 0 1100 210" role="img"><title>Startup sequence</title><defs><marker id="st" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#59656b"/></marker></defs>${stages.map(([n,t,s], i) => { const x=18+i*181; return `<rect x="${x}" y="40" width="154" height="120" rx="16" class="${i<3?"control":"switch"}"/><circle cx="${x+25}" cy="66" r="16" class="badge"/><text x="${x+25}" y="72" text-anchor="middle" class="num">${n}</text><text x="${x+77}" y="108" text-anchor="middle" class="dh">${t}</text><text x="${x+77}" y="137" text-anchor="middle" class="ds">${s}</text>${i<5?`<path d="M${x+154} 100H${x+178}" class="flow" marker-end="url(#st)"/>`:""}`; }).join("")}</svg><figcaption>Normal startup order. A failed or ambiguous stage is a stop condition; do not infer downstream safety from an illuminated LED or a selector label.</figcaption></figure>`;
}

function benchDiagram() {
  const labels = kind === "multi" ? ["Inspect", "PD reject", "No-load rails", "EN / PG", "Rail sweeps", "Dynamics", "Combined load", "Thermal", "Fault / prebias", "Compliance"] : ["Inspect", "Harness", "5 V attach", "All PDOs", "Mismatch", "Load sweep", "Dynamics", "Overload", "Reverse", "Thermal / lab"];
  return `<figure class="diagram compact"><svg viewBox="0 0 1100 285" role="img"><title>Ordered bench validation</title><defs><marker id="bf" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#59656b"/></marker></defs>${labels.map((label,i)=>{const row=i<5?0:1; const col=i%5; const x=34+col*212; const y=35+row*135; return `<rect x="${x}" y="${y}" width="170" height="82" rx="15" class="${i<3?"control":i<8?"switch":"protect"}"/><text x="${x+20}" y="${y+30}" class="step">${String.fromCharCode(65+i)}</text><text x="${x+85}" y="${y+56}" text-anchor="middle" class="ds">${label}</text>${col<4?`<path d="M${x+170} ${y+41}H${x+205}" class="flow" marker-end="url(#bf)"/>`:""}`}).join("")}<path d="M1052 76V142H18V211H34" fill="none" class="flow dash" marker-end="url(#bf)"/></svg><figcaption>Stop at the first failed stage and preserve the evidence. Higher-current and destructive tests come only after low-risk stages pass.</figcaption></figure>`;
}

function renderMarkdown(markdown) {
  const lines = markdown.split(/\r?\n/);
  const out = [];
  let i = 0;
  let previousHeading = "";
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }
    const heading = /^(#{1,4})\s+(.+)$/.exec(line);
    if (heading) {
      const level = heading[1].length;
      const title = heading[2];
      previousHeading = title;
      i += 1;
      if (level === 1) continue;
      const id = slugify(title);
      out.push(`<h${level} id="${id}">${inline(title)}<a class="anchor" href="#${id}">#</a></h${level}>`);
      if (/^(3\. Power and control sequence|3\. Startup and power flow)$/.test(title)) out.push(startupDiagram());
      if (title === "9. Ordered bench-test procedure") out.push(benchDiagram());
      continue;
    }
    if (line.startsWith("```")) {
      const language = line.slice(3).trim();
      const code = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith("```")) code.push(lines[i++]);
      i += 1;
      out.push(previousHeading === "Functional block diagram" ? (kind === "multi" ? multiArchitecture() : triggerArchitecture()) : `<pre><code class="language-${escapeHtml(language)}">${escapeHtml(code.join("\n"))}</code></pre>`);
      continue;
    }
    if (line.includes("|") && i + 1 < lines.length && isDivider(lines[i + 1])) {
      const headers = splitTableRow(line); i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")) rows.push(splitTableRow(lines[i++]));
      out.push(`<div class="table-wrap"><table><thead><tr>${headers.map(c=>`<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${inline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
      continue;
    }
    const unordered = /^\s*[-*]\s+(.+)$/.exec(line);
    const ordered = /^\s*\d+\.\s+(.+)$/.exec(line);
    if (unordered || ordered) {
      const tag = ordered ? "ol" : "ul";
      const items = [];
      while (i < lines.length) {
        const match = tag === "ol" ? /^\s*\d+\.\s+(.+)$/.exec(lines[i]) : /^\s*[-*]\s+(.+)$/.exec(lines[i]);
        if (!match) break;
        items.push(match[1]); i += 1;
      }
      out.push(`<${tag}>${items.map(item=>`<li>${inline(item)}</li>`).join("")}</${tag}>`);
      continue;
    }
    const paragraph = [line.trim()]; i += 1;
    while (i < lines.length && lines[i].trim() && !/^(#{1,4})\s+/.test(lines[i]) && !lines[i].startsWith("```") && !/^\s*[-*]\s+/.test(lines[i]) && !/^\s*\d+\.\s+/.test(lines[i]) && !(lines[i].includes("|") && i + 1 < lines.length && isDivider(lines[i + 1]))) paragraph.push(lines[i++].trim());
    out.push(`<p>${inline(paragraph.join(" "))}</p>`);
  }
  return out.join("\n");
}

const title = /^#\s+(.+)$/m.exec(source)?.[1] || path.basename(boardDir);
const headings = source.split(/\r?\n/).flatMap(line => { const m=/^##\s+(.+)$/.exec(line); return m ? [m[1]] : []; });
const tocCounts = new Map();
const toc = headings.map(h => { const b=baseSlug(h); const c=tocCounts.get(b)||0; tocCounts.set(b,c+1); const id=c?`${b}-${c+1}`:b; return `<li><a href="#${id}">${inline(h)}</a></li>`; }).join("");
const subtitle = kind === "multi" ? "15 V PD input • four simultaneous 3 A rails • manual review and validation" : "Selectable 5–20 V PD sink • protected 3 A output • manual review and validation";
const body = renderMarkdown(source);

const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escapeHtml(title)}</title><style>
:root{--ink:#1d292e;--muted:#5c696f;--line:#bdc7cb;--paper:#fff;--soft:#f4f7f7;--accent:${kind === "multi" ? "#9b4629" : "#a13e31"};--teal:#216b75;--teal-soft:#e8f3f4;--warm:#fff2e8;--rose:#faece8;--gold:#86652c}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#e9edee;color:var(--ink);font-family:Inter,Segoe UI,Arial,sans-serif;line-height:1.55;font-size:15px}.page{max-width:1120px;margin:24px auto;background:var(--paper);box-shadow:0 8px 32px #24323825;padding:54px 64px}.cover{border-top:10px solid var(--accent);padding:62px 0 48px;border-bottom:1px solid var(--line);margin-bottom:40px}.eyebrow{text-transform:uppercase;letter-spacing:.16em;font-size:12px;font-weight:800;color:var(--accent)}h1{font-size:46px;line-height:1.08;margin:18px 0 20px;max-width:900px}.subtitle{font-size:20px;color:var(--muted);max-width:800px}.notice{margin-top:34px;padding:17px 20px;border-left:5px solid var(--accent);background:var(--rose);font-weight:650}.toc{columns:2;column-gap:42px;margin:20px 0 50px;padding:20px 28px;background:var(--soft);border:1px solid var(--line);border-radius:12px}.toc li{break-inside:avoid;margin:5px 0}.toc a,a{color:var(--teal);text-decoration:none}.toc a:hover,a:hover{text-decoration:underline}h2{font-size:29px;line-height:1.2;margin:58px 0 18px;padding-top:8px;border-top:3px solid var(--accent);break-after:avoid-page}h3{font-size:21px;margin:32px 0 12px;color:#243b43;break-after:avoid-page}h4{font-size:17px;margin:25px 0 10px}.anchor{font-size:.65em;margin-left:.4em;color:#aeb8bc}p{margin:10px 0 15px}li{margin:5px 0}code{font-family:SFMono-Regular,Consolas,monospace;background:#eef1f2;border-radius:4px;padding:.08em .32em;font-size:.91em}pre{white-space:pre-wrap;background:#152329;color:#f4f7f7;padding:20px;border-radius:10px;overflow:auto}pre code{background:none;padding:0}.table-wrap{overflow-x:auto;margin:17px 0 27px}table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.38}th{background:#263d45;color:#fff;text-align:left;padding:9px 10px;border:1px solid #52676e}td{vertical-align:top;padding:8px 10px;border:1px solid var(--line)}tbody tr:nth-child(even){background:#f6f8f8}strong{color:#162328}.diagram{margin:24px 0 34px;padding:16px;border:1px solid var(--line);border-radius:14px;background:#fcfdfd;break-inside:avoid-page}.diagram svg{width:100%;height:auto;display:block}.diagram figcaption{font-size:12px;color:var(--muted);padding:8px 12px 0;text-align:center}.usb,.control{fill:var(--teal-soft);stroke:var(--teal);stroke-width:3}.protect{fill:#f8edf0;stroke:#8d3850;stroke-width:3}.switch{fill:var(--warm);stroke:var(--accent);stroke-width:3}.fuse{fill:#fff0e9;stroke:var(--accent);stroke-width:3}.selector{fill:#f7f1df;stroke:var(--gold);stroke-width:3}.note{fill:#f1f3f4;stroke:#748086;stroke-width:2}.power{fill:none;stroke:var(--accent);stroke-width:7}.signal{fill:none;stroke:var(--teal);stroke-width:4}.flow{fill:none;stroke:#59656b;stroke-width:3}.dash{stroke-dasharray:8 6}.dh{font:700 18px Segoe UI,Arial,sans-serif;fill:#1d292e}.ds{font:15px Segoe UI,Arial,sans-serif;fill:#435158}.dn{font:700 14px SFMono-Regular,Consolas,monospace;fill:#39464b}.badge{fill:var(--accent)}.num{font:700 16px Segoe UI,Arial,sans-serif;fill:#fff}.step{font:800 20px Segoe UI,Arial,sans-serif;fill:var(--accent)}.footer{margin-top:60px;padding-top:18px;border-top:1px solid var(--line);font-size:12px;color:var(--muted)}
@page{size:A4;margin:14mm 12mm 16mm}@media print{body{background:#fff;font-size:10.3pt}.page{max-width:none;margin:0;padding:0;box-shadow:none}.cover{min-height:235mm;padding-top:35mm;break-after:page}.toc{columns:2}.anchor{display:none}a{color:inherit;text-decoration:none}a[href^="http"]::after{content:""}h2{font-size:20pt;margin-top:28px}h3{font-size:14pt}.table-wrap{overflow:visible}table{font-size:8.1pt}thead{display:table-header-group}tr,td,th{break-inside:avoid}.diagram{padding:8px;margin:12px 0 18px}.compact{max-height:95mm}.footer{break-before:avoid}}
</style></head><body><main class="page"><header class="cover"><div class="eyebrow">AruviX hardware engineering guide</div><h1>${escapeHtml(title)}</h1><p class="subtitle">${escapeHtml(subtitle)}</p><div class="notice">Prototype documentation — calculated and automated results are not substitutes for signed first-article measurements or certification.</div></header><nav aria-label="Contents"><h2>Contents</h2><ol class="toc">${toc}</ol></nav>${body}<footer class="footer">Self-contained printable edition generated from <code>CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md</code>. Verify the board revision, BOM, and latest manufacturer datasheets before use.</footer></main></body></html>`;

fs.writeFileSync(outputPath, html);
console.log(outputPath);
