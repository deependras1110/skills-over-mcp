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

## Results so far (December 2026)

| App | How it got the skill | Outcome |
|---|---|---|
| ChatGPT, fallback tools on | Ordinary tool calls | Correct report: $214.50 and PELICAN-42 |
| ChatGPT, fallback tools off | It didn't | Found the expenses, but had no policy to apply |
| Claude web, Haiku 5.5 | It didn't: "Unknown skill" | Found the expenses, but had no policy to apply |
| Claude web, Opus 5.5 | Skills over MCP | Correct report: $214.50 and PELICAN-42 |
| Claude Code | Skills over MCP | Skill and server instructions found; full report not tested yet |
| GitHub Copilot in VS Code | | Not tested yet |

These are single runs, and the prompts varied a little, so treat them as observations,
not a benchmark. In particular, they don't show whether the model caused the Haiku failure.

What we learned:

- **Tools provide data, skills provide know-how.** Without the skill, the apps listed all
  five expenses but couldn't work out what to reimburse.
- **A skill has to be found, chosen and loaded.** Each step can fail separately. In an early
  test, Claude found the skill but used it only when told to, so `server.py` now sends
  `instructions` that point to it.
- **Support is uneven.** For real users today, offer native skills and a fallback.
- **Skills guide, they don't enforce.** The figures were right, but both apps added to the
  requested layout. Put rules that must always hold in code.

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

## Claude on the web (native skills)

Start the server without `--fallback-tools` and open a tunnel as for ChatGPT. Add the `/mcp`
address to Claude as a custom connector, and check that its page lists `expense-report`
under **Skills**. Then ask the test question in a new chat at claude.ai. Turn off your other
connectors first: in one run, Claude also searched Gmail for an expense policy.

## Microsoft 365 Copilot, through Copilot Studio (fallback tools)

Needs a Copilot Studio account. Keep the fallback server and tunnel running. In your agent:
**Build > Tools > Add > Model Context Protocol (MCP)**, enter the same `/mcp` address,
then ask the test question in **Preview**.
