# Walkthrough: every file

- `README.md` - what the repo is, what broke, how to run, limits.
- `LICENSE` - MIT license, copyright Yazan Alshareef.
- `.gitignore` - keeps `.env.local` (your API key), caches and virtualenvs out of git.
- `.env.example` - template for `.env.local`: `LLM_PROVIDER`, `GEMINI_API_KEY`, optional `GEMINI_MODEL`. No real key.
- `requirements.txt` - `google-genai` (Gemini SDK), `python-dotenv` (reads `.env.local`), `pytest`.
- `prompts/*.md` - the five prompts. Same sections in each: Purpose, Template (in a fenced block labelled `template`, with `{{name}}` slots), Example input, Example output, Known failure. Example outputs currently say "not run with live key".
- `promptlib.py` - the script.
  - `load_template` reads the `template` block from a prompt file.
  - `fill` swaps each `{{name}}` for its value in one pass; a missing value raises an error naming it.
  - `parse_vars` turns `--var name=value` (or `name=@file`) into a dict.
  - `call_gemini` sends the text to Gemini; `PROVIDERS` and `complete` choose the provider from `LLM_PROVIDER`.
  - `main` is the command line; `--dry-run` prints the filled prompt and stops.
- `tests/test_promptlib.py` - pytest tests: filling, missing values, no double expansion, `--var` parsing, dry run, unknown provider, and a check that every prompt file has all five sections and at least one placeholder.
