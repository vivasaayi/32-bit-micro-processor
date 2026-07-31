#!/usr/bin/env node
/**
 * Extract a single machine-readable catalog of every AruviX board from the
 * KiCad sources, so the website and the handbook are generated from the same
 * ground truth the fab packages are.
 *
 * Nothing here is hand-maintained content: component descriptions, datasheet
 * URLs, MPNs and manufacturers all already live in the schematics because the
 * board generators put them there. This just gathers them up.
 *
 *   node web/tools/extract_catalog.mjs        # writes web/data/catalog.json
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { parseSexpr, children, properties, value } from "./lib/sexpr.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const boardsRoot = path.join(repoRoot, "boards");
const outPath = path.join(repoRoot, "web", "data", "catalog.json");

/** The five module lines, plus the standalone power boards. */
const LINES = [
  {
    id: "sensor-modules",
    prefix: "axs",
    name: "Sensor modules",
    tagline: "Read the physical world — switches, light, motion, climate, distance.",
  },
  {
    id: "actuator-modules",
    prefix: "axa",
    name: "Actuator modules",
    tagline: "Drive the physical world — motors, servos, solenoids, robot power.",
  },
  {
    id: "io-modules",
    prefix: "axo",
    name: "I/O modules",
    tagline: "Displays, video, audio and storage — everything a standalone computer needs.",
  },
  {
    id: "comms-modules",
    prefix: "axc",
    name: "Comms modules",
    tagline: "Get the FPGA talking — Ethernet, Wi-Fi, LoRa, USB, RS-485.",
  },
  {
    id: "lab-modules",
    prefix: "axl",
    name: "Lab modules",
    tagline: "Instruments and adapters — logic analyser, scope, breakouts, expanders.",
  },
  {
    id: "power",
    prefix: "",
    name: "Power boards",
    tagline: "USB-C and battery input, rail generation and distribution.",
  },
];

/** Standalone (non-line) board directories that sit directly under boards/. */
const STANDALONE = [
  "usb-c-5v-breakout",
  "usb-c-pd-trigger",
  "usb-c-multi-rail-power",
  "battery-power-input",
  "robot-power-dist",
];

function readIfExists(file) {
  try {
    return fs.readFileSync(file, "utf8");
  } catch {
    return null;
  }
}

function firstFileMatching(dir, ext) {
  let entries;
  try {
    entries = fs.readdirSync(dir);
  } catch {
    return null;
  }
  const hit = entries.find((e) => e.endsWith(ext));
  return hit ? path.join(dir, hit) : null;
}

/**
 * Pull the human-facing framing out of a board README: title, the lead
 * paragraph, the declared teaching level, and the "What it teaches" section
 * when the board has one.
 */
function parseReadme(markdown) {
  if (!markdown) return { title: "", summary: "", level: "", teaches: "" };
  const lines = markdown.split("\n");

  let title = "";
  let cursor = 0;
  for (; cursor < lines.length; cursor++) {
    const m = /^#\s+(.*)$/.exec(lines[cursor]);
    if (m) {
      title = m[1].trim();
      cursor++;
      break;
    }
  }

  // Lead paragraph: the first non-empty block that is not a heading.
  const paragraph = [];
  for (; cursor < lines.length; cursor++) {
    const line = lines[cursor];
    if (!line.trim()) {
      if (paragraph.length) break;
      continue;
    }
    if (line.startsWith("#")) break;
    paragraph.push(line.trim());
  }
  const summary = paragraph.join(" ");

  const levelMatch = /level\s+\*\*(L\d)\*\*/i.exec(markdown);

  // "## What it teaches" body, which is the most useful blurb for a catalog.
  let teaches = "";
  const teachIdx = lines.findIndex((l) => /^##\s+What it teaches/i.test(l));
  if (teachIdx !== -1) {
    const body = [];
    for (let i = teachIdx + 1; i < lines.length; i++) {
      if (/^##\s/.test(lines[i])) break;
      body.push(lines[i]);
    }
    teaches = body.join("\n").trim();
  }

  return {
    title,
    summary,
    level: levelMatch ? levelMatch[1].toUpperCase() : "",
    teaches,
  };
}

/**
 * Component records from a schematic. KiCad stores placed components as
 * top-level `(symbol ...)` nodes; the `(lib_symbols ...)` block holds the
 * library definitions and must not be confused for instances, hence reading
 * only the root's direct children.
 */
function parseSchematic(schPath) {
  const text = readIfExists(schPath);
  if (!text) return { components: [], signals: [] };

  let root;
  try {
    root = parseSexpr(text);
  } catch (err) {
    console.warn(`  ! could not parse ${path.basename(schPath)}: ${err.message}`);
    return { components: [], signals: [] };
  }

  const components = [];
  for (const symbol of children(root, "symbol")) {
    const props = properties(symbol);
    const ref = props.Reference || "";
    // Power symbols and flags (#PWR, #FLG) are netlist scaffolding, not parts.
    if (!ref || ref.startsWith("#")) continue;

    components.push({
      ref,
      value: props.Value || "",
      footprint: props.Footprint || "",
      datasheet: props.Datasheet && props.Datasheet !== "~" ? props.Datasheet : "",
      description: props.Description || "",
      manufacturer: props.Manufacturer || "",
      mpn: props.MPN || "",
      libId: value(symbol, "lib_id"),
      inBom: value(symbol, "in_bom", "yes") !== "no",
      dnp: value(symbol, "dnp", "no") === "yes",
    });
  }

  components.sort((a, b) => a.ref.localeCompare(b.ref, "en", { numeric: true }));

  // Net labels give a readable signal list without a full netlist export.
  const signals = new Set();
  for (const tag of ["label", "global_label", "hierarchical_label"]) {
    for (const node of children(root, tag)) {
      if (typeof node[1] === "string") signals.add(node[1]);
    }
  }

  return { components, signals: [...signals].sort() };
}

/** Pipeline state, read from build artifacts rather than README claims. */
function readStatus(dir) {
  const pcb = firstFileMatching(dir, ".kicad_pcb");
  const hasLayout = Boolean(pcb) && fs.statSync(pcb).size > 5000;

  const ercReport = readIfExists(path.join(dir, "reports", "erc.rpt"));
  let ercErrors = null;
  if (ercReport) {
    const m = /Errors\s+(\d+)/.exec(ercReport);
    if (m) ercErrors = Number(m[1]);
  }

  const drcReport = readIfExists(path.join(dir, "reports", "drc.rpt"));
  let drcViolations = null;
  if (drcReport) {
    if (/Found 0 DRC violations/.test(drcReport)) drcViolations = 0;
    else {
      const m = /Found (\d+) DRC violations/.exec(drcReport);
      if (m) drcViolations = Number(m[1]);
    }
  }

  const fabDir = path.join(dir, "fab");
  let gerbers = 0;
  let zip = false;
  try {
    const files = fs.readdirSync(fabDir);
    gerbers = files.filter((f) => f.endsWith(".gbr")).length;
    zip = files.some((f) => f.endsWith("-gerbers.zip"));
  } catch {
    /* no fab package yet */
  }

  return {
    hasLayout,
    ercErrors,
    drcViolations,
    fabReady: zip && gerbers > 0,
    gerbers,
  };
}

function collectBoardDirs() {
  const found = [];
  for (const line of LINES) {
    if (line.id === "power") {
      for (const name of STANDALONE) {
        const dir = path.join(boardsRoot, name);
        if (fs.existsSync(dir)) found.push({ line, dir, id: name });
      }
      continue;
    }
    const lineDir = path.join(boardsRoot, line.id);
    let entries = [];
    try {
      entries = fs.readdirSync(lineDir, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      if (entry.name === "common") continue;
      const dir = path.join(lineDir, entry.name);
      if (!firstFileMatching(dir, ".kicad_sch")) continue;
      found.push({ line, dir, id: entry.name });
    }
  }
  found.sort((a, b) => a.id.localeCompare(b.id, "en", { numeric: true }));
  return found;
}

function main() {
  const boardDirs = collectBoardDirs();
  console.log(`Found ${boardDirs.length} board directories with schematics.`);

  const boards = [];
  for (const { line, dir, id } of boardDirs) {
    const relDir = path.relative(repoRoot, dir);
    const schPath = firstFileMatching(dir, ".kicad_sch");
    const { components, signals } = parseSchematic(schPath);
    const readme = readIfExists(path.join(dir, "README.md"));
    const meta = parseReadme(readme);
    const guidePath = path.join(dir, "CIRCUIT_REVIEW_AND_BENCH_TEST_GUIDE.md");

    boards.push({
      id,
      line: line.id,
      code: (id.match(/^ax[saocl]-\d+/i) || [""])[0].toUpperCase(),
      title: meta.title || id,
      summary: meta.summary,
      level: meta.level,
      teaches: meta.teaches,
      dir: relDir,
      hasReadme: Boolean(readme),
      hasGuide: fs.existsSync(guidePath),
      components,
      signals,
      status: readStatus(dir),
    });
  }

  // Master parts catalog: one entry per distinct physical part, so a reader can
  // ask "what is this chip and which boards use it?" rather than hunting BOMs.
  const partsByKey = new Map();
  for (const board of boards) {
    for (const comp of board.components) {
      const key = comp.mpn || `${comp.value}|${comp.footprint}`;
      if (!key.trim() || key === "|") continue;
      let part = partsByKey.get(key);
      if (!part) {
        part = {
          key,
          mpn: comp.mpn,
          manufacturer: comp.manufacturer,
          value: comp.value,
          footprint: comp.footprint,
          datasheet: comp.datasheet,
          description: comp.description,
          libId: comp.libId,
          usedOn: [],
          totalQty: 0,
        };
        partsByKey.set(key, part);
      }
      // Prefer the richest metadata seen across boards.
      if (!part.datasheet && comp.datasheet) part.datasheet = comp.datasheet;
      if (!part.description && comp.description) part.description = comp.description;
      if (!part.manufacturer && comp.manufacturer) part.manufacturer = comp.manufacturer;

      let usage = part.usedOn.find((u) => u.board === board.id);
      if (!usage) {
        usage = { board: board.id, line: board.line, refs: [] };
        part.usedOn.push(usage);
      }
      usage.refs.push(comp.ref);
      part.totalQty++;
    }
  }

  const parts = [...partsByKey.values()].sort((a, b) => {
    if (b.usedOn.length !== a.usedOn.length) return b.usedOn.length - a.usedOn.length;
    return (a.mpn || a.value).localeCompare(b.mpn || b.value);
  });

  const lines = LINES.map((line) => {
    const members = boards.filter((b) => b.line === line.id);
    return {
      ...line,
      count: members.length,
      fabReady: members.filter((b) => b.status.fabReady).length,
      laidOut: members.filter((b) => b.status.hasLayout).length,
    };
  }).filter((line) => line.count > 0);

  const catalog = {
    generated: new Date().toISOString(),
    totals: {
      boards: boards.length,
      modules: boards.filter((b) => b.line !== "power").length,
      laidOut: boards.filter((b) => b.status.hasLayout).length,
      fabReady: boards.filter((b) => b.status.fabReady).length,
      components: boards.reduce((n, b) => n + b.components.length, 0),
      distinctParts: parts.length,
      withDatasheet: parts.filter((p) => p.datasheet).length,
    },
    lines,
    boards,
    parts,
  };

  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, `${JSON.stringify(catalog, null, 2)}\n`);

  const t = catalog.totals;
  console.log(
    `Wrote ${path.relative(repoRoot, outPath)}\n` +
      `  ${t.boards} boards (${t.modules} modules) · ${t.laidOut} laid out · ${t.fabReady} fab-ready\n` +
      `  ${t.components} placed components · ${t.distinctParts} distinct parts · ` +
      `${t.withDatasheet} with datasheet links`,
  );
}

main();
