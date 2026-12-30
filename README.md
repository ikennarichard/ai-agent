# AI Coding Agent

This is my solution to the [Build an AI Agent in Python](https://www.boot.dev/courses/build-ai-agent-python) course on Boot.dev. It is a small command line agent that uses Google's Gemini API to read, write and run code until it has finished the task you gave it.

## Table of contents

- [Overview](#overview)
  - [The challenge](#the-challenge)
  - [Screenshot](#screenshot)
  - [Links](#links)
- [Getting started](#getting-started)
  - [Requirements](#requirements)
  - [Setup](#setup)
  - [Usage](#usage)
  - [Running the tests](#running-the-tests)
- [My process](#my-process)
  - [Built with](#built-with)
  - [How it works](#how-it-works)
  - [Project structure](#project-structure)
  - [What I learned](#what-i-learned)
  - [Continued development](#continued-development)
  - [Useful resources](#useful-resources)
- [Safety](#safety)
- [Author](#author)

## Overview

### The challenge

Users should be able to:

- Ask the agent a question or give it a task from the command line
- Have it list files, read files, write files and run Python files
- See each function it calls while it works
- Add `--verbose` to see the arguments, results and token counts

The agent works on the project in the `calculator` folder, a small command line calculator for it to explore and fix.

### Screenshot

I changed the precedence of `+` so that `3 + 7 * 2` gave `20`, then asked the agent to fix it. It corrected the code, added a test and ran the tests to check its work.

![Terminal output of the agent fixing the calculator bug, with the tests passing and 3 + 7 * 2 returning 17](image.png)

### Links

- Repository: [github.com/ikennarichard/ai-agent](https://github.com/ikennarichard/ai-agent)

## Getting started

### Requirements

- [Python](https://www.python.org/) 3.13 or newer
- [uv](https://docs.astral.sh/uv/), which installs the packages and runs the project
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

### Setup

1. Clone the repository and go into the folder:

   ```bash
   git clone https://github.com/ikennarichard/ai-agent.git
   cd ai-agent
   ```

2. Install the packages:

   ```bash
   uv sync
   ```

3. Create a file named `.env` in the project folder and add your API key:

   ```text
   GEMINI_API_KEY=your_api_key_here
   ```

   Git ignores this file, so your key stays out of the repository.

### Usage

Read the [safety notes](#safety) first, because the agent can change files. Then put your request in quotes:

```bash
uv run main.py "how does the calculator render results to the console?"
```

Add `--verbose` after the request to see more detail:

```bash
uv run main.py "run the calculator tests" --verbose
```

### Running the tests

```bash
# Test the agent's functions
uv run tests.py

# Test the calculator
uv run calculator/tests.py
```

## My process

### Built with

- [Python](https://www.python.org/)
- [Google Gen AI SDK](https://googleapis.github.io/python-genai/), to talk to Gemini
- [python-dotenv](https://pypi.org/project/python-dotenv/), to load the API key from `.env`
- [uv](https://docs.astral.sh/uv/), to manage packages
- `unittest`, Python's built-in testing tool

### How it works

The model cannot open files or run code itself. It can only ask for a function to be called, and this program does the work:

1. Your request is sent to Gemini with a list of the available functions.
2. Gemini replies with either text or a request to call one or more functions.
3. If it asks for functions, the program runs them and sends the results back.
4. Steps 2 and 3 repeat until Gemini replies with text, or until it reaches 20 steps.

| Function | What it does |
| --- | --- |
| `get_files_info` | Lists the files and folders in a directory |
| `get_file_content` | Reads a file, up to 10,000 characters |
| `write_file` | Creates a file or replaces its contents |
| `run_python_file` | Runs a Python file, with a 30 second limit |

### Project structure

```text
ai-agent/
├── calculator/            # The project the agent works on
├── functions/
│   ├── call_function.py   # Runs the function the model asked for
│   └── index.py           # The four functions and their schemas
├── main.py                # Starts the agent and runs the loop
└── tests.py               # Tests for the four functions
```

### What I learned

**1. A schema tells the model what it can use.** The model never sees my Python code. It sees a description of each function and its arguments:

```python
schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description=f"Returns the text of a file, cut off after {MAX_CHARS} characters.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path of the file to read, relative to the working directory.",
            ),
        },
        required=["file_path"],
    ),
)
```

- `name` should match the real function, and `description` helps the model decide when to use it.
- `OBJECT` holds named arguments, `STRING` is text and `ARRAY` is a list.
- `required` lists the arguments the model must supply.
- `types.Tool` bundles all the schemas together to send to Gemini.

**2. A dictionary can store functions.** This one matches each name to its function. It also limits the model to the functions I listed:

```python
function = FUNCTIONS.get(call.name or "")
```

- There are no `()` after the function names in the dictionary, because they are being stored, not called.
- `.get()` returns `None` for an unknown name, while `FUNCTIONS[name]` would crash with a `KeyError`.

**3. `**` turns a dictionary into named arguments.** `{"directory": "pkg"}` becomes `directory="pkg"`:

```python
args = dict(call.args or {})
args["working_directory"] = WORKING_DIR
response = {"result": function(**args)}
```

- `dict(...)` makes a copy, so the model's original request is not changed.
- The working directory is set last, so the model cannot replace it with its own value.
- If the arguments are wrong, Python raises a `TypeError`. The program sends that error back so the model can try again.

**4. The model does not remember earlier messages.** The whole conversation is sent every time, so each request and its results must be added in order:

```python
messages.append(response.candidates[0].content)
# ...run the functions and collect their results...
messages.append(types.Content(role="user", parts=function_results))
```

- Gemini conversations have two roles, `user` and `model`. Function results come from my side, so they use `user`.
- The model's reply is added unchanged, because it can include hidden data that Gemini needs back.
- `response.text` is `None` when the model only asks for a function, so I check `response.function_calls` first.

**5. An agent loop needs a limit.** `for _ in range(MAX_STEPS)` stops a confused model from calling functions forever and using up the API quota.

### Continued development

Ideas I would like to work on next:

- Let the agent edit part of a file instead of rewriting all of it
- Add tests for `call_function` and the agent loop
- Choose the working directory from the command line instead of always using `calculator`

### Useful resources

- [Boot.dev: Build an AI Agent in Python](https://www.boot.dev/courses/build-ai-agent-python) - The course this project is based on.
- [Gemini API: Function calling](https://ai.google.dev/gemini-api/docs/function-calling) - Explains how the model asks for functions and receives results.
- [Python `pathlib` documentation](https://docs.python.org/3/library/pathlib.html) - Covers the tools used to check and open file paths.

## Safety

This is a learning project, not a secure tool.

- The four functions reject paths outside the `calculator` folder.
- That check does **not** limit what a Python file does once it is running. The agent can write and run code, so that code could affect anything your user account can access.
- Only use it on code you trust, and commit your work first so you can undo its changes.

## Author

- GitHub: [@ikennarichard](https://github.com/ikennarichard)
