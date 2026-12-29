import os
import tempfile
import unittest

from functions.index import get_files_info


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


if __name__ == "__main__":
    unittest.main()
