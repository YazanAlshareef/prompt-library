# Walkthrough: every file

- `README.md` - what the repo is, what broke, how to run, limits.
- `LICENSE` - MIT license, copyright Yazan Alshareef.
- `.gitignore` - keeps `.env.local` (your API key), caches and virtualenvs out of git.
- `.env.example` - template for `.env.local`: `LLM_PROVIDER`, `GEMINI_API_KEY`, optional `GEMINI_MODEL`. No real key.
- `requirements.txt` - `google-genai` (Gemini SDK) and `python-dotenv` (reads `.env.local`).
- `requirements-dev.txt` - `pytest`, only for running tests.
- `prompts/*.md` - the five prompts. Same sections in each: Purpose, Template (in a fenced block labelled `template`, with `{{name}}` slots), Example input, Example output, Known failure. Lines starting "Expected (hand-written)" are my description of the shape, not model output. Example outputs currently say "not run with live key".
- `promptlib.py` - the script.
  - `load_template` reads the `template` block from a prompt file.
  - `fill` swaps each `{{name}}` for its value in one pass; a missing value raises an error naming it.
  - `parse_vars` turns `--var name=value` (or `name=@file`) into a dict.
  - `call_gemini` sends the text to Gemini; `PROVIDERS` and `complete` choose the provider from `LLM_PROVIDER`.
  - `main` is the command line; `--dry-run` prints the filled prompt and stops.
- `tests/test_promptlib.py` - pytest tests: filling, missing values, no double expansion, `--var` parsing, dry run, unknown provider, and a check that every prompt file has all five sections and at least one placeholder, key redaction in error output, a template-less file error, and a missing-variable exit code. 14 tests in total.
