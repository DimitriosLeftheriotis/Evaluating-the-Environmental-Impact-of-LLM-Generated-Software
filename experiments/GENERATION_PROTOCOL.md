# Protocol for the new generations (control experiment (d) of Section 3.8)

These generations are obtained in the public web interfaces, as the original code was (Section 3.2).
They must be independent and unedited: reviewers will judge experiment (d) on exactly that, and the
replaced Claude determinant shows what happens when a generation is not documented.

## What is generated (18 conversations, 6 already done)

| Log id | Prompts | Per model | Saved in |
|---|---|---|---|
| `eff` | `experiments/prompts_efficiency/` for optimal_bst, dinic, strassen_algorithm, bubble_sort only (timed at n = 1000, 1000, 1024, 100000). The other 17 efficiency prompts are not used | 4 | `generated_code/<model>_eff` |
| `compat` | `experiments/prompts_compatible/` (Dinic with float output, determinant as (sign, logabsdet)). **Done** on 28 Nov 2026 | 2 | `generated_code/<model>_compat` |

The generation experiment (several generations per model with the original prompts) was dropped from the
revision, so nothing is saved in `generated_code/<model>_g<k>` any more.

## Rules

1. **Same models.** GPT-4o, Claude Sonnet 5 and Gemini 3.6 Flash, in the public web interfaces with default
   settings. Check the model picker every time. If a model is no longer offered, use its closest successor and
   pass its exact name with `--ui "..."` so that the log records it.
2. **A new conversation for every prompt.** Turn off memory and personalisation, or use the temporary mode
   (ChatGPT: Temporary Chat; Claude: incognito chat; Gemini: Saved info and activity off). No custom instructions.
3. **Paste the prompt exactly.** Add nothing.
4. **Only the first answer.** No follow-ups, no regenerate, no corrections.
5. **Save the code unchanged.** If the answer has several code blocks, keep the one that defines the function.
6. **Keep failures.** A wrong or crashing answer is a result. Never replace it.
7. **Log every conversation.** The helper does this. Add the conversation link when the interface gives one.

## Using the helper

    python experiments/collect_generations.py status
    python experiments/collect_generations.py next --model claude            # all pending rows for Claude
    python experiments/collect_generations.py next --model gemini --experiment eff

For each row the helper puts the prompt on the clipboard. You paste it into a new conversation, click the
copy button of the answer's code block and press Enter. The helper saves the file at the right path, checks
that it parses and defines the function, and logs model, date, link and notes in
`generated_code/generation_log.csv`. `q` stops; the next call resumes at the first pending row.

## After collection

    python validation/validate_all.py --repo . --suite new          # correctness of every new file, all 3 sizes

Results go to `results/validation_new.csv`. Commit the code, the log and the validation results.
Timing runs on the measurement machine only (README_REVISION.md, Section 3).
