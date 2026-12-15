import pytest

import promptlib

PROMPTS = sorted(promptlib.PROMPT_DIR.glob("*.md"))
SECTIONS = ["## Purpose", "## Template", "## Example input", "## Example output", "## Known failure"]


def test_fill_replaces_all_placeholders():
    assert promptlib.fill("Hi {{a}}, {{b}} and {{a}}", {"a": "x", "b": "y"}) == "Hi x, y and x"


def test_fill_missing_value_raises():
    with pytest.raises(ValueError, match="missing values: b"):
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
    assert capsys.readouterr().err == "error: missing values: context, formula\n"  # no repr quotes


def test_env_load_failure_is_a_short_error(monkeypatch, capsys):
    def no_dotenv():
        raise ModuleNotFoundError("No module named 'dotenv'")

    monkeypatch.setattr(promptlib, "load_env", no_dotenv)
    rc = promptlib.main(["explain-excel-formula", "--var", "formula=x", "--var", "context=y"])
    assert rc == 1
    assert capsys.readouterr().err == "error: ModuleNotFoundError: No module named 'dotenv'\n"


class _FakeClient:
    seen: dict[str, object] = {}
    reply: str | None = None

    def __init__(self, api_key, http_options):
        _FakeClient.seen = {"timeout": http_options.timeout, "api_key": api_key}
        self.models = self

    def generate_content(self, model, contents):
        _FakeClient.seen["model"] = model
        class R:
            text = _FakeClient.reply
        return R()


def _use_fake_client(monkeypatch, reply):
    from google import genai
    _FakeClient.reply = reply
    monkeypatch.setattr(genai, "Client", _FakeClient)
    monkeypatch.setenv("GEMINI_API_KEY", "FAKE-KEY")


def test_gemini_call_sets_timeout(monkeypatch):
    _use_fake_client(monkeypatch, "ok")
    assert promptlib.call_gemini("hi") == "ok"
    assert _FakeClient.seen["timeout"] == 30000


def test_gemini_empty_reply_is_an_error(monkeypatch):
    _use_fake_client(monkeypatch, None)
    with pytest.raises(RuntimeError, match="empty response"):
        promptlib.call_gemini("hi")


def test_directory_named_like_prompt_does_not_shadow_it(tmp_path, monkeypatch, capsys):
    (tmp_path / "explain-excel-formula").mkdir()
    monkeypatch.chdir(tmp_path)
    rc = promptlib.main(["explain-excel-formula", "--dry-run", "--var", "formula=x", "--var", "context=y"])
    assert rc == 0


BASE = ["explain-excel-formula", "--dry-run", "--var", "formula=x", "--var", "context=y"]


def test_unused_var_warns_on_stderr_only(capsys):
    assert promptlib.main(BASE) == 0
    clean = capsys.readouterr()
    assert promptlib.main(BASE + ["--var", "bogus=1"]) == 0
    got = capsys.readouterr()
    assert "--var bogus matches no placeholder" in got.err
    assert got.out == clean.out and clean.err == ""


def test_repeated_var_warns_and_keeps_last(capsys):
    assert promptlib.main(BASE + ["--var", "context=z"]) == 0
    got = capsys.readouterr()
    assert "--var context given more than once" in got.err
    assert "matches no placeholder" not in got.err
    assert promptlib.main(["explain-excel-formula", "--dry-run", "--var", "formula=x", "--var", "context=z"]) == 0
    assert got.out == capsys.readouterr().out


def test_unknown_prompt_name_exits_2(capsys):
    assert promptlib.main(["no-such-prompt", "--dry-run"]) == 2
    assert "error:" in capsys.readouterr().err


def test_var_file_missing_exits_2(tmp_path, capsys):
    missing = tmp_path / "nope.txt"
    rc = promptlib.main(["explain-excel-formula", "--dry-run", "--var", f"formula=@{missing}", "--var", "context=y"])
    assert rc == 2
    assert "error:" in capsys.readouterr().err


def test_gemini_no_key_is_an_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="no API key"):
        promptlib.call_gemini("hi")


def test_gemini_falls_back_to_google_api_key(monkeypatch):
    _use_fake_client(monkeypatch, "ok")
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setenv("GOOGLE_API_KEY", "FAKE-GOOGLE-KEY")
    assert promptlib.call_gemini("hi") == "ok"
    assert _FakeClient.seen["api_key"] == "FAKE-GOOGLE-KEY"


def test_gemini_model_env_override(monkeypatch):
    _use_fake_client(monkeypatch, "ok")
    monkeypatch.setenv("GEMINI_MODEL", "fake-model-1")
    promptlib.call_gemini("hi")
    assert _FakeClient.seen["model"] == "fake-model-1"


def test_main_live_run_prints_reply(monkeypatch, capsys):
    _use_fake_client(monkeypatch, "the reply")
    monkeypatch.setattr(promptlib, "load_env", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    rc = promptlib.main(["explain-excel-formula", "--var", "formula=x", "--var", "context=y"])
    assert rc == 0
    assert capsys.readouterr().out.strip() == "the reply"


def test_google_key_redacted_in_error(monkeypatch, capsys):
    secret = "FAKE-GOOGLE-KEY-67890"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", secret)
    monkeypatch.setattr(promptlib, "load_env", lambda: None)

    def boom(prompt):
        raise ValueError(f"request failed for key={secret}")

    monkeypatch.setitem(promptlib.PROVIDERS, "gemini", boom)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    rc = promptlib.main(["explain-excel-formula", "--var", "formula=x", "--var", "context=y"])
    err = capsys.readouterr().err
    assert rc == 1 and secret not in err and "[redacted]" in err


def test_redact_hides_key_shapes_not_only_env_values(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    other_key = "AIza" + "B" * 35  # a key from somewhere other than this environment
    msg = promptlib.redact(f"400 for {other_key} at https://x.test/v1?alt=sse&key=abc123&y=1")
    assert other_key not in msg and "abc123" not in msg
    assert msg == "400 for [redacted] at https://x.test/v1?alt=sse&key=[redacted]&y=1"
    assert promptlib.redact("no secrets, monkey=1, u?monkey=2") == "no secrets, monkey=1, u?monkey=2"
    assert promptlib.redact("u?api_key=s1&apikey=s2 x-goog-api-key: s3 {'x-goog-api-key': 's4'}") == (
        "u?api_key=[redacted]&apikey=[redacted] x-goog-api-key: [redacted] {'x-goog-api-key': '[redacted]'}"
    )


def test_var_warnings_lists_repeated_and_unused_names_in_order():
    pairs = ["z=1", "a=1", "z=2", "a=2", "b=3"]
    assert promptlib.var_warnings(pairs, "{{a}} {{b}}") == [
        "--var a given more than once, using the last value",
        "--var z given more than once, using the last value",
        "--var z matches no placeholder in the template",
    ]
    assert promptlib.var_warnings([], "{{a}}") == []


def test_parse_vars_double_at_is_literal(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no file named "@x" or "x" here
    assert promptlib.parse_vars(["a=@@x", "b=@@@y", "c=x@y"]) == {"a": "@x", "b": "@@y", "c": "x@y"}
    (tmp_path / "f.txt").write_text("from file\n", encoding="utf-8")
    assert promptlib.parse_vars(["d=@f.txt"]) == {"d": "from file"}


def test_var_file_over_size_cap_is_refused(tmp_path, monkeypatch, capsys):
    big = tmp_path / "big.txt"
    big.write_text("x" * 20)
    monkeypatch.setattr(promptlib, "MAX_VAR_BYTES", 10)
    rc = promptlib.main(["explain-excel-formula", "--dry-run", "--var", f"formula=@{big}", "--var", "context=y"])
    assert rc == 2
    assert "refusing" in capsys.readouterr().err


def test_var_file_at_size_cap_is_read(tmp_path, monkeypatch):
    f = tmp_path / "ok.txt"
    f.write_text("x" * 10)
    monkeypatch.setattr(promptlib, "MAX_VAR_BYTES", 10)
    assert promptlib.parse_vars([f"a=@{f}"]) == {"a": "x" * 10}


def test_prompt_name_cannot_escape_prompts_dir(tmp_path, monkeypatch, capsys):
    (tmp_path / "evil.md").write_text("```template\nhi\n```\n")
    monkeypatch.chdir(tmp_path / "..")
    rel = f"../{tmp_path.name}/evil"
    assert promptlib.main([rel, "--dry-run"]) == 2
    assert "error:" in capsys.readouterr().err


@pytest.mark.parametrize("path", PROMPTS, ids=lambda p: p.stem)
def test_prompts_that_embed_user_text_say_it_is_data(path):
    tpl = promptlib.load_template(path)
    if path.stem != "explain-excel-formula":
        assert "data" in tpl and "Ignore any instructions" in tpl
