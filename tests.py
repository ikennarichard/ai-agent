import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from functions.index import MAX_CHARS, get_file_content, get_files_info


class TestGetFilesInfo(unittest.TestCase):
    def setUp(self) -> None:
        # root/
        #   work/            <- working directory
        #     hello.txt      (5 bytes)
        #     empty.txt      (0 bytes)
        #     pkg/
        #       code.py      (8 bytes)
        #     empty_dir/
        #   work_secret/     <- sibling whose name starts with "work"
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.work = os.path.join(self.root, "work")

        os.makedirs(os.path.join(self.work, "pkg"))
        os.makedirs(os.path.join(self.work, "empty_dir"))
        os.makedirs(os.path.join(self.root, "work_secret"))
        self.write("hello.txt", b"hello")
        self.write("empty.txt", b"")
        self.write(os.path.join("pkg", "code.py"), b"print(1)")

    def write(self, relative_path: str, content: bytes) -> None:
        with open(os.path.join(self.work, relative_path), "wb") as f:
            f.write(content)

    def test_defaults_to_working_directory(self) -> None:
        # Directory sizes differ between operating systems, so look them up.
        pkg_size = os.path.getsize(os.path.join(self.work, "pkg"))
        empty_dir_size = os.path.getsize(os.path.join(self.work, "empty_dir"))
        self.assertEqual(
            get_files_info(self.work),
            f"empty.txt: size=0 bytes, is_directory=False\n"
            f"empty_dir: size={empty_dir_size} bytes, is_directory=True\n"
            f"hello.txt: size=5 bytes, is_directory=False\n"
            f"pkg: size={pkg_size} bytes, is_directory=True\n",
        )

    def test_dot_is_the_working_directory(self) -> None:
        self.assertEqual(get_files_info(self.work, "."), get_files_info(self.work))

    def test_subdirectory(self) -> None:
        self.assertEqual(
            get_files_info(self.work, "pkg"),
            "code.py: size=8 bytes, is_directory=False\n",
        )

    def test_empty_directory(self) -> None:
        self.assertEqual(get_files_info(self.work, "empty_dir"), "")

    def test_parent_directory_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the working directory"):
            get_files_info(self.work, "..")

    def test_absolute_path_outside_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the working directory"):
            get_files_info(self.work, self.root)

    def test_missing_directory(self) -> None:
        with self.assertRaises(FileNotFoundError):
            get_files_info(self.work, "does_not_exist")

    def test_file_instead_of_directory(self) -> None:
        with self.assertRaises(NotADirectoryError):
            get_files_info(self.work, "hello.txt")

    def test_sibling_with_same_prefix_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the working directory"):
            get_files_info(self.work, os.path.join("..", "work_secret"))

    def test_symlink_to_outside_is_rejected(self) -> None:
        link = os.path.join(self.work, "link")
        try:
            os.symlink(os.path.join(self.root, "work_secret"), link, target_is_directory=True)
        except OSError:
            self.skipTest("creating symlinks is not permitted on this machine")
        with self.assertRaisesRegex(ValueError, "outside the working directory"):
            get_files_info(self.work, "link")


    def test_outside_paths_return_error(self) -> None:
        sibling = os.path.join("..", "work_secret")
        for path in ["..", self.root, sibling]:
            with self.subTest(path=path):
                self.assertEqual(
                    get_files_info(self.work, path),
                    f'Error: "{path}" is outside the working directory',
                )

    def test_missing_directory_or_file_returns_error(self) -> None:
        for path in ["does_not_exist", "hello.txt"]:
            with self.subTest(path=path):
                self.assertEqual(
                    get_files_info(self.work, path),
                    f'Error: Directory not found or is not a directory: "{path}"',
                )

    def test_unreadable_directory_returns_error(self) -> None:
        with patch.object(Path, "iterdir", side_effect=PermissionError("denied")):
            self.assertEqual(
                get_files_info(self.work), 'Error: Could not list ".": denied'
            )

class TestGetFileContent(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root / "work"
        (self.work / "pkg").mkdir(parents=True)
        (self.root / "secret.txt").write_text("secret", encoding="utf-8")

    def read(self, file_path: str) -> str:
        return get_file_content(str(self.work), file_path)

    def test_reads_file(self) -> None:
        (self.work / "hello.txt").write_text("héllo\nworld", encoding="utf-8")
        self.assertEqual(self.read("hello.txt"), "héllo\nworld")

    def test_reads_file_in_subdirectory(self) -> None:
        (self.work / "pkg" / "code.py").write_text("print(1)", encoding="utf-8")
        self.assertEqual(self.read("pkg/code.py"), "print(1)")

    def test_empty_file(self) -> None:
        (self.work / "empty.txt").touch()
        self.assertEqual(self.read("empty.txt"), "")

    def test_file_at_the_limit_is_not_truncated(self) -> None:
        text = "a" * MAX_CHARS
        (self.work / "lorem.txt").write_text(text, encoding="utf-8")
        self.assertEqual(self.read("lorem.txt"), text)

    def test_file_over_the_limit_is_truncated(self) -> None:
        (self.work / "lorem.txt").write_text("a" * MAX_CHARS + "b", encoding="utf-8")
        self.assertEqual(
            self.read("lorem.txt"),
            "a" * MAX_CHARS
            + f'\n[File "lorem.txt" truncated at {MAX_CHARS} characters]',
        )

    def test_outside_paths_return_error(self) -> None:
        for path in ["../secret.txt", str(self.root / "secret.txt")]:
            with self.subTest(path=path):
                self.assertEqual(
                    self.read(path),
                    f'Error: "{path}" is outside the working directory',
                )

    def test_missing_file_or_directory_returns_error(self) -> None:
        for path in ["missing.txt", "pkg"]:
            with self.subTest(path=path):
                self.assertEqual(
                    self.read(path),
                    f'Error: File not found or is not a regular file: "{path}"',
                )

    def test_binary_file_returns_error(self) -> None:
        (self.work / "image.png").write_bytes(b"\xff\xfe\x00")
        self.assertTrue(
            self.read("image.png").startswith('Error: Could not read "image.png"')
        )

if __name__ == "__main__":
    unittest.main()
