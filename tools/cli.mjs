import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";

const ROOT = process.cwd();
const MAX_LINES = 350;
const IGNORE_DIRS = new Set([".git", ".venv", "venv", "node_modules", "__pycache__", "backups", ".agent-bridge", "storage"]);
const CODE_EXTS = new Set([".py", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".css"]);

function walk(dir, acc = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (IGNORE_DIRS.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, acc);
    else acc.push(full);
  }
  return acc;
}

function checkQuality() {
  const files = walk(ROOT).filter((f) => CODE_EXTS.has(path.extname(f)));
  const violations = [];
  for (const f of files) {
    const lines = fs.readFileSync(f, "utf8").split(/\r?\n/).length;
    if (lines > MAX_LINES) violations.push({ file: path.relative(ROOT, f), lines });
  }
  const es5Violations = [];
  for (const htmlName of ["jarvis_os_shell.html", "jarvis_tab3_os.html"]) {
    const shellPath = path.join(ROOT, htmlName);
    if (fs.existsSync(shellPath)) {
      const html = fs.readFileSync(shellPath, "utf8");
      const scriptMatch = html.match(/<script[^>]*>([\s\S]*?)<\/script>/gi) || [];
      const js = scriptMatch.join("\n");
      if (/\b(let|const)\s+/.test(js)) es5Violations.push(`let/const em ${htmlName}`);
      if (/=>/.test(js)) es5Violations.push(`arrow function (=>) em ${htmlName}`);
      if (/\bfetch\s*\(/.test(js)) es5Violations.push(`fetch() em ${htmlName}`);
    }
  }
  return { rule: "quality/max-lines", maxLines: MAX_LINES, totalScanned: files.length, violations, es5Violations };
}

function auditSecrets() {
  const patterns = [/AIzaSy[0-9A-Za-z_-]{20,}/, /sk-ant-[0-9A-Za-z_-]{20,}/, /sk-[0-9A-Za-z]{32,}/];
  // Usa git ls-files para escanear só arquivos rastreados/staged (respeita .gitignore)
  let files;
  try {
    const out = execSync("git ls-files --cached", { cwd: ROOT, encoding: "utf8" });
    files = out.split("\n").filter(Boolean).map((f) => path.join(ROOT, f));
  } catch {
    files = walk(ROOT);
  }
  files = files.filter((f) => !f.endsWith(".env") && !f.endsWith(".png") && !f.endsWith(".zip"));
  const hits = [];
  for (const f of files) {
    try {
      const text = fs.readFileSync(f, "utf8");
      for (const p of patterns) {
        if (p.test(text)) hits.push({ file: path.relative(ROOT, f), pattern: p.toString() });
      }
    } catch {}
  }
  return hits;
}

const cmd = process.argv[2] || "check";
if (cmd === "check") {
  const q = checkQuality();
  console.log(JSON.stringify(q, null, 2));
  process.exit(q.es5Violations.length > 0 ? 1 : 0);
} else if (cmd === "audit") {
  const hits = auditSecrets();
  console.log(JSON.stringify({ secretHits: hits }, null, 2));
  process.exit(hits.length > 0 ? 1 : 0);
} else if (cmd === "health") {
  const status = { root: ROOT, bridge8765: false, moneyia8899: false };
  try { execSync("curl -s -m 2 [http://127.0.0.1:8765/api/health](http://127.0.0.1:8765/api/health)", { stdio: "ignore" }); status.bridge8765 = true; } catch {}
  try { execSync("curl -s -m 2 [http://127.0.0.1:8899](http://127.0.0.1:8899)", { stdio: "ignore" }); status.moneyia8899 = true; } catch {}
  console.log(JSON.stringify(status, null, 2));
} else if (cmd === "mcp") {
  execSync("node tools/mcp-server.mjs", { stdio: "inherit" });
} else if (cmd === "auth-bridge") {
  execSync("powershell -ExecutionPolicy Bypass -File tools/auth-bridge.ps1", { stdio: "inherit" });
} else {
  console.log("Uso: node tools/cli.mjs [check|audit|health|mcp|auth-bridge]");
}