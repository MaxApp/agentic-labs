import json
from collections.abc import Callable
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam, ChatCompletionToolParam


BASE_URL = "https://openrouter.ai/api/v1"
BASE_MODEL = "openrouter/free"
# "google/gemma-4-26b-a4b-it:free", "~z-ai/glm-latest:free"

def get_current_time() -> str:
    """Get the current time"""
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
    return {
        "get_current_time": get_current_time
    }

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

    tool_func = tool_mapping[name]
    try:
        result = tool_func(**parsed_arguments)
    except TypeError as error:
        raise ValueError(f"Invalid arguments for tool {name}: {error}") from error

    return result


def chat_with_model():
    client = OpenAI(base_url=BASE_URL)

    user_input = input("user: ").strip()
    # history messages
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "You're a polite assistant to help user answer questions."}
    ]

    while user_input:
        messages.append({"role": "user", "content": user_input})

        while True:
            stream = client.chat.completions.create(
                model=BASE_MODEL,
                messages=messages,
                temperature=0.7,
                stream=True,
                tools=get_tools(),  # supply tools
                tool_choice="auto",
            )

            response = ""
            printed_response = False
            logged_tool_request = False
            tool_calls: dict[int, dict[str, str]] = {}
            for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    if not printed_response:
                        print("assistant: ", end="", flush=True)
                        printed_response = True
                    print(delta.content, end="", flush=True)
                    response += delta.content
                for tool_call in delta.tool_calls or []:
                    if not logged_tool_request:
                        if printed_response:
                            print()
                            printed_response = False
                        print("[assistant requested a tool]", flush=True)
                        logged_tool_request = True
                    call = tool_calls.setdefault(
                        tool_call.index, {"id": "", "name": "", "arguments": ""}
                    )
                    if tool_call.id:
                        call["id"] = tool_call.id
                    if tool_call.function:
                        if tool_call.function.name:
                            call["name"] += tool_call.function.name
                        if tool_call.function.arguments:
                            call["arguments"] += tool_call.function.arguments
            if printed_response:
                print()

            if not tool_calls:
                messages.append({"role": "assistant", "content": response})
                break

            completed_calls = [
                tool_calls[index] for index in sorted(tool_calls)
            ]
            if any(not call["id"] or not call["name"] for call in completed_calls):
                raise RuntimeError("The model returned an incomplete tool call.")

            messages.append(
                {
                    "role": "assistant",
                    "content": response or None,
                    "tool_calls": [
                        {
                            "id": call["id"],
                            "type": "function",
                            "function": {
                                "name": call["name"],
                                "arguments": call["arguments"] or "{}",
                            },
                        }
                        for call in completed_calls
                    ],
                }
            )

            # tool execution
            for call in completed_calls:
                print(f"[tool] {call['name']}", flush=True)
                result = execute_tool(call["name"], call["arguments"] or "{}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": result,
                    }
                )

        user_input = input("user: ").strip()


if __name__ == "__main__":
    load_dotenv()
    chat_with_model()