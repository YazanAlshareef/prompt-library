# Prompt quality checklist

Run through this before adding or changing a prompt in `prompts/`.

- [ ] The purpose fits in one sentence.
- [ ] Every input is a `{{placeholder}}`; nothing real is hard-coded.
- [ ] The output format is stated (one line per input, JSON only, max N sentences).
- [ ] There is a rule for what to do when the answer is not in the input (`null`, `CANNOT_ANSWER`, `UNCHANGED:`). The model should not guess.
- [ ] The example input is small enough to check by hand.
- [ ] The example output is either real model output, or says `not run with live key`. Hand-written shapes are labelled "Expected (hand-written)".
- [ ] The known failure is something I saw or can reason about, not a generic warning.
- [ ] `python promptlib.py <name> --dry-run ...` prints the filled prompt with no `{{` left over.
- [ ] `python -m pytest` passes (it checks every prompt has the five sections).
