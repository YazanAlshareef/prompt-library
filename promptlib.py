"""Fill a prompt template from prompts/*.md and optionally send it to an LLM."""
import argparse
import os
import re
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
PROMPT_DIR = Path(__file__).parent / "prompts"
PROMPT_NAME = re.compile(r"[A-Za-z0-9_-]+")
# a --var @file bigger than this is refused: it would be sent whole to the provider
MAX_VAR_BYTES = 1_000_000
# Google API keys ("AIza" + 35 or more characters), URL parameters key=, api_key=, api-key=,
# apikey= and the x-goog-api-key header, whatever the value
KEY_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_-]{35,}"),
    re.compile(r"(?i)(?<=[?&])((?:api[_-]?)?key=)[^&\s'\"]+"),
    re.compile(r"(?i)(x-goog-api-key['\"]?\s*[:=]\s*['\"]?)[^\s'\",}]+"),
]


def load_template(path: str | Path) -> str:
    """Return the text of the first ```template block in a prompt file."""
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(r"```template\n(.*?)\n```", text, re.S)
    if not m:
        raise ValueError(f"no ```template block in {path}")
    return m.group(1)


def placeholders(template: str) -> list[str]:
    return sorted(set(PLACEHOLDER.findall(template)))


def fill(template: str, values: dict[str, str]) -> str:
    """Replace {{name}} with values[name]. Missing names raise ValueError."""
    missing = [p for p in placeholders(template) if p not in values]
    if missing:
        raise ValueError(f"missing values: {', '.join(missing)}")
    # one-pass substitution so a value containing {{x}} is not expanded again
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def read_var_file(path: str) -> str:
    """Read a --var @file, at most MAX_VAR_BYTES, so a huge or endless file (/dev/zero) cannot hang or bill."""
    with open(path, "rb") as f:
        data = f.read(MAX_VAR_BYTES + 1)
    if len(data) > MAX_VAR_BYTES:
        raise ValueError(f"{path} is larger than {MAX_VAR_BYTES} bytes, refusing to send it")
    return data.decode("utf-8").rstrip("\n")


def parse_vars(pairs: Sequence[str]) -> dict[str, str]:
    """['a=1', 'b=@file.txt', 'c=@@x'] -> {'a': '1', 'b': <file contents>, 'c': '@x'}."""
    out: dict[str, str] = {}
    for pair in pairs:
        name, sep, value = pair.partition("=")
        if not sep or not name:
            raise ValueError(f"bad --var '{pair}', expected name=value")
        if value.startswith("@@"):  # escape: @@text is the literal value @text
            value = value[1:]
        elif value.startswith("@"):
            value = read_var_file(value[1:])
        out[name] = value
    return out


def var_warnings(pairs: Sequence[str], template: str) -> list[str]:
    """Warnings for --var names given more than once or matching no placeholder, sorted by name."""
    names = [pair.partition("=")[0] for pair in pairs]
    known = placeholders(template)
    out = []
    for name in sorted(set(names)):
        if names.count(name) > 1:
            out.append(f"--var {name} given more than once, using the last value")
        if name not in known:
            out.append(f"--var {name} matches no placeholder in the template")
    return out


def load_env() -> None:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env.local")


def call_gemini(prompt: str) -> str:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("no API key: add GEMINI_API_KEY to .env.local (or use --dry-run)")
    from google import genai
    from google.genai import types
    # 30 s limit (SDK takes milliseconds) so a stuck call fails instead of hanging
    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30000))
    # default model is unverified, set your own with GEMINI_MODEL
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    text = client.models.generate_content(model=model, contents=prompt).text
    if not text:  # .text is None when the reply was blocked or empty
        raise RuntimeError("empty response from model (possibly blocked)")
    return text


# the one adapter: add a new provider by adding an entry here
PROVIDERS: dict[str, Callable[[str], str]] = {"gemini": call_gemini}


def redact(msg: str) -> str:
    """Hide API keys in an error message: the exact env values, plus anything shaped like a key."""
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(var):
            msg = msg.replace(os.environ[var], "[redacted]")
    for pattern in KEY_PATTERNS:
        msg = pattern.sub(lambda m: (m.group(1) if m.groups() else "") + "[redacted]", msg)
    return msg


def complete(prompt: str) -> str:
    name = os.environ.get("LLM_PROVIDER", "gemini").lower()
    if name not in PROVIDERS:
        raise RuntimeError(f"unknown LLM_PROVIDER '{name}', choose from: {', '.join(PROVIDERS)}")
    return PROVIDERS[name](prompt)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prompt", help="name in prompts/ (e.g. sql-from-schema) or a path")
    ap.add_argument("--var", action="append", default=[], help="name=value or name=@file")
    ap.add_argument("--dry-run", action="store_true", help="print the filled prompt, no API call")
    args = ap.parse_args(argv)

    path = Path(args.prompt)
    if not path.is_file():
        if not PROMPT_NAME.fullmatch(args.prompt):  # a bundled name, never a path out of prompts/
            print(f"error: no such prompt or file: {args.prompt}", file=sys.stderr)
            return 2
        path = PROMPT_DIR / f"{args.prompt}.md"
    try:
        template = load_template(path)
        values = parse_vars(args.var)
        for warning in var_warnings(args.var, template):
            print(f"warning: {warning}", file=sys.stderr)
        filled = fill(template, values)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(filled)
        return 0
    try:
        load_env()  # inside the handler: a missing python-dotenv or unreadable .env.local is a short error too
        print(complete(filled))
    except Exception as e:  # network/API errors: short message, no traceback
        msg = redact(str(e))
        print(f"error: {type(e).__name__}: {msg[:300]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
