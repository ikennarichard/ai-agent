from pathlib import Path

MAX_CHARS = 10000

def get_files_info(working_directory: str, directory: str = ".") -> str:
    """List the contents of a directory, one entry per line, sorted by name..
    """
    root = Path(working_directory).resolve()
    target = (root / directory).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{directory}" is outside the working directory.'
    if not target.exists():
        return f'Error: "{directory}" does not exist.'

    try:
        return "".join(
            f"{entry.name}: size={entry.stat().st_size} bytes, is_directory={entry.is_dir()}\n"
            for entry in sorted(target.iterdir())
        )
    except OSError as e:
        return f"Error accessing directory '{directory}': {e}"

def get_file_content(working_directory: str, file_path: str) -> str:
    root = Path(working_directory).resolve()
    target = (root / file_path).resolve()

    if not target.is_relative_to(root):
        return f'Error: "{file_path}" is outside the working directory.'
    if not target.is_file():
        return f'Error: "{file_path}" is not a file.'
    try:
        with target.open(encoding="utf-8") as f:
            content = f.read(MAX_CHARS)
            if f.read(1):
                content+= f'\n[File "{file_path}" truncated  at {MAX_CHARS} characters]'
        return content
    except OSError as e:
        return f"Error accessing file '{file_path}': {e}"