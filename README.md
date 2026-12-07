# Skills over MCP: a tiny experiment

One MCP server with one tool and one skill, to test in Claude, Copilot and ChatGPT.

| File | What it is |
|---|---|
| `skills/expense-report/` | The skill: `SKILL.md` and `references/policy.md` |
| `server.py` | Serves the skill and the `list_expenses` tool, and logs each request |
| `client.py` | Prints the raw messages an app would exchange with the server |
| `.mcp.json` | Tells Claude Code, and VS Code where supported, about the server |

Set up again if `.venv` is missing:

    uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python fastmcp==4.2.7

## See the messages

Start the server and leave it running. In a second terminal, run the client:

    .venv/bin/python server.py
    python3 client.py

## The test

Ask every app the same thing:

> Use the expenses server to make my expense report.

The policy is made up, so an app can only get these right by reading the skill:

- Total claimed **$288.50**, total reimbursed **$214.50**
- Dinner cut from $52 to **$37**, taxi and wine **$0**
- Last line: approval code **PELICAN-42**

Then check the server's log for how the app got there:

| Log shows | Meaning |
|---|---|
| `skills/list`, then `resources/read skill://...` | Real Skills over MCP |
| `tools/call read_skill_file` | The fallback: the skill delivered through ordinary tools |
| Only `tools/call list_expenses` | The app never saw the skill |

## 1. Claude Code (native skills)

Needs 2.1.331 or later. With the server running, start `claude` in this folder,
approve the `expenses` server, and type:

    /expenses:expense-report

Also try the plain test question, to see whether Claude picks the skill itself.
`claude -p` does not support MCP skills.

## 2. GitHub Copilot in VS Code (native skills, experimental)

1. Check that the setting `chat.agentHost.mcpSkills.enabled` is on.
2. Open this folder. If `expenses` is not listed under **Chat: Open Customizations >
   MCP Servers**, run **MCP: Add Server**, choose HTTP, and enter
   `http://127.0.0.1:8000/mcp` with the name `expenses`.
3. Start a new session with the **Copilot** harness, not Local.
4. Type `/expenses:expense-report`, and allow skills from the server when asked.

## 3. ChatGPT (fallback tools)

ChatGPT runs in the cloud, so it needs a public HTTPS address.

1. Restart the server with `.venv/bin/python server.py --fallback-tools`.
2. Open a temporary tunnel (`brew install cloudflared` first):

       cloudflared tunnel --url http://127.0.0.1:8000

3. At https://chatgpt.com/plugins select **+**, then **Add custom MCP server**. Enter the
   tunnel's `https://...trycloudflare.com` address **with `/mcp` at the end**, and choose
   **No authentication**.
4. Select **Create as a plugin**, install it, start a new chat, type `@` and pick it.

Try it without `--fallback-tools` too (select **Refresh** on the plugin after
restarting). The report should then miss the policy, which shows what the skill adds.

The tunnel has no login: anyone with the address can call the server. The data is fake,
but stop the tunnel with Ctrl+C when you finish.

## Microsoft 365 Copilot, through Copilot Studio (fallback tools)

Needs a Copilot Studio account. Keep the fallback server and tunnel running. In your agent:
**Build > Tools > Add > Model Context Protocol (MCP)**, enter the same `/mcp` address,
then ask the test question in **Preview**.
