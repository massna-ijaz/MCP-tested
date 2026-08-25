"""FastAPI chatbot using Groq as the model and a local Python MCP server for tools."""

from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from groq import AsyncGroq
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI(title="Python MCP Agent Chatbot")


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)


@app.get("/")
async def home() -> FileResponse:
    return FileResponse(BASE_DIR / "index.html")


@app.get("/health")
async def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "language": "python",
        "provider": "groq",
        "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        "apiKeyConfigured": bool(os.getenv("GROQ_API_KEY")),
    }


def tool_result_text(result: object) -> str:
    parts: list[str] = []
    for item in getattr(result, "content", []):
        text = getattr(item, "text", None)
        parts.append(text if text is not None else str(item))
    return "\n".join(parts) or "Tool completed without text output."


@app.post("/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(500, "GROQ_API_KEY missing hai. .env file mein key add karein.")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(BASE_DIR / "mcp_server.py")],
        cwd=str(BASE_DIR),
    )

    messages: list[dict] = [
        {
            "role": "system",
            "content": (
                "You are an MCP classroom assistant. Reply in the user's language, including "
                "Roman Urdu. Use tools for arithmetic, current time/date, and demo student records. "
                "Never invent tool results. Briefly name the MCP tool after using it."
            ),
        },
        *[message.model_dump() for message in request.history[-8:]],
        {"role": "user", "content": request.message},
    ]

    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                listed = await session.list_tools()
                tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description or "",
                            "parameters": tool.input_schema,
                        },
                    }
                    for tool in listed.tools
                ]

                groq = AsyncGroq(api_key=api_key)
                for _ in range(6):
                    completion = await groq.chat.completions.create(
                        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                        messages=messages,
                        tools=tools,
                        tool_choice="auto",
                        temperature=0.2,
                    )
                    assistant = completion.choices[0].message
                    assistant_message: dict = {
                        "role": "assistant",
                        "content": assistant.content or "",
                    }

                    if assistant.tool_calls:
                        assistant_message["tool_calls"] = [
                            tool_call.model_dump() for tool_call in assistant.tool_calls
                        ]
                    messages.append(assistant_message)

                    if not assistant.tool_calls:
                        return {"reply": assistant.content or "Koi text response nahi mila."}

                    for tool_call in assistant.tool_calls:
                        try:
                            arguments = json.loads(tool_call.function.arguments or "{}")
                        except json.JSONDecodeError:
                            arguments = {}
                        result = await session.call_tool(tool_call.function.name, arguments)
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": tool_result_text(result),
                            }
                        )

                raise HTTPException(500, "Agent tool loop limit tak pohanch gaya.")
    except HTTPException:
        raise
    except Exception as error:
        traceback.print_exc()
        raise HTTPException(500, f"Agent error: {error}") from error
