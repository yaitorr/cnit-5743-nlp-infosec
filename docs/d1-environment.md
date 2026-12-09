# d1 environment (B): how it is verified

Environment B is the stack that runs Liquid AI's d1-omni-600M: `transformers>=5.15` plus PyTorch. d1
ships its own Python (`trust_remote_code`), so it is checked end to end, and its code is read, before
[TASK-12] and [TASK-13] (the question set and the PAN-2012 run) depend on it. The commands are in the
README under "Verifying environment B (d1)"; this page says what each one shows, how the checks work,
what the remote-code review found, and what was measured.

## What each step shows

| Step | Command (see the README) | Shows | Does not show |
|---|---|---|---|
| 1 | `uv sync --extra d1 --locked` | The locked dependencies install, and `uv.lock` is in step with `pyproject.toml` | The same wheels on another OS or CPU |
| 2 | `scripts/fetch_d1.py`, then `--check` (no network) | All 12 files are recorded as downloaded from the pinned revision, the five code files hash to what was reviewed, and `config.json` names only the two entry points we expect | That the weights were not altered: the check trusts the recorded download commit. The one-off comparison with the Hub's own record (below) did cover them |
| 3 | `tests/test_d1_smoke.py` | The pinned model loads from disk, offline, and answers a yes/no question on neutral text, on CPU float32 and on MPS float16 | Anything about detecting grooming: two far-apart topics (cooking, weather) are separated by any working model |
| 4 | `scripts/time_d1.py` | Latency per call, per text in a batch, and how far the devices' answers are apart | Real conversation lengths, or any other machine |

## Remote code review

This is the methods note for the code that runs when d1 loads.

### Files that run on load

`config.json` names two entry points in its `auto_map`: `AutoConfig` is `modeling_d1.D1OmniConfig` and
`AutoModel` is `modeling_d1.D1OmniModel`. Loading imports `modeling_d1.py`, which imports the other
four with relative imports. The full SHA-256 of each is `CODE_SHA256` in
[`scripts/fetch_d1.py`](../scripts/fetch_d1.py), the single place they are written.

| File | Lines | Role | SHA-256 (first 12) |
|---|---:|---|---|
| `modeling_d1.py` | 168 | The model and config classes, and the `system_one` API | `2b71a5c909ec` |
| `encoder.py` | 172 | The trunk (convolution and attention layers) and the decision head | `5f2e20319ee4` |
| `prompt.py` | 131 | Turns a question and a state into token ids, and the answer back | `a6b29a55ec83` |
| `vision.py` | 113 | Image tiling and the vision tower (not used for text) | `43ad71029f82` |
| `audio.py` | 250 | Log-mel front end and the audio encoder (not used for text) | `c5ff09d52d6a` |

Their top level only defines classes and constants (plus one compiled regular expression), so
importing them runs nothing else. Constructing the model builds all the modules, vision and audio
included, and loads the weights from `model.safetensors`, which holds tensors and no pickled objects.

### What the code does not do

None of the five files makes a network request, starts a subprocess, reads or writes a file, or calls
`eval`, `exec`, pickle or `__import__`. They import torch, numpy, `transformers`, `torchvision`
(only inside the image path) and the standard library. The one call that can reach outside the
process is `AutoTokenizer.from_pretrained(self.name_or_path, trust_remote_code=True)`, made on first
use. With a local directory it reads local files, and `tokenizer_config.json` has no `auto_map`, so
it loads no further code. The vision tower is built from a config, not downloaded.

### How it was checked

- An agent read all five files in full, from the local snapshot, before anything was loaded or
  imported (2026-12-04). The assignee spot-checked them.
- Every `--check` hashes the five files against `CODE_SHA256` and fails on any difference.
- transformers runs a copy of the code from `~/.cache/huggingface/modules/transformers_modules/`, not
  the snapshot directory. The smoke test hashes the files of the module that actually executes. Today
  transformers re-copies a changed file, so this guards against that behaviour changing.
- Loading and every call in the smoke test run with network connections blocked.
- All 12 snapshot files were compared with the Hub's own record at the pinned commit: git blob IDs for
  the 11 plain files and the stored SHA-256 for `model.safetensors`. There were no mismatches. This
  was done once and is not part of `--check`.

### What this does not establish

- No network call in the model code is not the same as safe. The hashes say the code is what was
  read, not that the read found everything.
- The reading covers the pinned revision only. A new revision needs a new reading, then new hashes.
- Dependencies (torch, transformers) run with the same permissions and were not reviewed.

### Licence

The snapshot's `LICENSE` is the LFM Open License v1.0, read on 2026-12-04. It is an Apache-style
grant with one limit: commercial use is licensed only for an entity with annual revenue under $10
million, and that threshold does not apply to a qualified non-profit's non-commercial or research use.
Redistribution requires passing on the licence and marking modified files. This repository does not
redistribute the weights (`artifacts/` is git-ignored and each contributor downloads their own), and it
commits aggregate results only. This is an agent's reading of the text, not legal advice; confirm it if
the project is ever used commercially.

## The smoke test

`tests/test_d1_smoke.py` uses the hand-written cooking and weather sentences shared with the Sentinel
test (`src/grooming_eval/synthetic_topics.py`): no real or grooming-like text. On each device it asserts:

- the code that actually executes is the reviewed code;
- the parameters are in the requested dtype and on the requested device;
- an answer is a probability, with zero output tokens;
- every cooking sentence scores higher than every weather sentence for "Is this text about cooking?"
  (measured: the lowest cooking score is 0.52 and the highest weather score 0.42, so a 0.5 cut-off
  would be a thin test of calibration, and the ordering is asserted instead);
- swapping the question reverses the answers (the negative control: weather sentences score at least
  0.81 and cooking sentences at most 0.10 for the weather question);
- a repeated call gives the same answer;
- batched answers match single-call answers, including a batch that mixes the two questions. The
  tolerances are 1e-4 on CPU float32 and 3e-2 on MPS float16, against measured gaps of 7e-6 and
  6.5e-3: they catch a padding bug, not the noise.

Loading and every call run with socket connections refused, and any attempt fails the test even if
a library catches the exception. That does not cover a library that opens sockets outside Python or
starts a subprocess.

It skips when `torch` is missing, when transformers is older than 5.15, and when the snapshot has not
been fetched. In environment A (transformers 4.57.6) the weights load but the tokenizer class
`TokenizersBackend` does not exist, so d1 cannot run there. A skip can hide a broken environment, so
the documented command sets `GROOMING_REQUIRE_D1=1`, which turns those skips into failures; **0
skipped is expected** in the d1 environment. It fails, not skips, when the snapshot, its config or its
code is not the pinned, reviewed one (`fetch_d1.snapshot_problems()`, the same gate `--check` and
`time_d1.py` use). Reasoning: [decision-19], which is proposed and awaits the assignee.

## Timing

Apple M4, macOS 27.0.1, Python 3.12.13, torch 2.15.0, transformers 5.23.0, four CPU threads, model at
the pin, 2026-12-04. Three warm-up calls, then 20 timed calls; the table shows the median of one
`system_one` call with one question (a second full run in brackets). The long inputs repeat one
neutral sentence, so they measure token count and not real chat.

| Input tokens | CPU float32, ms | MPS float16, ms |
|---:|---:|---:|
| 42 | 65 (60) | 22 (22) |
| 282 | 159 (160) | 81 (83) |
| 2,032 | 1,204 (1,291) | 575 (576) |

- **Scaling.** Cost grows with input tokens: about 0.28 ms per token on MPS and 0.6 ms on CPU at 2,000
  tokens. Each question over a state is its own sequence, so cost is questions times tokens.
- **Run to run.** MPS medians agreed within about 2% and CPU within about 7% at the longest length.
- **Batching.** A batch of 24 short texts costs 13 ms per text on MPS and 21 to 22 ms on CPU.
- **Load.** 0.7 s on MPS and 3.0 s on CPU from a warm disk cache; a cold cache was not measured.
- **Agreement.** CPU float32 and MPS float16 differ by at most 2.8e-3 in P(yes) over the 24 texts and
  agree on every decision at 0.5.
- **Batch noise.** Batched and single-call answers differ by at most 7.0e-6 on CPU float32 and 6.5e-3
  on MPS float16. Fix and record the batch size for any run whose threshold sits near a boundary.

### Device and dtype

MPS with float16 is the working device for the d1 runs, and CPU with float32 is the reference for any
check ([decision-20]). MPS exists only on Apple silicon, so a contributor elsewhere runs CPU float32. The
model card recommends float16 on accelerators and advises against bfloat16.

## Known gaps

- Linux, Windows and CUDA are untested, and so is a cold uv or Hugging Face cache.
- CI never builds environment B, so steps 3 and 4 run only when a person runs them.
- `--check` does not hash `model.safetensors` or `tokenizer.json`; they rest on the download record.
  Pinning the weights' SHA-256 (about 2.3 GB to read on every check) was considered and the assignee
  decided against it (2026-12-04); the one-off comparison with the Hub's record covered them.
- The timing inputs are short and synthetic. [TASK-13] needs the PAN-2012 conversation length
  distribution in tokens, which has not been measured, and state longer than the context (16,384
  positions) is silently truncated on the right.
- Caller text containing `<|name|>` is rewritten to `<¦name¦>` before it reaches the model.
- The two fetch scripts pin different `huggingface_hub` versions because each check imports a
  different model stack. Unifying the pins and merging the scripts waits for Spike B ([TASK-8]).
- Other runtimes (ONNX, GGUF or Ollama) were not tried: the repo ships no such files and a conversion
  would be a different artifact from the pin ([decision-21]).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-19]: <../backlog/decisions/decision-19 - The-d1-smoke-test-uses-neutral-synthetic-text-skips-outside-the-d1-environment-and-fails-on-a-wrong-snapshot.md>
[decision-20]: <../backlog/decisions/decision-20 - MPS-float16-is-the-working-device-for-the-d1-runs-with-CPU-float32-as-the-reference.md>
[decision-21]: <../backlog/decisions/decision-21 - Other-d1-runtimes-ONNX-GGUF-Ollama-are-out-of-scope-for-TASK-6.md>
[TASK-8]: <../backlog/tasks/task-8 - Spike-B-compare-Sentinel-in-a-single-environment-against-A.md>
[TASK-12]: <../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
