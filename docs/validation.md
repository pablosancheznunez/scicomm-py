# Validation study

Before reporting codes from a model, or measures from rules, compare them with
people. `validation/study.py` in the repository runs the whole study in five
steps and writes the tables a methods section needs.

```bash
# 1. Collect posts (Bluesky search needs an app password; YouTube a key; accounts are open)
python validation/study.py collect --query "vacunas" --query "vaccine" --since 2025-01-01 \
                                   --account agenciasinc.es
# 2. Draw a sample, stratified by platform
python validation/study.py sample --n 200
# 3. One coding sheet per person (each shuffled differently), with the codebook beside it
python validation/study.py --codebook checkworthy sheets --coders ana luis
#    ... two people code validation/work/sheets/ana.csv and luis.csv independently ...
# 4. The same posts coded by models, three runs each (local with Ollama, and/or Claude)
python validation/study.py --codebook checkworthy models --ollama qwen2.5:14b --ollama llama3.1:8b --claude
# 5. Reliability, models and rules against people, stability
python validation/study.py --codebook checkworthy evaluate
```

`evaluate` writes to `validation/work/results/`:

| File | Content |
| --- | --- |
| `reliability_people.csv` | Krippendorff's alpha (95% bootstrap interval), kappa and agreement among the people |
| `models_vs_people.csv` | Each model, and the rule baseline (`rules:claims` for check-worthiness), against the majority of people: accuracy, kappa, macro F1, alpha with people, share of failed answers |
| `per_category.csv` | Precision, recall and F1 per category |
| `stability.csv` | Whether each model gives the same codes when asked again |
| `summary.md` | All of it, with the sample and versions, ready for a methods section |

`validation/work/log.jsonl` records every step with its settings and time.
The folder is ignored by git because it holds posts of real people: share
the results and the pseudonymised sample (`sc.pseudonymise()`), not the raw
posts.

!!! tip "Design"
    Read the people's reliability first: if it is below 0.667, the codebook,
    not the model, needs work. Choose codebooks with `--codebook`
    (`checkworthy`, `science_frames`, `generic_frames`, `sentiment`,
    `purpose`), keep the codebook version fixed during the study, and report
    the model names, versions and settings with the results.
