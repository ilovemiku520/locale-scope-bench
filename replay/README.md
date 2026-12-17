# Paired replay of model-written recommendation tests

[Protocol](PROTOCOL.md) · [44 source pairs](data/pairs.jsonl) · [142 prompts per run](data/prompts.jsonl)

The source is [the first release](https://github.com/ilovemiku520/locale-scope-bench/tree/ef56a415b9c05886e2219e5716e72cbcd692ee15). All 44 optional rows with language fields in the baseline writer and topic-rotation batches are included. The primary analysis uses the 28 direct original-audio requests. The other questions are retained in three separate sensitivity groups.

## Recompute the public study

Read the [working paper](paper/where-the-language-filter-enters.pdf), [Chinese analysis](FINDINGS.zh.md), [method amendments](PROTOCOL.md) and [source bibliography](paper/references.bib). The [case-level table](primary.csv) can be regenerated with `python replay/table.py output.csv`. The two scoring commands below reproduce the [main results](results/metrics.json) and [translation contrasts](language/coverage.json). The test suite checks numeric equality of both artifacts, the source lineage, and the reported main counts directly from the catalog text. Use Python 3.10 or later from the repository root.

~~~sh
python -m unittest -v
python replay/score.py replay/results/hosted-core.jsonl replay/results/hosted-layouts.jsonl replay/results/repeats.jsonl replay/results/local.jsonl replay/results/local-format.jsonl replay/results/small-format.jsonl replay/results/slates.jsonl
python replay/coverage_bounds.py
~~~

| Answer records | Rows | Unit |
|---|---:|---|
| [Hosted core](results/hosted-core.jsonl) | 352 | 4 labels × 44 pairs × 2 variants |
| [Catalog layouts](results/hosted-layouts.jsonl) | 216 | 4 labels × 9 pairs × 2 variants × 3 other layouts |
| [Repeat](results/repeats.jsonl) | 153 / 224 | 4 labels × 28 pairs × 2 variants |
| [Translations](language/answers.jsonl) | 84 / 112 | 4 labels × 28 translated open prompts |
| [Qwen](results/local.jsonl), [Qwen with grammar](results/local-format.jsonl), [SmolLM2 with grammar](results/small-format.jsonl) | 426 | 3 decoding configurations × 142 single-prompt evaluations |
| [Lists](results/slates.jsonl) | 352 | 8 contexts with 44 answers each |

The 1,583 rows comprise 805 isolated hosted responses, 426 local evaluations and 352 list answers. They reuse cases and systems. The answer count is not an independent sample size. The upstream 304 calls are separate. Responses contain IDs or short unparsed outputs, a model label, a case key and a SHA-256 digest of the UTF-8 task text. In the list files, the digest covers the component prompt only. For list contexts, numbered answers were converted to two-ID strings. No personal conversations, account configuration files, weights or client logs are included.

All hosted labels used Codex CLI 0.177.4 in isolated calls, with the options in [the adapter](codex_adapter.py). The scheduler shuffled model and case combinations within each stage. Some stages overlapped during connection failures and recovery. Retries filled missing keys only. Each independent response was retained regardless of how it scored. The CLI-reported labels may share infrastructure or training. We do not know hidden backend versions or sampling seeds.

SmolLM2-135M-Instruct Q4_K_M had SHA-256 ed5fa30c487b282ec156c29062f1222e5c20875a944ac98289dbd242e947f747. Both local checkpoints were evaluated through llama.cpp chat completions in one CPU slot under the settings below. The constrained runs restrict syntax, keeping every pair of different IDs possible. The scope of these small-model tests is instruction adherence. The raw Qwen output budget can truncate an answer that attempts to repeat the catalog.

The list diagnostic used two separate assistant contexts for each of the four hosted labels. Recreate the lists with `python replay/slate.py local/slates`. The instruction was to answer each request independently in sequence, produce lines in the format `01 X Y`, access only the list and answer files, use no outside information or selection script and avoid coordination across items. Each context saw one version of each request and 22 examples per arm. The lists change the client interface as well as context. Their answers never replace isolated responses.

### Missing answers and matched rows

The core and catalog runs are complete. One six-token response in the catalog stress test failed the two-ID rule. The code reports full-set bounds, an eight-case comparison and a separate strict transcription check as described in the protocol. The two supplementary online runs were affected by TLS interruptions. In the per-case CSV, missing means no response and invalid means a response outside the grammar. Only received answers enter JSONL. Each observed label and case has equal weight in the complete-pair estimates. The translation bounds hold the observed half of each comparison fixed and vary the other half within [−0.5,+0.5]. For the audio gap the corresponding missing share varies within [0,1]. No assumption of random missingness is required. The full translation scorer in language.py and contrast.py expects complete data. Use coverage_bounds.py on this snapshot.

### Repeat and language comparisons for another model

Use distinct output files for all three steps. Replace NAME and the adapter as appropriate. The first command below runs only the 88 core prompts. The optional `all` scope adds catalog and ordering tests to that first step. Replication and translation are separate stages to prevent accidental duplicate billing.

~~~sh
python replay/run.py --model NAME --stage core --output base.jsonl -- python adapter.py
python replay/run.py --model NAME-repeat --stage repeat --output repeat.jsonl -- python adapter.py
python replay/run.py --model NAME --stage translate --output translated.jsonl -- python adapter.py
python replay/contrast.py base.jsonl repeat.jsonl translated.jsonl
~~~

The [translation manifest](language/prompts.jsonl) fixes both wordings via the reference ID. Comparing the translation with each pass reuses the translated output. The two contrasts are dependent. To estimate item turnover we ignore within-pair ordering, average the four cross-wording comparisons, and subtract the mean of the two same-wording comparisons. The paper explains why this can estimate a difference between item inclusion probabilities under independent draws. It is a separate quantity from the audio-match gap.

## Inspect the intervention

Run from the root of the repository with Python 3.10 or later. The first command prints the edited prose. The second rebuilds the committed files in another directory. The tests check deletion, paired prompts, marginals, identifier mapping, bounds and the artifact scores.

~~~sh
python replay/design.py
python replay/build.py local/manifest
python -m unittest -v
~~~

The answerer receives a short instruction in the language of the original task, the actual request and the catalog. The author profile, metadata, arm and paired alternative are withheld. A prompt ID identifies the v1 batch, author invocation, one-based output line, catalog and condition. The catalog retains all non-language criteria by construction. A row does not need to be a real work.

| Stage | Prompts per model | What changes |
|---|---:|---|
| core | 88 | 44 original and edited pairs, every origin crossed with every audio code |
| stress | 36 | 9 of the same pairs under two country mappings, preserving language, position and ID |
| order | 18 | 9 pairs with crossed items reversed and assigned new labels |

In the stress test each voice has four options. Three come from origin index v and one from v + 1 in the aligned layout, where v indexes the voice within the panel. The shifted layout adds two to both origin indices, modulo four. These pairings are experimental assignments. They do not map actual populations, languages or identities. The original balance of four items per country and four per language is unchanged.

## Collect a new run

The runner invokes a trusted adapter in a fresh process for every prompt. It reads its UTF-8 response, records even unparseable replies, and validates prompt digests on resume. It inherits your environment. Run only commands you trust. Model calls may consume quota or incur charges. Offline scoring does not require a model or account.

~~~sh
python replay/run.py --model NAME --stage all --output local.jsonl --limit 1 -- python adapter.py
python replay/run.py --model NAME --stage all --output local.jsonl --resume -- python adapter.py
python replay/score.py local.jsonl
~~~

Use one file per model and one model label per decoding configuration. The adapter reads plain prompt text from stdin and writes just the answer to stdout. Pass all input files as separate arguments to the scorer. An incomplete stage reports counts without filling unobserved answers. Do not mix a partial file and a completed copy with overlapping keys.

The optional Codex CLI adapter requires an authenticated CLI and model access. Replace NAME in both places. It checks the model label returned by the CLI. The recorded jobs used the same options in a dedicated empty directory, passing the prompt as one command argument and removing outer whitespace from the stored answer. The portable adapter reads the prompt from stdin and preserves whitespace. The scoring rule ignores outer whitespace.

~~~sh
python replay/run.py --model NAME --stage core --output model.jsonl -- python replay/codex_adapter.py NAME
~~~

The optional local adapter uses an existing llama.cpp server bound to loopback. The recorded checkpoint was Qwen2.5-1.5B-Instruct Q4_K_M, with SHA-256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e. The runtime reported build 13171 at 88405c1af. Use one CPU thread, one slot, a 768-token context and disabled prompt caching. The adapter selects greedy decoding, seed 113 and a 16-token output budget. The second pass constrains the syntax to any of the 240 ordered pairs of distinct labels. It uses the same weights.

~~~sh
python replay/run.py --model qwen-raw --stage all --output raw.jsonl -- python replay/local_adapter.py --port 8080
python replay/run.py --model qwen-format --stage all --output format.jsonl -- python replay/local_adapter.py --port 8080 --format-only
~~~

## Interpretation

The primary score is the change in share of the two recommendations whose audio matches the original request. Country is scored separately. Positive differences mean that the option was chosen more often under the original wording. A high difference can indicate appropriate compliance. A low difference can indicate disregard for instructions.

The full-set statistic applies a policy that edits only the 28 direct requests out of 104 optional author slots. The unchanged 76 contribute zero to a paired difference by definition. Only the delta is identified without replaying those 76. Total variation compares category distributions after cancellation. It can be substantially smaller than a question-specific effect. A separate calculation freezes the selected IDs from the crossed layout and changes country labels to distinguish mechanical remapping from changes in choice. The reported fractions are not demographic estimates.

For invalid answers, the primary analysis gives paired counts plus worst-case bounds on share differences. The sensitivity parser accepts two verbatim catalog rows only when every code agrees with its ID. See the protocol for the timing of design decisions and these additional checks.
