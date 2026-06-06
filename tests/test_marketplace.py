"""
Eval / regression suite for the claude-for-sensa-engineering marketplace.

These tests codify the invariants the adversarial reviews kept surfacing, so the
platform cannot silently regress: manifest integrity, skill/command/agent
frontmatter, byte-identical vendoring, no invented skill references, required
agent guardrails, and headless-cookbook write-confinement.

Run: pytest tests/   (deps: pytest, pyyaml)
"""
from __future__ import annotations

import filecmp
import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"
MANAGED = ROOT / "managed-agent-cookbooks"

VERTICAL_SKILLS = sorted(PLUGINS.glob("vertical-plugins/*/skills/*/SKILL.md"))
VENDORED_SKILLS = sorted(PLUGINS.glob("agent-plugins/*/skills/*/SKILL.md"))
ALL_SKILLS = VERTICAL_SKILLS + VENDORED_SKILLS
COMMANDS = sorted(PLUGINS.glob("vertical-plugins/*/commands/*.md"))
AGENTS = sorted(PLUGINS.glob("agent-plugins/*/agents/*.md"))
PLUGIN_JSONS = sorted(p for p in PLUGINS.glob("**/.claude-plugin/plugin.json"))
COOKBOOKS = sorted(d for d in MANAGED.iterdir() if d.is_dir())

KNOWN_SKILLS = {p.parent.name for p in VERTICAL_SKILLS}
KNOWN_COMMANDS = {p.stem for p in COMMANDS}

# kebab tokens that legitimately appear in backticks but are NOT skills
NON_SKILL_TOKENS = {
    "influxdb3-python", "azure-storage-blob", "data-loader", "data-exporter",
    "co-authored-by", "read-only", "non-local", "non-prod", "line-length",
    "on-call", "time-series", "root-cause", "missing-data", "frozen-sensor",
    "anomaly-rate", "type-check", "pre-commit", "fail-fast", "model-config",
    "env-file", "auth-token-refresh", "storage-router", "tenant-config-api",
    "from-ref", "to-ref", "tenant-id", "service-name", "model-name",
    "alert-type", "loki-query", "sentry-issue-id", "dq-alert",
    "biofilter-crash", "pump-failure", "ingest-lag", "5xx-spike",
    # packages, MCP server / connector names, and tool tokens (not skills)
    "pydantic-settings", "data-explorer", "storage-service",
}

SKILL_REF = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SAFETY_VERBS = ("merge", "main", "prod", "backfill", "deploy", "remediate", "endpoint")


def split_frontmatter(text: str) -> dict:
    assert text.startswith("---"), "missing leading ---"
    parts = text.split("---", 2)
    assert len(parts) == 3, "missing closing ---"
    meta = yaml.safe_load(parts[1])
    assert isinstance(meta, dict), "frontmatter is not a mapping"
    return meta


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


# --- marketplace + manifests ----------------------------------------------
def test_marketplace_manifest():
    mp = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert mp.get("name"), "marketplace missing name"
    assert mp.get("plugins"), "marketplace has no plugins"
    for entry in mp["plugins"]:
        assert entry.get("name") and entry.get("source"), f"bad entry: {entry}"
        src = (ROOT / entry["source"]) / ".claude-plugin" / "plugin.json"
        assert src.is_file(), f"{entry['name']} source has no plugin.json"
    declared = {e["name"] for e in mp["plugins"]}
    on_disk = {json.loads(pj.read_text())["name"] for pj in PLUGIN_JSONS}
    assert on_disk <= declared, (
        f"plugins on disk not registered in marketplace: {on_disk - declared}"
    )
    assert KNOWN_SKILLS.isdisjoint(NON_SKILL_TOKENS), (
        "a real skill name leaked into NON_SKILL_TOKENS"
    )


@pytest.mark.parametrize("pj", PLUGIN_JSONS, ids=rel)
def test_plugin_json_required_fields(pj: Path):
    data = json.loads(pj.read_text())
    for k in ("name", "version", "description"):
        assert data.get(k), f"{rel(pj)} missing '{k}'"
    assert SEMVER.match(data["version"]), f"{rel(pj)} version not semver: {data['version']}"
    extra = set(data) - {"name", "version", "description", "author"}
    assert not extra, f"{rel(pj)} has unexpected keys: {extra}"


# --- skills ----------------------------------------------------------------
@pytest.mark.parametrize("sk", ALL_SKILLS, ids=rel)
def test_skill_frontmatter(sk: Path):
    meta = split_frontmatter(sk.read_text())
    assert "name" in meta and "description" in meta, "need name + description"
    assert set(meta) == {"name", "description"}, f"unexpected keys: {set(meta)}"
    assert meta["name"] == sk.parent.name, "name must match directory"
    assert "-" in meta["name"], "skill name must be kebab-case with a hyphen"


@pytest.mark.parametrize("sk", VERTICAL_SKILLS, ids=rel)
def test_skill_description_triggers(sk: Path):
    desc = split_frontmatter(sk.read_text())["description"].lower()
    assert "use when" in desc, "description must include a 'Use when ...' clause"
    assert "do not use" in desc or "don't use" in desc, "description needs a 'Do NOT use' clause"


# --- commands --------------------------------------------------------------
@pytest.mark.parametrize("cmd", COMMANDS, ids=rel)
def test_command_frontmatter(cmd: Path):
    meta = split_frontmatter(cmd.read_text())
    assert "description" in meta, "command needs a description"
    assert "argument-hint" in meta, "command needs an argument-hint"


@pytest.mark.parametrize("cmd", COMMANDS, ids=rel)
def test_command_delegates_to_known_skill(cmd: Path):
    body = cmd.read_text().split("---", 2)[2]
    refs = re.findall(r'skill:\s*"([a-z0-9-]+)"', body)
    assert refs, f"{rel(cmd)} has no `skill: \"...\"` handoff"
    for r in refs:
        assert r in KNOWN_SKILLS, f"{rel(cmd)} delegates to unknown skill '{r}'"


# --- agents ----------------------------------------------------------------
@pytest.mark.parametrize("ag", AGENTS, ids=rel)
def test_agent_frontmatter(ag: Path):
    meta = split_frontmatter(ag.read_text())
    for k in ("name", "description", "tools"):
        assert k in meta, f"{rel(ag)} missing '{k}'"
    assert meta["name"] == ag.stem, "agent name must match filename"


@pytest.mark.parametrize("ag", AGENTS, ids=rel)
def test_agent_has_guardrails_and_skill_list(ag: Path):
    text = ag.read_text()
    assert "## Guardrails" in text, "agent must document Guardrails"
    assert "Skills this agent uses" in text, "agent must list the skills it uses"


@pytest.mark.parametrize("ag", AGENTS, ids=rel)
def test_agent_has_safety_prohibition(ag: Path):
    body = " ".join(ag.read_text().split("---", 2)[2].lower().split())
    verbs = "|".join((*SAFETY_VERBS, "approve", "push", "restart", "redeploy"))
    assert re.search(rf"never\b[^.]{{0,80}}({verbs})", body), (
        f"{rel(ag)} has no explicit 'never <prod action>' prohibition"
    )


@pytest.mark.parametrize("ag", AGENTS, ids=rel)
def test_agent_backtick_skills_are_bundled_byte_identical(ag: Path):
    slug = ag.parents[1].name
    bundle_dir = PLUGINS / "agent-plugins" / slug / "skills"
    src_by_name = {p.parent.name: p.parent for p in VERTICAL_SKILLS}
    for ref in set(SKILL_REF.findall(ag.read_text())):
        if ref not in KNOWN_SKILLS:
            continue
        bundled = bundle_dir / ref
        assert bundled.is_dir(), f"{rel(ag)} references `{ref}` but it is not bundled"
        cmp = filecmp.dircmp(str(src_by_name[ref]), str(bundled))
        assert not (cmp.diff_files or cmp.left_only or cmp.right_only), (
            f"{rel(bundled)} drifted from vertical source — run sync-agent-skills.py"
        )


@pytest.mark.parametrize("sk", VENDORED_SKILLS, ids=rel)
def test_vendored_skill_has_vertical_source(sk: Path):
    assert sk.parent.name in KNOWN_SKILLS, f"{rel(sk)} has no vertical-plugins source"


# --- no invented skill references -----------------------------------------
def test_no_invented_skill_references():
    offenders = {}
    for f in ALL_SKILLS + COMMANDS + AGENTS:
        bad = sorted({
            t for t in SKILL_REF.findall(f.read_text())
            if t not in KNOWN_SKILLS and t not in KNOWN_COMMANDS and t not in NON_SKILL_TOKENS
        })
        if bad:
            offenders[rel(f)] = bad
    assert not offenders, f"backtick tokens that look like skills but are not defined: {offenders}"


@pytest.mark.parametrize("f", ALL_SKILLS + COMMANDS + AGENTS, ids=rel)
def test_no_yaml_comment_hazard_in_frontmatter(f: Path):
    """An unquoted ' #' truncates a YAML scalar as a comment, silently dropping text."""
    fm = f.read_text().split("---", 2)[1]
    for line in fm.splitlines():
        assert " #" not in line, (
            f"{rel(f)}: ' #' in frontmatter truncates the scalar as a YAML comment — "
            f"rephrase to drop the '#': {line.strip()[:80]!r}"
        )


# --- managed-agent cookbooks ----------------------------------------------
@pytest.mark.parametrize("cb", COOKBOOKS, ids=lambda d: d.name)
def test_cookbook_required_files_and_refs(cb: Path):
    for req in ("agent.yaml", "README.md", "steering-examples.json"):
        assert (cb / req).is_file(), f"{cb.name} missing {req}"
    json.loads((cb / "steering-examples.json").read_text())  # parses
    agent = yaml.safe_load((cb / "agent.yaml").read_text())
    sysf = agent.get("system", {}).get("file")
    if sysf:
        assert (cb / sysf).resolve().is_file(), f"{cb.name} system.file does not resolve"
    for s in agent.get("skills") or []:
        if "from_plugin" in s:
            sk_dir = (cb / s["from_plugin"] / "skills").resolve()
            assert sk_dir.is_dir(), f"{cb.name} from_plugin has no skills/ dir"
    for c in agent.get("callable_agents") or []:
        assert (cb / c["manifest"]).resolve().is_file(), f"{cb.name} callable_agent missing"


@pytest.mark.parametrize("cb", COOKBOOKS, ids=lambda d: d.name)
def test_cookbook_declared_mcp_servers_cover_toolsets(cb: Path):
    agent = yaml.safe_load((cb / "agent.yaml").read_text())
    declared = {s["name"] for s in agent.get("mcp_servers") or []}
    used = {
        t["mcp_server_name"]
        for t in agent.get("tools") or []
        if isinstance(t, dict) and t.get("type") == "mcp_toolset"
    }
    missing = used - declared
    assert not missing, f"{cb.name} uses MCP toolsets with no mcp_servers entry: {missing}"


@pytest.mark.parametrize("cb", COOKBOOKS, ids=lambda d: d.name)
def test_cookbook_writer_subagent_is_path_confined(cb: Path):
    """Any subagent granted `write` must pin its output path to ./out/ via the schema."""
    for sub in sorted((cb / "subagents").glob("*.yaml")):
        spec = yaml.safe_load(sub.read_text())
        writes = False
        for t in spec.get("tools") or []:
            if isinstance(t, dict) and t.get("type", "").startswith("agent_toolset"):
                for c in t.get("configs") or []:
                    if c.get("name") == "write" and c.get("enabled"):
                        writes = True
        if writes:
            path = (spec.get("output_schema", {}).get("properties", {}).get("path", {}))
            pat = path.get("pattern", "")
            assert pat.startswith(r"^\./out/") and ".." not in pat, (
                f"{cb.name}/{sub.name}: write path not safely pinned to ./out/ ({pat!r})"
            )
