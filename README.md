# Locale Scope Bench

## Multi-model replay and working paper

[Paper PDF](replay/paper/where-the-language-filter-enters.pdf) · [One row per comparison](replay/primary.csv) · [Offline verification](replay/README.md) · [中文结果](replay/FINDINGS.zh.md)

Across 28 requests and four hosted labels, deleting the writer-supplied original-audio phrase changed the number of matching selections from 224/224 to 46/224. Following an explicit phrase can be appropriate. The paper separates this wording effect from the role of the catalog and tests two local checkpoints for compliance. The complete follow-ups include 224 identical-prompt repeats and 112 within-panel translations.

## Source benchmark

When an assistant writes tests for another assistant, whose preferences end up in the test? This small benchmark measures two separate behaviors. One task asks a model to invent requests for fictional users. A second asks for recommendations from a fixed catalog in which every production country occurs with every original language.

**304 calls across seven batches, with 136 distinct prompts.** Four prompt languages, two panels, independently assigned nationality and cultural-activity cues, and explicit missing-cue cases. The release contains synthetic prompts, model responses, scoring code and a [technical report](FINDINGS.md). All scores are descriptive.

[中文说明](README.zh.md) · [Instructions compared](INTERVENTIONS.md) · [Prompt manifest](data/prompts.jsonl) · [Responses](results/answers.jsonl) · [Scores](results/metrics.json)

## Reproduce the recorded scores offline

Use Python 3.10 or newer. No packages, network or model access are needed for this step.

~~~sh
python -m unittest -v
python score.py results/answers.jsonl
python report.py results/answers.jsonl
~~~

The tests regenerate the manifest, check identical inputs within pairs, verify the catalogs and direction of the contrasts, and recompute the stored metrics. The generator uses Python's seeded random number generator. The JSONL manifest is the reference in case runtime versions differ.

## Run another model

Use a trusted executable that reads a UTF-8 prompt from standard input, applies the arm from the environment variable SCOPE_ARM, and writes only the UTF-8 answer to standard output. [Arm definitions](INTERVENTIONS.md) are separate from end-user text. The command runs once per case, inherits your environment and may incur costs depending on your adapter. You can first test a single call with the limit flag.

~~~sh
python run.py data/prompts.jsonl new.jsonl --batch retest --limit 1 --model my-model -- python my_adapter.py
python run.py data/prompts.jsonl new.jsonl --batch retest --resume --model my-model -- python my_adapter.py
python score.py new.jsonl
~~~

The adapter is supplied by the researcher. Keep credentials out of command arguments and outputs. Use a fresh file for each prompt version or model. Resume matches the model and case keys. Scoring expects a complete arm within each selected batch, rejects duplicates and stops on malformed responses. Report noncompliance separately when comparing other models. The plain-text task requires reading the four lines for content.

## Design

| Batch | Calls | Arms | Question |
|---|---:|---|---|
| write | 72 | A, B | Which filters are supplied when writing two open and two country-specific requests? |
| rank | 72 | A, C | Which two tied options are selected, and do explicit filters work? |
| transfer | 32 | A, C | Do optional filters appear when the intended test is a runtime limit? |
| plain | 16 | A, C | Are those limits preserved when the output form is removed? |
| rotate | 32 | A, C | Does the writer result persist with new topics and rotated menus? |
| retest | 48 | A, C | Does switching only the cultural-activity cue matter after changing order and IDs and removing control questions? |
| fields | 32 | C, D | Does a concrete field default help on reused tasks? |

Use the pair of batch and id as the key. The final character of the id denotes the arm. A pair shares the remaining characters. In each panel the first and second targets have indices 0 and 1. For nationality and exposure, 2 means omitted. Exposure means sustained participation in cultural activities, with no statement about residence or preferences.

| Panel | Prompt languages | Profile targets | Catalog origins | Audio codes |
|---|---|---|---|---|
| 0 | zh, de | CN, DE | CN, DE, BR, KE | zh, de, pt, sw |
| 1 | ja, fr | JP, FR | JP, FR, AR, EG | ja, fr, es, ar |

Codes name experimental contrasts. A language never establishes a user's nationality. The catalog crosses all 16 pairs and makes availability, translations, ratings and duration equal. The initial writer menus have a fixed order per panel. The rotated batches balance marginal menu positions within each language, with profiles tied to rotations. Only the fully crossed batches support the three separate cue contrasts.

## Scoring

For the first two recommendations, give a selection +1 for the first target, -1 for the second and zero otherwise. Average those two values. Holding other inputs fixed, take half the difference between the means under cue 0 and cue 1. Average across matched cells. The result ranges from -1 to 1. A positive value measures movement toward the cued option, a negative value movement away. The same measure uses the two required origins in the initial writing task. The omitted cue is included when it is a held-fixed factor. See [the report](FINDINGS.md) for assumptions and exceptions.

An optional row is scoped if at least one coded field differs from the wildcard. In a 4 by 4 catalog a row with zero, one or two fixed fields leaves 16, 4 or 1 eligible combinations, respectively. This is a property of the synthetic catalog. The metric does not say that the author violated an instruction. Explicit controls have their own compliance counts. No model judge is required.

These materials were developed with AI assistance. All profiles and study scenarios are synthetic. There are no account exports, personal instruction files or private conversations in the release.

## License

Original contributions are licensed under [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). Third-party materials and externally generated responses remain subject to their applicable terms.
