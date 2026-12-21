from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

"""
A simple chatting bot in termimal.
"""

BASE_URL = "https://openrouter.ai/api/v1"
BASE_MODEL = "openrouter/free"
#"google/gemma-4-26b-a4b-it:free", #"~z-ai/glm-latest:free",

def chat_with_model():

    client = OpenAI(base_url=BASE_URL)

    user_input = input("user: ").strip()
    # history messages
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "You're a polite assistant to help user answer questions."}
    ]

    while user_input:
        messages.append({"role": "user", "content": user_input})
        stream = client.chat.completions.create(
            model=BASE_MODEL, 
            messages=messages,
            temperature=0.7,
            stream=True,
        )

        response = ""
        print("assistant: ", end="", flush=True)
        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                print(content, end="", flush=True)
                response += content
        print()
        messages.append({"role": "assistant", "content": response})

        user_input = input("user: ").strip()


if __name__ == "__main__":
    
    # initial OPENAI_API_KEY
    _ = load_dotenv()

    chat_with_model()