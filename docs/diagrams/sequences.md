# Sequences

Two flows through `main()` in promptlib.py: a dry run and a live call.

Source: [promptlib.py](../../promptlib.py), [tests/test_promptlib.py](../../tests/test_promptlib.py)

## Dry run

Shows what happens with `--dry-run`: the prompt is filled and printed, with no API call.

```mermaid
sequenceDiagram
    actor U as User
    participant M as main()
    participant P as parse_vars()
    participant L as load_template()
    participant F as fill()
    U->>M: prompt name, --var, --dry-run
    M->>L: prompts/name.md
    L-->>M: template block
    M->>P: --var pairs
    P-->>M: values dict
    M->>F: template, values
    F-->>M: filled prompt
    M-->>U: print filled prompt
```

## Live run

Shows a live run: the key is read from the environment, the provider is picked from `PROVIDERS`, and errors print as one line with the key redacted.

```mermaid
sequenceDiagram
    actor U as User
    participant M as main()
    participant E as load_env()
    participant C as complete()
    participant G as call_gemini()
    participant A as Gemini API
    U->>M: prompt name, --var
    M->>M: load_template, parse_vars, fill
    M->>E: load .env.local
    M->>C: filled prompt
    C->>C: pick LLM_PROVIDER (default gemini)
    C->>G: prompt
    G->>A: generate_content (30 s timeout)
    alt reply has text
        A-->>G: text
        G-->>M: text
        M-->>U: print reply, exit 0
    else error or empty reply
        G-->>M: exception
        M-->>U: one-line error on stderr, key redacted, exit 1
    end
```
