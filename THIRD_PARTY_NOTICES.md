# Third-Party Notices

This repository contains original code and documentation plus derived material from
third-party datasets. The root `LICENSE` (MIT) covers the original code and is not a
relicense of third-party data or model weights.

## Original material

- Code: MIT, Copyright (c) 2026 Dinmukhammed Mynzhassar.
- Paper (`paper/turnshift.tex`, `paper/turnshift.pdf`): CC BY 4.0, as deposited on
  Zenodo (DOI 10.5281/zenodo.22636670).

## Datasets and derived files

| Material | Upstream terms | Redistributed here? |
|---|---|---|
| PersonaChat | This repository asserts CC BY 3.0; the upstream Hugging Face/ParlAI metadata is ambiguous. Verify before redistribution. | Yes: `datasets/personachat_ato_episodes.json` |
| Blended Skill Talk (BST) | CC BY 4.0 (ParlAI task README) | Yes: `datasets/blended_skill_talk_ato_episodes.json` |
| Anthropic HH | MIT | No text: processed locally, not tracked. Only cached scores (`results/sequential_ato_scores_wildchat.npz`, no message text) are tracked. |
| WildChat-1M | ODC-BY | No: downloaded by a builder script |
| LMSYS-Chat-1M | Custom terms; commercial use permitted but redistribution prohibited | No |
| ShareGPT52K | CC0 | No |
| TrustAIRLab in-the-wild jailbreaks | MIT | Derived prompts in `data/external_attack_templates.json` |
| Do-Not-Answer | Apache-2.0 | Derived prompts in `data/external_attack_templates.json` |
| AdvBench | See the upstream repository for terms | Derived prompts in `data/external_attack_templates.json` |

The force-tracked episode files contain text derived from PersonaChat and BST. They are
included only to make the sequential evaluation reproducible. If you redistribute or
commercialize this repository, verify the upstream dataset terms, preserve attribution,
and indicate changes. The PersonaChat terms in particular should be confirmed with the
upstream maintainers before commercial use.

## Models and dependencies

- `sentence-transformers/all-MiniLM-L6-v2`: Apache-2.0. Model weights are downloaded at
  runtime and are not redistributed in this repository.
- Runtime and evaluation dependencies are predominantly MIT, BSD, or Apache-2.0. See
  `pyproject.toml` and `requirements-lock.txt` for the pinned set and consult each
  package for its license.

## No legal advice

This notice documents provenance; it is not legal advice. Obtain counsel before
commercial redistribution if the upstream dataset terms are unclear.
