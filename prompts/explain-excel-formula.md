# Explain an Excel formula

## Purpose
Explain what an Excel formula does, step by step, for someone who did not write it.

## Template
```template
Explain this Excel formula to a beginner.

Formula: {{formula}}
Context (what the sheet holds): {{context}}

Format:
1. One sentence: what the formula returns.
2. A numbered list: each function, innermost first, with what it does here.
3. One edge case where it returns an error or a wrong result.
```

## Example input
```text
formula: =IFERROR(INDEX(B2:B100, MATCH(F2, A2:A100, 0)), "none")
context: A = product ID, B = price, F2 = the ID being looked up
```

## Example output
not run with live key

Expected (hand-written): one summary sentence (looks up the price for the ID in F2, else "none"), a numbered list MATCH then INDEX then IFERROR, one edge case (duplicate IDs return only the first match).

## Known failure
Long nested formulas: the model sometimes explains the outer function correctly but mislabels which argument is which inside the inner ones. Check the explanation against the formula yourself.
