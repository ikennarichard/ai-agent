from pathlib import Path
import subprocess
import sys
from google.genai import types


MAX_CHARS = 10000
TIMEOUT_SECONDS = 30


def get_files_info(working_directory: str, directory: str = ".") -> str:
    """List the contents of a directory, one entry per line, sorted by name."""
    root = Path(working_directory).resolve()
    target = (root / directory).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{directory}" is outside the working directory'
    if not target.is_dir():
        return f'Error: Directory not found or is not a directory: "{directory}"'

    try:
        return "".join(
            f"{entry.name}: size={entry.stat().st_size} bytes, is_directory={entry.is_dir()}\n"
            for entry in sorted(target.iterdir())
        )
    except OSError as e:
        return f'Error: Could not list "{directory}": {e}'

def get_file_content(working_directory: str, file_path: str) -> str:
    """Return the text of a file, cut off after MAX_CHARS characters."""
    root = Path(working_directory).resolve()
    target = (root / file_path).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{file_path}" is outside the working directory'
    if not target.is_file():
        return f'Error: File not found or is not a regular file: "{file_path}"'

    try:
        with target.open(encoding="utf-8") as f:
            content = f.read(MAX_CHARS)
            if f.read(1):
                content += f'\n[File "{file_path}" truncated at {MAX_CHARS} characters]'
        return content
    except (OSError, UnicodeDecodeError) as e:
        return f'Error: Could not read "{file_path}": {e}'

def write_file(working_directory: str, file_path: str, content: str) -> str:
    """Write content to a file, replacing anything already in it."""
    root = Path(working_directory).resolve()
    target = (root / file_path).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{file_path}" is outside the working directory'
    if target.is_dir():
        return f'Error: Cannot write to "{file_path}" because it is a directory'

    try:
        # print(target.parent)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except OSError as e:
        return f'Error: Could not write to "{file_path}": {e}'

def run_python_file(working_directory: str, file_path: str, args: list[str] | None = None) -> str:
    root = Path(working_directory).resolve()
    target= (root/file_path).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{file_path}" is outside the working directory'
    if not target.is_file():
        return f'Error: File not found or is not a regular file: "{file_path}"'
    if target.suffix != ".py":
        return f'Error: "{file_path}" is not a python file'

    try:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(target), *(args or [])],
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS
            )
    except subprocess.TimeoutExpired:
        return f'Error: "{file_path}" took longer than {TIMEOUT_SECONDS} seconds'
    except OSError as e:
        return f'Error: could not run python file "{file_path}": {e}'

    output = f"Exit code: {result.returncode}\n"
    if result.stdout:
        output += f"STDOUT:\n{result.stdout}"
    if result.stderr:
        output += f"STDERR:\n{result.stderr}"
    if not result.stdout and not result.stderr:
        output += "No output produced"
    return output

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists the files and folders in a directory, with each one's size and whether it is a directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description='Directory to list, relative to the working directory. Defaults to ".", the working directory itself.',
            ),
        },
    ),
)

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

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes text to a file, replacing anything already in it. Creates the file and any missing folders.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path of the file to write, relative to the working directory.",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The full text to write to the file.",
            ),
        },
        required=["file_path", "content"],
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs a Python file and returns its exit code, stdout and stderr.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path of the .py file to run, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Optional command line arguments to pass to the file.",
            ),
        },
        required=["file_path"],
    ),
)

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_write_file,
        schema_run_python_file,
    ],
)


# the path check only limits which file runs, not what its code does. Since the agent can also write files, it could write and run code that touches anything on your computer. Only use it on projects you trust, and commit first.