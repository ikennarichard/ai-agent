import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from functions.index import get_file_content, write_file

load_dotenv()
working_dir = "calculator"

def main():
    apikey= os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=apikey)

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
    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=messages,
    )

    if response is None or response.usage_metadata is None:
        print("No response received from the model.")
        return

    print(response.text + "\n")
    if verbose_flag:
        print("Prompt tokens used:", response.usage_metadata.prompt_token_count, "Response tokens:", response.usage_metadata.candidates_token_count)

# main()
print(get_file_content(working_dir, "main.py"))
print(get_file_content(working_dir, "pkg/calculator.py"))
print(get_file_content(working_dir, "/bin/cat"))

print(write_file(working_dir, "lorem.txt", "waiting for the lorem ipsum to be generated..."))
print(write_file(working_dir, "pkg/calculator.py", "print('Hello, World!')"))
print(write_file(working_dir, "/bin/cat", "cat /bin/cat"))

# whitespace counts as a token
# roles: user and model
# we store messages in list to later we will use it to keep track of the conversation