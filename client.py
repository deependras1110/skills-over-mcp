"""A tiny MCP client that prints every message. Standard library only.

It does what an app like Claude Code does behind the scenes:
discover -> list skills -> read SKILL.md -> read a supporting file -> verify.
(A real app must also ask for approval and compare the SKILL.md frontmatter.)

    python3 client.py [server address]
"""

import hashlib
import json
import sys
import urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/mcp"
VERSION = "2026-07-28"
next_id = 0


def call(method, **params):
    """Send one JSON-RPC request and return its result."""
    global next_id
    next_id += 1
    request = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": params}
    print(f"\n--> {json.dumps(request)}")

    # MCP wants these details on every request. Left out of the printout to keep it short.
    params["_meta"] = {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "tiny-client", "version": "1.0"},
        "io.modelcontextprotocol/clientCapabilities": {"extensions": {"io.modelcontextprotocol/skills": {}}},
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "tiny-client",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": method,
    }
    if "uri" in params or "name" in params:
        headers["Mcp-Name"] = params.get("uri") or params["name"]

    http_request = urllib.request.Request(URL, json.dumps(request).encode(), headers)
    with urllib.request.urlopen(http_request) as response:
        text = response.read().decode()
    if text.lstrip().startswith("{"):
        reply = json.loads(text)
    else:  # the server may also answer as an event stream
        events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:") and line[5:].strip()]
        reply = next(e for e in events if e.get("id") == next_id)

    if "error" in reply:
        raise SystemExit(f"<-- ERROR {reply['error']}")
    result = {k: v for k, v in reply["result"].items() if k != "_meta"}
    print(f"<-- {json.dumps(result, indent=2)}")
    return result


def matches(content: bytes, listed: dict) -> bool:
    """Is this exactly the file that skills/list promised?"""
    digest = "sha256:" + hashlib.sha256(content).hexdigest()
    return len(content) == listed["size"] and digest == listed["digest"]


def step(text):
    print(f"\n{'=' * 70}\n{text}\n{'=' * 70}")


step("1. What can this server do?")
capabilities = call("server/discover")["capabilities"]
if "io.modelcontextprotocol/skills" not in capabilities.get("extensions", {}):
    raise SystemExit("This server does not offer skills.")

step("2. Which skills does it have? (No instructions are loaded yet.)")
skill = call("skills/list")["skills"][0]

for number, listed in enumerate(skill["resources"], start=3):
    step(f"{number}. Read {listed['uri']} and verify it")
    content = call("resources/read", uri=listed["uri"])["contents"][0]["text"].encode()
    if not matches(content, listed):
        raise SystemExit("MISMATCH: a real app must refuse this file.")
    print("\nVerified: size and hash match the listing.")

step("5. Now change the last file by a few characters and verify it again")
tampered = content.replace(b"$37", b"$99")
if tampered == content:
    tampered = content + b"!"
print("Still accepted?!" if matches(tampered, listed) else "Rejected: the hash no longer matches, so a real app must refuse it.")
