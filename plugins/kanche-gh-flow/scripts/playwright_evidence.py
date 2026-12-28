#!/usr/bin/env python3
"""Zero-dependency stdlib runner & evidence scrubber for secured headless Playwright verification."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOCALHOST_HOSTS = {"localhost", "127.0.0.1", "::1"}
MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
REDACTED = "***REDACTED***"
SENSITIVE_KEY_RE = re.compile(
    r"(?:password|passwd|secret|token|cookie|authorization|api[_-]?key|session|credential|auth)",
    re.IGNORECASE,
)

TEXT_REDACTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), REDACTED),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}"), f"Bearer {REDACTED}"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), REDACTED),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), REDACTED),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), REDACTED),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), REDACTED),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), REDACTED),
    (re.compile(r"(?im)\b(Set-Cookie|Cookie)\s*:\s*[^\r\n]+"), rf"\1: {REDACTED}"),
    (
        re.compile(
            r"(?i)\b(password|passwd|secret|token|api[_-]?key|apikey|access_token|refresh_token|session_id|session)\s*([=:])\s*['\"]?([^\s&,'\";}]+)['\"]?"
        ),
        rf"\1\2{REDACTED}",
    ),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_testing_dir_gitignored(workspace: Path | str, evidence_dir: str = ".docs/testing") -> bool:
    """Return True only when evidence_dir is confirmed ignored by git or .gitignore (fail-closed)."""
    ws = Path(workspace).resolve()
    rel = evidence_dir.strip().rstrip("/")
    if not rel or rel.startswith("/") or ".." in Path(rel).parts:
        return False

    try:
        proc = subprocess.run(
            ["git", "-C", str(ws), "check-ignore", "-q", f"{rel}/"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            return True
        if proc.returncode == 1:
            return False
    except (subprocess.SubprocessError, OSError):
        pass

    gitignore = ws / ".gitignore"
    if not gitignore.is_file():
        return False
    try:
        for raw_line in gitignore.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("!"):
                continue
            norm = line.lstrip("/").rstrip("/")
            if norm == rel or norm == Path(rel).parts[0]:
                return True
    except OSError:
        return False
    return False


def is_localhost_host(host: str | None) -> bool:
    if not host:
        return False
    return host.strip().lower().strip("[]") in LOCALHOST_HOSTS


def _host_allowed(host: str, allow_hosts: list[str]) -> bool:
    norm_host = host.strip().lower().strip("[]")
    for raw in allow_hosts:
        entry = str(raw or "").strip().lower().strip("[]")
        if not entry:
            continue
        if entry.startswith("."):
            if norm_host.endswith(entry) or norm_host == entry[1:]:
                return True
        elif norm_host == entry:
            return True
    return False


def validate_request_policy(
    url: str,
    method: str,
    allow_hosts: list[str] | None = None,
    block_remote_mutations: bool = True,
) -> tuple[bool, str]:
    """Enforce http/https scheme, host allowlist, and non-localhost mutation blocking."""
    parsed = urlparse(str(url or "").strip())
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return False, f"Blocked disallowed URL scheme '{scheme or 'none'}'"

    host = parsed.hostname or ""
    if not host:
        return False, "Blocked URL without hostname"

    effective_allow = allow_hosts if allow_hosts is not None else sorted(LOCALHOST_HOSTS)
    if not _host_allowed(host, effective_allow):
        return False, f"Blocked non-allowlisted host '{host}'"

    norm_method = str(method or "GET").upper()
    if block_remote_mutations and norm_method in MUTATING_METHODS and not is_localhost_host(host):
        return False, f"Blocked remote mutating method '{norm_method}' on '{host}'"

    return True, "allowed"


def scrub_text(text: str) -> str:
    """Redact common tokens, cookies, credentials, and local $HOME paths."""
    out = str(text)
    home = str(Path.home())
    if home and home != "/":
        out = out.replace(home, "~")
    for pat, repl in TEXT_REDACTION_PATTERNS:
        out = pat.sub(repl, out)
    return out


def scrub_obj(obj: Any) -> Any:
    """Recursively scrub strings and sensitive dictionary keys."""
    if isinstance(obj, str):
        return scrub_text(obj)
    if isinstance(obj, list):
        return [scrub_obj(item) for item in obj]
    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            key_str = str(k)
            if SENSITIVE_KEY_RE.search(key_str) and not isinstance(v, (bool, int, float)):
                if isinstance(v, dict):
                    cleaned[key_str] = {str(sk): REDACTED for sk in v.keys()}
                elif isinstance(v, list):
                    cleaned[key_str] = [
                        {
                            **{
                                str(sk): (REDACTED if SENSITIVE_KEY_RE.search(str(sk)) or str(sk).lower() == "value" else scrub_obj(sv))
                                for sk, sv in entry.items()
                            }
                        }
                        if isinstance(entry, dict)
                        else REDACTED
                        for entry in v
                    ]
                else:
                    cleaned[key_str] = REDACTED
            else:
                cleaned[key_str] = scrub_obj(v)
        return cleaned
    return obj


def save_masked_auth_state(
    raw_state: dict[str, Any],
    target_path: Path | str,
    workspace: Path | str,
    evidence_dir: str = ".docs/testing",
) -> dict[str, Any]:
    """Persist Playwright storageState locally (0600, gitignore-gated) and return a masked manifest."""
    if not is_testing_dir_gitignored(workspace, evidence_dir):
        raise PermissionError(
            f"Refusing to save auth storageState: '{evidence_dir}' is not gitignored in {workspace}"
        )

    out_path = Path(target_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(raw_state, indent=2) + "\n"
    out_path.write_text(payload, encoding="utf-8")
    os.chmod(out_path, 0o600)

    cookies_raw = raw_state.get("cookies") if isinstance(raw_state.get("cookies"), list) else []
    origins_raw = raw_state.get("origins") if isinstance(raw_state.get("origins"), list) else []

    masked_cookies = [
        {
            "name": str(c.get("name") or ""),
            "domain": str(c.get("domain") or ""),
            "path": str(c.get("path") or "/"),
            "httpOnly": bool(c.get("httpOnly")),
            "secure": bool(c.get("secure")),
            "sameSite": str(c.get("sameSite") or ""),
            "value": REDACTED,
        }
        for c in cookies_raw
        if isinstance(c, dict)
    ]

    masked_origins = []
    for org in origins_raw:
        if not isinstance(org, dict):
            continue
        ls_items = org.get("localStorage") if isinstance(org.get("localStorage"), list) else []
        masked_origins.append(
            {
                "origin": str(org.get("origin") or ""),
                "localStorage": [
                    {"name": str(item.get("name") or ""), "value": REDACTED}
                    for item in ls_items
                    if isinstance(item, dict)
                ],
            }
        )

    return {
        "saved_locally": True,
        "mode": "0600",
        "cookies_count": len(masked_cookies),
        "origins_count": len(masked_origins),
        "cookies": masked_cookies,
        "origins": masked_origins,
    }


def generate_secured_playwright_runner(
    spec_cfg: dict[str, Any],
    out_dir: Path | str,
    workspace: Path | str,
) -> Path:
    """Write a secured headless Node ESM Playwright runner enforcing allowlist & mutation guards."""
    if spec_cfg.get("headless", True) is not True:
        raise ValueError("Refusing non-headless configuration: headless MUST be true.")

    evidence_dir = str(spec_cfg.get("evidence_dir") or ".docs/testing")
    if not is_testing_dir_gitignored(workspace, evidence_dir):
        raise PermissionError(
            f"Refusing to initialize evidence runner: '{evidence_dir}' is not gitignored."
        )

    dest = Path(out_dir)
    (dest / "screenshots").mkdir(parents=True, exist_ok=True)
    (dest / "traces").mkdir(parents=True, exist_ok=True)
    (dest / "auth").mkdir(parents=True, exist_ok=True)

    cfg = {
        "baseUrl": str(spec_cfg.get("base_url") or "http://127.0.0.1:3000"),
        "allowHosts": list(spec_cfg.get("allow_hosts") or sorted(LOCALHOST_HOSTS)),
        "blockRemoteMutations": bool(spec_cfg.get("block_remote_mutations", True)),
        "timeoutMs": int(spec_cfg.get("timeout_ms") or 30000),
        "failOnConsoleError": bool(spec_cfg.get("fail_on_console_error", True)),
        "captureScreenshots": str(spec_cfg.get("capture_screenshots") or "always"),
        "captureTrace": str(spec_cfg.get("capture_trace") or "retain-on-failure"),
        "storageStatePath": str(spec_cfg.get("storage_state_path") or ""),
        "cases": list(spec_cfg.get("cases") or [{"id": "smoke", "path": "/", "assertText": ""}]),
    }

    runner_js = f"""// Auto-generated secured headless Playwright runner (kanche-gh-flow)
import fs from "node:fs";
import path from "node:path";
import {{ fileURLToPath }} from "node:url";
import {{ chromium }} from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CONFIG = {json.dumps(cfg, indent=2)};
const LOCALHOST = new Set(["localhost", "127.0.0.1", "::1"]);
const MUTATING = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function hostAllowed(host) {{
  const h = (host || "").toLowerCase().replace(/^\\[|\\]$/g, "");
  return CONFIG.allowHosts.some((raw) => {{
    const entry = String(raw || "").toLowerCase().replace(/^\\[|\\]$/g, "");
    if (!entry) return false;
    if (entry.startsWith(".")) return h.endsWith(entry) || h === entry.slice(1);
    return h === entry;
  }});
}}

async function run() {{
  const browser = await chromium.launch({{ headless: true }});
  const results = [];
  try {{
    for (const tc of CONFIG.cases) {{
      const started = Date.now();
      const ctxOpts = {{ ignoreHTTPSErrors: false }};
      if (CONFIG.storageStatePath && fs.existsSync(CONFIG.storageStatePath)) {{
        ctxOpts.storageState = CONFIG.storageStatePath;
      }}
      const context = await browser.newContext(ctxOpts);
      context.setDefaultTimeout(CONFIG.timeoutMs);
      const blockedRequests = [];
      const consoleErrors = [];
      const pageErrors = [];

      await context.route("**/*", async (route) => {{
        const req = route.request();
        let parsed;
        try {{
          parsed = new URL(req.url());
        }} catch {{
          blockedRequests.push({{ url: req.url(), method: req.method(), reason: "invalid-url" }});
          return route.abort("blockedbyclient");
        }}
        if (!["http:", "https:"].includes(parsed.protocol)) {{
          blockedRequests.push({{ url: req.url(), method: req.method(), reason: "scheme" }});
          return route.abort("blockedbyclient");
        }}
        if (!hostAllowed(parsed.hostname)) {{
          blockedRequests.push({{ url: req.url(), method: req.method(), reason: "host-not-allowlisted" }});
          return route.abort("blockedbyclient");
        }}
        const isLocal = LOCALHOST.has(parsed.hostname.toLowerCase().replace(/^\\[|\\]$/g, ""));
        if (CONFIG.blockRemoteMutations && MUTATING.has(req.method().toUpperCase()) && !isLocal) {{
          blockedRequests.push({{ url: req.url(), method: req.method(), reason: "remote-mutation-blocked" }});
          return route.abort("blockedbyclient");
        }}
        return route.continue();
      }});

      const page = await context.newPage();
      page.on("console", (msg) => {{
        if (msg.type() === "error") consoleErrors.push(msg.text());
      }});
      page.on("pageerror", (err) => pageErrors.push(String(err)));

      const traceActive = CONFIG.captureTrace === "always" || CONFIG.captureTrace === "retain-on-failure";
      if (traceActive) await context.tracing.start({{ screenshots: true, snapshots: true }});

      let status = "PASS";
      let error = null;
      let screenshotRel = null;
      let traceRel = null;
      try {{
        const target = new URL(tc.path || "/", CONFIG.baseUrl).toString();
        await page.goto(target, {{ waitUntil: "networkidle", timeout: CONFIG.timeoutMs }});
        if (tc.assertText) {{
          await page.getByText(tc.assertText).first().waitFor({{ timeout: CONFIG.timeoutMs }});
        }}
        if (CONFIG.failOnConsoleError && (consoleErrors.length > 0 || pageErrors.length > 0)) {{
          throw new Error(`Console/page errors detected: console=${{consoleErrors.length}}, page=${{pageErrors.length}}`);
        }}
      }} catch (err) {{
        status = "FAIL";
        error = String(err);
      }} finally {{
        if (CONFIG.captureScreenshots === "always" || (CONFIG.captureScreenshots === "only-on-failure" && status === "FAIL")) {{
          const sName = `${{String(tc.id || "case").replace(/[^a-zA-Z0-9_-]/g, "_")}}.png`;
          await page.screenshot({{ path: path.join(__dirname, "screenshots", sName), fullPage: true }}).catch(() => {{}});
          screenshotRel = `screenshots/${{sName}}`;
        }}
        if (traceActive && (CONFIG.captureTrace === "always" || status === "FAIL")) {{
          const tName = `${{String(tc.id || "case").replace(/[^a-zA-Z0-9_-]/g, "_")}}.zip`;
          await context.tracing.stop({{ path: path.join(__dirname, "traces", tName) }}).catch(() => {{}});
          traceRel = `traces/${{tName}}`;
        }} else if (traceActive) {{
          await context.tracing.stop().catch(() => {{}});
        }}
        await context.close();
      }}

      results.push({{
        id: tc.id || "case",
        path: tc.path || "/",
        status,
        durationMs: Date.now() - started,
        error,
        consoleErrors,
        pageErrors,
        blockedRequests,
        screenshot: screenshotRel,
        trace: traceRel,
      }});
    }}
  }} finally {{
    await browser.close();
  }}

  const report = {{ headless: true, generatedAt: new Date().toISOString(), baseUrl: CONFIG.baseUrl, results }};
  fs.writeFileSync(path.join(__dirname, "raw-report.json"), JSON.stringify(report, null, 2));
  const failed = results.some((r) => r.status !== "PASS");
  process.exitCode = failed ? 1 : 0;
}}

run().catch((err) => {{
  console.error(err);
  process.exit(2);
}});
"""
    runner_path = dest / "run_playwright.mjs"
    runner_path.write_text(runner_js, encoding="utf-8")
    return runner_path


def finalize_evidence_report(
    raw_report: dict[str, Any],
    out_dir: Path | str,
    issue_num: int | str,
    auth_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Scrub raw Playwright report and write report.json + GitHub-ready summary.md."""
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)

    scrubbed = scrub_obj(raw_report)
    results = scrubbed.get("results") if isinstance(scrubbed.get("results"), list) else []
    passed = sum(1 for r in results if isinstance(r, dict) and r.get("status") == "PASS")
    failed = sum(1 for r in results if isinstance(r, dict) and r.get("status") != "PASS")
    console_err_total = sum(len(r.get("consoleErrors") or []) for r in results if isinstance(r, dict))
    page_err_total = sum(len(r.get("pageErrors") or []) for r in results if isinstance(r, dict))
    blocked_total = sum(len(r.get("blockedRequests") or []) for r in results if isinstance(r, dict))

    final_report: dict[str, Any] = {
        "issue": str(issue_num),
        "headless": bool(scrubbed.get("headless", True)),
        "generatedAt": scrubbed.get("generatedAt") or _utc_now(),
        "totals": {
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "consoleErrors": console_err_total,
            "pageErrors": page_err_total,
            "blockedRequests": blocked_total,
        },
        "authState": auth_manifest,
        "results": results,
    }

    (dest / "report.json").write_text(json.dumps(final_report, indent=2) + "\n", encoding="utf-8")

    verdict = "GO" if failed == 0 and console_err_total == 0 and page_err_total == 0 else "NO-GO"
    rows = [
        "| Case | Status | Duration | Console/Page Errs | Blocked | Local Artifact |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        if not isinstance(r, dict):
            continue
        errs = f"{len(r.get('consoleErrors') or [])}/{len(r.get('pageErrors') or [])}"
        art = r.get("screenshot") or r.get("trace") or "-"
        if art != "-":
            art = f"`.docs/testing/issue-{issue_num}/{art}`"
        rows.append(
            f"| `{r.get('id', 'case')}` | **{r.get('status', 'UNKNOWN')}** | {r.get('durationMs', 0)}ms | {errs} | {len(r.get('blockedRequests') or [])} | {art} |"
        )

    auth_line = (
        f"- **Login Auth State:** Saved locally (`0600`, gitignored) — {auth_manifest.get('cookies_count', 0)} cookies, {auth_manifest.get('origins_count', 0)} origins (values masked `{REDACTED}`)."
        if auth_manifest
        else "- **Login Auth State:** None (ephemeral unauthenticated context)."
    )

    summary_md = "\n".join(
        [
            "<!-- gew:qa:start -->",
            f"## Playwright Verification Evidence — Issue #{issue_num}",
            f"- **Verdict:** `{verdict}` | **Mode:** `headless: true` | **Cases:** `{passed}/{len(results)}` passed",
            f"- **Errors:** console=`{console_err_total}`, page=`{page_err_total}` | **Blocked outbound:** `{blocked_total}`",
            auth_line,
            f"- **Local Evidence (gitignored):** `.docs/testing/issue-{issue_num}/report.json`",
            "",
            *rows,
            "<!-- gew:qa:end -->",
            "",
        ]
    )
    (dest / "summary.md").write_text(summary_md, encoding="utf-8")
    return final_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Secured headless Playwright evidence helper")
    sub = parser.add_subparsers(dest="action", required=True)

    p_ig = sub.add_parser("check-gitignore", help="Verify evidence directory is gitignored")
    p_ig.add_argument("--workspace", default=".")
    p_ig.add_argument("--dir", default=".docs/testing")

    p_url = sub.add_parser("check-url", help="Validate URL/method against allowlist policy")
    p_url.add_argument("--url", required=True)
    p_url.add_argument("--method", default="GET")
    p_url.add_argument("--allow-host", action="append", dest="allow_hosts", default=None)
    p_url.add_argument("--allow-remote-mutations", action="store_true")

    p_init = sub.add_parser("init-run", help="Generate secured headless run_playwright.mjs")
    p_init.add_argument("--workspace", default=".")
    p_init.add_argument("--out-dir", required=True)
    p_init.add_argument("--config-json", required=True)

    p_mask = sub.add_parser("mask-auth", help="Save storageState (0600, gitignore-gated) and print masked manifest")
    p_mask.add_argument("--workspace", default=".")
    p_mask.add_argument("--input", required=True)
    p_mask.add_argument("--output", required=True)
    p_mask.add_argument("--evidence-dir", default=".docs/testing")

    p_fin = sub.add_parser("finalize", help="Scrub raw-report.json and write report.json + summary.md")
    p_fin.add_argument("--input", required=True)
    p_fin.add_argument("--out-dir", required=True)
    p_fin.add_argument("--issue", required=True)
    p_fin.add_argument("--auth-manifest", default=None)

    ns = parser.parse_args(argv)
    if ns.action == "check-gitignore":
        ok = is_testing_dir_gitignored(ns.workspace, ns.dir)
        sys.stdout.write(json.dumps({"gitignored": ok, "dir": ns.dir}) + "\n")
        return 0 if ok else 1
    if ns.action == "check-url":
        ok, reason = validate_request_policy(
            ns.url,
            ns.method,
            ns.allow_hosts,
            block_remote_mutations=not ns.allow_remote_mutations,
        )
        sys.stdout.write(json.dumps({"allowed": ok, "reason": reason}) + "\n")
        return 0 if ok else 1
    if ns.action == "init-run":
        cfg = json.loads(ns.config_json)
        path = generate_secured_playwright_runner(cfg, ns.out_dir, ns.workspace)
        sys.stdout.write(json.dumps({"runner": str(path)}) + "\n")
        return 0
    if ns.action == "mask-auth":
        raw_state = json.loads(Path(ns.input).read_text(encoding="utf-8"))
        manifest = save_masked_auth_state(raw_state, ns.output, ns.workspace, ns.evidence_dir)
        sys.stdout.write(json.dumps(manifest, indent=2) + "\n")
        return 0
    if ns.action == "finalize":
        raw_rep = json.loads(Path(ns.input).read_text(encoding="utf-8"))
        auth_m = json.loads(Path(ns.auth_manifest).read_text(encoding="utf-8")) if ns.auth_manifest else None
        final = finalize_evidence_report(raw_rep, ns.out_dir, ns.issue, auth_m)
        sys.stdout.write(json.dumps(final, indent=2) + "\n")
        return 0 if final["totals"]["failed"] == 0 else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
