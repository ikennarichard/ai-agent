from pathlib import Path
import subprocess
import sys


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

# the path check only limits which file runs, not what its code does. Since the agent can also write files, it could write and run code that touches anything on your computer. Only use it on projects you trust, and commit first.