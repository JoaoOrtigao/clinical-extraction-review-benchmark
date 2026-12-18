# Input files

[← Back to the study summary](../README.md)

## Provenance

The 112 records are aliased, synthetic chart projections derived from [Synthea](https://github.com/synthetichealth/synthea) FHIR R4 examples. Each projection holds one synthetic patient, the index encounter and selected Condition fields. It is not a full FHIR bundle and does not describe a real person.

Resource identifiers are replaced by short aliases (`Patient/P1`, `Encounter/E1`, `Condition/C4`), and record identifiers run from C001 to C112. The upstream generator configuration and random seed are not available.

Synthea's [public downloads](https://synthetichealth.github.io/downloads.html) page identifies the upstream sample data and provides attribution. This repository asserts no separate license for these records or for any model artifact, and it includes no model weights.

## Files

| File | Contents |
|---|---|
| `synthetic_cases.jsonl` | The 112 aliased record projections, one per line |
| `gold.json` | The reference answer and its supporting citations for every field, built by rule and not adjudicated by clinicians |
| `reference_label_audit.json` | Every condition label the reference rule considered, its code, whether it matched and how often |
| `models.json` | Model names, Ollama tags, manifest digests and generation settings |
| `response_schema.json` | The JSON schema of an answer |

The prompts in [`../prompts/`](../prompts/) are byte-for-byte copies of the two extraction prompts and the two review prompts that were run.

## Reference

Walonoski J, Kramer M, Nichols J, et al. Synthea: An approach, method, and software mechanism for generating synthetic patients and the synthetic electronic health care record. *Journal of the American Medical Informatics Association*. 2018;25(3):230–238.
