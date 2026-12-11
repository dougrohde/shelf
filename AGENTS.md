# shelf: contract for agents

A tiny reading-list command line in Python 3.10+, standard library only.

## Read first

1. `kb/ACTIVE.md`: what we are working on now and why. Read it before anything else.
2. `kb/decisions/`: decisions already made. Follow them; don't reopen one
   without asking.

## Where things live

- `shelf/commands/`: one module per subcommand, discovered automatically.
- `shelf/store.py`: the shelf file on disk, and its format.
- `shelf/models.py`: the `Book` record and the valid statuses.
- `tests/`: `unittest` suites; `tests/support.py` has `ShelfTestCase`.
- `scripts/stop_gate.py`: the Stop hook that runs the tests.
- `issues/<name>/plan.md`: the plan for one issue, written before the code.
- `kb/`: the current goal (`ACTIVE.md`) and decisions (`decisions/`).

## Commands

Run from this folder. Use `python3` if that is how Python 3 is called.

- Run the tool: `python -m shelf --help`
- Run the tests: `python -m unittest` (add `-v` for test names)
- Try it by hand: set `SHELF_PATH` to a temporary file first, never your real
  `~/.shelf.json`.

## Rules for a change

- Standard library only. Add no dependencies.
- A new command is a new module in `shelf/commands/` with `register(subparsers)`.
  Don't edit a shared list or other commands to add one.
- Tests use a temporary `SHELF_PATH`: subclass `ShelfTestCase` and run the CLI
  through `self.shelf(...)`. No test may read or write the real `~/.shelf.json`.
- Errors the user should see raise `ShelfError` (exit 1); invalid usage goes
  through `parser.error` (exit 2).
- Don't weaken, skip or delete a test to make the suite pass. Fix the code.

## Done means

- `python3 -m unittest` passes.
- The Stop gate passes.
- Each new behavior has a test that fails when the change is reverted.
