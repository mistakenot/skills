# Context: Task 001

Codebase facts for fixing GitHub issue #554 (stale `lastrowid` after `INSERT OR IGNORE`); see [plan.html](plan.html).

## Key Files
- `sqlite_utils/db.py:4385-4400` -- single-record `last_rowid`/`last_pk` population in `Table.insert_all()`:
  ```python
  if not upsert and result is not None:
      self.last_rowid = result.lastrowid
      if (hash_id or pk) and self.last_rowid:
          row = list(self.rows_where("rowid = ?", [self.last_rowid]))[0]   # IndexError from #554
          ...
      else:
          self.last_pk = self.last_rowid
  ```
- `sqlite_utils/db.py:4309-4310` -- `last_rowid` / `last_pk` reset to `None` at the start of every `insert_all()`.
- `sqlite_utils/db.py:3900-3908` -- `build_insert_queries_and_params()` emits a single `INSERT OR IGNORE INTO ... VALUES ...` statement when `ignore=True` (non-upsert, non-replace).
- `sqlite_utils/db.py:4046-4087` -- `insert_chunk()` returns the cursor of the last executed statement (`result`); for a single ignore-insert that is the `INSERT OR IGNORE` cursor.
- `sqlite_utils/db.py:4590-4617` -- `Table.lookup()` calls `.insert(...).last_pk` (without `ignore`), so it is unaffected.
- `tests/test_create.py:944-953` -- existing `test_insert_ignore` (checks row contents only, not `last_pk`/`last_rowid`).
- `tests/test_create.py:155-165` -- existing `last_rowid` assertions.
- `docs/python-api.rst:665-667` -- documents `last_rowid` / `last_pk`.
- `docs/python-api.rst:1019` -- documents `ignore=True` for `.insert()` / `.insert_all()`.
- `docs/changelog.rst:1043` -- `last_pk` only available for single-record inserts/upserts (issue #98).

## Patterns
- Python `sqlite3` `Cursor.lastrowid` wraps `sqlite3_last_insert_rowid()`, which is **connection-wide**. After an `INSERT OR IGNORE` that inserts nothing it keeps the previous successful insert's rowid, which may come from a different table. Verified locally (Python 3.11.2, SQLite 3.40.1): after ignoring a row in `u`, `lastrowid == 1` (from table `o`) and `rowcount == 0`; a real insert gives `rowcount == 1`.
- Consequences: (a) the stale rowid is missing from the target table, giving `IndexError` (#554); (b) the stale rowid matches a *different* row in the target table, so `last_pk` is silently wrong; (c) with no `pk`/`hash_id`, `last_pk = last_rowid` = stale value.
- Tests use the `fresh_db` fixture (`tests/conftest.py`) and plain `assert`s; run with `pytest`.
- The environment has no dependencies installed (`click`, `pytest` missing). Use `just test` / `uv run pytest` (dev dependency group in `pyproject.toml:35`) and `just lint` for black/flake8/mypy/ty/cog.

## Related Tasks
- None. `docs/tasks/` did not exist before this task. Related history: #98 (limit `last_pk` to single-record inserts) and commit `811150a` (InvalidColumns on bad `pk=`).
