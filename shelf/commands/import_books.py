"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from shelf.models import Book
from shelf.store import ShelfError, Store

HEADER = ["title", "author"]


def register(subparsers) -> None:
    parser = subparsers.add_parser(
        "import",
        help="add books from a CSV file",
        description="Add the books in a CSV file whose header is: title,author",
    )
    parser.add_argument("file", metavar="FILE", help="CSV file with a title,author header")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(Path(args.file))
    books = store.load()
    next_id = max((book.id for book in books), default=0) + 1
    # A row is a duplicate when its exact title and author are already on
    # the shelf, including books added earlier in this import.
    seen = {(book.title, book.author) for book in books}
    lines = []
    added = skipped = 0
    for title, author in rows:
        if (title, author) in seen:
            lines.append(f'Skipped "{title}" by {author}: already on your shelf')
            skipped += 1
            continue
        seen.add((title, author))
        book = Book(id=next_id, title=title, author=author)
        next_id += 1
        books.append(book)
        lines.append(f"Added {book}")
        added += 1
    # Save once, after the whole file has been read, so a bad file
    # never leaves half an import behind.
    store.save(books)
    for line in lines:
        print(line)
    summary = f"Imported {count(added, 'book')}"
    if skipped:
        summary += f", skipped {count(skipped, 'duplicate')}"
    print(f"{summary}.")
    return 0


def read_rows(path: Path) -> list[tuple[str, str]]:
    """Read and check every row of the CSV file, or raise ShelfError."""
    try:
        # utf-8-sig also accepts the byte-order mark some spreadsheets write.
        with path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.reader(file)
            header = next(reader, None)
            if header is None or [field.strip() for field in header] != HEADER:
                raise ShelfError(f"{path}: the first line must be: title,author")
            rows = []
            for fields in reader:
                if not fields:
                    continue  # a blank line
                fields = [field.strip() for field in fields]
                if len(fields) != 2 or not all(fields):
                    raise ShelfError(
                        f"{path}, line {reader.line_num}: expected a title and an author"
                    )
                rows.append((fields[0], fields[1]))
            return rows
    except OSError as error:
        raise ShelfError(f"cannot read {path}: {error.strerror}") from error
    except (UnicodeDecodeError, csv.Error) as error:
        raise ShelfError(f"{path} is not a readable UTF-8 CSV file") from error


def count(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"
