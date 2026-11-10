# prompt-library

Five reusable prompts for everyday data tasks, plus a tiny Python script that fills a prompt template and, if you have an API key, sends it to Gemini.

| Prompt | File |
|---|---|
| Clean a column | `prompts/clean-column.md` |
| Write SQL from a schema | `prompts/sql-from-schema.md` |
| Explain an Excel formula | `prompts/explain-excel-formula.md` |
| Summarize a table | `prompts/summarize-table.md` |
| Extract fields from text | `prompts/extract-fields.md` |

Each prompt file has: purpose, template with `{{placeholders}}`, example input, example output, known failure.

## Example outputs are NOT run yet
No Gemini key was available when this was built, so every "Example output" says `not run with live key` and shows only the expected shape. No output was invented. To fill them in, add a key (below), run each example, and paste the real output.

## How an AI coding assistant helped
An AI coding assistant drafted the prompt templates, the script and the tests. I reviewed each file and can explain it (see `WALKTHROUGH.md`). It looked up the current Gemini Python SDK call (`genai.Client(api_key=...).models.generate_content`) in the library docs instead of relying on memory.

## What broke and how it was fixed
- A first test call to Gemini returned `404 NOT_FOUND`: the default model `gemini-2.5-flash` is no longer available to new users. The API message suggested `gemini-3.8-flash`, so that is now the default; override it with `GEMINI_MODEL`. I did not confirm the new default works end to end (a follow-up call hung and I stopped it).
- The SDK raised a long traceback on API errors. `main()` now catches them and prints one short error line, with any API key value replaced by `[redacted]` (tested).
- A value containing `{{x}}` could be expanded twice if substituted in a loop. `fill()` uses one regex pass, and a test covers it.

## How to run
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt   # only needed for tests
python -m pytest   # 14 tests
```
Preview a filled prompt (no API call, no key needed):
```bash
python promptlib.py sql-from-schema --dry-run --var dialect=SQLite --var "schema=books(id,title,author_id)" --var "question=How many books are there?"
```
Call Gemini: copy `.env.example` to `.env.local`, set `GEMINI_API_KEY`, then run the same command without `--dry-run`. `--var name=@file.txt` reads a value from a file. This is intentional, but it means the whole file is sent to Gemini on a live run, so never point it at a file you would not paste into a chat. `--dry-run` shows exactly what would be sent. `LLM_PROVIDER` picks the provider; only `gemini` exists today.

## Limits
- Live Gemini calls are unverified (see above).
- Only one provider. The switch is a dict in `promptlib.py`; adding another means writing one function.
- Placeholders are plain text replacement: no escaping, no validation of values.
- Prompts were not benchmarked. Treat the "Known failure" notes as starting points, not measured rates.

MIT licensed.
