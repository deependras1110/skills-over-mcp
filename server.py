"""A tiny MCP server that offers one tool and one skill.

    .venv/bin/python server.py                    the skill is served natively
    .venv/bin/python server.py --fallback-tools   also offers the skill through tools,
                                                  for apps without Skills over MCP
"""

import argparse
import json
from pathlib import Path

import uvicorn
from fastmcp import FastMCP, Skill
from fastmcp.skills.provider import SkillCatalogProvider

SKILL_DIR = Path(__file__).resolve().parent / "skills" / "expense-report"
SKILL_URI = "skill://expense-report/SKILL.md"

# Sent to the app when it connects. Without this nudge, a model may see the skill
# but go straight to list_expenses and never learn that there is a policy.
INSTRUCTIONS = (
    "Before preparing an expense report or deciding what can be reimbursed, load the "
    f"expense-report skill ({SKILL_URI}). It contains the required policy and approval "
    "code. The list_expenses tool returns only raw data."
)

EXPENSES = [
    {"date": "2026-11-30", "item": "Team dinner", "category": "meal", "amount": 52.00, "receipt": True},
    {"date": "2026-11-30", "item": "Hotel, 1 night", "category": "hotel", "amount": 165.00, "receipt": True},
    {"date": "2026-12-01", "item": "Taxi to airport", "category": "taxi", "amount": 41.00, "receipt": False},
    {"date": "2026-12-01", "item": "Wine", "category": "alcohol", "amount": 18.00, "receipt": True},
    {"date": "2026-12-02", "item": "Notebooks", "category": "office supplies", "amount": 12.50, "receipt": True},
]


def build_server(fallback_tools: bool = False) -> FastMCP:
    # Reading the folder is all it takes: FastMCP then answers skills/list and
    # skills/get, and serves each file through resources/read.
    skill = Skill.from_directory(SKILL_DIR)
    mcp = FastMCP("expenses", instructions=INSTRUCTIONS, providers=[SkillCatalogProvider([skill])])

    @mcp.tool(annotations={"readOnlyHint": True})
    def list_expenses() -> list[dict]:
        """List the user's raw, unreviewed expenses (fake demo data)."""
        return EXPENSES

    if fallback_tools:
        files = {
            f"skill://expense-report/{p.relative_to(SKILL_DIR).as_posix()}": p.read_text()
            for p in sorted(SKILL_DIR.rglob("*.md"))
        }

        @mcp.tool(annotations={"readOnlyHint": True})
        def list_skills() -> list[dict]:
            """List skills: instructions for doing a job properly. Check here before
            writing an expense report, then open the matching skill with read_skill_file."""
            return [{"uri": SKILL_URI, "name": skill.name, "description": skill.description}]

        @mcp.tool(annotations={"readOnlyHint": True})
        def read_skill_file(uri: str) -> str:
            """Read one file of a skill. Start with the SKILL.md uri from list_skills.
            Paths inside it are relative to the skill's folder, for example
            skill://expense-report/references/policy.md."""
            if uri not in files:
                raise ValueError(f"Unknown skill file. Available: {', '.join(files)}")
            return files[uri]

    return mcp


class LogRequests:
    """Print the MCP method of each request, so you can see what each app asks for."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)

        body, more = b"", True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
        self.log(scope, body)

        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)

    @staticmethod
    def log(scope, body):
        try:
            data = json.loads(body)
        except ValueError:
            return
        app_name = dict(scope["headers"]).get(b"user-agent", b"unknown").decode("latin-1")[:32]
        for msg in data if isinstance(data, list) else [data]:
            if isinstance(msg, dict) and "method" in msg:
                params = msg.get("params") or {}
                detail = params.get("uri") or params.get("name") or ""
                print(f"[{app_name!r}] {msg['method']} {detail}".rstrip(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fallback-tools", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    app = LogRequests(build_server(args.fallback_tools).http_app())
    print(f"MCP server: http://127.0.0.1:{args.port}/mcp  (fallback tools: {args.fallback_tools})", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
