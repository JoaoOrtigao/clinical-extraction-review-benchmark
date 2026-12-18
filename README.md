# Clinical Extraction and Self-Review Benchmark

## Introduction

Can a model extract the right clinical information and identify the records that support it? We tested whether detailed extraction instructions improve both parts of the task, and whether self-review fixes errors in the answer or its evidence.

We compared four open-weight models on 112 synthetic FHIR records. They extracted age at the index encounter, documented hypertension history, and documented type 2 diabetes history. We scored answer correctness (value and documentation status) on its own and together with the citation requirement.

## Results at a glance

**Correct answers did not guarantee valid supporting evidence.** With the minimal prompt, GPT-OSS 20B got the age right in 98 of 112 records and supplied citations for all 98, but none used the required record IDs in `ResourceType/id` form (`Patient/P1` and `Encounter/E1`). Most used labels such as `patient` or `patient.birthDate` instead. The detailed extraction prompt improved fully correct fields for all four models, by 14.3 to 68.2 percentage points. Detailed self-review beat generic review in 6 of 8 matched comparisons but improved on the original answer in only 2 of 8.

## Key findings

1. **A correct answer could still miss the required citations.** With the minimal prompt, GPT-OSS 20B got the value and documentation status right in 89.9% of fields, but only 31.0% also met the citation requirement. With detailed instructions, the gap narrowed: 99.4% were correct on value and status, and 99.1% were fully correct.
2. **Self-review was a small lever.** Detailed review beat generic review in 6 of 8 matched comparisons (1 tie, 1 loss). Against the unreviewed answer, it improved 2 of 8, tied 3 and worsened 3, and two of those three losses were a single field.
3. **Generic review mostly did harm.** Across the eight configurations it fixed 15 fields and broke 122, 95 of them in one configuration (MedGemma 2 26B after the detailed prompt). Detailed review fixed 40 and broke 28.
4. **Fixing the answer did not necessarily fix the evidence.** Self-review could recover the right value without supplying valid citations, or lose previously correct values and citations.

## Study design

<p align="center">
  <img src="figures/study-workflow.png" alt="Study workflow. 112 synthetic records and four models. A minimal and a detailed extraction prompt give 896 saved answers. Each answer receives a generic and a detailed review, 1,792 calls in total, and each review is scored against its own original answer." width="760">
</p>
<p align="center"><sub><b>Figure 1.</b> Study workflow. Both reviews of an answer received the same source record and the same saved answer, in separate calls.</sub></p>

| Component | Setting |
|---|---|
| **Records** | 112 synthetic FHIR projections from Synthea, one index encounter each |
| **Fields** | Age at the index encounter, hypertension history, type 2 diabetes history |
| **Models** | Llama 3.1 8B Instruct, Qwen2.5 7B Instruct, MedGemma 2 26B, GPT-OSS 20B, served locally with Ollama |
| **Extraction** | Minimal and detailed prompts, 896 saved answers |
| **Self-review** | Generic and detailed instructions, 1,792 review calls in 16 groups |
| **Primary score** | Fully correct field: value, documentation status and required citations |

Generation used temperature 0, a fixed seed and a 550-token output cap. Full details are in [Methods](METHODS.md).

## Results

### 1. Initial extraction

Each rate is the share of 336 fields (3 fields × 112 records) for that model and prompt. The *Minimal* and *Detailed* columns require both a correct answer and valid citations; the last column shows answer correctness without checking citations.

| Model | Minimal | Detailed | Gain | Value and status only, minimal → detailed |
|---|---:|---:|---:|---:|
| Llama 3.1 8B Instruct | 49.1% | 63.4% | +14.3 pp | 49.4% → 67.9% |
| Qwen2.5 7B Instruct | 48.8% | 65.5% | +16.7 pp | 61.3% → 67.3% |
| MedGemma 2 26B | 44.6% | 88.7% | +44.0 pp | 63.1% → 90.8% |
| GPT-OSS 20B | 31.0% | 99.1% | +68.2 pp | 89.9% → 99.4% |

<p align="center">
  <img src="figures/initial-extraction.png" alt="Bar chart of fully correct initial extraction by model. Minimal prompt: Llama 49.1%, Qwen 48.8%, MedGemma 44.6%, GPT-OSS 31.0%. Detailed prompt: 63.4%, 65.5%, 88.7% and 99.1%." width="760">
</p>
<p align="center"><sub><b>Figure 2.</b> Fully correct fields after initial extraction, by model and prompt.</sub></p>

Both prompts ask for an `evidence_refs` list. Only the detailed prompt defines age at the index encounter, says which records to cite for age and explains how to choose evidence for a diagnosis. Under the minimal prompt, no model supplied a fully correct age field. For GPT-OSS 20B, the detailed prompt raised the number of correct age answers from 98 to 111 and the number that also cited both required records from 0 to 110 (out of 112 in each condition). The comparison tests two complete prompt designs; it does not isolate length or show which instruction caused the gain.

### 2. Self-review

Both reviews of an answer were separate calls with the same record and the same saved answer. Neither saw the other, and neither was a fresh extraction. The same rubric scores the answer before and after review. **Fixed** counts fields that were wrong before review and correct after; **broke** counts the reverse.

| Model | First prompt | Original | Generic review | Detailed review | Generic fixed / broke | Detailed fixed / broke |
|---|---|---:|---:|---:|---:|---:|
| Llama 3.1 8B Instruct | Minimal | 49.1% | 49.1% | 49.1% | 0 / 0 | 0 / 0 |
| | Detailed | 63.4% | 62.5% | 64.6% | 4 / 7 | 7 / 3 |
| Qwen2.5 7B Instruct | Minimal | 48.8% | 48.2% | 48.8% | 0 / 2 | 0 / 0 |
| | Detailed | 65.5% | 66.4% | 63.1% | 5 / 2 | 3 / 11 |
| MedGemma 2 26B | Minimal | 44.6% | 43.8% | 44.6% | 0 / 3 | 0 / 0 |
| | Detailed | 88.7% | **62.2%** | 88.4% | 6 / **95** | 10 / 11 |
| GPT-OSS 20B | Minimal | 31.0% | 31.0% | **36.3%** | 0 / 0 | **18** / 0 |
| | Detailed | 99.1% | 95.2% | 98.8% | 0 / 13 | 2 / 3 |
| **All eight** | | | | | **15 / 122** | **40 / 28** |

<p align="center">
  <img src="figures/self-review-effects.png" alt="Change in fully correct fields after review, in percentage points, for each model, first prompt and review type. The largest loss is MedGemma after the detailed prompt with generic review, minus 26.5 points. The largest gain is GPT-OSS after the minimal prompt with detailed review, plus 5.4 points." width="860">
</p>
<p align="center"><sub><b>Figure 3.</b> Change in fully correct fields after each review, relative to the answer it reviewed.</sub></p>

A strong first answer leaves little to fix and much to lose. GPT-OSS 20B had 333 of 336 fields fully correct after the detailed prompt, so a review could fix at most three; generic review broke 13.

### 3. Two failure modes the overall score hides

#### Correct ages and citations lost

After the detailed prompt, MedGemma 2 26B had the correct age in 87.5% of records, all with valid citations. Generic review cut correct ages to 48.2%, and correct ages with valid citations to 7.1%.

#### Corrected answers without valid citations

On MedGemma's minimal-prompt answers, detailed review raised correct ages from 4.5% to 86.6%, but none met the citation requirement before or after review.

In record C105, Qwen's generic review of the answer to the minimal extraction prompt correctly changed type 2 diabetes from "not documented" to "documented". It then listed 29 consecutive condition IDs without the resource type. Only two of them, C40 and C48, support the diagnosis, and both were recorded after the index encounter. The answer was valid JSON and still failed the citation criterion.

<p align="center">
  <img src="figures/medgemma-age.png" alt="MedGemma 2 26B age fields. Left, detailed extraction then generic review: correct age falls from 87.5% to 48.2%, and correct age with citations from 87.5% to 7.1%. Right, minimal extraction then detailed review: correct age rises from 4.5% to 86.6%, while correct age with citations stays at 0%." width="760">
</p>
<p align="center"><sub><b>Figure 4.</b> MedGemma 2 26B: age fields with the correct value, and with the correct value and valid citations, before and after review.</sub></p>

## Limitations

- **Small, synthetic sample.** 112 records and three fields per record. Fields from one record are not independent, and the 16 review groups are not independent samples.
- **Descriptive comparisons.** All comparisons are paired. The per-field exact tests in the results file are exploratory and unadjusted, and no conclusion rests on them.
- **Rule-built reference.** The reference follows a written rule and was not adjudicated by clinicians.
- **Narrow conditions.** Citation checks measure whether the returned IDs support the answer under this benchmark's rules. They do not show which records the model actually used to reach the answer. Results depend on the model builds, prompts, citation requirements and record mix, with temperature 0 and one seed.
- **Not a clinical tool.** The benchmark does not evaluate diagnosis, treatment or performance on real patients.

## Reproduce the scores

The repository holds every prompt, input record, model setting, saved response and scoring script. From the repository root, with Python 3 and its standard library only:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/replay_scores.py
```

The replay rebuilds the reference, rescores all 2,688 saved responses and checks both result tables byte for byte. It makes no model call. See [Reproduction](REPRODUCE.md) for figures and runtime.

## Repository layout

```text
├── README.md            Study summary (this page)
├── METHODS.md           Design, reference standard and scoring
├── REPRODUCE.md         Score replay, figures and runtime
├── input/               Synthetic records, reference and model settings
├── prompts/             Two extraction and two review prompts, as run
├── responses/           Every saved model answer, as emitted
├── results/             Initial and self-review score tables
├── figures/             Figures 1 to 4, as PNG and SVG
├── scripts/             Run, score, replay and plotting scripts
├── tests/               Input checks
├── containers/          Ollama runtime recipes
└── SHA256SUMS           Checksums for the tracked files
```

## License

The [MIT License](LICENSE) covers the original code, tests and runtime recipes in this repository. It does not cover the synthetic records and reference files, the saved model responses, the figures, or any third-party model or dependency. No model weights are included. The records derive from [Synthea](https://github.com/synthetichealth/synthea); see [input/README.md](input/README.md) for provenance.
