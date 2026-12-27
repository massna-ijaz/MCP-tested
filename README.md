# Python MCP Agent Chatbot

This is a chatbot that uses the Model Context Protocol (MCP) to call Python tools. A FastAPI backend sends each question to a language model on Groq, the model picks a tool, and a local MCP server runs it over stdio. It is an agentic AI classroom project, written in Python.

## Architecture

`Browser -> FastAPI (Python) -> Groq -> MCP Client -> MCP Server (Python) -> Tool`

## MCP tools

| Tool | What it does |
|---|---|
| `calculate` | Works out basic arithmetic such as `(25 * 4) + 10`. It never runs Python code from the question. |
| `get_current_time` | Gives the date and time for a timezone, `Asia/Karachi` by default |
| `find_student` | Looks up the course, attendance and status of three demo students: Ali, Sara and Ahmed |

## Tech stack

Python 3.11 or newer, FastAPI, the official MCP Python SDK, the Groq API and uv.

## Files

- `app.py`: FastAPI backend, Groq agent loop and MCP client
- `mcp_server.py`: MCP server with the three tools
- `test_mcp.py`: test that lists the tools and calls one
- `index.html`: chat page
- `pyproject.toml`: Python dependencies

## Run locally

You need [uv](https://docs.astral.sh/uv/) and a Groq API key. Copy `.env.example` to `.env` and put your key in it:

```
GROQ_API_KEY=your-key
GROQ_MODEL=openai/gpt-oss-20b
```

Then start the server. The commands are the same on Windows, macOS and Linux:

```bash
uv sync --cache-dir .uv-cache
uv run --cache-dir .uv-cache uvicorn app:app --reload
```

Open <http://127.0.0.1:8000> and ask in English or Roman Urdu:

- `25 * 8 + 10 calculate karo`
- `Karachi mein abhi kya time hai?`
- `What is Ahmed's attendance?`

The `.env` file is excluded from Git, so your key stays on your computer.

## How the MCP flow works

1. Functions in `mcp_server.py` are registered with `@mcp.tool()`.
2. `app.py` starts that MCP server as a local Python process and talks to it over stdio.
3. The MCP client calls `list_tools()` so the model can see the available tools.
4. The model picks a tool and writes its arguments.
5. The MCP client calls `call_tool()` and sends the result back to the model.
6. The model turns the result into a normal sentence.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Chat page |
| GET | `/health` | Model name, and whether the API key is set |
| POST | `/chat` | Send a message with optional history and get the reply |

## FAQ

### What is MCP?

The Model Context Protocol is an open standard for connecting language models to tools and data. In this project `mcp_server.py` is the server that owns the tools, and `app.py` is the client that lists and calls them.

### How does the model decide which tool to use?

`app.py` sends the name, description and input schema of every tool to Groq along with the question. The model answers with a tool call or with plain text. One question can use up to 6 rounds of tool calls.

### How do I add my own tool?

Write a Python function in `mcp_server.py`, put `@mcp.tool()` above it and give it a docstring. The client finds it through `list_tools()`, so `app.py` stays as it is.

### Can I test the MCP server without a Groq key?

Yes. This command starts the server, lists its tools and calls `calculate`. It ends with `Tool result: Result: 110`.

```bash
uv run --cache-dir .uv-cache python test_mcp.py
```

## Author

[Massna Ijaz](https://github.com/massna-ijaz), Machine Learning Engineer and Computer Vision Researcher. Portfolio: [massna-ijaz-portfolio.vercel.app](https://massna-ijaz-portfolio.vercel.app)
