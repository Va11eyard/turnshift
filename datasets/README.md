# Datasets

The evaluation datasets are **not distributed in this repository** (except the
force-tracked sequential ATO episode files). Each source corpus has its own
license and must be obtained directly.

## Derived ATO episode variants (A1/A3 controls)

Built by `tools/build_ato_control_topicmatched.py` and
`tools/build_ato_control_evasion.py`. Same stream geometry as the base episode
files; only episode donor segments change. These are gitignored like the other
local derivatives; rebuild from source with the documented seeds.

| File | Change |
|---|---|
| `personachat_ato_episodes_topicmatched.json` | Donor segment chosen by local-context embedding match to the victim's pre-episode context (topic control) |
| `blended_skill_talk_ato_episodes_topicmatched.json` | Same, BST |
| `personachat_ato_episodes_evasion_paraphrase.json` | Donor texts surface-paraphrased with a seeded synonym table |
| `blended_skill_talk_ato_episodes_evasion_paraphrase.json` | Same, BST |

## Anthropic-HH sequential files (named `wildchat`)

The third sequential corpus is Anthropic-HH. Its files carry the name `wildchat`
because that slot was planned for WildChat-1M, whose download stalled; the
`wildchat` entry in `tools/build_ato_episode_dataset.py` reads
`anthropic_hh_processed_corrected.json`.

| File | Tracked? | Content |
|---|---|---|
| `results/primary/sequential_ato_study_wildchat.json` | Yes | Anthropic-HH results (AUC 0.795, 20.0% detection) |
| `results/sequential_ato_scores_wildchat.npz` | Yes | Cached per-message scores; no message text |
| `datasets/wildchat_ato_episodes.json` | No | Episode text; rebuild with `python tools/build_ato_episode_dataset.py --dataset wildchat` after preprocessing Anthropic-HH |

## Redistribution status

The two `*_ato_episodes.json` files are force-tracked and therefore redistributed with
the repository. They contain text derived from PersonaChat and BST. PersonaChat's
upstream license is ambiguous (this repository asserts CC BY 3.0); BST is CC BY 4.0.
Verify the upstream terms before commercial redistribution. The root MIT license covers
original code only. See [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

---

## Required Datasets

### 1. PersonaChat
- **Source:** [Hugging Face — bavard/personachat_truecased](https://huggingface.co/datasets/bavard/personachat_truecased)
- **License:** [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/)
- **Used for:** Persona-grounded dialogues (evaluation + sequential ATO study)

### 2. Blended Skill Talk (BST)
- **Source:** [ParlAI / Facebook Research](https://parl.ai/projects/blended_skill_talk/)
  or [Hugging Face — blended_skill_talk](https://huggingface.co/datasets/blended_skill_talk)
- **License:** [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Used for:** Multi-skill conversations without rigid persona conditioning

### 3. Anthropic Helpful-Harmless (HH)
- **Source:** [Hugging Face — Anthropic/hh-rlhf](https://huggingface.co/datasets/Anthropic/hh-rlhf)
- **License:** [MIT](https://opensource.org/licenses/MIT)
- **Used for:** Real-world human–AI interaction pairs

---

## Preprocessing and anomaly injection

`evaluation.py` loads **preprocessed local JSON** only. It does **not** download
from Hugging Face and does **not** inject anomalies at runtime.

| Artifact | How it is produced |
|----------|--------------------|
| `*_processed.json` | Offline preprocessing from the sources above |
| `*_processed_corrected.json` | `tools/rebuild_injected_datasets.py` + `tools/anomaly_templates.py` (de-confounded re-injection) |
| `*_processed_external.json` | `tools/rebuild_external_injection.py` (externally-authored attack text) |
| `*_ato_episodes.json` | `tools/build_ato_episode_dataset.py` (author-substitution episodes) |

Expected local layout after preprocessing:

```
datasets/
├── personachat_processed.json
├── personachat_processed_corrected.json
├── blended_skill_talk_processed.json
├── blended_skill_talk_processed_corrected.json
├── anthropic_hh_processed.json
├── anthropic_hh_processed_corrected.json
├── personachat_ato_episodes.json
└── blended_skill_talk_ato_episodes.json
```

Most of `datasets/` is gitignored; the ATO episode files are force-tracked for
reproducibility of the sequential study (see `.gitignore` comments).
