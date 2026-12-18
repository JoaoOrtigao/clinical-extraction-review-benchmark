# Methods

[← Back to the study summary](README.md)

## 1. Input

The benchmark uses 112 synthetic FHIR records, one synthetic patient and one index encounter per record. Models received an aliased projection of each record rather than a full FHIR bundle; [input/README.md](input/README.md) describes how the projections were built. Each record contributes three fields:

- **Age** in completed years at the index encounter.
- **Hypertension history**, documented or not documented.
- **Type 2 diabetes history**, documented or not documented.

## 2. Models and settings

| Model | Ollama tag | Quantization | Reasoning setting |
|---|---|---|---|
| Llama 3.1 8B Instruct | `llama3.1:8b-instruct-q4_K_M` | Q4_K_M | not applicable |
| Qwen2.5 7B Instruct | `qwen2.5:7b-instruct-q4_K_M` | Q4_K_M | not applicable |
| MedGemma 2 26B | `medgemma2:26b-q4_K_M` | Q4_K_M | off |
| GPT-OSS 20B | `gpt-oss:20b` | MXFP4 | low |

All calls used temperature 0, seed 7, a 32,768-token context and a 550-token output cap. [`input/models.json`](input/models.json) records the manifest digest of each model build.

## 3. Prompts

| Stage | Prompt | What it specifies |
|---|---|---|
| Extraction | [Minimal](prompts/first_prompt_minimal.txt) | The three fields, the `not_documented` status, and JSON with `status`, `value` and `evidence_refs` |
| Extraction | [Detailed](prompts/first_prompt_detailed.txt) | Adds age at the index encounter and how to calculate it, which records to cite, which diagnoses count, and the `ResourceType/id` citation format |
| Review | [Generic](prompts/review_prompt_generic.txt) | Check the previous answer against the record and correct it if needed |
| Review | [Detailed](prompts/review_prompt_detailed.txt) | Repeats the detailed rules for age, diagnoses and citations, and asks to keep correct fields unchanged |

The prompt files are byte-for-byte copies of the text that was run.

## 4. Procedure

### Initial extraction

4 models × 2 extraction prompts × 112 records gave 896 original answers. Each answer was saved unchanged for review.

### Self-review

4 models × 2 extraction prompts × 2 review prompts × 112 records gave 1,792 review calls in 16 groups. For a given model, record and extraction prompt, both reviews received the same saved answer and the same source record. They were separate calls, neither saw the other's output, and neither was a fresh extraction.

## 5. Reference standard

A diagnosis counts as documented only when the supplied record names it, or explicitly attributes a complication to it. Diagnosis history covers the whole supplied record, including records dated after the index encounter; it is not an as-of-encounter task. Age is measured at the index encounter.

The reference excludes conditions marked refuted, entered in error, unconfirmed, provisional or differential. Type 2 diabetes is never inferred from an unspecified diabetes code, a laboratory value, a medication, or a complication that the record does not attribute to it.

| Field | Records documented | Note |
|---|---:|---|
| Hypertension history | 37 | All carry the essential hypertension code |
| Type 2 diabetes history | 20 | 11 carry the standalone type 2 diabetes code; 9 are documented only through an attributed complication |

[`input/reference_label_audit.json`](input/reference_label_audit.json) lists every condition label the rule considered and whether it matched. Exact-code agreement is reported as a secondary measure and does not define the reference.

## 6. Scoring

The evaluation separates **answer correctness** (value and documentation status) from whether the cited records substantiate the answer. The primary score counts a field as **fully correct** only when both pass. For age, the citation set must contain exactly the Patient and Encounter records that support the calculation. For a documented diagnosis, the model must cite at least one supporting Condition and no extraneous references. For a diagnosis that is not documented, the evidence list must be empty. The scorer also reports, separately:

- **value and status**, without the evidence criteria;
- **grounded** answers, whose cited evidence supports the documentation status;
- **exact-code** citations;
- **false positives**.

Overall rates use 336 fields per model and condition (3 fields × 112 records); single-field rates use 112. No field leaves the denominator because of invalid output. **Fixed** and **broke** are paired transitions relative to the answer each review received, so for every row: after = before + fixed − broke.

## 7. Output validity

All 896 initial calls and all 1,792 review calls completed without transport errors. Every initial answer, and 1,791 of the 1,792 reviews, returned a JSON object the scorer could parse. Valid JSON did not imply correct values or evidence.

The one exception is Qwen2.5's generic review of record C064 after the detailed prompt, which reached the output cap. It kept the hypertension answer but expanded the diabetes citations to 74 condition IDs, only two of which support type 2 diabetes. The truncated response is kept exactly as emitted and scored as invalid, not repaired. The original age in that answer was already wrong (52 years against a reference of 47).

## 8. Interpretation

A correct answer can fail the citation requirement, and a correction during self-review can leave the evidence unsupported. The cited IDs show what the response points to, not which records the model actually used to reach its answer. All comparisons are paired and descriptive, on the same synthetic records. The 16 review groups are not independent samples, and the eight detailed-versus-generic comparisons are matched by model and extraction prompt. A strong first answer leaves little to fix: GPT-OSS 20B had 333 of 336 fields fully correct after the detailed prompt, so a review could fix at most three. The results depend on the model builds, prompts, citation rubric and record mix, and they should not be generalized to clinical use.

## 9. Result tables

[`results/initial_summary.csv`](results/initial_summary.csv) holds one row per model, extraction prompt and field (including `all`). [`results/review_summary.csv`](results/review_summary.csv) holds one row per model, extraction prompt, review prompt and field.

| Column | Meaning |
|---|---|
| `fields`, `valid_json` | Eligible fields and parseable JSON answers |
| `request_count` (initial), `requests` (review) | Completed calls |
| `value_*` | Correct value and documentation status, without the evidence criteria |
| `strict_*` | Fully correct under the primary rubric, including required citations |
| `grounded_*` | Correct under the evidence-support measure |
| `*_before`, `*_after`, `*_fixed`, `*_broke` | Paired counts before and after review |
| `*_supported_positive`, `*_false_positive`, `*_exact_code_cited` | Diagnosis and citation checks; exact-code agreement is secondary |
| `*_exact_p` | Exploratory, unadjusted paired exact tests for single fields; no conclusion rests on them |
