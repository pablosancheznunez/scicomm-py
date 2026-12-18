# AI assistants (MCP)

scicomm can be used by an AI assistant, such as Claude, through the
[Model Context Protocol](https://modelcontextprotocol.io). The assistant then
gathers posts, asks the ready questions of the studio and saves the answers,
while every step is written as Python code you can check and run again
without it.

```bash
pip install "scicomm[mcp]"
scicomm mcp          # the assistant starts this; you do not need to
```

In Claude Desktop, add it to `claude_desktop_config.json`:

```json
{"mcpServers": {"scicomm": {"command": "scicomm", "args": ["mcp"]}}}
```

In Claude Code: `claude mcp add scicomm -- scicomm mcp`.

Keys and passwords never pass through the conversation: the server reads
`BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD` and `YOUTUBE_API_KEY` from the
environment, as the package does.

## Tools

| Tool | What it does |
|---|---|
| `load_example` | Loads the 360 invented example posts |
| `search_bluesky`, `bluesky_thread` | A Bluesky search, or a thread with its replies |
| `mastodon_hashtag` | A hashtag on a Mastodon server |
| `search_youtube` | YouTube videos, optionally with their comments |
| `search_news` | Recent headlines from Google News |
| `read_files` | Exported posts (TikTok, Meta, X, Reddit, Media Cloud...) |
| `summary` | How many posts, platforms, dates, busiest accounts |
| `questions` | The ready questions |
| `answer` | Runs a question: tables and methods text |
| `save_answer` | Writes the results pack (report, Excel, code, methods) |
| `methods` | The methods text of everything done |
| `script` | The Python code of everything done |

The server keeps one set of posts per conversation, in memory, on your
computer. The tools are methods of `scicomm.mcp_server.Assistant`, which works
without the MCP library too.
