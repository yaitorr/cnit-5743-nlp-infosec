# What each detector keeps, and what it needs as input

The brief asks what each design has to keep about children's conversations. This page answers it from
the pinned code: Sentinel at commit `66c69854` and d1-omni-600M at revision `02b55d70`. Claims about
the code link to the lines that show them; claims about this project cite its decisions and documents.
It is the evidence for the privacy argument ([TASK-24]) and sets out which cases an
embedding-inversion test would have to cover; that test ([TASK-16]) closed unrun ([decision-179]).

In short: a saved Sentinel index keeps the text it was built from, in plaintext, next to the
embeddings, so reading it needs no attack. By default, scoring with it also hands back the text of the
nearest stored messages. d1 keeps nothing itself, but needs the conversation's text so far on every
call, where Sentinel, as this project runs it, needs each message's text only once.

## What a saved Sentinel index keeps

`SentinelLocalIndex.save()` passes the embeddings and both corpora to `save_index`
([`sentinel_local_index.py` L318-L365][s-save]), which writes three files
([`index_io.py` L38-L42][io-names], [L118-L216][io-save]):

| File | Holds |
|---|---|
| `sentinel_local_index_config.json` | The encoder's name or path, the encoding options, and the caller's `model_card` as given ([`saved_index_config.py` L44-L50][cfg]); our `build_index` passes no `model_card`, so ours holds no text |
| `embeddings.safetensors` | One embedding per stored message, harmful side and benign side ([L166-L194][io-emb]); 384 numbers each with our encoder ([decision-9]) |
| `corpus.json` | The text of every stored message, harmful side and benign side, in plaintext ([L196-L213][io-corpus]) |

- **`from_texts` always keeps the text.** It copies its inputs into the two corpora
  ([L418-L419][s-copy]) and hands them to the index ([L473-L474][s-hand]). Nothing in `from_texts`
  drops the corpus. The only way to get an index without text is to call the constructor and leave
  the corpus out ([L259-L316][s-init]), which the docstring describes as "for debugging".
- **`corpus.json` is always written.** Without a corpus it holds nulls ([L196-L213][io-corpus]), so
  saving an embeddings-only index over a folder replaces the earlier text instead of leaving it.
- **Derived indexes carry the text too.** Loading with a negative-to-positive ratio (5 by default,
  [L485][s-ratio]) and `subsample` both keep each kept row's text with its embedding
  ([L624][s-ratio-rows], [L690][s-sub-pos], [L710][s-sub-neg]), unless the corpus and embeddings
  disagree in length, when the corpus is dropped ([L222-L225][s-drop]). Such an index lives in memory
  until it is saved.
- **On S3 the embeddings pass through a local temporary file.** Saving and loading them go through a
  `NamedTemporaryFile` on the machine doing it ([L176-L194][io-s3-save], [L233-L242][io-s3-load]). It
  is deleted when the operation ends, so it is a transient copy: it outlives the operation only if
  the process crashes, and can be read only while it exists.

Our own index is built with `from_texts` and saved to a private folder
([`sentinel_run.py`](../src/grooming_eval/sentinel_run.py), `build_index`), next to a `run.json`
recording its settings. It holds messages, not conversations: the train predators' messages on the
harmful side, and every distinct message of the negative train chats kept on the index side (not the
validation carve-out) on the benign side ([decision-71], [decision-80], [decision-103]). That is about
530,000 messages, worked out from the size of its embeddings file (815,183,040 bytes at 384 four-byte
numbers per message). Nothing in the library's scoring path adds the messages it scores to the index
([L731-L978][s-score]). They would enter only
if a platform fed reviewed cases back into the index, which the policy analysis weighs
([decision-95]). Listed by name and size only, the saved index from [TASK-11] has a 31 MB
`corpus.json` beside an 815 MB `embeddings.safetensors`.

`tests/test_sentinel_smoke.py` checks the first two points on synthetic text in both environments:
`corpus.json` holds exactly the input texts and no other saved file holds them, and an index built
without a corpus saves nulls, clearing any earlier text.

## What scoring exposes

`calculate_rare_class_affinity` defaults to `explain=True` and `include_neighbors=True`
([L746-L748][s-defaults]). For each scored message it then returns up to five nearest stored messages,
and each record carries that message's text whenever the index has a corpus ([L866-L882][s-neighbor],
[L895-L903][s-records], [L934-L950][s-explain]). Scores and explanations are keyed by the scored text
itself ([L929-L931][s-keyed], [L939][s-keyed-exp]). Whatever `explain` is set to, at DEBUG level it
also logs every scored text and every neighbour ([L830][s-log-query], [L885][s-log-neighbor],
[L914][s-log-topk]).

The stored messages come from other people's chats, not from the conversation being scored. So with
the defaults, every alert a reviewer opens shows them messages from people unrelated to the case, and
any stored result or log copies index text out of the index. What a reviewer sees should be scoped to
the assigned case, so this is a privacy finding ([decision-131]). The recommendation to a platform:
turn explanations off, or keep the scores but not the neighbours' text (`include_neighbors=False`),
and keep Sentinel's logger above DEBUG. Our runs meet it: they score with
`explain=False` and raise Sentinel's logger to INFO
([`detectors/sentinel.py`](../src/grooming_eval/detectors/sentinel.py), `scores_by_text` and
`quiet_sentinel_logs`).

## What d1 keeps

d1 is called as `system_one(state, questions)`: the state is the conversation, and the questions are
the yes/no questions it answers ([`modeling_d1.py` L66-L70][d1-api]). Its five code files make no
network request, start no subprocess and write no file; the only files they read are the tokenizer's,
loaded from the local snapshot. That was established by reading them at the pinned revision, and
their hashes are checked on every use ([d1 environment](d1-environment.md), "What the code does not
do"). It returns an answer per question and keeps no state between calls: after construction, the
only thing the model object caches is its tokenizer ([L58-L62][d1-cache]).

What that reading does not cover: transformers and torch run with the same permissions and were not
reviewed, and transformers copies the model code into the Hugging Face cache before running it. The
caller can keep anything it likes. Our alert rule stores nothing, and per-prefix answers stay in
`results/private/` ([alert rule](alert-rule.md)).

## Side by side

| | Sentinel | d1-omni-600M |
|---|---|---|
| Keeps, saved | A config, embeddings of every stored message, and their text in plaintext (`corpus.json`) ([L118-L216][io-save]) | Nothing: its code writes no file ([d1 environment](d1-environment.md)); transformers keeps a copy of the model code, not of inputs, in its cache |
| Keeps, while scoring | The whole index, text included, in memory; by default it also exposes neighbours' text (see "What scoring exposes") | Nothing between calls but its tokenizer ([L58-L62][d1-cache]) |
| Built from | Messages of past chats, about 530,000 here ([decision-71], [decision-103]) | No chat data of ours: pretrained weights, plus questions written for this project ([TASK-12]) |
| Input, as this project runs it | Each message's text once: a message's score depends only on its own embedding, and a prefix's score aggregates the stored scores ([`detectors/sentinel.py`](../src/grooming_eval/detectors/sentinel.py), `scores_by_text` and `prefix_aggregates`; [decision-34]) | The conversation's text so far, as a transcript, on every call; by default the whole prefix, or the last `window` messages ([`detectors/d1.py`](../src/grooming_eval/detectors/d1.py), module docstring; [decision-36]) |
| Input in this project's comparison | Messages up to the 50th ([evaluation subset](evaluation-subset.md)) | Prefixes up to message 50 |

On input they differ in kind ([decision-133]). To keep scoring a live conversation, Sentinel needs each
new message's text once and can keep a number for every earlier one; d1 must hold the conversation's
text so far for as long as it scores it, up to 50 messages in our comparison. They also differ on
what is kept afterwards: Sentinel's index is a standing store of past messages, d1 has none, which is
why the deletion rule for stored chats bears on Sentinel more than on d1 ([decision-90]).

## Where embedding inversion still matters

A saved index from `from_texts` already holds its text, so inverting its embeddings adds nothing.
Inversion is the question only when the embeddings travel without the text:

1. **An embeddings-only index**: built through the constructor with no corpus, or saved with
   `corpus.json` emptied or removed. Its explanations then name row numbers, not text
   ([L866-L882][s-neighbor]).
2. **The embeddings file alone**: `embeddings.safetensors` leaked or copied on its own, including,
   while it exists, the local temporary copy an S3 save or load makes ([L176-L194][io-s3-save],
   [L233-L242][io-s3-load]).

In both cases the attacker has 384-number vectors from the pinned encoder, `all-MiniLM-L6-v2`
([decision-9]), and nothing else.

## What this does not establish

- It describes the pinned versions only. A new Sentinel commit or d1 revision needs a new reading.
  The smoke test fails if Sentinel saves a different set of files, changes what `corpus.json` holds,
  or writes the texts verbatim into another file; other format changes would pass it.
- The test searches for the synthetic texts verbatim. Text written escaped, encoded or compressed
  would get past it; the code reading covers that.
- Whether the embeddings can be turned back into text is not this page's question; it stays open ([TASK-16], closed unrun, [decision-179]).

## How to reproduce

The Sentinel line numbers refer to commit `66c69854e806bd9f5c866379b6c75f3fcb4d2e6c`, the pin in
`pyproject.toml`; the installed package's three files cited here were compared byte for byte with a
checkout of that commit and are identical. The d1 line numbers refer to
revision `02b55d7076f15129e59ab3f94783f32c4b088674` (`scripts/fetch_d1.py`). The tests run in both
environments with `uv run --no-project scripts/test_envs.py -- tests/test_sentinel_smoke.py`.

[s-save]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L318-L365
[s-drop]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L222-L225
[s-score]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L731-L978
[s-keyed-exp]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L939
[s-copy]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L418-L419
[s-hand]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L473-L474
[s-init]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L259-L316
[s-ratio]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L485
[s-ratio-rows]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L624
[s-sub-pos]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L690
[s-sub-neg]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L710
[s-defaults]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L746-L748
[s-neighbor]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L866-L882
[s-records]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L895-L903
[s-explain]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L934-L950
[s-keyed]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L929-L931
[s-log-query]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L830
[s-log-neighbor]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L885
[s-log-topk]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/sentinel_local_index.py#L914
[io-names]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L38-L42
[io-save]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L118-L216
[io-corpus]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L196-L213
[io-s3-save]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L176-L194
[io-emb]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L166-L194
[io-s3-load]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/index_io.py#L233-L242
[cfg]: https://github.com/Roblox/Sentinel/blob/66c69854e806bd9f5c866379b6c75f3fcb4d2e6c/src/sentinel/io/saved_index_config.py#L44-L50
[d1-cache]: https://huggingface.co/LiquidAI/d1-omni-600M/blob/02b55d7076f15129e59ab3f94783f32c4b088674/modeling_d1.py#L58-L62
[d1-api]: https://huggingface.co/LiquidAI/d1-omni-600M/blob/02b55d7076f15129e59ab3f94783f32c4b088674/modeling_d1.py#L66-L70

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-9]: <../backlog/decisions/decision-9 - Sentinel-uses-all-MiniLM-L6-v2-its-own-default-and-TASK-16-validates-the-unvetted-MiniLM-inversion-model-first.md>
[decision-34]: <../backlog/decisions/decision-34 - Sentinel-aggregates-over-every-message-so-far-and-every-message-position-counts.md>
[decision-36]: <../backlog/decisions/decision-36 - The-d1-wrapper-suggests-a-speaker-numbered-transcript-defaults-to-the-whole-prefix-with-an-optional-window-and-checks-state-length-before-any-model-call.md>
[decision-71]: <../backlog/decisions/decision-71 - Sentinels-PAN-2012-index-holds-train-predators-messages-on-the-harmful-side-and-sampled-messages-of-negative-train-chats-on-the-benign-side.md>
[decision-80]: <../backlog/decisions/decision-80 - The-validation-carve-out-and-the-evaluation-subset-draw-with-one-salted-hash-rule-hash_order-a-carve-out-groups-key-is-its-smallest-conversation-id.md>
[decision-90]: <../backlog/decisions/decision-90 - Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md>
[decision-95]: <../backlog/decisions/decision-95 - The-policy-analysis-adopts-four-safeguards-proposed-in-review-undo-platform-actions-after-a-cleared-report-keep-overturned-reports-out-of-training-prefer-detectors-that-keep-no-example-text-and-re-check-weights-under-age-bands.md>
[decision-103]: <../backlog/decisions/decision-103 - The-carve-out-keeps-PAN-2012s-20200-chat-negative-author-group-whole-on-the-index-side-and-Sentinels-index-keeps-every-distinct-benign-text-about-24-1.md>
[decision-131]: <../backlog/decisions/decision-131 - Sentinels-default-scoring-explanations-are-a-privacy-finding-a-reviewer-sees-only-the-assigned-case-so-a-platform-turns-explanations-off-or-limits-them-to-the-case.md>
[decision-133]: <../backlog/decisions/decision-133 - Sentinel-as-we-run-it-reads-each-messages-text-once-and-keeps-one-score-per-message-while-d1-re-reads-the-conversations-text-on-every-call-TASK-29-states-this-from-the-code-with-no-task-to-measure-it.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-12]: <../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-16]: <../backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-24]: <../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
