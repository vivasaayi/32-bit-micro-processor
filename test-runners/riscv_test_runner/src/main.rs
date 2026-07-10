// RISC-V Cross-Check Test Runner
//
// Runs self-checking assembly programs across a 2x2+ matrix of
//   assembler  ∈ { GNU (riscv64-elf-as), LLVM (llvm-mc), Aruvi (AruviAsm) }
//   core       ∈ { QEMU (qemu-system-riscv32 virt), Aruvi (Verilog core via iverilog) }
//
// Each program self-checks by printing "PASS" or "FAIL" over the UART at
// 0x10000000 (see temp/assert conventions). A cell passes iff the captured
// output contains "PASS". This proves the Aruvi core executes code produced by
// standard Linux tooling, and that AruviAsm output is consumable by a standard
// reference core (QEMU).

use clap::{Parser, Subcommand};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

#[derive(Parser)]
#[command(name = "riscv_test_runner")]
#[command(about = "RISC-V Cross-Check Test Runner")]
struct Cli {
    #[arg(short, long, default_value = "test_report.html")]
    output: String,
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// GNU/LLVM assembler on the QEMU reference core
    RiscvAssemblerOnRiscvCore { #[arg(num_args = 0..)] paths: Vec<String> },
    /// GNU/LLVM assembler on the Aruvi Verilog core
    RiscvAssemblerOnAruviCore { #[arg(num_args = 0..)] paths: Vec<String> },
    /// AruviAsm on the QEMU reference core
    AruviAssemblerOnRiscvCore { #[arg(num_args = 0..)] paths: Vec<String> },
    /// AruviAsm on the Aruvi Verilog core
    AruviAssemblerOnAruviCore { #[arg(num_args = 0..)] paths: Vec<String> },
    /// Full cross-check matrix (all available assembler x core cells)
    Matrix { #[arg(num_args = 0..)] paths: Vec<String> },
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Asm { Gnu, Llvm, Aruvi }
#[derive(Clone, Copy, PartialEq, Eq)]
enum Core { Qemu, Aruvi }

impl Asm {
    fn label(self) -> &'static str {
        match self { Asm::Gnu => "GNU", Asm::Llvm => "LLVM", Asm::Aruvi => "AruviAsm" }
    }
}
impl Core {
    fn label(self) -> &'static str {
        match self { Core::Qemu => "QEMU", Core::Aruvi => "Aruvi core" }
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Outcome { Pass, Fail, Skip }

struct CellResult {
    outcome: Outcome,
    log: String,
}

// ---- environment capability probing --------------------------------------

struct Env {
    root: PathBuf,
    have_gnu: bool,
    llvm_mc: Option<String>,
    aruvi_asm: Option<PathBuf>,
    have_qemu: bool,
    aruvi_sim: Option<PathBuf>, // compiled vvp, if iverilog build succeeded
}

fn tool_exists(name: &str) -> bool {
    Command::new(name).arg("--version")
        .stdout(Stdio::null()).stderr(Stdio::null())
        .status().map(|s| s.success()).unwrap_or(false)
}

fn find_llvm_mc() -> Option<String> {
    let candidates = [
        "llvm-mc",
        "/opt/homebrew/opt/llvm/bin/llvm-mc",
        "/usr/local/opt/llvm/bin/llvm-mc",
    ];
    for c in candidates {
        if Command::new(c).arg("--version")
            .stdout(Stdio::null()).stderr(Stdio::null())
            .status().map(|s| s.success()).unwrap_or(false) {
            return Some(c.to_string());
        }
    }
    None
}

fn find_project_root() -> PathBuf {
    let cwd = std::env::current_dir().expect("cwd");
    let mut dir = cwd.clone();
    loop {
        if dir.join("sample_programs").exists() && dir.join("Makefile").exists() {
            return dir;
        }
        if !dir.pop() { return cwd; }
    }
}

/// Compile the Aruvi Verilog core + testbench into a vvp once, cached in temp/.
fn build_aruvi_sim(root: &Path) -> Option<PathBuf> {
    let tmp = root.join("temp");
    let _ = fs::create_dir_all(&tmp);
    let vvp = tmp.join("aruvi_sim.vvp");

    let mut sources: Vec<PathBuf> = vec![
        root.join("AruviCore/testbench/tb_microprocessor_system.v"),
        root.join("AruviCore/microprocessor_system.v"),
    ];
    for sub in ["AruviCore/cpu", "AruviCore/memory", "AruviCore/io"] {
        if let Ok(entries) = fs::read_dir(root.join(sub)) {
            let mut vs: Vec<PathBuf> = entries.flatten().map(|e| e.path())
                .filter(|p| p.extension().and_then(|e| e.to_str()) == Some("v"))
                .collect();
            vs.sort();
            sources.extend(vs);
        }
    }

    let mut cmd = Command::new("iverilog");
    cmd.arg("-g2012").arg("-o").arg(&vvp)
        .arg("-s").arg("tb_microprocessor_system");
    for s in &sources { cmd.arg(s); }
    cmd.current_dir(root).stdout(Stdio::piped()).stderr(Stdio::piped());

    match cmd.output() {
        Ok(o) if o.status.success() => Some(vvp),
        Ok(o) => {
            eprintln!("iverilog build failed:\n{}", String::from_utf8_lossy(&o.stderr));
            None
        }
        Err(e) => { eprintln!("iverilog not available: {}", e); None }
    }
}

fn probe_env(root: PathBuf) -> Env {
    let aruvi_asm_path = root.join("AruviAsm/assembler");
    let aruvi_asm = if aruvi_asm_path.exists() { Some(aruvi_asm_path) } else { None };
    let have_qemu = tool_exists("qemu-system-riscv32");
    // The Aruvi sim is built lazily only if we know we'll need it.
    Env {
        have_gnu: tool_exists("riscv64-elf-as") && tool_exists("riscv64-elf-ld")
            && tool_exists("riscv64-elf-objcopy"),
        llvm_mc: find_llvm_mc(),
        aruvi_asm,
        have_qemu,
        aruvi_sim: None,
        root,
    }
}

// ---- helpers --------------------------------------------------------------

fn run(cmd: &mut Command) -> (bool, String) {
    match cmd.stdout(Stdio::piped()).stderr(Stdio::piped()).output() {
        Ok(o) => {
            let mut s = String::new();
            s += &String::from_utf8_lossy(&o.stdout);
            s += &String::from_utf8_lossy(&o.stderr);
            (o.status.success(), s)
        }
        Err(e) => (false, format!("spawn error: {}", e)),
    }
}

/// objcopy an ELF to a raw binary, then emit a $readmemh hex file (one
/// little-endian 32-bit word per line). Returns Err(log) on failure.
fn elf_to_hex(root: &Path, elf: &Path, bin: &Path, hex: &Path) -> Result<(), String> {
    let (ok, log) = run(Command::new("riscv64-elf-objcopy")
        .arg("-O").arg("binary").arg(elf).arg(bin).current_dir(root));
    if !ok { return Err(format!("objcopy failed:\n{}", log)); }

    let bytes = fs::read(bin).map_err(|e| format!("read bin: {}", e))?;
    let mut out = String::new();
    let mut i = 0;
    while i < bytes.len() {
        let mut word: u32 = 0;
        for b in 0..4 {
            let byte = if i + b < bytes.len() { bytes[i + b] as u32 } else { 0 };
            word |= byte << (8 * b);
        }
        out.push_str(&format!("{:08x}\n", word));
        i += 4;
    }
    fs::write(hex, out).map_err(|e| format!("write hex: {}", e))?;
    Ok(())
}

fn contains_pass(s: &str) -> bool { s.contains("PASS") }

// ---- the core execution of a single (assembler, core) cell ----------------

fn run_cell(env: &mut Env, asm: Asm, core: Core, asm_file: &Path) -> CellResult {
    let root = env.root.clone();
    let tmp = root.join("temp");
    let _ = fs::create_dir_all(&tmp);
    let obj = tmp.join("mrun.o");
    let elf = tmp.join("mrun.elf");
    let bin = tmp.join("mrun.bin");
    let hex = tmp.join("mrun.hex");
    let uart = tmp.join("mrun.uart");
    let mut log = String::new();

    // 1. Assemble (and, for GNU/LLVM, link) into a runnable artifact.
    //    `artifact` is either an ELF (Gnu/Llvm) or a raw hex/bin (Aruvi).
    match asm {
        Asm::Gnu => {
            if !env.have_gnu {
                return CellResult { outcome: Outcome::Skip,
                    log: "GNU riscv64-elf toolchain not installed".into() };
            }
            let (ok, l) = run(Command::new("riscv64-elf-as")
                .arg("-march=rv32im").arg("-mabi=ilp32")
                .arg(asm_file).arg("-o").arg(&obj).current_dir(&root));
            log += &l;
            if !ok { return CellResult { outcome: Outcome::Fail,
                log: format!("assemble failed:\n{}", log) }; }
            if let Err(e) = link(&root, core, &obj, &elf) {
                return CellResult { outcome: Outcome::Fail, log: format!("{}{}", log, e) };
            }
        }
        Asm::Llvm => {
            let mc = match &env.llvm_mc {
                Some(m) => m.clone(),
                None => return CellResult { outcome: Outcome::Skip,
                    log: "LLVM (llvm-mc) with RISC-V support not found. Install: brew install llvm".into() },
            };
            if !env.have_gnu {
                return CellResult { outcome: Outcome::Skip,
                    log: "LLVM path needs riscv64-elf-ld for linking".into() };
            }
            let (ok, l) = run(Command::new(&mc)
                .arg("-triple=riscv32").arg("-mattr=+m")
                .arg("-filetype=obj").arg(asm_file).arg("-o").arg(&obj).current_dir(&root));
            log += &l;
            if !ok { return CellResult { outcome: Outcome::Fail,
                log: format!("llvm-mc failed:\n{}", log) }; }
            if let Err(e) = link(&root, core, &obj, &elf) {
                return CellResult { outcome: Outcome::Fail, log: format!("{}{}", log, e) };
            }
        }
        Asm::Aruvi => {
            let aa = match &env.aruvi_asm {
                Some(p) => p.clone(),
                None => return CellResult { outcome: Outcome::Skip,
                    log: "AruviAsm not built (run: make -C AruviAsm)".into() },
            };
            // AruviAsm emits raw hex (for the Aruvi core) or raw binary (for QEMU).
            match core {
                Core::Aruvi => {
                    let (ok, l) = run(Command::new(&aa)
                        .arg(asm_file).arg("-o").arg(&hex).current_dir(&root));
                    log += &l;
                    if !ok { return CellResult { outcome: Outcome::Fail,
                        log: format!("AruviAsm failed:\n{}", log) }; }
                }
                Core::Qemu => {
                    let (ok, l) = run(Command::new(&aa)
                        .arg(asm_file).arg("-o").arg(&bin).arg("-b").current_dir(&root));
                    log += &l;
                    if !ok { return CellResult { outcome: Outcome::Fail,
                        log: format!("AruviAsm failed:\n{}", log) }; }
                }
            }
        }
    }

    // 2. Execute on the target core.
    match core {
        Core::Qemu => {
            if !env.have_qemu {
                return CellResult { outcome: Outcome::Skip,
                    log: "qemu-system-riscv32 not installed".into() };
            }
            let mut cmd = Command::new("gtimeout");
            cmd.arg("8").arg("qemu-system-riscv32")
                .arg("-nographic").arg("-machine").arg("virt").arg("-bios").arg("none");
            match asm {
                Asm::Aruvi => {
                    cmd.arg("-device")
                        .arg(format!("loader,file={},addr=0x80000000", bin.display()));
                }
                _ => { cmd.arg("-kernel").arg(&elf); }
            }
            cmd.current_dir(&root);
            let (_ok, out) = run(&mut cmd); // qemu is killed by gtimeout; ignore status
            log += &out;
            let outcome = if contains_pass(&out) { Outcome::Pass } else { Outcome::Fail };
            CellResult { outcome, log }
        }
        Core::Aruvi => {
            // For GNU/LLVM we still need to turn the ELF into a hex image.
            if asm != Asm::Aruvi {
                if let Err(e) = elf_to_hex(&root, &elf, &bin, &hex) {
                    return CellResult { outcome: Outcome::Fail, log: format!("{}{}", log, e) };
                }
            }
            if env.aruvi_sim.is_none() {
                env.aruvi_sim = build_aruvi_sim(&root);
            }
            let vvp = match &env.aruvi_sim {
                Some(v) => v.clone(),
                None => return CellResult { outcome: Outcome::Skip,
                    log: "Aruvi sim could not be built (iverilog missing or RTL error)".into() },
            };
            let _ = fs::remove_file(&uart);
            let (_ok, out) = run(Command::new("gtimeout").arg("30")
                .arg("vvp").arg(&vvp)
                .arg(format!("+hexfile={}", hex.display()))
                .arg(format!("+uartfile={}", uart.display()))
                .current_dir(&root));
            let uart_txt = fs::read_to_string(&uart).unwrap_or_default();
            log += &format!("[UART capture]: {:?}\n", uart_txt);
            log += &out;
            let outcome = if contains_pass(&uart_txt) { Outcome::Pass } else { Outcome::Fail };
            CellResult { outcome, log }
        }
    }
}

fn link(root: &Path, core: Core, obj: &Path, elf: &Path) -> Result<(), String> {
    let ld = match core {
        Core::Qemu => root.join("temp/link.ld"),
        Core::Aruvi => root.join("temp/link_aruvi.ld"),
    };
    let (ok, l) = run(Command::new("riscv64-elf-ld")
        .arg("-m").arg("elf32lriscv").arg("-T").arg(&ld)
        .arg(obj).arg("-o").arg(elf).current_dir(root));
    if ok { Ok(()) } else { Err(format!("link failed:\n{}", l)) }
}

// ---- file collection ------------------------------------------------------

fn collect_asm_files(path: &Path, out: &mut Vec<PathBuf>) {
    if path.is_file() {
        if path.extension().and_then(|e| e.to_str()) == Some("s") {
            out.push(path.to_path_buf());
        }
    } else if path.is_dir() {
        if let Ok(entries) = fs::read_dir(path) {
            let mut children: Vec<_> = entries.flatten().map(|e| e.path()).collect();
            children.sort();
            for child in children { collect_asm_files(&child, out); }
        }
    }
}

fn resolve_files(paths: &[String], root: &Path) -> Vec<PathBuf> {
    let roots: Vec<PathBuf> = if paths.is_empty() {
        vec![root.join("sample_programs")]
    } else {
        paths.iter().map(|p| {
            let pb = PathBuf::from(p);
            if pb.is_absolute() { pb } else { root.join(p) }
        }).collect()
    };
    let mut files = Vec::new();
    for r in roots { collect_asm_files(&r, &mut files); }
    files
}

// ---- reporting ------------------------------------------------------------

fn html_escape(s: &str) -> String {
    s.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
}

fn single_cell_report(rows: &[(String, CellResult)], title: &str) -> String {
    let total = rows.len();
    let passed = rows.iter().filter(|(_, r)| r.outcome == Outcome::Pass).count();
    let skipped = rows.iter().filter(|(_, r)| r.outcome == Outcome::Skip).count();
    let failed = total - passed - skipped;
    let mut html = format!(
        "<!DOCTYPE html><html><head><title>RISC-V Test Report</title><style>\
         body{{font-family:Arial,sans-serif;margin:20px}}\
         .summary{{background:#f0f0f0;padding:10px;border-radius:5px;margin-bottom:20px}}\
         .test{{border:1px solid #ccc;margin:8px 0;padding:10px;border-radius:5px}}\
         .passed{{background:#d4edda}} .failed{{background:#f8d7da}} .skip{{background:#e2e3e5}}\
         .log{{background:#f8f9fa;padding:8px;margin-top:8px;border-radius:3px;\
               white-space:pre-wrap;font-family:monospace;font-size:.82em}}\
         </style></head><body><h1>RISC-V Cross-Check</h1><h2>{}</h2>\
         <div class=\"summary\">Total: <b>{}</b> &nbsp; \
         <span style=\"color:green\">Passed: {}</span> &nbsp; \
         <span style=\"color:red\">Failed: {}</span> &nbsp; \
         <span style=\"color:gray\">Skipped: {}</span></div>\n",
        title, total, passed, failed, skipped);
    for (name, r) in rows {
        let (cls, st) = match r.outcome {
            Outcome::Pass => ("passed", "PASSED"),
            Outcome::Fail => ("failed", "FAILED"),
            Outcome::Skip => ("skip", "SKIPPED"),
        };
        html += &format!("<div class=\"test {}\"><b>{}</b> — {}<div class=\"log\">{}</div></div>\n",
            cls, html_escape(name), st, html_escape(&r.log));
    }
    html += "</body></html>\n";
    html
}

fn cell_html(o: Outcome) -> &'static str {
    match o {
        Outcome::Pass => "<td style=\"background:#28a745;color:#fff;text-align:center\">PASS</td>",
        Outcome::Fail => "<td style=\"background:#dc3545;color:#fff;text-align:center\">FAIL</td>",
        Outcome::Skip => "<td style=\"background:#adb5bd;color:#fff;text-align:center\">skip</td>",
    }
}

fn matrix_report(cells: &[(Asm, Core)], rows: &[(String, Vec<CellResult>)]) -> String {
    let mut html = String::from(
        "<!DOCTYPE html><html><head><title>RISC-V Cross-Check Matrix</title><style>\
         body{font-family:Arial,sans-serif;margin:20px}\
         table{border-collapse:collapse;width:100%}\
         th,td{border:1px solid #ccc;padding:6px 10px;font-size:.9em}\
         th{background:#f0f0f0} td.name{font-family:monospace;font-size:.82em}\
         details{margin:4px 0}\
         </style></head><body><h1>RISC-V Cross-Check Matrix</h1>\n");
    // per-column totals
    html += "<table><tr><th>Program</th>";
    for (a, c) in cells {
        html += &format!("<th>{}<br>→ {}</th>", a.label(), c.label());
    }
    html += "</tr>\n";
    for (name, results) in rows {
        html += &format!("<tr><td class=\"name\">{}</td>", html_escape(name));
        for r in results { html += cell_html(r.outcome); }
        html += "</tr>\n";
    }
    // totals row
    html += "<tr><th>PASS / total</th>";
    for (i, _) in cells.iter().enumerate() {
        let p = rows.iter().filter(|(_, rs)| rs[i].outcome == Outcome::Pass).count();
        let t = rows.iter().filter(|(_, rs)| rs[i].outcome != Outcome::Skip).count();
        html += &format!("<th>{}/{}</th>", p, t);
    }
    html += "</tr></table>\n";
    // failure details
    html += "<h2>Failure details</h2>\n";
    for (name, results) in rows {
        for (i, r) in results.iter().enumerate() {
            if r.outcome == Outcome::Fail {
                let (a, c) = cells[i];
                html += &format!(
                    "<details><summary>{} — {} → {}</summary><pre style=\"white-space:pre-wrap;\
                     font-size:.8em;background:#f8f9fa;padding:8px\">{}</pre></details>\n",
                    html_escape(name), a.label(), c.label(), html_escape(&r.log));
            }
        }
    }
    html += "</body></html>\n";
    html
}

// ---- entry points ---------------------------------------------------------

fn run_single(env: &mut Env, asm_choices: &[Asm], core: Core, files: &[PathBuf], title: &str, report: &Path) {
    // For a "riscv assembler" column, prefer GNU, fall back to LLVM per file.
    let mut rows: Vec<(String, CellResult)> = Vec::new();
    for f in files {
        let label = f.strip_prefix(&env.root).unwrap_or(f).display().to_string();
        // choose first available assembler
        let mut res = None;
        for &a in asm_choices {
            let r = run_cell(env, a, core, f);
            if r.outcome != Outcome::Skip { res = Some(r); break; }
            res = Some(r); // keep last skip as fallback
        }
        let r = res.unwrap();
        println!("  {:6} {}", match r.outcome { Outcome::Pass => "PASS", Outcome::Fail => "FAIL", Outcome::Skip => "skip" }, label);
        rows.push((label, r));
    }
    let p = rows.iter().filter(|(_, r)| r.outcome == Outcome::Pass).count();
    println!("\nResults: {}/{} passed", p, rows.len());
    fs::write(report, single_cell_report(&rows, title)).expect("write report");
    println!("Report: {}", report.display());
}

fn run_matrix(env: &mut Env, files: &[PathBuf], report: &Path) {
    let cells: Vec<(Asm, Core)> = vec![
        (Asm::Gnu, Core::Qemu),
        (Asm::Gnu, Core::Aruvi),
        (Asm::Llvm, Core::Qemu),
        (Asm::Llvm, Core::Aruvi),
        (Asm::Aruvi, Core::Qemu),
        (Asm::Aruvi, Core::Aruvi),
    ];
    println!("Capabilities: GNU={} LLVM={} AruviAsm={} QEMU={}",
        env.have_gnu, env.llvm_mc.is_some(), env.aruvi_asm.is_some(), env.have_qemu);
    let mut rows: Vec<(String, Vec<CellResult>)> = Vec::new();
    for f in files {
        let label = f.strip_prefix(&env.root).unwrap_or(f).display().to_string();
        print!("  {} ", label);
        let mut results = Vec::new();
        for &(a, c) in &cells {
            let r = run_cell(env, a, c, f);
            print!("{}", match r.outcome { Outcome::Pass => "P", Outcome::Fail => "F", Outcome::Skip => "-" });
            results.push(r);
        }
        println!();
        rows.push((label, results));
    }
    for (i, (a, c)) in cells.iter().enumerate() {
        let p = rows.iter().filter(|(_, rs)| rs[i].outcome == Outcome::Pass).count();
        let t = rows.iter().filter(|(_, rs)| rs[i].outcome != Outcome::Skip).count();
        println!("  {} -> {}: {}/{}", a.label(), c.label(), p, t);
    }
    fs::write(report, matrix_report(&cells, &rows)).expect("write report");
    println!("Report: {}", report.display());
}

fn main() {
    let cli = Cli::parse();
    let root = find_project_root();
    println!("Project root: {}", root.display());
    let report = root.join(&cli.output);
    let mut env = probe_env(root.clone());

    match cli.command {
        Commands::RiscvAssemblerOnRiscvCore { paths } => {
            let files = resolve_files(&paths, &root);
            println!("Found {} assembly file(s)", files.len());
            run_single(&mut env, &[Asm::Gnu, Asm::Llvm], Core::Qemu, &files,
                "RISC-V Assembler on RISC-V (QEMU) Core", &report);
        }
        Commands::RiscvAssemblerOnAruviCore { paths } => {
            let files = resolve_files(&paths, &root);
            println!("Found {} assembly file(s)", files.len());
            run_single(&mut env, &[Asm::Gnu, Asm::Llvm], Core::Aruvi, &files,
                "RISC-V Assembler on Aruvi Core", &report);
        }
        Commands::AruviAssemblerOnRiscvCore { paths } => {
            let files = resolve_files(&paths, &root);
            println!("Found {} assembly file(s)", files.len());
            run_single(&mut env, &[Asm::Aruvi], Core::Qemu, &files,
                "AruviAsm on RISC-V (QEMU) Core", &report);
        }
        Commands::AruviAssemblerOnAruviCore { paths } => {
            let files = resolve_files(&paths, &root);
            println!("Found {} assembly file(s)", files.len());
            run_single(&mut env, &[Asm::Aruvi], Core::Aruvi, &files,
                "AruviAsm on Aruvi Core", &report);
        }
        Commands::Matrix { paths } => {
            let files = resolve_files(&paths, &root);
            println!("Found {} assembly file(s)", files.len());
            run_matrix(&mut env, &files, &report);
        }
    }
}
