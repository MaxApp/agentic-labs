import json
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam, ChatCompletionToolParam
from pydantic import BaseModel


BASE_URL = "https://openrouter.ai/api/v1"
BASE_MODEL = "openrouter/free"

load_dotenv()


def get_current_time() -> str:
    """Get the current local time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_tools() -> list[ChatCompletionToolParam]:
    return [
        {
            "type": "function",
            "function": {
                "name": "get_current_time",
                "description": "Get the current local time.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        },
    ]


def get_tools_mapping() -> dict[str, Callable[..., str]]:
    return {"get_current_time": get_current_time}


def execute_tool(name: str, arguments: str) -> str:
    try:
        parsed_arguments = json.loads(arguments)
    except json.JSONDecodeError as error:
        raise ValueError(f"Arguments for {name} must be valid JSON.") from error

    if not isinstance(parsed_arguments, dict):
        raise ValueError(f"Arguments for {name} must be a JSON object.")

    tool_mapping = get_tools_mapping()
    if name not in tool_mapping:
        raise ValueError(f"Unknown tool requested by model: {name}")

    try:
        return tool_mapping[name](**parsed_arguments)
    except TypeError as error:
        raise ValueError(f"Invalid arguments for tool {name}: {error}") from error


class UserRequest(BaseModel):
    user_prompt: str
    session_id: str | None = None


class ToolApproval(BaseModel):
    session_id: str
    tool_id: int
    approved: bool = True


@dataclass
class PendingTool:
    call_id: str
    name: str
    arguments: str


@dataclass
class ChatSession:
    messages: list[ChatCompletionMessageParam] = field(
        default_factory=lambda: [
            {
                "role": "system",
                "content": "You're a polite assistant to help user answer questions.",
            }
        ]
    )
    pending_tools: dict[int, PendingTool] = field(default_factory=dict)
    next_tool_id: int = 1
    completed_tool_ids: set[int] = field(default_factory=set)
    awaiting_response: bool = False
    lock: threading.RLock = field(default_factory=threading.RLock)


app = FastAPI()
sessions: dict[str, ChatSession] = {}
sessions_lock = threading.Lock()


def get_session(session_id: str) -> ChatSession:
    with sessions_lock:
        session = sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Unknown session_id.")
    return session


def pending_tools_response(session_id: str, session: ChatSession) -> dict[str, Any]:
    return {
        "session_id": session_id,
        "status": "approval_required",
        "pending_tools": [
            {
                "tool_id": tool_id,
                "name": tool.name,
                "arguments": tool.arguments,
            }
            for tool_id, tool in session.pending_tools.items()
        ],
    }


def continue_conversation(session: ChatSession) -> dict[str, Any]:
    client = OpenAI(base_url=BASE_URL)
    completion = client.chat.completions.create(
        model=BASE_MODEL,
        messages=session.messages,
        temperature=0.7,
        tools=get_tools(),
        tool_choice="auto",
    )

    message = completion.choices[0].message
    if message.tool_calls:
        session.messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments or "{}",
                        },
                    }
                    for call in message.tool_calls
                ],
            }
        )
        for call in message.tool_calls:
            tool_id = session.next_tool_id
            session.next_tool_id += 1
            session.pending_tools[tool_id] = PendingTool(
                call_id=call.id,
                name=call.function.name,
                arguments=call.function.arguments or "{}",
            )
        session.awaiting_response = False
        return {"status": "approval_required"}

    response = message.content or ""
    session.messages.append({"role": "assistant", "content": response})
    session.awaiting_response = False
    return {"status": "completed", "response": response}


@app.post("/request")
def user_request(request: UserRequest) -> dict[str, Any]:
    if not request.user_prompt.strip():
        raise HTTPException(status_code=422, detail="user_prompt must not be empty.")

    if request.session_id is None:
        session_id = str(uuid4())
        session = ChatSession()
        with sessions_lock:
            sessions[session_id] = session
    else:
        session_id = request.session_id
        session = get_session(session_id)

    with session.lock:
        if session.pending_tools:
            raise HTTPException(
                status_code=409,
                detail="Approve or deny pending tool calls before sending another request.",
            )
        if session.awaiting_response:
            raise HTTPException(
                status_code=409,
                detail="Resume the previous turn by retrying its /approve request.",
            )

        session.messages.append({"role": "user", "content": request.user_prompt})
        result = continue_conversation(session)

        if result["status"] == "approval_required":
            return pending_tools_response(session_id, session)
        return {"session_id": session_id, **result}


@app.post("/approve")
def approve_tool_use(approval: ToolApproval) -> dict[str, Any]:
    session = get_session(approval.session_id)

    with session.lock:
        pending_tool = session.pending_tools.get(approval.tool_id)
        if pending_tool is not None:
            if approval.approved:
                try:
                    result = execute_tool(
                        pending_tool.name, pending_tool.arguments
                    )
                except ValueError as error:
                    raise HTTPException(status_code=422, detail=str(error)) from error
            else:
                result = "The user denied this tool call."

            session.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": pending_tool.call_id,
                    "content": result,
                }
            )
            del session.pending_tools[approval.tool_id]
            session.completed_tool_ids.add(approval.tool_id)

        elif not (
            session.awaiting_response
            and approval.tool_id in session.completed_tool_ids
        ):
            raise HTTPException(
                status_code=404,
                detail="No pending tool call with this tool_id in the session.",
            )

        if session.pending_tools:
            return pending_tools_response(approval.session_id, session)

        session.awaiting_response = True
        result = continue_conversation(session)
        if result["status"] == "approval_required":
            return pending_tools_response(approval.session_id, session)
        return {"session_id": approval.session_id, **result}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
