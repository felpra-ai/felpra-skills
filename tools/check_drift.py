#!/usr/bin/env python3
"""Check the skill against the live FELPRA MCP server.

    python3 tools/check_drift.py [--url URL] [--tools-json FILE] [--update-baseline]

Two comparisons, both against the server's tools/list:

1. Baseline (exact). Tool names, every parameter's name and type, required parameters, enum values
   and the readOnlyHint / destructiveHint annotations, compared with tools/tools_list_baseline.json:
   the tools/list snapshot the current skill was written against.
2. Catalog (mentions). Every tool has a "### `name`" section in
   plugins/felpra/skills/felpra-trading-intelligence/references/tools-catalog.md, and every required
   parameter and enum value of the tool is written in that section, in its group's introduction or
   in the catalog's preamble (shared values such as the market ids are listed once at the top).

Exit status: 0 = no differences; 1 = differences, listed; 2 = the check could not run.
The script never edits the skill. Once the skill has been updated for a server change, refresh the
baseline with --update-baseline, which writes only tools/tools_list_baseline.json.

initialize and tools/list are protocol calls: they do not count against the daily quota.
Tool descriptions are not compared, so a change to description text alone is not reported.
Standard library only; Python 3.8 or later.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_URL = "https://api.felpra.ai/mcp"
CATALOG = (ROOT / "plugins" / "felpra" / "skills" / "felpra-trading-intelligence" / "references"
           / "tools-catalog.md")
BASELINE = ROOT / "tools" / "tools_list_baseline.json"
PROTOCOL = "2025-06-18"
USER_AGENT = "felpra-check/1.0 (felpra-skills tools/check_drift.py)"
HINTS = ("readOnlyHint", "destructiveHint")


class CheckError(Exception):
    """The check could not run (network, protocol or file problem)."""


# ---------------------------------------------------------------------------------------------
# MCP over streamable HTTP: initialize -> notifications/initialized -> tools/list (all pages)


def _post(url: str, message: dict, session: str | None, protocol: str | None, timeout: float):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": USER_AGENT,
    }
    if session:
        headers["Mcp-Session-Id"] = session
    if protocol:
        headers["MCP-Protocol-Version"] = protocol
    request = urllib.request.Request(
        url, data=json.dumps(message).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            content_type = response.headers.get("Content-Type", "")
            session = response.headers.get("Mcp-Session-Id") or session
    except urllib.error.HTTPError as exc:
        raise CheckError(f"{message.get('method')}: HTTP {exc.code} {exc.reason}") from None
    except (urllib.error.URLError, OSError) as exc:
        raise CheckError(f"{message.get('method')}: {exc}") from None
    if "id" not in message or not body.strip():
        return None, session
    if "text/event-stream" in content_type:
        replies = []
        for line in body.splitlines():
            if line.startswith("data:"):
                try:
                    replies.append(json.loads(line[5:].strip()))
                except ValueError:
                    continue
        reply = next((r for r in replies if r.get("id") == message["id"]), None)
    else:
        try:
            reply = json.loads(body)
        except ValueError:
            raise CheckError(f"{message['method']}: the reply is not JSON") from None
    if not isinstance(reply, dict):
        raise CheckError(f"{message['method']}: no JSON-RPC reply")
    if "error" in reply:
        raise CheckError(f"{message['method']}: JSON-RPC error {reply['error']}")
    return reply.get("result"), session


def fetch_live(url: str, timeout: float) -> dict:
    result, session = _post(url, {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                   "clientInfo": {"name": "felpra-skills-check-drift", "version": "1.0"}},
    }, None, None, timeout)
    if not isinstance(result, dict):
        raise CheckError("initialize: empty result")
    protocol = result.get("protocolVersion") or PROTOCOL
    _post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session, protocol, timeout)
    tools, cursor, page = [], None, 0
    while True:
        page += 1
        params = {"cursor": cursor} if cursor else {}
        listed, session = _post(url, {"jsonrpc": "2.0", "id": 1 + page, "method": "tools/list",
                                      "params": params}, session, protocol, timeout)
        if not isinstance(listed, dict) or not isinstance(listed.get("tools"), list):
            raise CheckError("tools/list: no tools array in the reply")
        tools.extend(listed["tools"])
        cursor = listed.get("nextCursor")
        if not cursor or page >= 50:
            break
    return {"serverInfo": result.get("serverInfo") or {}, "protocolVersion": protocol, "tools": tools}


def load_tools_json(path: pathlib.Path) -> dict:
    """A saved tools/list reply: the JSON-RPC message, its result, or a bare {"tools": [...]}."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CheckError(f"--tools-json {path}: {exc}") from None
    if isinstance(data, dict) and isinstance(data.get("result"), dict):
        data = data["result"]
    if not isinstance(data, dict) or not isinstance(data.get("tools"), list):
        raise CheckError(f"--tools-json {path}: no tools array")
    return {"serverInfo": data.get("serverInfo") or {}, "protocolVersion": data.get("protocolVersion"),
            "tools": data["tools"]}


# ---------------------------------------------------------------------------------------------
# Normal form: what the skill depends on, without descriptions


def _types(schema: dict) -> set:
    found = set()
    kind = schema.get("type")
    if isinstance(kind, str):
        found.add(kind)
    elif isinstance(kind, list):
        found.update(k for k in kind if isinstance(k, str))
    for key in ("anyOf", "oneOf"):
        for sub in schema.get(key) or []:
            if isinstance(sub, dict):
                found |= _types(sub)
    return found


def _enums(schema, out: list) -> None:
    if isinstance(schema, dict):
        if isinstance(schema.get("enum"), list):
            out.extend(schema["enum"])
        for key in ("anyOf", "oneOf", "allOf"):
            for sub in schema.get(key) or []:
                _enums(sub, out)
        _enums(schema.get("items"), out)
        for sub in (schema.get("properties") or {}).values():
            _enums(sub, out)


def _sorted_values(values) -> list:
    unique = {json.dumps(v, sort_keys=True): v for v in values}
    return [unique[k] for k in sorted(unique)]


def normalise(listing: dict) -> dict:
    tools = {}
    for tool in listing["tools"]:
        name = tool.get("name")
        if not isinstance(name, str):
            continue
        schema = tool.get("inputSchema") or {}
        params = {}
        for pname, pschema in sorted((schema.get("properties") or {}).items()):
            pschema = pschema if isinstance(pschema, dict) else {}
            values: list = []
            _enums(pschema, values)
            params[pname] = {"type": sorted(_types(pschema)), "enum": _sorted_values(values)}
        annotations = tool.get("annotations") or {}
        tools[name] = {
            "required": sorted(schema.get("required") or []),
            "params": params,
            **{hint: annotations.get(hint) for hint in HINTS},
        }
    info = listing.get("serverInfo") or {}
    return {"server": {"name": info.get("name"), "version": info.get("version")},
            "protocolVersion": listing.get("protocolVersion"),
            "tools": dict(sorted(tools.items()))}


# ---------------------------------------------------------------------------------------------
# Comparisons


def _show(values) -> str:
    return ", ".join(json.dumps(v, ensure_ascii=False) for v in values)


def compare_baseline(base: dict, live: dict) -> list:
    diffs = []
    base_tools, live_tools = base.get("tools") or {}, live["tools"]
    for name in sorted(set(live_tools) - set(base_tools)):
        diffs.append(f"tool added: {name}")
    for name in sorted(set(base_tools) - set(live_tools)):
        diffs.append(f"tool removed: {name}")
    for name in sorted(set(base_tools) & set(live_tools)):
        old, new = base_tools[name], live_tools[name]
        for pname in sorted(set(new["params"]) - set(old["params"])):
            diffs.append(f"{name}: parameter added: {pname} {new['params'][pname]['type']}")
        for pname in sorted(set(old["params"]) - set(new["params"])):
            diffs.append(f"{name}: parameter removed: {pname}")
        for pname in sorted(set(old["params"]) & set(new["params"])):
            a, b = old["params"][pname], new["params"][pname]
            if a["type"] != b["type"]:
                diffs.append(f"{name}.{pname}: type {a['type']} -> {b['type']}")
            a_enum = {json.dumps(v, sort_keys=True) for v in a["enum"]}
            b_enum = {json.dumps(v, sort_keys=True) for v in b["enum"]}
            if b_enum - a_enum:
                diffs.append(f"{name}.{pname}: enum added: {', '.join(sorted(b_enum - a_enum))}")
            if a_enum - b_enum:
                diffs.append(f"{name}.{pname}: enum removed: {', '.join(sorted(a_enum - b_enum))}")
        if set(new["required"]) - set(old["required"]):
            diffs.append(f"{name}: now required: {_show(sorted(set(new['required']) - set(old['required'])))}")
        if set(old["required"]) - set(new["required"]):
            diffs.append(f"{name}: no longer required: {_show(sorted(set(old['required']) - set(new['required'])))}")
        for hint in HINTS:
            if old.get(hint) != new.get(hint):
                diffs.append(f"{name}: {hint} {old.get(hint)} -> {new.get(hint)}")
    return diffs


def parse_catalog(text: str) -> tuple:
    """(preamble, {group heading: intro}, {tool: (group heading, section text)})."""
    preamble, intros, sections = [], {}, {}
    group, tool = None, None
    for line in text.split("\n"):
        if line.startswith("## "):
            group, tool = line.strip(), None
            intros[group] = []
            continue
        if line.startswith("### "):
            match = re.match(r"###\s+`([A-Za-z0-9_\-]+)`", line)
            tool = match.group(1) if match else None
            if tool:
                sections[tool] = (group, [line])
            elif group:
                intros[group].append(line)
            continue
        if tool:
            sections[tool][1].append(line)
        elif group:
            intros[group].append(line)
        else:
            preamble.append(line)
    return ("\n".join(preamble), {g: "\n".join(v) for g, v in intros.items()},
            {t: (g, "\n".join(v)) for t, (g, v) in sections.items()})


def _mentioned(token: str, text: str) -> bool:
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(token) + r"(?![A-Za-z0-9_])", text) is not None


def compare_catalog(catalog_text: str, live: dict) -> list:
    preamble, intros, sections = parse_catalog(catalog_text)
    diffs = []
    for name in sorted(set(sections) - set(live["tools"])):
        diffs.append(f"catalog has a section for a tool the server does not list: {name}")
    for name, tool in live["tools"].items():
        if name not in sections:
            diffs.append(f"{name}: no '### `{name}`' section in the catalog")
            continue
        group, body = sections[name]
        text = "\n".join((body, intros.get(group, ""), preamble))
        for pname in tool["required"]:
            if not _mentioned(pname, text):
                diffs.append(f"{name}: required parameter {pname} is not in the catalog")
        for pname, param in tool["params"].items():
            for value in param["enum"]:
                if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                    if not _mentioned(str(value), text):
                        diffs.append(f"{name}.{pname}: enum value {json.dumps(value)} is not in the catalog")
    return diffs


# ---------------------------------------------------------------------------------------------


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", default=DEFAULT_URL, help=f"MCP endpoint (default {DEFAULT_URL})")
    parser.add_argument("--tools-json", type=pathlib.Path,
                        help="compare a saved tools/list reply instead of calling the server")
    parser.add_argument("--catalog", type=pathlib.Path, default=CATALOG, help=argparse.SUPPRESS)
    parser.add_argument("--baseline", type=pathlib.Path, default=BASELINE, help=argparse.SUPPRESS)
    parser.add_argument("--timeout", type=float, default=20.0, help="seconds per request (default 20)")
    parser.add_argument("--update-baseline", action="store_true",
                        help="write the live tools/list as the new baseline (after the skill is updated)")
    args = parser.parse_args(argv)

    try:
        source = str(args.tools_json) if args.tools_json else args.url
        listing = load_tools_json(args.tools_json) if args.tools_json else fetch_live(args.url, args.timeout)
        live = normalise(listing)
        server = live["server"]
        print(f"FELPRA drift check - {source}")
        print(f"server: {server.get('name')} {server.get('version')} "
              f"(protocol {live.get('protocolVersion')}), {len(live['tools'])} tools")

        if args.update_baseline:
            snapshot = dict(live)
            snapshot["captured"] = {"date": _dt.date.today().isoformat(), "source": source}
            args.baseline.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
                                     encoding="utf-8", newline="\n")
            print(f"baseline written: {args.baseline}")

        try:
            base = json.loads(args.baseline.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CheckError(f"baseline {args.baseline}: {exc} (create it with --update-baseline)") from None
        try:
            catalog_text = args.catalog.read_text(encoding="utf-8")
        except OSError as exc:
            raise CheckError(f"catalog {args.catalog}: {exc}") from None
    except CheckError as exc:
        print(f"check_drift: could not run - {exc}", file=sys.stderr)
        return 2

    base_server = base.get("server") or {}
    if base_server.get("version") != server.get("version"):
        print(f"note: server version {base_server.get('version')} -> {server.get('version')} "
              f"(the catalog title names the version the skill was written for)")
    base_diffs = compare_baseline(base, live)
    catalog_diffs = compare_catalog(catalog_text, live)
    captured = (base.get("captured") or {}).get("date", "?")
    for label, diffs in (
        (f"baseline (tools/tools_list_baseline.json, captured {captured})", base_diffs),
        ("catalog (references/tools-catalog.md)", catalog_diffs),
    ):
        if diffs:
            print(f"{label}: {len(diffs)} difference(s)")
            for line in diffs:
                print(f"  - {line}")
        else:
            print(f"{label}: no differences")
    if base_diffs or catalog_diffs:
        print("DRIFT - update the skill, raise its version, then refresh the baseline (--update-baseline).")
        return 1
    print("OK - the skill matches the server.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
