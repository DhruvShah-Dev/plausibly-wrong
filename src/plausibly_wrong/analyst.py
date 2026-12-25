"""Ask Claude for SQL, using the signed-in Claude plan (no API key, no API bill)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import duckdb

from . import DB, ROOT
from .grade import rows_of

MODEL, EFFORT = "claude-opus-5-6", "medium"


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


ANALYST = obj(action={"type": "string", "enum": ["answer", "clarify", "unsupported"]},
              sql={"type": "string", "description": "Empty unless action is answer"}, message={"type": "string"})


def find_claude():
    if os.environ.get("CLAUDE_EXE") or shutil.which("claude"):
        return os.environ.get("CLAUDE_EXE") or shutil.which("claude")
    hits = sorted((Path.home() / ".vscode" / "extensions").glob("anthropic.claude-code-*/resources/native-binary/claude*"),
                  key=lambda p: p.stat().st_mtime)
    if not hits:
        sys.exit("Claude Code not found. Install it, or set CLAUDE_EXE.")
    return str(hits[-1])


def ask(system, prompt, schema, model=MODEL, effort=EFFORT):
    """One independent call: no tools, no files, no memory of other questions."""
    # Drop API keys, endpoints and session settings, so nothing is billed and nothing leaks in from this session.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        sysfile = Path(empty) / "system.md"
        sysfile.write_text(system, encoding="utf-8")
        cmd = [find_claude(), "-p", "--model", model, "--effort", effort, "--tools", "", "--strict-mcp-config",
               "--setting-sources", "", "--no-session-persistence", "--system-prompt-file", str(sysfile),
               "--json-schema", json.dumps(schema), "--output-format", "json"]
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", cwd=empty, env=env, timeout=300)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"No JSON from Claude: {(p.stdout or p.stderr)[-300:]}") from None
    if d.get("is_error") or not d.get("structured_output"):
        raise RuntimeError(f"Claude call failed: {str(d.get('result'))[:300]}")
    return d["structured_output"], {"usd": d.get("total_cost_usd", 0), "seconds": d.get("duration_ms", 0) / 1000}


@lru_cache
def connect():
    """Read-only, and closed to files and the network, because the SQL is machine-written."""
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set threads=6")
    con.execute("set enable_external_access=false")
    con.execute("set lock_configuration=true")
    return con


@lru_cache
def schema_text():
    con, out = connect(), []
    tables = con.execute("select table_name from duckdb_tables() where schema_name='main' order by 1").fetchall()
    for (t,) in tables:
        n = con.execute(f"select count(*) from {t}").fetchone()[0]
        lines = [f"## {t} ({n:,} rows)"]
        for col, typ, *_ in con.execute(f"describe {t}").fetchall():
            note = ""
            if typ == "VARCHAR":
                v = [r[0] for r in con.execute(f"select {col} from {t} where {col} is not null group by 1 order by count(*) desc, 1 limit 17").fetchall()]
                note = (": " if len(v) <= 16 else ", for example: ") + " | ".join(v if len(v) <= 16 else v[:4])
            lines.append(f"- {col} {typ}{note}")
        out.append("\n".join(lines))
    return "\n\n".join(out)


@lru_cache
def system_prompt(version):
    text = (ROOT / "prompts" / "analyst.md").read_text(encoding="utf-8") + schema_text()
    if version == "B":
        text += "\n\n" + (ROOT / "questions" / "definitions.md").read_text(encoding="utf-8")
    return text


def run_sql(sql):
    st = duckdb.extract_statements(sql)
    if len(st) != 1 or st[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only one SELECT statement is allowed")
    if "control." in sql.lower():
        raise ValueError("Unknown schema")
    return [[v if isinstance(v, (int, float, str, bool, type(None))) else float(v) if v.__class__.__name__ == "Decimal" else str(v)
             for v in r] for r in rows_of(connect(), sql)]


def draft(question, version, model=MODEL):
    """Question -> action, SQL and rows. A query that errors gets one chance to be fixed, in every version."""
    out, use = ask(system_prompt(version), question, ANALYST, model)
    rec = {"action": out["action"], "sql": out["sql"], "message": out["message"], "rows": None, "error": None, "repaired": False, **use}
    for attempt in (0, 1):
        if rec["action"] != "answer":
            break
        try:
            rec["rows"], rec["error"] = run_sql(rec["sql"]), None
            break
        except Exception as e:  # noqa: BLE001 (any database error is reported back)
            rec["error"] = str(e)[:500]
            if attempt == 0:
                out, use = ask(system_prompt(version), f"{question}\n\nThis query failed:\n{rec['sql']}\n\nError: {rec['error']}\n\nFix it.", ANALYST, model)
                rec.update(action=out["action"], sql=out["sql"], message=out["message"], repaired=True,
                           usd=rec["usd"] + use["usd"], seconds=rec["seconds"] + use["seconds"])
    return rec
