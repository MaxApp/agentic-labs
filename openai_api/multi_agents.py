import os
import json
import re
from collections.abc import Callable
from dotenv import load_dotenv, find_dotenv
from tavily import TavilyClient
from openai import OpenAI
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)

"""
The script build a research team 
which write a report for popular tourist destinations.
The team consists of a websearcher, a copywriter and a reviewer.
- websearcher: search the lateset hotspot for tourist destinations.
- copywriter: write a report by search results.
- reviewer: review and revise the copy, give out the polished report.
"""

BASE_URL = "https://openrouter.ai/api/v1"
BASE_MODEL = "openrouter/free"
MAX_TOOL_ROUNDS = 20


def tavily_search(query: str):
    """Search the web for the user's tourism topic."""
    return tavily_client.search(query=query, search_depth="advanced", max_results=5)


def tavily_extract(urls: list[str]):
    """Extract readable content from URLs returned by search."""
    return tavily_client.extract(urls=urls)


def get_tools_mapping() -> dict[str, Callable[..., object]]:
    return {
        "tavily_search": tavily_search,
        "tavily_extract": tavily_extract,
    }


def get_tools() -> list[ChatCompletionToolParam]:
    return [
        {
            "type": "function",
            "function": {
                "name": "tavily_search",
                "description": "Search the latest web information about tourist destinations.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Specific tourism search query.",
                        }
                    },
                    "required": ["query"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "tavily_extract",
                "description": "Extract detailed content from a list of web page URLs.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "urls": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "URLs to extract.",
                        }
                    },
                    "required": ["urls"],
                },
            },
        },
    ]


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
        result = tool_mapping[name](**parsed_arguments)
    except TypeError as error:
        raise ValueError(f"Invalid arguments for tool {name}: {error}") from error
    except Exception as error:
        raise RuntimeError(f"Tool {name} failed: {error}") from error

    return json.dumps(result, ensure_ascii=False, default=str)

def team_manager(user_input: str):
    """
    The team manager who manage the workflow, 
    assign each task to specific agent.
    """

    team_manager_prompt = f"""
    You're the team manager, your team task is to write a report 
    about the most popular tourist destinations over the world
    according to the user's demand.
    Your team consists of a websearcher, a copywriter and a reviewer.
    Their responsibility are:
    - websearch: search the latest information from internet about the topic
    - copywriter: write a draft according to the search result
    - reviewer: review and revise the draft from copywriter, give out a markdown report.

    You should decompose the task into steps and assign them to your team members to accomplish it.
    Don't directly response, just output your steps in JSON format like below:

    {{
        "steps": [
            {{
                "step": 1,
                "reasoning": "describe your decision",
                "assign_to": "websearcher"
            }},
            {{
                "step": 2,
                "reasoning": "describe your decision",
                "assign_to": "copywriter"
            }},
            {{
                "step": 3,
                "reasoning": "describe your decision",
                "assign_to": "reviewer"
            }}
        ]
    }}
    """

    messages: list[ChatCompletionMessageParam] = [{
            "role":"system",
            "content": team_manager_prompt
        },
        {
            "role": "user",
            "content": user_input
        }]

    response = openai_client.chat.completions.create(
        model=BASE_MODEL,
        messages=messages,
        temperature=0,
    )
    content = response.choices[0].message.content

    try:
        plan = json.loads(str(content))
        return plan
    except ValueError:
        raise ValueError(f"The plan is not valid format: {content}")

# websearcher
def websearcher(user_input: str):
    """
    search destinations over the world according to user's demands,
    then give out the detail description about the destination
    """

    websearcher_prompt = f"""
    You're the web content searcher, 
    get the most recent paragraphs about the popular viewsites
    according to demands. Summarize the content and return information
    as JSON format like below:

    [
        {{
            "destination": "Singapore",
            "reason": "the recommend reason",
            "avg_cost": $100
        }}
    ]

    You should use the limited tool use times, no more than {MAX_TOOL_ROUNDS}.
    You should limit your search range in 10 candidates at most.
    """

    messages :list[ChatCompletionMessageParam]= [
        {
            "role":"system",
            "content": websearcher_prompt
        },
        {
            "role": "user",
            "content": user_input
        }
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = openai_client.chat.completions.create(
            model=BASE_MODEL,
            messages=messages,
            temperature=0,
            tools=get_tools(),
            tool_choice="auto",
        )
        message = response.choices[0].message
        tool_calls = message.tool_calls

        if not tool_calls:
            content = message.content
            if not content:
                raise RuntimeError("The websearcher did not return any search results.")
            try:
                recommendations = json.loads(str(content))
            except ValueError:
                raise RuntimeError("The websearcher did not return valid JSON content")
            
            if not isinstance(recommendations, list):
                raise RuntimeError("The websearcher returned an invalid recommendation format.")
            return recommendations

        print(f"\nWebsearcher Need Tool Call: \n{tool_calls}")

        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in tool_calls
            ],
        })

        for tool_call in tool_calls:
            name = tool_call.function.name
            arguments = tool_call.function.arguments or "{}"
            try:
                print(f"\nExecuting Tool: {name}  args: {arguments}")
                result = execute_tool(name, arguments)
                print(f"\nResult: {result}")
            except (ValueError, RuntimeError) as error:
                result = json.dumps({"error": str(error)})
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    raise RuntimeError("The websearcher exceeded the tool-call limit.")

def copywriter(recommends: list[dict]):
    """
    write a draft about the recommends from websearcher in markdown format.
    """

    copywriter_prompt = """
    You're a copywriter. Turn the research recommendations into a
    clear, accurate Markdown travel report. Organize it with a title,
    introduction, destination sections, practical considerations,
    and a short conclusion. Preserve source facts and mark estimates
    clearly. Do not invent prices or availability.
    """
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": copywriter_prompt},
        {
            "role": "user",
            "content": (
                "Use this researched JSON as your only source for destination facts:\n"
                + json.dumps(recommends, ensure_ascii=False)
            ),
        },
    ]
    response = openai_client.chat.completions.create(
        model=BASE_MODEL,
        messages=messages,
        temperature=0.4,
    )
    draft = response.choices[0].message.content
    if not draft:
        raise RuntimeError("The copywriter did not produce a draft.")
    return draft

def reviewer(drafts: str):
    """
    review the drafts from copywriter.
    revise and polish it, give out the final report in markdown format.
    """

    reviewer_prompt = """
    You're a reviewer and editor. Improve the supplied Markdown draft
    for accuracy, clarity, structure, factual consistency, and useful
    practical advice. Do not add unsupported facts or remove important
    qualifications. Return only the polished final Markdown report.
    """
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": reviewer_prompt},
        {"role": "user", "content": drafts},
    ]
    response = openai_client.chat.completions.create(
        model=BASE_MODEL,
        messages=messages,
        temperature=0.2,
    )
    final_report = response.choices[0].message.content
    if not final_report:
        raise RuntimeError("The reviewer did not produce a final report.")
    return final_report


def log_role_output(role: str, output: object):
    """Print one compact output line for a role."""
    if isinstance(output, str):
        compact_output = output.replace("\r", "").replace("\n", "\\n")
    else:
        compact_output = json.dumps(output, ensure_ascii=False, default=str)
    print(f"[{role} output] {compact_output}")


def run_team(user_input: str):
    """Host the workflow and hand work between the three specialized roles."""
    plan = team_manager(user_input)
    log_role_output("team_manager", plan)

    recommendations: list[dict] = []
    draft = ""
    final_report = ""

    for step in plan["steps"]:
        role = step["assign_to"]
        if role == "websearcher":
            recommendations = websearcher(user_input)
            log_role_output(role, recommendations)
        elif role == "copywriter":
            draft = copywriter(recommendations)
            log_role_output(role, draft)
        elif role == "reviewer":
            if not draft:
                raise RuntimeError("The reviewer cannot run before the copywriter produces a draft.")
            final_report = reviewer(draft)
            log_role_output(role, final_report)

    return final_report

if __name__ == "__main__":
    load_dotenv(find_dotenv())
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    openai_client = OpenAI(base_url=BASE_URL)
    tavily_client = TavilyClient(api_key=tavily_api_key)

    user_input = input(
        "Tourist report request (blank: use the default request): "
    ).strip()
    if not user_input:
        user_input = "Give me 3 of the most valuable tourist destinations in Asia."

    report = run_team(user_input)
    print("\nFinal report:\n")
    print(report)

