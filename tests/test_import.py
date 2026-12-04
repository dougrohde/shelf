import json

from tests.support import ShelfTestCase


class ImportTestCase(ShelfTestCase):
    def write_csv(self, text: str, name: str = "books.csv") -> str:
        path = self.home / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def titles_on_shelf(self) -> list[str]:
        if not self.shelf_path.exists():
            return []
        return [book["title"] for book in json.loads(self.shelf_path.read_text())]


class ImportCommandTest(ImportTestCase):
    def test_import_onto_an_empty_shelf(self):
        csv_file = self.write_csv(
            "title,author\n"
            "Dune,Frank Herbert\n"
            '"I, Robot",Isaac Asimov\n'
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Dune by Frank Herbert",
            "Added #2 [to-read] I, Robot by Isaac Asimov",
            "Imported 2 books.",
        ])
        self.assertEqual(result.stderr, "")
        listed = self.shelf("list")
        self.assertEqual(listed.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [to-read] I, Robot by Isaac Asimov",
        ])

    def test_imported_books_follow_the_existing_ids(self):
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] Dune by Frank Herbert",
            "Imported 1 book.",
        ])
        self.assertEqual(self.titles_on_shelf(), ["Kindred", "Dune"])

    def test_spaces_around_fields_and_blank_lines_are_ignored(self):
        csv_file = self.write_csv(" title , author \n  Dune ,  Frank Herbert \n\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], "Added #1 [to-read] Dune by Frank Herbert")

    def test_a_file_with_only_the_header_imports_nothing(self):
        csv_file = self.write_csv("title,author\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 0 books.\n")


class ImportErrorTest(ImportTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Kindred", "Octavia E. Butler")
        self.before = self.shelf_path.read_text()

    def assert_fails_and_leaves_the_shelf_alone(self, result, message: str) -> None:
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("shelf: error: "), result.stderr)
        self.assertIn(message, result.stderr)
        self.assertEqual(self.shelf_path.read_text(), self.before)

    def test_a_wrong_header_is_an_error(self):
        csv_file = self.write_csv("name,writer\nDune,Frank Herbert\n")

        result = self.shelf("import", csv_file)

        self.assert_fails_and_leaves_the_shelf_alone(result, "the first line must be: title,author")

    def test_an_empty_file_is_an_error(self):
        csv_file = self.write_csv("")

        result = self.shelf("import", csv_file)

        self.assert_fails_and_leaves_the_shelf_alone(result, "the first line must be: title,author")

    def test_a_row_without_an_author_is_an_error_and_nothing_is_imported(self):
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nPiranesi,\n")

        result = self.shelf("import", csv_file)

        self.assert_fails_and_leaves_the_shelf_alone(result, "line 3: expected a title and an author")

    def test_a_row_with_too_many_fields_is_an_error(self):
        csv_file = self.write_csv("title,author\nDune,Frank Herbert,1965\n")

        result = self.shelf("import", csv_file)

        self.assert_fails_and_leaves_the_shelf_alone(result, "line 2: expected a title and an author")

    def test_a_missing_file_is_an_error(self):
        result = self.shelf("import", str(self.home / "nope.csv"))

        self.assert_fails_and_leaves_the_shelf_alone(result, "cannot read")


class ImportUsageTest(ShelfTestCase):
    def test_a_missing_file_argument_is_a_usage_error(self):
        result = self.shelf("import")

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf import", result.stderr)


class ImportDuplicateTest(ImportTestCase):
    def test_a_book_already_on_the_shelf_is_skipped(self):
        self.shelf("add", "Dune", "Frank Herbert", "--status", "reading")
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nEmma,Jane Austen\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            'Skipped "Dune" by Frank Herbert: already on your shelf',
            "Added #2 [to-read] Emma by Jane Austen",
            "Imported 1 book, skipped 1 duplicate.",
        ])
        self.assertEqual(self.titles_on_shelf(), ["Dune", "Emma"])
        listed = self.shelf("list", "--status", "reading")
        self.assertEqual(listed.stdout, "#1 [reading] Dune by Frank Herbert\n")

    def test_a_row_repeated_in_the_file_is_added_once_in_file_order(self):
        csv_file = self.write_csv(
            "title,author\n"
            "Piranesi,Susanna Clarke\n"
            "Dune,Frank Herbert\n"
            "Piranesi,Susanna Clarke\n"
            "Emma,Jane Austen\n"
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Piranesi by Susanna Clarke",
            "Added #2 [to-read] Dune by Frank Herbert",
            'Skipped "Piranesi" by Susanna Clarke: already on your shelf',
            "Added #3 [to-read] Emma by Jane Austen",
            "Imported 3 books, skipped 1 duplicate.",
        ])
        self.assertEqual(self.titles_on_shelf(), ["Piranesi", "Dune", "Emma"])

    def test_importing_the_same_file_twice_adds_nothing_the_second_time(self):
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nEmma,Jane Austen\n")
        self.shelf("import", csv_file)

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1], "Imported 0 books, skipped 2 duplicates.")
        self.assertEqual(self.titles_on_shelf(), ["Dune", "Emma"])

    def test_only_an_exact_title_and_author_match_is_a_duplicate(self):
        self.shelf("add", "Dune", "Frank Herbert")
        csv_file = self.write_csv(
            "title,author\n"
            "Dune,Brian Herbert\n"
            "dune,Frank Herbert\n"
            " Dune , Frank Herbert \n"
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #2 [to-read] Dune by Brian Herbert",
            "Added #3 [to-read] dune by Frank Herbert",
            'Skipped "Dune" by Frank Herbert: already on your shelf',
            "Imported 2 books, skipped 1 duplicate.",
        ])

    def test_a_file_of_only_duplicates_imports_nothing_and_succeeds(self):
        self.shelf("add", "Dune", "Frank Herbert")
        before = self.shelf_path.read_text()
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nDune,Frank Herbert\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1], "Imported 0 books, skipped 2 duplicates.")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.titles_on_shelf(), ["Dune"])
        self.assertEqual(self.shelf_path.read_text(), before)
