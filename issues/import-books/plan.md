# Plan: `shelf import FILE`

Add a command that imports books from a CSV file:

```sh
python3 -m shelf import FILE
```

Branch: `s2-import-books`

## Status

- [x] Task 1: Import new books from the CSV (commit `5a76acf`)
- [x] Task 2: Skip and report duplicates (done)

## Decisions

| Decision | Choice | Source |
| --- | --- | --- |
| Duplicate handling | Skip the row, report it, exit 0 (option 1) | Doug chose option 1 |
| What counts as a duplicate | Exact title and author already on the shelf | Doug's request |
| Rows repeated within the same file | Also duplicates: added once, then skipped | Doug confirmed |
| Matching | Case-sensitive, after trimming spaces | Claude's default, not objected to |
| Status of imported books | `to-read` | Claude's default, not objected to |
| Bad header or bad row | Exit 1, nothing imported | Claude's default, not objected to |
| Message wording | As in the examples below | Claude's proposal |

Other duplicate options that were considered: import every row anyway, stop the
whole import on a duplicate, or skip by default with an `--on-duplicate` flag.

## Task 1: Import new books from the CSV (done)

Commit `5a76acf` on `s2-import-books`.

- New file `shelf/commands/import_books.py`; no other command changed.
- The file is read with the `csv` module as UTF-8 (`utf-8-sig`, so a
  byte-order mark is accepted). Quoted titles such as `"I, Robot"` work.
- The header must be `title,author` (spaces around fields are trimmed).
- Each row becomes a `to-read` book, printed like `shelf add`:
  `Added #3 [to-read] I, Robot by Isaac Asimov`.
- A summary line ends the output: `Imported 5 books.` (`1 book` when singular).
- The shelf is loaded once and saved once, after the whole file is checked.
- Blank lines are skipped.
- Errors exit 1 with `shelf: error: …` on stderr and leave the shelf
  unchanged: missing or unreadable file, wrong or missing header, a row
  without exactly a non-empty title and author (the message names the line).
- Tests: `tests/test_import.py`, 10 tests. Full suite: 28 tests, OK.

## Task 2: Skip and report duplicates (done)

Full suite: 33 tests, OK. Importing `books.csv` twice onto a temporary
shelf gave exactly the output below.

- In `run`, keep a set of the `(title, author)` pairs already on the shelf.
  A row whose pair is in the set is skipped. Each added book joins the set,
  so a row repeated within the file is also skipped.
- Output keeps the file's order, one line per row:

  ```text
  Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin
  Skipped "A Wizard of Earthsea" by Ursula K. Le Guin: already on your shelf
  ```

- The summary mentions skips only when there are some:
  `Imported 5 books, skipped 2 duplicates.` /
  `Imported 0 books, skipped 1 duplicate.`
- Exit code stays 0.
- New tests (`ImportDuplicateTest` in `tests/test_import.py`):
  - a row matching a book already on the shelf is skipped;
  - a row repeated within the file is added once, then skipped, in file order;
  - importing the same file twice adds nothing the second time;
  - a different author, or a title differing only in case, is imported;
  - a file of only duplicates prints `Imported 0 books, skipped N duplicates.`
    and exits 0.
- Checks: full suite, then import `books.csv` twice onto a temporary shelf.

Expected result for `books.csv` on an empty shelf:

```text
Added #1 [to-read] A Wizard of Earthsea by Ursula K. Le Guin
Added #2 [to-read] Piranesi by Susanna Clarke
Skipped "A Wizard of Earthsea" by Ursula K. Le Guin: already on your shelf
Added #3 [to-read] I, Robot by Isaac Asimov
Added #4 [to-read] A Psalm for the Wild-Built by Becky Chambers
Skipped "Piranesi" by Susanna Clarke: already on your shelf
Added #5 [to-read] The Fifth Season by N. K. Jemisin
Imported 5 books, skipped 2 duplicates.
```

A second import of the same file adds nothing:
`Imported 0 books, skipped 7 duplicates.`

## Notes

- `books.csv` exists at the repo root and, identically, in `shelf/`. Both
  are untracked; the copy in `shelf/` looks like a stray.
