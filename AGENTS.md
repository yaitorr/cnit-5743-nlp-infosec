# Agent instructions

Rules for AI coding agents working in this repository. Humans: these are also the project's working rules.

New to this repository, or the person you work with is? Follow `ONBOARDING.md` (Claude Code:
`/onboard`). If they are already set up, do not re-run it; run `uv run --no-project scripts/doctor.py`
only when a tool is missing or a command fails.

## Data handling (the repo is public)

- Never commit anything under `data/` or `artifacts/`, raw chats, Sentinel indexes, or embeddings.
- Never print raw chat text in a notebook, test output, or log that could be committed or published.
  `field(repr=False)` is not enough: pytest's dataclass diff still prints the fields, so `tests/conftest.py`
  redacts that diff for our record types. A person debugging in their own terminal can opt out with
  `GROOMING_SHOW_CHAT=1`. **Agents never set it**, and never print real messages by any other route:
  their command output reaches an outside service and can end up in a PR. Look at raw data through counts
  and `(conversation id, line)` addresses, not text.
- **Agents disclose any access to raw data.** Reading a file under `data/`, `artifacts/` or
  `results/private/` sends its text to the model provider even when nothing is printed, so it is never
  silent: an agent says in its reply, or in its report if it is a reviewer, which paths it read and why.
  Reviewers work from code, plans and diffs and should not need the data at all. No permission rules
  block these paths: they would also bar the counts and addresses above, and a shell gets around them
  ([decision-143]).
- Commit statistics over conversations at any granularity: counts, rates, curves and score distributions,
  including ROC or precision-recall curves drawn at the observed scores, as long as they are not in dataset
  order and carry no other per-conversation attribute.
- A row per conversation, message or author is per-conversation output, with or without an id (for example a
  score per conversation in dataset order, a prefix-by-prefix score trajectory, or a row with a conversation's
  length or timestamps). It goes in `results/private/` (git-ignored).
- No committed file, aggregate or not, contains text, tokens or author names from the chats, so no n-gram,
  vocabulary or top-token tables.
- Why: the datasets have no license to redistribute and may contain real minors' conversations
  (`data/README.md`), so they and anything that can reconstruct them (embeddings, indexes) stay out.
  Statistics over conversations neither redistribute the corpus nor expose its text.
- Ask before pushing to GitHub or changing repository settings.

## Notebooks and the published results site

Notebooks (marimo, in `notebooks/`) are exported to a public static site, so they are written for a reader,
not for the author.

- **Hide code by default.** The site is exported with `--no-include-code`, so no cell source appears.
  To show code, wrap the cell's output in `mo.show_code(...)`, and only when it strengthens a point or
  gives the reader information they need (e.g. how a metric is defined, or a non-obvious method choice).
  Readers can consult the source for everything else.
- Notebooks read only committed files in `results/`, never `data/` or `artifacts/`, so the site builds without datasets.
- **Use marimo's components and idioms as the [marimo documentation](https://docs.marimo.io) shows them**
  for tables, charts and layout (for example `mo.ui.table`, `mo.stat`, `mo.hstack`/`mo.vstack`,
  `mo.ui.tabs`, `mo.accordion`, and a plotting library's figure as a cell's output). A bespoke solution
  must pair well with those components, and its reason is given where it is introduced: in the pull
  request, or in a decision when it sets a pattern for other notebooks. The site runs no Python, so
  controls that recompute cells do nothing there ([decision-104]).
- Look at the rendered page, not only whether the export succeeded, at desktop width and at phone width
  (375 px): layouts reflow, and tables and charts stay readable.

## Environments

- **Implement and test in environment B by default** (`envs/spike-b`, Sentinel and d1 together). Spike B
  showed Sentinel behaves identically there ([decision-31]). Environment A (the `sentinel` extra,
  `.venv-sentinel`) is kept as the reference until [TASK-26]: it produced the reported Sentinel scores. A
  change to `src/`, `scripts/`, `tests/`, a `pyproject.toml`, a `uv.lock` or `.python-version` must also pass
  in A: run `uv run --no-project scripts/test_envs.py` before review. Any other change (docs, notebooks,
  `report/`, `backlog/`, `results/`) needs only B: `uv run --no-project scripts/test_envs.py --env B`. No test
  runs the notebook in either environment: check it by its export and the rendered page. Code that bridges the
  two library versions goes only in the backward-compatibility layer `src/grooming_eval/compat.py`, never
  inline. See [decision-32] and [decision-181]. The `d1` extra and `.venv-d1` remain until [TASK-27]
  consolidates everything into one environment.
- Third-party code is pinned to exact versions/commits (see the README). d1 runs its own code on load.

## Division of work

Agents scaffold plumbing, tooling, and checks. The core logic (dataset loaders, metrics, and the evaluation
harness) is a different matter: the project authors own its **design** and must be able to explain and
defend every part of it, whoever typed the code.

- **An agent always works on behalf of the task's assignee.** Any proposal (a design choice, a pin, a new
  dependency, a change to another task's notes, a change to this file) is discussed with the assignee before
  the agent goes ahead. Nothing is settled by being written into code, Backlog or a PR first.
- **Check every task plan against the project brief before proposing it.** The brief
  ([Project brief: catching grooming early](https://claude.ai/artifact/A7Gyv4UFcm1QrJzwdU8foy)) sets the
  project's questions: how early, who is wrongly flagged, and what is retained. Say which of them the plan
  serves, what later tasks will reuse from it, and anything the brief asks for that no task covers (propose a
  task for it; do not widen the current one). The brief predates later decisions; where they differ, Backlog
  decisions win, and the plan says so. Where the task calls for one, an alignment reviewer checks this
  before the plan reaches the assignee (see "Coding preferences").
- **The brief changes only with a team member's approval, given in GitHub.** When an accepted decision
  changes the project as a whole (its data, its questions, what counts as an alert, what is published),
  write the proposed brief edit into the Backlog item it comes from: the decision, or the task's notes when
  no decision covers it. Give the section, what it says now, what contradicts it, and the new wording.
  Technical decisions stay out, and the brief cites no decision numbers; it links the decisions directory on
  `main` instead. At least one team member approves the edit in the pull request that carries that Backlog
  item, and only then is it published; the brief's update line says what changed. No agent publishes a
  brief change on its own ([decision-55]).
- **Default:** agents explain options and review. They do not author core logic unprompted.
- **When the task's assignee asks an agent to drive a task,** the agent may write the implementation, core
  logic included. The assignee still sets the direction, and the agent works like this:
  - **Decisions stay with the assignee.** Put each design choice to them with the options, the trade-offs and a
    recommendation. Do not settle a design question silently in code.
  - **Work in layers, and stop at a checkpoint after each** (for example contract, then tests, then
    implementation). At each one, explain what now exists, how the pieces fit, why each choice was made, what
    it does not protect against, and which questions the assignee should be ready to answer. Do not build the
    next layer on a design the assignee has not understood.
  - **Be candid about what is unverified or was wrong.** Report measured facts, not borrowed ones, and say so
    when a first attempt was mistaken.
  - **Record it:** note in the task's Backlog notes and in the PR description that an agent wrote the code, at
    whose direction, and which Definition of Done items remain the owner's to attest to (for example "can
    explain the decisions without help"). An agent never ticks those.

## Coding preferences

- **Prefer idiomatic solutions.** Write code the way an experienced practitioner of that language or tool
  would: standard-library and community idioms (for example `pathlib`, dataclasses, comprehensions, context
  managers, `uv`/`ruff`/`pytest` conventions) over generic or hand-rolled patterns. If the existing code
  works but a more idiomatic form exists, say so.
- **Check your work against an adversarial reviewer sub-agent** before calling it done. Brief the reviewer
  to look for problems, not to approve, and fix or explicitly answer each finding. The architectural,
  alignment and editorial reviewers run on the most capable model available (for Claude, Opus) at high
  reasoning effort, since they weigh a change against the whole project; the quality and code reviewers run
  on the model and effort of the session that starts them. For Claude Code, each reviewer is defined in `.claude/agents/`, which sets its
  model and effort and points back to its bullet here; this file stays the source of truth. Pick the
  reviewer by what changed:
  - **Architectural reviewer** when changing contracts or module seams (loader interfaces, metric
    signatures, harness boundaries, public function shapes, cross-module data formats).
  - **Quality reviewer** every time tests are introduced or changed: do they assert real behavior, cover
    edge cases and failure modes, avoid tautologies and over-mocking, and fail when the code is wrong?
  - **Code reviewer** for clarity and cohesiveness: duplication (DRY), needless complexity or scope (keep
    it simple, do less), naming, and whether each unit does one thing.
  - **Alignment reviewer** for tasks whose output other tasks consume (loaders, metrics, the harness, the
    sweep format) or that answer one of the brief's questions. It reviews the plan, not the code, once:
    before the plan is proposed to the assignee. Give it the plan, the project brief, the accepted
    decisions and the acceptance criteria of dependent tasks. It reports which brief question the plan
    serves, what the brief asks that no task covers, conflicts with accepted decisions or dependent tasks,
    design choices settled without the assignee, and where the brief is already out of date with accepted
    decisions, as a proposed brief edit (see "Division of work"). Its findings go to the assignee with the
    plan; it settles nothing and edits nothing, the brief included ([decision-143] and [decision-55]).
  - **Editorial reviewer** before the pull request, for tasks that touch something a reader sees (the
    notebooks or results site, committed results, the README or other docs, or a decision that changes the
    project as a whole) and for every task that ran the alignment reviewer. It reviews the diff against the plan and asks what the task changed that has not
    been carried into the documents that should reflect it: a brief edit the task calls for (proposed in
    the Backlog item, never published), results-page prose, docs, a decision that was settled but not
    recorded, and unlinked task or decision references. Comparing the diff with the plan also shows drift:
    scope that grew, and decisions that landed during the task. Notebook text a reader sees is its to judge;
    comments and docstrings are the code reviewer's. It also checks that the report's working drafts stay current (those
    listed in `report/README.md`): a result that lands or changes, or a decision that changes something a draft
    claims, is carried into the draft or flagged, until a note at the draft's top says it has moved into
    PowerPoint or Word ([decision-146]). Like the alignment reviewer, it settles and edits nothing.
- The reviewers never see raw chat data: give them code, plans and aggregate outputs only (see Data
  handling).

## Finding work in Backlog

Agents: read the board with the CLI, using `--plain`, and never edit files in `backlog/` by hand.
If `backlog` is not found or is too old, follow Step 1 of `ONBOARDING.md` to install it.

- `backlog task list --labels track-policy --plain` (also `track-tech`, `track-both`): work by track.
- `backlog task list --labels pickup-ready --unassigned --plain`: can start now, nobody has claimed it.
- `backlog task view TASK-N --plain`: description, acceptance criteria, notes, and the dependency graph.
  A task whose dependencies are not Done cannot really start, whatever its label.
- Show your human the options and let them choose. Do not claim, start, or reassign a task for them
  unless they ask. Full walkthrough: "Reading the backlog from the command line" in `ONBOARDING.md`.

## Collaboration workflow

- **One branch per task**, named `<name>/task-N-slug` (for example `yai/task-3-loader-interface`).
  `main` is protected: never push to it directly.
- **Claim the task first** in Backlog: `backlog task edit TASK-N -s "In Progress" -a @<github-username>`.
  One assignee per task. Read `backlog instructions task-execution` before starting.
- **Open a pull request into `main`.** Link the task and say how each Definition of Done item was met.
  The repo owner reviews and merges. Backlog changes (status, notes, final summary) travel in the same branch.
- **Record decisions in Backlog**, not only in task notes. When a design question is settled (by the assignee, at
  a checkpoint or in review), create a decision the same session, with its reasoning:
  `backlog decision create "<the decision as a sentence>" -s accepted --context ... --decision ...
  --consequences ... --alternatives ...`. Link it from the task with
  `backlog task edit TASK-N --add-doc "backlog/decisions/<file>"`. To change one, create a new decision and
  run `backlog decision edit decision-N -s superseded --superseded-by decision-M`, so the history stays.
  Decisions with content need Backlog 1.57 or newer (`backlog --version`). Never paste raw chat into one.
- **Keep commits focused**, with messages that explain why, not only what.
- **Each contributor keeps their own local copy of the data.** Never share it through the repo, Teams, or SharePoint.
- **Ask the repo owner** before changing repository settings, other people's tasks, or this file's rules.

## Conventions

- Python 3.12, `uv` for everything, `ruff` for lint/format, `pytest` for tests.
- Deliverable exports go in `dist/` named `YYYY-MM-DD_<ids>_CNIT-57400_<work>.<ext>`, where `<ids>` is
  `baughm16-ytorresv` for work by both authors (the final report and video) and `ytorresv` otherwise
  ([decision-148]).
- **Link every decision or task you mention** in markdown outside `backlog/`, so a reader can open it in one
  click. Write it as a reference link, `[decision-54]` or `[TASK-13]`, then run
  `uv run --no-project scripts/link_backlog_refs.py`, which rebuilds the generated block of definitions at
  the end of the file. Write above that block, never in or below it. Backlog renames a file whenever its
  title is edited and nothing updates links to it, so rerun the script after a rename: the test suite fails
  while a block is out of date, and lychee fails CI on any local link that does not resolve (`lychee.toml`
  has the command, to run it locally). Labels in code spans and fences are examples and get no link. A bare
  `decision-54` is neither linked nor caught: pull-request reviewers check for them.
- **As the source of a choice, cite the decision or task, not a person or a pull request.** The decision or
  task already records who chose and why.

<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 1.57.4 -->
<CRITICAL_INSTRUCTION>

## Backlog.md Workflow

This project uses Backlog.md for task and project management.

**At the beginning of each conversation in this project, run `backlog instructions overview` before answering or taking action. Re-read it only if you have not read it yet in the current conversation.**

Use the overview to decide whether to search, read, create, or update Backlog tasks.

Before task lifecycle actions, read the matching detailed guide:
- `backlog instructions task-creation` before creating or splitting tasks
- `backlog instructions task-execution` before planning, changing status or assignee, adding a plan or implementation notes, or implementing task work
- `backlog instructions task-finalization` before checking acceptance criteria, writing final summaries, or moving tasks to terminal statuses

Use `backlog <command> --help` before running unfamiliar commands. Help shows options, fields, and examples.

Do not edit Backlog task, draft, document, decision, or milestone markdown files directly. Use the `backlog` CLI so metadata, relationships, and history stay consistent.

</CRITICAL_INSTRUCTION>
<!-- BACKLOG.MD GUIDELINES END -->

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-31]: <backlog/decisions/decision-31 - Spike-B-adopts-the-single-environment-provisionally-gates-1a-and-1b-pass-with-A-and-B-identical-pending-gates-2-and-3-in-TASK-26.md>
[decision-32]: <backlog/decisions/decision-32 - Work-continues-in-environment-B-A-stays-the-reference-and-the-suite-must-pass-in-both-until-TASK-26.md>
[decision-55]: <backlog/decisions/decision-55 - Brief-drift-is-a-reviewer-finding-and-a-brief-change-needs-a-team-members-approval-in-the-pull-request-that-carries-it.md>
[decision-104]: <backlog/decisions/decision-104 - The-results-page-uses-marimo-components-that-work-without-a-kernel-such-as-tabs-and-tables-and-still-no-control-whose-value-recomputes-other-cells.md>
[decision-143]: <backlog/decisions/decision-143 - The-alignment-reviewer-runs-once-at-plan-time-an-editorial-reviewer-checks-the-pull-request-the-reviewers-that-weigh-a-change-against-the-whole-project-run-at-high-effort-and-agents-disclose-raw-data-access.md>
[decision-146]: <backlog/decisions/decision-146 - The-editorial-reviewer-keeps-the-reports-working-drafts-in-report-current-until-each-is-moved-into-Office-after-which-the-Office-file-is-the-working-copy.md>
[decision-148]: <backlog/decisions/decision-148 - Joint-deliverables-are-named-with-both-authors-Purdue-IDs-baughm16-ytorresv-single-author-work-keeps-ytorresv.md>
[decision-181]: <backlog/decisions/decision-181 - Environment-A-is-required-only-for-changes-to-code-or-locked-dependencies-other-changes-need-only-environment-B-superseding-decision-32.md>
[TASK-26]: <backlog/tasks/task-26 - Spike-B-evaluate-gates-2-and-3-for-the-single-environment.md>
[TASK-27]: <backlog/tasks/task-27 - Consolidate-into-the-single-environment.md>
