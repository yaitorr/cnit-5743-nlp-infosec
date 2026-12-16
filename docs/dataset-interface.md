# Dataset loader interface

Design record for [TASK-3]. Aggregate facts only: no message text, author id or conversation id appears here.
Code: `src/grooming_eval/data/` (`base.py` contract, `cleaning.py`, `pan2012.py`, `conda.py`). Corpus facts behind the
decisions: [pan2012-structure.md](pan2012-structure.md).

## Why one interface

The harness ([TASK-9]), the metrics ([TASK-10]) and the detectors read conversations through one contract, so
PANC ([TASK-14]) and CONDA can be added by writing a loader, with no change to experiments. The contract
encodes what [TASK-2] established about PAN-2012 and nothing more.

## The contract

A loader is any object with a `name` and a `conversations(split)` method that returns an iterator of
`Conversation` records. It is a `typing.Protocol`, so a new loader needs no import from or subclass of our
code.

| Field | Meaning |
|---|---|
| `Conversation.id` | The dataset's own id, unique within the dataset |
| `Conversation.split` | `TRAIN` or `TEST` from a loader; `VALIDATION` only after the [TASK-11] carve-out ([decision-58]) |
| `Conversation.messages` | Tuple of non-empty messages, ordered by source position |
| `Conversation.label` | Positive or not (PAN-2012: contains a problem-1 predator author; CONDA: always negative) |
| `Conversation.suspicious` | Message `index` values the dataset's annotators flagged; `None` if the dataset has no message labels. Means "judged suspicious", never "the rest is benign" |
| `Message.index` | 1-based position among kept messages; this is the position unit the metrics use |
| `Message.line` | The message's position in the source (PAN-2012: line number in the file; CONDA: row `Id`) |
| `Message.author`, `Message.text` | Author id and cleaned text; both hidden from `repr` |
| `has_min_messages`, `has_multiple_authors` | Derived flags (at least 6 kept messages; at least 2 authors). Nothing is removed for failing them |

Rules the records enforce when they are built, so a faulty loader fails on the offending conversation (the
error names its id) instead of skewing a metric later: indices run 1..n, source lines strictly increase,
`suspicious` points at real messages, and no message has blank text.

## Decisions and the reason for each

| Decision | Reason |
|---|---|
| Split-keyed access only (`conversations(Split.TRAIN)`); no method returns both | Train/test separation is structural. `only(split, stream)` additionally raises the moment a conversation of another split appears |
| `Split.VALIDATION` exists but loaders never emit it; a [TASK-11] helper ([decision-58]) re-tags a carve-out of train chosen from the conversation id | A carve-out that kept the `TRAIN` tag would pass the guard that protects the index. The tag lets the guard tell the pieces apart. Detectors never see the tag |
| Lazy iterator per split | The test file is 394 MB and 2.06M messages. Measured: about 3.5 s for train and 8.6 s for test, under 60 MB peak |
| Blank messages are dropped; the rest are renumbered; every conversation is kept | Position is counted in non-empty messages ([TASK-2]). A conversation with no messages stays, because flags are not deletions |
| `(conversation.id, message.line)` addresses the raw message | Troubleshooting must cross-reference the raw file. A gap in a conversation's `line` sequence may be a dropped blank message. Raw text is not stored alongside the cleaned text |
| Cleaning happens in the loader, through an injected function | Sentinel and d1 read identical text by construction, and the policy can be changed or switched off (`clean=lambda text: text`) in one place |
| Order inside the loader: clean, then drop blanks, then number | Position then means "non-empty messages" for the text the detectors see |
| `suspicious` is a set on the conversation | "Has message labels" and "which messages" are separate facts |
| Single-author conversations are kept | Reporting covers the full split and the flagged slice ([decision-56]), not a loader decision |

### The default cleaner

`clean_text` decodes entities that end in `;`, collapses whitespace runs and strips. It does not change case or
punctuation, because both detectors are sensitive to them. Measured on PAN-2012 (counts only):

- The text was escaped twice in the source. About 8% of messages change (train 74,741 of 900,631; test 173,501
  of 2,052,328), and 82% of those changes involve entity decoding (about 7% of all messages) rather than
  whitespace alone.
- No message and no conversation is lost to cleaning, so the [TASK-2] counts hold for cleaned text.
- Python's `html.unescape` also decodes entities without a semicolon (`&not`, `&para`), which damaged 106 train
  and 284 test messages (about 0.01%), and turns an unknown name such as `&notit;` into `¬it;`. The cleaner
  decodes a named entity only when the whole name is a real one.

### Encoding damage, and why `ftfy` is not in the cleaner

`ftfy` is the standard repair tool for mojibake (UTF-8 text decoded as MacRoman or Windows-1252). We tried it
on PAN-2012 with `scripts/probe_mojibake.py` (run with `uv run --with ftfy`, so it is not a project
dependency; ftfy 6.3.1, counts only):

| Split | Class | Messages flagged as mojibake | Conversations with one |
|---|---|---|---|
| Train | Positive | 0 of 78,824 | 0 of 2,016 |
| Train | Negative | 3,519 of 821,807 (0.43%) | 1,200 of 64,911 (1.85%) |
| Test | Positive | 0 of 125,259 | 0 of 3,737 |
| Test | Negative | 7,595 of 1,927,069 (0.39%) | 2,938 of 151,391 (1.94%) |

- **Mojibake occurs only in negative conversations.** That is consistent with the sources differing (positives
  come from one chat-log site, negatives mostly from Omegle and IRC; see `pan2012-structure.md`). A detector
  could learn "garbled characters mean benign" without reading any grooming content, so this belongs with
  [TASK-15]'s question of whether detectors rely on shortcuts.
- After our cleaner, ftfy would still change about 0.4% of sampled messages (727 of 183,136 train, 1,483 of
  412,024 test; every 5th conversation). About 60% of those are encoding repairs. The rest is mostly
  `uncurl_quotes`, which changes punctuation we deliberately leave alone, plus small counts of Unicode
  normalisation and entity decoding we do not do.
- **Decision: the default cleaner stays as it is, and the finding is recorded rather than silently repaired.**
  Repairing mojibake would remove the shortcut from the text, but it would also hide it from the analysis that
  should report it. The cleaner is injectable, so an ftfy-based variant (encoding repair only, with quote
  and normalisation fixes off) can be run as an ablation against the default, which is the honest test of how
  much the artifact matters. Re-evaluate once the detectors have run.

### Facts the loader reproduces

Checked locally against `results/pan2012_structure.json` (the check skips when the data is absent):
66,927 train and 155,128 test conversations; 2,016 and 3,737 positives; kept messages equal [TASK-2]'s message
count minus its empty-text count; 13 train and 27 test conversations with no kept message. All 6,478 problem-2
lines in 834 conversations land on kept messages.

## Using a conversation safely

- Build an index or fix a threshold only from `only(Split.TRAIN, ...)`, and report results only from the test
  split. This does not detect near-duplicate chats across splits, or the multi-segment relationships noted in
  [TASK-2].
- Detectors should receive message text only, never `split`, `label` or `suspicious`.
- Empty conversations (`messages == ()`) can be positive and can never be flagged; [TASK-10] decides how they are
  counted.
- Never print messages from real data. `repr` hides text and author. pytest's comparison diff would not, so
  `tests/conftest.py` redacts it for our record types. A person debugging locally can set
  `GROOMING_SHOW_CHAT=1` in their own terminal; coding agents must not.

## What a new loader must provide

To plug in without harness changes, a loader must:

1. Expose `name` and `conversations(split)`; serve `TRAIN` and `TEST` (an empty split is acceptable) and raise
   `ValueError` for anything else, at the call rather than on the first `next()`.
2. Give every conversation a unique `id`, with `split` set to the requested split.
3. Clean text with the shared cleaner (or document why not), drop messages that are blank afterwards, number
   the rest 1..n, and keep each message's source position in `line`.
4. Set `label` for every conversation, and `suspicious` to `None` when there are no message-level labels.
5. Pass `tests/test_dataset_contract.py`: add one fixture parameter. A loader that satisfies it needs nothing else.

Things we have not yet verified for PANC; confirm them from its documentation when it is obtained, and do not
assume:

| Question | Why it matters |
|---|---|
| PANC: does a message-level label cover every message? | `suspicious=None` or a set cannot say "complete". A `labels_complete` flag would be needed, and the "about 20 grooming messages" anchor in [TASK-10] relies on completeness |
| PANC: what is a physical source position? | `line` must strictly increase. Segments merged from several chats, or merged same-author messages, may not satisfy that, and the check may need relaxing |
| PANC: is there an official train/test split? | If not, a deterministic split must be defined and documented |
| PANC: are conversation ids opaque? | ChatCoder2 chats may be named after real handles; ids appear in error messages and in `repr` |
| PANC: chat length | Chats can run to thousands of messages. Prefix evaluation of a long chat is a harness cost, not a contract change |

CONDA answered both of its questions when it was loaded ([TASK-15], `src/grooming_eval/data/conda.py`). Its own
train/valid/test split is for its authors' tagging task and scatters each match across the three files, so the
loader ignores it: every match is one `TEST` conversation and `TRAIN` is served empty, which keeps thresholds and
the index on PAN-2012 (`carve_out` refuses an empty train). The author is the match plus the player's slot
(`"<matchId>:<playerSlot>"`), so author counts describe who spoke in one match. `line` is CONDA's row `Id`,
which is contiguous within a match, so a gap still means a blank message was dropped.

## Reproduce

```bash
uv sync                                  # shared and dev dependencies; no data needed
uv run ruff check . && uv run ruff format --check .
uv run pytest                            # synthetic tests; the real-data check runs when data/pan2012 exists
uv run python scripts/inspect_pan2012.py data/pan2012 | diff - results/pan2012_structure.json
uv run --with ftfy python scripts/probe_mojibake.py data/pan2012   # the table above; about 1 minute
```

Python 3.12, no randomness anywhere in the loader. The property-based tests (`tests/test_properties.py`,
Hypothesis) use two profiles set in `tests/conftest.py`: with `CI` set they are derandomised, so a run is
reproducible and a failure can be replayed; locally they search randomly, and a failing example is saved to the
git-ignored `.hypothesis/` and replayed next time. `data/pan2012` is a symlink to the shared copy (see
`data/README.md`).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-58]: <../backlog/decisions/decision-58 - Train-test-separation-is-structural-validation-is-its-own-split-tag-TASK-11-builds-the-carve-out-and-every-detectors-threshold-comes-from-it.md>
[TASK-2]: <../backlog/tasks/task-2 - Inspect-PAN-2012-structure-and-count-positives.md>
[TASK-3]: <../backlog/tasks/task-3 - Design-the-dataset-loader-interface.md>
[TASK-9]: <../backlog/tasks/task-9 - Build-the-early-detection-harness.md>
[TASK-10]: <../backlog/tasks/task-10 - Implement-latency-weighted-F1-and-early-detection-curves.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-14]: <../backlog/archive/tasks/task-14 - Obtain-ChatCoder2-and-build-PANC.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
