# Paired replay of model-written recommendation tests

[Protocol](PROTOCOL.md) · [44 source pairs](data/pairs.jsonl) · [142 prompts per run](data/prompts.jsonl)

The source is [the first release](https://github.com/ilovemiku520/locale-scope-bench/tree/ef56a415b9c05886e2219e5716e72cbcd692ee15). All 44 optional rows with language fields in the baseline writer and topic-rotation batches are included. The primary analysis uses the 28 direct original-audio requests. The other questions are retained in three separate sensitivity groups.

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
