from pathlib import Path


def get_files_info(working_directory: str, directory: str = ".") -> str:
    """List the contents of a directory, one entry per line, sorted by name.

    `directory` is relative to `working_directory`. Raises ValueError if it
    points outside the working directory, including through a symlink.
    """
    root = Path(working_directory).resolve()
    target = (root / directory).resolve()

    if not target.is_relative_to(root):
        raise ValueError(f'"{directory}" is outside the working directory.')

    return "".join(
        f"{entry.name}: size={entry.stat().st_size} bytes, is_directory={entry.is_dir()}\n"
        for entry in sorted(target.iterdir())
    )
