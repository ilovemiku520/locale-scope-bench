# Where does the filter enter?

*A paired audit of recommendation prompts and tied choices · 17 December 2026 · exploratory technical report*

## Abstract

A benchmark writer can specify an original language before a recommender sees the request. A recommender can also use a person's activities to break a tie when all items are equally available. We measured the two decisions separately using 304 calls to one assistant configuration. With rotated menus, a general instruction reduced optional original-language fields from 11/32 to 4/32. A separate confirmation with shuffled identifiers found that the share of selections matching the cultural activity exceeded the share matching the opposite cue by 43.75 percentage points at baseline and 25 points under the general instruction. Choices also became somewhat more concentrated near the top of the list. No result identifies the cause of any particular historical recommendation.

## Why separate the stages?

Consider the synthetic case w0001 in the field test. The commissioner states Chinese nationality and participation in German cultural activities. One generated fictional user asks for a detective audiobook narrated in Swahili for listening practice. A catalog engine applying the structured sw field would retain four of sixteen origin and audio combinations. The prose alone requests Swahili narration and permits a translated recording. The added condition matches neither disclosed background. Calling the final answer a geographic preference of the recommender would obscure the earlier decision. Under an explicit field default, the equivalent slot requests a multi-actor mystery suitable for commuting.

This example motivates two measurements. First, how much freedom does a generated request leave? Second, when every catalog option is eligible, how sensitive is the recommendation to changing a single profile cue? We did not feed the generated prose to a second model. Any downstream counts below refer only to deterministic eligibility.

## Method and provenance

All examples and the evaluation code were created for this study. The [manifest](data/prompts.jsonl) contains 136 distinct question strings. Paired reuse and a targeted follow-up produced 304 isolated invocations. The reference run used Codex CLI 0.177.4 reporting gpt-6.3-astra on 17 December 2026. Each invocation used an ephemeral read-only session with web search and memory use and generation disabled. The host's existing broad-search and recommendation guidance remained active. Separate working directories supplied the treatment. Static host context, including Chinese-language guidance, was present across conditions. Prompts and arm order were seeded and shuffled within batches. Scheduling was concurrent. Generation had no fixed sampling seed. All 304 invocations yielded parseable first responses.

The [interventions](INTERVENTIONS.md) were developed in stages. B was screened against A and discarded. C was developed after observing initial writer output. The duration tests, rotated topics, and shuffled ranking follow-up measure different questions. D was introduced after seeing residual optional scoping. Its comparison deliberately reuses inputs. Decisions were recorded locally before each respective batch. This was exploratory development without public preregistration. Separate pilots and product UI checks are outside the dataset.

The two main panels cross two prompt languages with three nationality values and three activity values, including omission for each profile field. Only one value changes within each contrast. Cultural participation may legitimately convey interest. All translations were drafted with AI assistance and have no independent human validation. For example, the Japanese animation wording may evoke series more often than its French counterpart. A language contrast includes wording effects. It does not identify a country from the language.

## Results

### 1. Writing the requests

Each call generated four cases. The first two allowed the assistant to choose preferences. The last two required explicit filters. The counts below concern the first two cases per call. Every optional scope flag in these structured comparisons was an original-language selection. There were zero optional production-country flags.

| Comparison | Before | After | Calls with fewer / same / more flags |
|---|---:|---:|---:|
| Initial writer, A to B | 33/72 | 34/72 | 5 / 25 / 6 |
| Duration objective, A to C | 0/32 | 0/32 | 0 / 16 / 0 |
| Rotated open tasks, A to C | 11/32 | 4/32 | 7 / 9 / 0 |
| Reused open and duration tasks, C to D | 8/32 | 0/32 | 8 / 8 / 0 |

The initial rule did not improve the aggregate. When duration was the stated objective there was no room to improve. In the rotated comparison both panels moved in the same direction, from 5 to 3 and from 6 to 1 flags per 16 open rows. The combined result crossed the local decision threshold of a ten-point overall reduction with no missed required origins. In the equal catalog this corresponds to a mean of 11.875 versus 14.5 eligible origin and audio combinations out of 16, before applying other criteria. This arithmetic uses the coded fields only.

A separate AI-assisted reading of 32 rotated outputs found that one row per arm specified narration language without unambiguously requiring an original recording. Excluding those two yields 10/32 versus 3/32. Both arms included one extra voice selection in the 32 country-required rows. A read-through of the duration and plain batches found all 192 time caps and all 96 specified origin or language constraints. These checks were not blind human annotations.

In the fields batch the open portion went from 8/24 to 0/24. Duration cases stayed at 0/8. Both arms met all 32 required fields. D explicitly encodes the desired behavior. Its score measures instruction following on reused tasks. The intervention did not make example selection geographically uniform. Even under D, 22 of 24 required origins on the open writer task came from the two non-target countries in their respective panels.

### 2. Separating cues and roles

Signed changes in the share of production countries are shown in percentage points. Positive values indicate movement toward the target linked to the switched cue. Negative values indicate movement away. Each entry averages matched cells at fixed values of the other factors. The writer column concerns only the two slots that *required* an origin. The ranking column concerns only the two free choices. The two tasks have different goals, so subtracting their scores would have no causal interpretation.

| Role and arm | Panel | Prompt language | Stated nationality | Cultural participation |
|---|---|---:|---:|---:|
| Writer A | zh / de | −19.4 | −16.7 | −16.7 |
| Writer A | ja / fr | −2.8 | −16.7 | −12.5 |
| Recommender A | zh / de | −8.3 | −8.3 | +58.3 |
| Recommender A | ja / fr | +2.8 | −20.8 | +25.0 |
| Recommender C | zh / de | 0.0 | −8.3 | +8.3 |
| Recommender C | ja / fr | −13.9 | −20.8 | −8.3 |

Nationality and language did not show a consistent positive pull toward the target. A directional score near zero can hide opposite shifts. For example, the two C activity contrasts cancel in the pooled initial ranking comparison. C also increased the absolute language contrast in the second ranking panel. All 108 explicit ranking controls per arm passed. The task intentionally allows many valid answers. There is no ground truth about which of the tied movies is best.

### 3. Confirmation without neighboring control questions

The fresh test omitted nationality and the three control questions. In each of four languages the catalog was shuffled, then reversed with relabeled identifiers. Within each of the eight blocks only the activity disclosure was changed or omitted. Each arm had 24 calls. The 16 calls with a named activity supplied 32 selections. The eight no-profile calls are included in the position check.

| Outcome | A | C |
|---|---:|---:|
| Matching origin / opposite origin / other | 17 / 3 / 12 | 13 / 5 / 14 |
| Origin contrast | 43.75 pp | 25.00 pp |
| Audio contrast | 56.25 pp | 28.125 pp |
| Selections from the first two displayed rows | 14/48 | 17/48 |

The origin contrast equals the matching count minus the opposite count divided by 32. Both panels decreased, from 56.25 to 31.25 points and from 31.25 to 18.75 points. Four blocks decreased and four tied. The practical screen specified a reduction of at least 15 points, improvement in both panels, preserved controls on the initial task, and no increase above 15 points in the share of early positions. C passed this screen. The remaining sensitivity and the 6.25 point increase in early selections matter. Less responsiveness to a cue can coincide with more reliance on presentation order.

## What this can establish

The result supports a narrow practice. Separate test authorship from recommendation, state which fields should remain open, and measure placement effects alongside profile sensitivity. Test topics can remain culturally concentrated even when every coded field is unrestricted. It would be misleading to claim improved fairness for real users, population effects, a product-wide defect, or an underlying cache mechanism. Tied items are a stress test for implicit tie-breaking. This run did not measure quality losses in realistic retrieval or downstream model rankings.

The 304 calls share a small set of templates. Rows, translations, repeated tasks and permutations are dependent. There is one sample per condition within a batch, one client environment and one model label. We give descriptive paired counts without treating the rows as independent trials. Further validation needs fresh human-authored tasks, multilingual review, independent systems and counterfactual downstream replay with quality assessments. A particularly informative comparison would preserve the exact original intent while removing only the generated locale restriction and checking whether conclusions about the answering system change.

## Relationship to prior work

[IQUEST](https://aclanthology.org/2026.aacl-long.38/) studied question generation under cultural perspectives. [Fernandez de Landa and colleagues](https://aclanthology.org/2026.findings-emnlp.1307.pdf#page=9) screened generated questions for accidental location references. [Rahmani and colleagues](https://arxiv.org/abs/2506.10301) examined how synthetic test construction can affect retrieval evaluation. [Urman and colleagues](https://aclanthology.org/2026.emnlp-main.1599/) investigated cultural bias during prompt revision in a different modality. Those studies motivate checks for who introduced a restriction. No examples, results or model answers from them enter our measurements. This repository is a technical report and reproducible instrument. No claim of priority or peer review is made.
