import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from functions.call_function import call_function
from functions.index import available_functions

load_dotenv()
MAX_STEPS=20

def main():
    apikey= os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=apikey)
    system_prompt = """
    You are a helpful AI coding agent.

    When a user asks a question or makes a request, make a function call plan. You can:

    - List files and directories
    - Read file contents
    - Write or overwrite files
    - Run Python files with optional arguments

    All paths must be relative to the working directory. Do not mention the working directory in function calls, because it is added automatically.
    """

    if len(sys.argv) < 2:
        print("Please provide a prompt as a command line argument.")
        sys.exit(1)

    verbose_flag = False

    if len(sys.argv) > 2 and sys.argv[2] == "--verbose":
        verbose_flag = True
        
    prompt = sys.argv[1]
    
    messages = [
        types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    ]

    for _ in range(MAX_STEPS):
        response = client.models.generate_content(
            model='gemini-3.5-flash-lite',
            contents=messages,
            config=types.GenerateContentConfig(
            tools=[available_functions],
            system_instruction=system_prompt
            )
        )
        if verbose_flag and response.usage_metadata:
            print("Prompt tokens used:", response.usage_metadata.prompt_token_count, "Response tokens:", response.usage_metadata.candidates_token_count)

        if not response.candidates or not response.candidates[0].content:
            print("No response received from the model.")
            sys.exit(1)

        if not response.function_calls:
            print(response.text)
            return

        messages.append(response.candidates[0].content)

        function_results = []
        for call in response.function_calls:
            part = call_function(call, verbose_flag)
            function_results.append(part)
            if verbose_flag:
                print(f"-> {part.function_response.response}")

        messages.append(types.Content(role="user", parts=function_results))

    print(f"Stopped: no final answer after {MAX_STEPS} steps.")
    sys.exit(1)

if __name__ == "__main__":
    main()