---
id: D-0001
title: Version the shelf file (C2) before adding tags (C1)
status: accepted
decided_on: 2026-12-11
---

# D-0001: Version the shelf file (C2) before adding tags (C1)

## Context

C1 (tags) and C2 (versioning the file format) both change how books are
stored, and the code pins today's format in three places:

- `tests/test_store.py:29`, `test_the_file_is_a_json_list_of_books`, asserts
  that the file is a bare JSON list (line 34) and that each book has exactly
  the fields `id, title, author, status, added_at, finished_at` (line 36).
  C2 changes the list into a versioned file, and C1 adds a field, so both
  issues must change this test.
- `tests/test_import.py:15` reads the file as a bare list, so C2 must change
  that helper too.
- `Book.from_dict` in `shelf/models.py` calls `cls(**data)`, so any field it
  doesn't know makes the load fail. The file has no version marker, so a
  reader can't tell an old file from a new one (`shelf/store.py`).

## Options considered

1. **C1 first.** Add `tags` to the bare list now and version the file later.
   An older copy of shelf can't load a file that has `tags`, and C2 would have
   to migrate an unversioned format that has already changed once.
2. **C2 first.** Give the file a version before anything else changes, then
   add tags as a new version.
3. **Both in one change.** One migration, but one large PR that touches the
   same files and tests for two issues, so neither can be reviewed or reverted
   alone.

## Decision

Option 2: C2 goes first. The file gets a version before anything else changes,
and C1 becomes version 3 with its own migration. The reason is backwards
compatibility: every shelf file written so far must stay readable.

## Consequences

- C2 must read today's unversioned list and change the store test and the
  import test helper above.
- C1 can't start until C2 is merged. It then bumps the file to version 3,
  migrates earlier versions (a book without tags gets none), and updates the
  stored-fields assertion in `tests/test_store.py` again.
- Each later format change follows the same pattern: a new version and its
  own migration.
