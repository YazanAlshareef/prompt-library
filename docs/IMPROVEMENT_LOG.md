# Improvement log

## 2026-11-15, cycle 1

Baseline: 16 tests pass. No linter or type checker is installed or configured.

### Done this cycle (branches awaiting review, not merged)

| Item | Branch | Result |
|---|---|---|
| Prompt name shadowed by a directory or file in the working directory (promptlib.py:86-88). Bug fix, behaviour change: a non-file argument now falls back to the bundled prompt. | fix/prompt-name-shadowing | 17 tests pass, new test fails on main |
| Warn on unused or repeated `--var` names (promptlib.py:34-44). Warnings go to stderr, stdout and exit codes are unchanged. | fix/warn-unused-vars | 18 tests pass, both new tests fail on main |
| Tests for CLI error paths and live-path wiring. Tests only. | test/cli-error-paths | 23 tests pass, promptlib.py untouched |

Each branch was reviewed on its own: tests run, diff read, commit author and message checked.

### Backlog, re-ranked

1. Missing-value error prints with Python repr quotes (promptlib.py:29, 91-93). Effort S, risk low. Changes the exception type, so tests/test_promptlib.py:18 needs a matching edit. Do after the `--var` warnings branch lands, since it edits nearby lines. Done 2026-12-12: fill raises ValueError.
2. `load_env` runs outside the error handler (promptlib.py:97). Effort S, risk low. Done 2026-12-12.
3. A value starting with `@` is always read as a file, no literal escape (promptlib.py:41-42). Effort S, risk medium.
4. No installable package, loose dependency pins, tests rely on a path hack (tests/test_promptlib.py:6, requirements-dev.txt:1). Effort M, risk medium.
5. No lint, format or type configuration, no type hints. Effort S to M, risk low. Done: ruff in CI (2026-12-10); 2026-12-12 every function in promptlib.py annotated, mypy 2.3.1 in CI (mypy.ini). No formatter configured.
6. Key redaction covers exact environment values only (promptlib.py:100-105). Effort S, risk low. Done 2026-12-12: redact() also hides AIza... key shapes, key=/api_key=/apikey= URL parameters and x-goog-api-key values.
7. README does not say `.env.local` must sit next to promptlib.py (README.md:39, promptlib.py:49). Effort S, risk low. Done 2026-12-12: README says where the file is read from and that a key already in the shell wins.

### Lessons

- Two of the three new tests in the CLI branch read `.env.local` if it exists. Patch `load_env` in every test that calls `main`.
- A worktree branch must be created from `main`, not from the current branch, or unrelated commits come along.
- Not checked: live Gemini calls, the default model name, and lint or type results.

## 2026-12-13, status update

The "Done this cycle (branches awaiting review, not merged)" heading above is out of date. Checked against main (a0791e2):

- The three cycle-1 branches are merged: prompt-name shadowing (5ad3c4c), `--var` warnings (940c31d) and the CLI error-path tests (a978e06). The warnings now live in `var_warnings()` with its own test (pull request #7).
- Backlog items 1, 2, 6 and 7 are done (pull requests #3 to #5). Item 5 is done except a formatter: ruff and mypy run in CI (#1, #6).
- Still open: item 3 (no escape for a literal value starting with `@`) and item 4 (no installable package, loose pins, the `sys.path` line in tests/test_promptlib.py).
- 29 tests pass on main.
- Still not checked: live Gemini calls and the default model name.
- Item 4 partly done after this update: pytest.ini puts the repo root on the import path (the `sys.path` line in the tests is gone) and requirements are capped below the next major versions (google-genai <4, python-dotenv <2, pytest <10). Not done: an installable package; for a one-file CLI it adds little (pull request #9).
- Item 3 done after this update: `--var name=@@text` passes the literal value `@text`; a single `@` still reads a file. Before, `@@text` tried to read a file named `@text` (pull request #10).

## 2026-12-15, hardening pass

- `--var @file` capped at 1,000,000 bytes and read in bounded form (an endless file used to hang).
- A bare prompt name is limited to `[A-Za-z0-9_-]`, so `../x` cannot read outside `prompts/`.
- Data-not-instructions rule added to four prompts (prompt-injection hygiene). Not tested against a live model.
- Dependabot added for pip and GitHub Actions.
- `pip-audit` on requirements.txt: no known vulnerabilities. 38 tests, ruff and mypy pass.
- Licence check: all five prompts and the code are original; no third-party prompt text found.
