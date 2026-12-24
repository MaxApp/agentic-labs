import os
import json
from pprint import pprint
from collections.abc import Callable
from dotenv import load_dotenv, find_dotenv
from tavily import TavilyClient
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

"""
The script build a research team 
which write a report for popular tourist destinations.
The team consists of a websearcher, a copywriter and a reviewer.
- websearcher: search the lateset hotspot for tourist destinations.
- copywriter: write a report by search results.
- reviewer: review and revise the copy, give out the polished report.
"""

# search
def tavily_search(prompts: str):
    response = tavily_client.search(prompts)
    return response

# extract
def tavily_extract(urls: list[str]):
    response = tavily_client.extract(urls)
    return response

# tool execute
def run_tool(target_tools: list[tuple[str, str]]):
    tool_result = []
    for tool_index, tool_use in enumerate(target_tools,1):
        if tool_use[0] in TOOLS:
            try:
                args = json.loads(tool_use[1])
                rs_str = TOOLS[tool_use[0]](**args)
            except Exception as ex:
                rs_str = "failed"
            
            tool_result.append(
                {
                    "tool_index": tool_index,
                    "tool_name": tool_use[0],
                    "result": rs_str
                }
            )
    return tool_result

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

    [
        {{
            "step": 1,
            "reasoning": "describe your decision",
            "assign_to": "websearcher"
        }},
        {{
            "step": 2,
            "reasoning": "describe your decision",
            "assign_to": "copywriter"
        }}
    ]
    """

    messages: list[ChatCompletionMessageParam] = [{
            "role":"system",
            "content": team_manager_prompt
        },
        {
            "role": "user",
            "content": user_input
        }]

    # print()
    # pprint(messages)
    # print()

    response = openai_client.chat.completions.create(
        model=BASE_MODEL,
        messages=messages,
        temperature=0,
    )

    return response.choices[0].message.content

# websearcher
def websearcher(user_input: str):
    """
    search the most 3 popular destinations over the world,
    then give out the detail description about the destination
    """

    websearcher_prompt = f"""
    You're the web content searcher, 
    get the most recent paragraphs about the popular viewsites
    according to demands. Summarize the content and return information
    as JSON format like below:

    [
        {{
            "viewsite": "Singapore",
            "description": "<the recommend content>",
            "avg_cost": $100
        }}
    ]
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

    response = openai_client.chat.completions.create(
        model=BASE_MODEL,
        messages=messages,
        temperature=0,
        tools=tools
    )

    return response

def copywriter(recommends: list[dict]):
    """
    write a draft about the recommends from websearcher in markdown format.
    """


    return  ""

def reviewer(drafts: str):
    """
    review the drafts from copywriter.
    revise and polish it, give out the final report in markdown format.
    """


    return ""

if __name__ == "__main__":

    BASE_URL = "https://openrouter.ai/api/v1"
    BASE_MODEL = "openrouter/free"
    
    load_dotenv(find_dotenv())
    # openai client
    openai_client = OpenAI(base_url=BASE_URL)
    # search engine
    tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

    TOOLS : dict[str, Callable] = {
        "search_tool": tavily_search,
        "extract_tool": tavily_extract,
    }

    # tools definitions
    tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "tavily_search",
                    },
                },
                {

                }
            ]

    # start from team leader
    resp = team_manager("Give me 3 most valuable tourist viewsites in Asia.")
    

