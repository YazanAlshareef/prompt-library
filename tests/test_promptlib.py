import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import promptlib

PROMPTS = sorted(promptlib.PROMPT_DIR.glob("*.md"))
SECTIONS = ["## Purpose", "## Template", "## Example input", "## Example output", "## Known failure"]


def test_fill_replaces_all_placeholders():
    assert promptlib.fill("Hi {{a}}, {{b}} and {{a}}", {"a": "x", "b": "y"}) == "Hi x, y and x"


def test_fill_missing_value_raises():
    with pytest.raises(KeyError, match="b"):
        promptlib.fill("{{a}} {{b}}", {"a": "1"})


def test_fill_does_not_expand_placeholder_inside_value():
    assert promptlib.fill("{{a}}", {"a": "{{b}}"}) == "{{b}}"


def test_parse_vars(tmp_path):
    f = tmp_path / "v.txt"
    f.write_text("line1\nline2\n", encoding="utf-8")
    assert promptlib.parse_vars(["a=1=2", f"b=@{f}"]) == {"a": "1=2", "b": "line1\nline2"}
    with pytest.raises(ValueError):
        promptlib.parse_vars(["novalue"])


def test_dry_run_prints_filled_prompt(capsys):
    rc = promptlib.main(["explain-excel-formula", "--dry-run", "--var", "formula==SUM(A1:A3)", "--var", "context=totals"])
    assert rc == 0
    assert "Formula: =SUM(A1:A3)" in capsys.readouterr().out


def test_unknown_provider_errors(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nope")
    with pytest.raises(RuntimeError, match="unknown LLM_PROVIDER"):
        promptlib.complete("hi")


@pytest.mark.parametrize("path", PROMPTS, ids=lambda p: p.stem)
def test_every_prompt_file_has_required_sections(path):
    text = path.read_text(encoding="utf-8")
    for s in SECTIONS:
        assert s in text
    assert promptlib.placeholders(promptlib.load_template(path))


def test_api_error_output_never_contains_key(monkeypatch, capsys):
    secret = "FAKE-KEY-12345"
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    monkeypatch.setattr(promptlib, "load_env", lambda: None)

    def boom(prompt):
        raise ValueError(f"request failed for key={secret}")

    monkeypatch.setitem(promptlib.PROVIDERS, "gemini", boom)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    rc = promptlib.main(["explain-excel-formula", "--var", "formula=x", "--var", "context=y"])
    err = capsys.readouterr().err
    assert rc == 1 and secret not in err and "[redacted]" in err


def test_load_template_without_block_raises(tmp_path):
    f = tmp_path / "bad.md"
    f.write_text("# no template here", encoding="utf-8")
    with pytest.raises(ValueError, match="no ```template block"):
        promptlib.load_template(f)


def test_main_missing_var_exits_2(capsys):
    assert promptlib.main(["explain-excel-formula", "--dry-run"]) == 2
    assert "missing values" in capsys.readouterr().err
