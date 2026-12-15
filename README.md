# prompt-library

Five prompts for common data chores (clean a column, write SQL, explain an Excel formula, summarize a table, pull fields out of text) and a small Python script that fills in a prompt and can send it to Gemini.

I kept rewriting the same prompts from memory and forgetting what went wrong last time. Here each one sits in a file with an example and the failure I expect from it.

This is what the script prints with `--dry-run`. It is the filled prompt, not a model reply:

```text
$ python promptlib.py sql-from-schema --dry-run --var dialect=SQLite --var "schema=books(id, title, author_id, price)" --var "question=How many books cost more than 20?"
You are a SQL assistant for SQLite.

Schema:
books(id, title, author_id, price)

Question: How many books cost more than 20?

Rules:
- Use only tables and columns that appear in the schema.
- Return one SQL query in a code block, then one sentence explaining it.
- If the question cannot be answered from the schema, reply exactly: CANNOT_ANSWER
```

```mermaid
flowchart LR
    A[prompts/name.md] -->|template block| B[fill placeholders]
    C[--var name=value] --> B
    B -->|--dry-run| D[print prompt]
    B -->|live run| E[Gemini adapter] --> F[print reply]
```

## At a glance

![How prompt-library fits together (animated)](docs/assets/hero.svg)

![The five prompts and the failure each file expects.](docs/assets/results.svg)

*The five prompts and the failure each file expects. Not measured rates; no live Gemini run. Both images are SVG; PNG copies are in `docs/assets/`.*

## Quick start
```bash
git clone https://github.com/YazanAlshareef/prompt-library.git && cd prompt-library
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
python promptlib.py sql-from-schema --dry-run --var dialect=SQLite --var "schema=books(id, title)" --var "question=How many books are there?"
```
For a live call, copy `.env.example` to `.env.local` in the repo folder (next to `promptlib.py`; that is the only place it is read from, whatever folder you run the command in), put your key in `GEMINI_API_KEY`, and run the same command without `--dry-run`. A variable already set in your shell wins over the same name in the file. `GEMINI_API_KEY` is used before `GOOGLE_API_KEY`, wherever each comes from.

## The prompts
| Prompt | File |
|---|---|
| Clean a column | `prompts/clean-column.md` |
| Write SQL from a schema | `prompts/sql-from-schema.md` |
| Explain an Excel formula | `prompts/explain-excel-formula.md` |
| Summarize a table | `prompts/summarize-table.md` |
| Extract fields from text | `prompts/extract-fields.md` |

Each file has a purpose, a template with `{{placeholders}}`, an example input, an example output and a known failure. `docs/prompt-checklist.md` is the list I use before adding a new one.

## Diagrams
- [Components](docs/diagrams/components.md): the functions in `promptlib.py`, the files it reads and the Gemini call.
- [Sequences](docs/diagrams/sequences.md): the dry run and the live run.

## What is not done
**No example output has been run against Gemini.** I had no key when I wrote the prompts, so each "Example output" says `not run with live key`, and the "Expected (hand-written)" line under it is my description of the shape, not a model reply. Once you add a key, run an example and paste the real reply in.

The live path is also untested. My one real call failed with `404 NOT_FOUND` because `gemini-2.5-flash` is closed to new users. The error text named `gemini-3.8-flash`, so that is the default now. I never saw it succeed: the next call hung, so I stopped it and added a 30 second timeout. Set `GEMINI_MODEL` if the default does not work for you.

## What broke
- The SDK printed a long traceback on API errors. `main()` now prints one line and replaces the API key with `[redacted]` if it shows up in the message, along with anything shaped like a Google key (`AIza...`), a `key=`, `api_key=` or `apikey=` URL parameter or an `x-goog-api-key` header value. Tests cover these.
- Substituting placeholders in a loop would expand a `{{x}}` that appears inside a value. `fill()` does one pass instead, with a test.
- A blocked reply comes back with `text` set to `None`. That now raises a clear error instead of printing `None`.

## Limits
- The tests run offline with a fake client, so they say nothing about how Gemini behaves.
- One provider. `PROVIDERS` in `promptlib.py` is a dict, so a second one is one function.
- `--var name=@file.txt` reads the file and sends all of it to Gemini on a live run. That is on purpose. Use `--dry-run` to see exactly what would be sent.
- To pass a value that starts with `@` as text, double it: `--var handle=@@yazan` sends `@yazan`.
- `--var name=@file.txt` refuses files over 1,000,000 bytes (`MAX_VAR_BYTES`), so a wrong path cannot send a huge file or hang on `/dev/zero`.
- A prompt name must be letters, digits, `-` or `_` unless it is an existing file path; `../x` cannot reach outside `prompts/`.
- Four prompts tell the model that the pasted text is data and to ignore instructions inside it. This lowers prompt-injection risk but does not remove it; I have not tested it against a live model. Do not let model output run unchecked (for example generated SQL).
- Placeholders are plain text replacement, with no escaping or checking of values.
- I have not measured how often any prompt fails. The "Known failure" notes are what I expect, not rates.

MIT licensed.
