# Components

Shows the parts of promptlib.py, the files it reads, and the one external service it calls.

Source: [promptlib.py](../../promptlib.py), [prompts/](../../prompts/), [.env.example](../../.env.example)

```mermaid
flowchart LR
    user["User (CLI)"]
    subgraph repo["prompt-library"]
        main["main()"]
        lt["load_template()"]
        pv["parse_vars()"]
        fl["fill()"]
        ph["placeholders()"]
        cx["complete()"]
        prov["PROVIDERS dict"]
        gem["call_gemini()"]
        env["load_env()"]
        prompts[("prompts/*.md")]
        envfile[(".env.local")]
        varfile[("@file for --var")]
    end
    api["Gemini API (google-genai SDK)"]

    user --> main
    main --> lt
    main --> pv
    main --> fl
    fl --> ph
    lt --> prompts
    pv --> varfile
    main --> env
    env --> envfile
    main --> cx
    cx --> prov
    prov --> gem
    gem --> api
```
