#!/usr/bin/env python3
"""Antigravity 2.0 multi-plugin schema, frontmatter, hooks, MCP, rules, agents, skills, and catalog validator."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}

VALID_NATIVE_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
    "call_mcp_tool",
    "list_resources",
    "read_resource",
    "ask_question",
    "invoke_subagent",
    "send_message",
    "define_subagent",
    "manage_subagents",
    "run_workflow",
    "swarm",
    "schedule",
    "search_marketplace",
    "list_plugin_accounts",
    "update_focus",
    "update_steps",
}

VALID_TRIGGERS = {"always_on", "model_decision", "glob", "manual"}

JSONC_COMMENT_OR_STR_RE = re.compile(r'("(?:\\.|[^"\\])*")|(/\*[\s\S]*?\*/|//[^\n]*)')
JSONC_TRAILING_COMMA_RE = re.compile(r'("(?:\\.|[^"\\])*")|,(\s*[}\]])')
LEGACY_KANCHE_CMD_RE = re.compile(r"/kanche:[a-z0-9-]+")
CROSS_PLUGIN_CMD_RE = re.compile(r"/(kanche-[a-z-]+):([a-z0-9-]+(?:\*)?)")


def strip_jsonc(src: str) -> str:
    """Strip JSONC comments and trailing commas while preserving quoted strings."""
    no_comments = JSONC_COMMENT_OR_STR_RE.sub(lambda m: m.group(1) if m.group(1) is not None else "", src)
    return JSONC_TRAILING_COMMA_RE.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2), no_comments)


def parse_frontmatter(text: str) -> tuple[dict[str, object], bool]:
    """Parse simple YAML frontmatter key/value pairs without external deps."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, False
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, False

    data: dict[str, object] = {}
    idx = 1
    while idx < end_idx:
        line = lines[idx]
        idx += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v in {">-", ">", ">+", "|-", "|", "|+"}:
            block_lines: list[str] = []
            while idx < end_idx and (lines[idx].startswith(" ") or lines[idx].startswith("\t") or not lines[idx].strip()):
                block_lines.append(lines[idx].strip())
                idx += 1
            joiner = "\n" if v.startswith("|") else " "
            data[k] = joiner.join(part for part in block_lines if part).strip()
        elif v == "":
            items: list[str] = []
            while idx < end_idx and lines[idx].lstrip().startswith("- "):
                items.append(lines[idx].lstrip()[2:].strip().strip("'\""))
                idx += 1
            data[k] = items
        elif v.lower() == "true":
            data[k] = True
        elif v.lower() == "false":
            data[k] = False
        elif v.startswith("[") and v.endswith("]"):
            data[k] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
        else:
            data[k] = v.strip("'\"")
    return data, True


def _validate_single_plugin(
    plugin_dir: Path,
    errors: list[str],
    warnings: list[str],
) -> tuple[str, set[str], set[str], int]:
    pname = plugin_dir.name
    agent_names: set[str] = set()
    skill_names: set[str] = set()
    rule_count = 0

    # 1. plugin.json (JSONC)
    try:
        manifest = json.loads(strip_jsonc((plugin_dir / "plugin.json").read_text(encoding="utf-8")))
        unknown = sorted(set(manifest.keys()) - ALLOWED_PLUGIN_KEYS)
        if unknown:
            errors.append(f"{pname}/plugin.json: unsupported top-level keys {unknown}")
        if not manifest.get("name"):
            errors.append(f"{pname}/plugin.json: missing 'name'")
        if not manifest.get("description"):
            errors.append(f"{pname}/plugin.json: missing 'description'")
        logo = manifest.get("logo")
        if logo and not (plugin_dir / logo).is_file():
            errors.append(f"{pname}/plugin.json: logo path missing: {logo}")
        prompts = manifest.get("suggestedPrompts", [])
        if isinstance(prompts, list) and len(prompts) > 3:
            warnings.append(f"{pname}/plugin.json: suggestedPrompts has {len(prompts)} entries (>3 ignored by UI)")
    except Exception as exc:
        errors.append(f"{pname}/plugin.json: invalid JSON ({exc})")

    # 2. hooks.json (optional)
    hooks_path = plugin_dir / "hooks.json"
    allowed_hook_spec_keys = {"enabled", "PreToolUse", "PostToolUse", "SessionStart", "PreInvocation", "PostInvocation", "Stop"}
    if hooks_path.is_file():
        try:
            hooks_data = json.loads(hooks_path.read_text(encoding="utf-8"))
            for hook_name, spec in hooks_data.items():
                if not isinstance(spec, dict):
                    errors.append(f"{pname}/hooks.json: hook '{hook_name}' must be an object")
                    continue
                unknown_hook_keys = sorted(set(spec.keys()) - allowed_hook_spec_keys)
                if unknown_hook_keys:
                    errors.append(f"{pname}/hooks.json ({hook_name}): unknown event key(s) {unknown_hook_keys}")
                for ev in ("PreToolUse", "PostToolUse", "SessionStart", "PreInvocation", "PostInvocation", "Stop"):
                    if ev not in spec:
                        continue
                    entries = spec[ev]
                    if not isinstance(entries, list):
                        errors.append(f"{pname}/hooks.json ({hook_name}.{ev}): must be an array")
                        continue
                    for entry in entries:
                        if ev in ("PreToolUse", "PostToolUse"):
                            if not isinstance(entry, dict) or "matcher" not in entry or not isinstance(entry.get("hooks"), list):
                                errors.append(f"{pname}/hooks.json ({hook_name}.{ev}): entry must contain 'matcher' and list 'hooks'")
                                continue
                            handlers = entry["hooks"]
                        else:
                            handlers = [entry]
                        for h in handlers:
                            if not isinstance(h, dict):
                                errors.append(f"{pname}/hooks.json ({hook_name}.{ev}): handler must be an object")
                                continue
                            cmd = h.get("command", "")
                            for rel_match in re.findall(r"\./[A-Za-z0-9_./-]+", cmd):
                                target_script = plugin_dir / rel_match[2:]
                                if not target_script.is_file():
                                    errors.append(f"{pname}/hooks.json ({hook_name}): missing script {rel_match}")
        except Exception as exc:
            errors.append(f"{pname}/hooks.json: invalid JSON ({exc})")

    # 3. mcp_config.json (optional)
    mcp_path = plugin_dir / "mcp_config.json"
    if mcp_path.is_file():
        try:
            mcp_data = json.loads(mcp_path.read_text(encoding="utf-8"))
            servers = mcp_data.get("mcpServers")
            if not isinstance(servers, dict) or not servers:
                errors.append(f"{pname}/mcp_config.json: missing non-empty 'mcpServers'")
            else:
                for sname, sdef in servers.items():
                    if not isinstance(sdef, dict) or not sdef.get("command"):
                        errors.append(f"{pname}/mcp_config.json ({sname}): missing 'command'")
                        continue
                    for arg in sdef.get("args", []):
                        if isinstance(arg, str) and "${PLUGIN_ROOT}/" in arg and not arg.startswith("--"):
                            rel = arg.split("${PLUGIN_ROOT}/", 1)[1]
                            if not (plugin_dir / rel).is_file():
                                errors.append(f"{pname}/mcp_config.json ({sname}): missing script {rel}")
        except Exception as exc:
            errors.append(f"{pname}/mcp_config.json: invalid JSON ({exc})")

    # 4. agents/*.md
    agents_dir = plugin_dir / "agents"
    agent_files = sorted(agents_dir.glob("*.md")) if agents_dir.is_dir() else []
    for af in agent_files:
        fm, has_fm = parse_frontmatter(af.read_text(encoding="utf-8"))
        if not has_fm:
            errors.append(f"{pname}/agents/{af.name}: missing YAML frontmatter")
            continue
        if fm.get("name") != af.stem:
            errors.append(f"{pname}/agents/{af.name}: frontmatter name '{fm.get('name')}' != '{af.stem}'")
        if not fm.get("description"):
            errors.append(f"{pname}/agents/{af.name}: missing description")
        if fm.get("subagent") is not True or fm.get("mainAgent") is not False:
            errors.append(f"{pname}/agents/{af.name}: must set subagent: true and mainAgent: false")
        tools = fm.get("tools")
        if not isinstance(tools, list) or not tools:
            errors.append(f"{pname}/agents/{af.name}: missing or empty tools list")
        else:
            invalid_tools = [t for t in tools if t not in VALID_NATIVE_TOOLS]
            if invalid_tools:
                errors.append(f"{pname}/agents/{af.name}: invalid tool name(s) {invalid_tools}")
        agent_names.add(af.stem)

    # 5. rules/*.md
    rules_dir = plugin_dir / "rules"
    rule_files = sorted(rules_dir.glob("*.md")) if rules_dir.is_dir() else []
    rule_count = len(rule_files)
    for rf in rule_files:
        raw = rf.read_text(encoding="utf-8")
        byte_len = len(raw.encode("utf-8"))
        if byte_len >= 24000:
            errors.append(f"{pname}/rules/{rf.name}: exceeds 24,000 byte cap ({byte_len} bytes)")
        fm, has_fm = parse_frontmatter(raw)
        if rf.name in ("AGENTS.md", "GEMINI.md"):
            if has_fm:
                errors.append(f"{pname}/rules/{rf.name}: must NOT contain frontmatter")
        else:
            if not has_fm or fm.get("trigger") not in VALID_TRIGGERS:
                errors.append(f"{pname}/rules/{rf.name}: missing or invalid trigger frontmatter ({fm.get('trigger')})")
            if fm.get("trigger") == "model_decision" and not fm.get("description"):
                errors.append(f"{pname}/rules/{rf.name}: trigger=model_decision requires description")
            if fm.get("trigger") == "glob" and not fm.get("globs"):
                errors.append(f"{pname}/rules/{rf.name}: trigger=glob requires globs")

    # 6. skills/*/SKILL.md
    skills_dir = plugin_dir / "skills"
    skill_files = sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    for sf in skill_files:
        sdir = sf.parent.name
        if sdir.startswith("sdd-"):
            errors.append(f"{pname}/skills/{sdir}: legacy sdd-* skill must be removed")
            continue
        raw = sf.read_text(encoding="utf-8")
        fm, has_fm = parse_frontmatter(raw)
        if not has_fm:
            errors.append(f"{pname}/skills/{sdir}/SKILL.md: missing YAML frontmatter")
            continue
        if fm.get("name") != sdir:
            errors.append(f"{pname}/skills/{sdir}/SKILL.md: name '{fm.get('name')}' != directory '{sdir}'")
        if not fm.get("description"):
            errors.append(f"{pname}/skills/{sdir}/SKILL.md: missing description")
        if "model" in fm:
            errors.append(f"{pname}/skills/{sdir}/SKILL.md: non-standard 'model:' key in frontmatter")
        if sdir != "plugin-validate":
            if "{NNN}_{slug}" in raw:
                errors.append(f"{pname}/skills/{sdir}/SKILL.md: contains legacy '{{NNN}}_{{slug}}' path")
            if "/git:" in raw:
                errors.append(f"{pname}/skills/{sdir}/SKILL.md: contains legacy '/git:' command reference")
            if "agent.json" in raw:
                errors.append(f"{pname}/skills/{sdir}/SKILL.md: contains stale 'agent.json' reference")
            if "plugins/kanche/" in raw:
                errors.append(f"{pname}/skills/{sdir}/SKILL.md: contains retired 'plugins/kanche/' path")
            if LEGACY_KANCHE_CMD_RE.search(raw):
                errors.append(f"{pname}/skills/{sdir}/SKILL.md: contains legacy '/kanche:<skill>' namespace")
        skill_names.add(sdir)

    return pname, agent_names, skill_names, rule_count


def validate(repo_root: Path) -> tuple[list[str], list[str], dict[str, int]]:
    errors: list[str] = []
    warnings: list[str] = []

    plugins_dir = repo_root / "plugins"
    if (repo_root / "plugin.json").is_file():
        bundle_dirs = [repo_root]
    elif plugins_dir.is_dir():
        bundle_dirs = sorted(
            d for d in plugins_dir.iterdir()
            if d.is_dir() and d.name.startswith("kanche-") and (d / "plugin.json").is_file()
        )
        if (plugins_dir / "kanche").is_dir():
            errors.append("plugins/kanche/: legacy monolithic directory still present")
    else:
        bundle_dirs = []

    if not bundle_dirs:
        return [f"No kanche-* plugin.json bundles found under {repo_root}"], warnings, {}

    all_agents: dict[str, str] = {}
    all_skills: dict[str, str] = {}
    total_rules = 0

    for bdir in bundle_dirs:
        pname, agents, skills, rule_cnt = _validate_single_plugin(bdir, errors, warnings)
        total_rules += rule_cnt
        for a in agents:
            if a in all_agents:
                errors.append(f"Duplicate agent '{a}' across '{all_agents[a]}' and '{pname}'")
            all_agents[a] = pname
        for s in skills:
            if s in all_skills:
                errors.append(f"Duplicate skill '{s}' across '{all_skills[s]}' and '{pname}'")
            all_skills[s] = pname

    # Cross-plugin /kanche-<domain>:<skill> reference check (when scanning plugins/ root)
    if plugins_dir.is_dir():
        for bdir in bundle_dirs:
            pname = bdir.name
            sdir = bdir / "skills"
            if not sdir.is_dir():
                continue
            for sf in sorted(sdir.glob("*/SKILL.md")):
                if sf.parent.name == "plugin-validate":
                    continue
                raw = sf.read_text(encoding="utf-8")
                for m in CROSS_PLUGIN_CMD_RE.finditer(raw):
                    target_plugin, target_skill = m.group(1), m.group(2)
                    if target_skill.endswith("*"):
                        prefix = target_skill[:-1]
                        matched = any(
                            pl == target_plugin and sk.startswith(prefix)
                            for sk, pl in all_skills.items()
                        )
                        if not matched:
                            errors.append(
                                f"{pname}/skills/{sf.parent.name}/SKILL.md: unknown wildcard command '/{target_plugin}:{target_skill}'"
                            )
                    elif all_skills.get(target_skill) != target_plugin:
                        errors.append(
                            f"{pname}/skills/{sf.parent.name}/SKILL.md: unknown command '/{target_plugin}:{target_skill}'"
                        )

    # index.html parity (when checking repo root)
    index_path = repo_root / "index.html"
    if index_path.is_file() and (plugins_dir.is_dir()):
        html = index_path.read_text(encoding="utf-8")
        if "@laravel-expert" in html:
            errors.append("index.html: contains legacy '@laravel-expert' reference")
        if "agent.json" in html:
            errors.append("index.html: contains stale 'agent.json' reference")

        cmd_blocks = "\n".join(re.findall(r"const \w+Commands = \[(.*?)\];", html, re.DOTALL))
        html_cmds = set(re.findall(r'name:\s*"/kanche-[a-z-]+:([a-z0-9-]+)"', cmd_blocks))
        if not html_cmds:
            html_cmds = set(re.findall(r'name:\s*"/kanche:([a-z0-9-]+)"', cmd_blocks))
        expected_skills = set(all_skills.keys())
        missing_in_html = sorted(expected_skills - html_cmds)
        extra_in_html = sorted(html_cmds - expected_skills)
        if missing_in_html:
            errors.append(f"index.html: missing skills from catalog: {missing_in_html}")
        if extra_in_html:
            errors.append(f"index.html: unknown skills in catalog: {extra_in_html}")
        for rel_asset in sorted(set(re.findall(r'(?:path|inspectorUrl):\s*"(plugins/[^"]+)"', html))):
            if not (repo_root / rel_asset).is_file():
                errors.append(f"index.html: broken path reference '{rel_asset}'")

        agents_block_match = re.search(r"const agentsData = \[(.*?)\];", html, re.DOTALL)
        if agents_block_match:
            html_agents = set(re.findall(r'name:\s*"([a-z0-9-]+)"', agents_block_match.group(1)))
            expected_agents = set(all_agents.keys())
            missing_agents = sorted(expected_agents - html_agents)
            extra_agents = sorted(html_agents - expected_agents)
            if missing_agents:
                errors.append(f"index.html: missing agents from agentsData: {missing_agents}")
            if extra_agents:
                errors.append(f"index.html: unknown agents in agentsData: {extra_agents}")
        else:
            errors.append("index.html: could not locate agentsData array")

    stats = {
        "plugins": len(bundle_dirs),
        "agents": len(all_agents),
        "rules": total_rules,
        "skills": len(all_skills),
    }
    return errors, warnings, stats


def main() -> int:
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    errors, warnings, stats = validate(target)

    print("=== Kanche Enterprise Plugin Validation Report ===")
    print(f"Target: {target}")
    if stats:
        print(
            f"Inventory: {stats['plugins']} plugins, {stats['agents']} agents, "
            f"{stats['rules']} rules, {stats['skills']} skills"
        )
    print(f"Errors: {len(errors)} | Warnings: {len(warnings)}")

    if warnings:
        print("\nWarnings:")
        for w in warnings:
            print(f"  - [WARN] {w}")
    if errors:
        print("\nErrors:")
        for e in errors:
            print(f"  - [ERROR] {e}")
        return 1

    print("\nPlugin Validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
