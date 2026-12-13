# Walkthrough

Every file, and what it does.

**Top level**
- `README.md`: what the project is, what I could not verify, how to run it.
- `LICENSE`: MIT, in my name.
- `.gitignore`: keeps `.env.local` (where the API key goes), caches and virtualenvs out of git.
- `.env.example`: a template for `.env.local`. It has `LLM_PROVIDER`, `GEMINI_API_KEY` (empty) and `GEMINI_MODEL`, which carries a note that the default is unverified.
- `requirements.txt`: `google-genai` for Gemini and `python-dotenv` to read `.env.local`.
- `requirements-dev.txt`: `pytest`, only needed for the tests. Both files cap each package below its next major version.
- `pytest.ini`: puts the repo root on the import path so the tests can `import promptlib`.
- `ruff.toml` and `mypy.ini`: lint and type-check settings used by CI.

**`prompts/`** holds the five prompts. Each has the same sections: Purpose, Template, Example input, Example output, Known failure. The template sits in a fenced block labelled `template`, with `{{name}}` slots. Example outputs say `not run with live key`. The line starting "Expected (hand-written)" is my guess at the shape.

**`promptlib.py`** is the script.
- `load_template` pulls the `template` block out of a prompt file and raises if there is none.
- `placeholders` lists the `{{names}}` in a template.
- `fill` swaps each name for its value in a single pass and raises if a value is missing.
- `parse_vars` turns `--var name=value` (or `name=@file`, which reads the file; `name=@@text` is the literal `@text`) into a dict.
- `call_gemini` makes the API call with a 30 second timeout and raises on an empty reply.
- `PROVIDERS` and `complete` pick the provider from `LLM_PROVIDER`.
- `main` is the command line. Exit code 2 means bad input, 1 means the call failed. `--dry-run` prints the filled prompt and stops.

**`tests/test_promptlib.py`** has 30 tests, all offline. They cover filling, missing values, no double expansion, `--var` parsing, dry run, an unknown provider, key redaction, the error exit codes, the timeout and the empty reply (both with a fake client). One test checks that every prompt file has all five sections and at least one placeholder.

**`docs/prompt-checklist.md`** is a short checklist for writing a prompt.

**`.github/workflows/ci.yml`** runs `ruff check`, `mypy` and `python -m pytest -q` on every push to `main` and every pull request. It uses no secrets.
