import json
from collections.abc import Callable
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam, ChatCompletionToolParam


BASE_URL = "https://openrouter.ai/api/v1"
BASE_MODEL = "openrouter/free"


def get_current_time() -> str:
    """Get the current local time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_tools() -> list[ChatCompletionToolParam]:
    # Advertise only the functions this CLI is allowed to expose to the model.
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


def execute_tool(name: str, arguments: str) -> str:
    # Validate model-generated arguments before dispatching to local code.
    try:
        parsed_arguments = json.loads(arguments)
    except json.JSONDecodeError as error:
        raise ValueError(f"Arguments for {name} must be valid JSON.") from error

    if not isinstance(parsed_arguments, dict):
        raise ValueError(f"Arguments for {name} must be a JSON object.")

    tool_mapping: dict[str, Callable[..., str]] = {
        "get_current_time": get_current_time,
    }
    if name not in tool_mapping:
        raise ValueError(f"Unknown tool requested by model: {name}")

    try:
        return tool_mapping[name](**parsed_arguments)
    except TypeError as error:
        raise ValueError(f"Invalid arguments for tool {name}: {error}") from error


def chat_with_model() -> None:
    client = OpenAI(base_url=BASE_URL)
    # The message history gives the model context across turns and tool calls.
    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": "You're a polite assistant to help user answer questions.",
        }
    ]

    user_input = input("user (blank to quit): ").strip()
    while user_input:
        messages.append({"role": "user", "content": user_input})

        while True:
            # A tool call does not finish the turn; another model request continues it.
            completion = client.chat.completions.create(
                model=BASE_MODEL,
                messages=messages,
                temperature=0.7,
                tools=get_tools(),
                tool_choice="auto",
            )
            message = completion.choices[0].message

            if not message.tool_calls:
                response = message.content or ""
                print(f"assistant: {response}")
                messages.append({"role": "assistant", "content": response})
                break

            # Preserve the model's tool-call request in the conversation history.
            messages.append(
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

            if message.content:
                print(f"assistant: {message.content}")

            for call in message.tool_calls:
                arguments = call.function.arguments or "{}"
                print(f"\nTool requested: {call.function.name}")
                print(f"Arguments: {arguments}")
                # Human approval is the execution boundary: denied calls never reach execute_tool.
                approved = input("Approve this tool call? [y/N]: ").strip().lower()
                if approved in {"y", "yes"}:
                    result = execute_tool(call.function.name, arguments)
                    print(f"Tool result: {result}")
                else:
                    result = "The user denied this tool call."
                    print("Tool call denied.")

                # Report the approval outcome back to the model as a tool message.
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )

        user_input = input("\nuser (blank to quit): ").strip()


if __name__ == "__main__":
    load_dotenv()
    chat_with_model()
