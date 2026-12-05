"""Does PAN-2012 contain encoding damage, and does it differ by class? (TASK-3 evidence)

Aggregate counts only: no message text, author id or conversation id is printed. ``ftfy`` is not a
project dependency; run it as a one-off with the extra requirement:

    uv run --with ftfy python scripts/probe_mojibake.py data/pan2012

Part 1 counts, per split and class, messages and conversations that ``ftfy.badness.is_bad`` flags
as mojibake (about 30 s). Part 2 samples every 5th conversation and counts which fixes ftfy would
still apply *after* our own ``clean_text``, so every change counted is one we do not already make.
"""

import sys
from collections import Counter
from pathlib import Path

import ftfy
from ftfy.badness import is_bad

from grooming_eval.data import Split
from grooming_eval.data.pan2012 import Pan2012

SAMPLE_EVERY = 5


def class_rates(loader: Pan2012, split: Split) -> None:
    # label -> [messages, flagged messages, conversations, conversations with a flagged message]
    stats = {True: [0, 0, 0, 0], False: [0, 0, 0, 0]}
    for conversation in loader.conversations(split):
        row = stats[conversation.label]
        flagged = [is_bad(m.text) for m in conversation.messages]
        row[0] += len(flagged)
        row[1] += sum(flagged)
        row[2] += 1
        row[3] += any(flagged)
    for label, (messages, bad, conversations, bad_conversations) in stats.items():
        name = "positive" if label else "negative"
        print(
            f"{split.value:5} {name}: messages {bad}/{messages} ({100 * bad / messages:.3f}%), "
            f"conversations {bad_conversations}/{conversations} "
            f"({100 * bad_conversations / conversations:.2f}%)"
        )


def extra_fixes(loader: Pan2012, split: Split) -> None:
    sampled = changed = 0
    steps: Counter[str] = Counter()
    for number, conversation in enumerate(loader.conversations(split)):
        if number % SAMPLE_EVERY:
            continue
        for message in conversation.messages:
            sampled += 1
            fixed = ftfy.fix_and_explain(message.text)
            if fixed.text != message.text:
                changed += 1
                # Step and codec names only, never text.
                steps.update(f"{action}:{param}" for action, param in set(fixed.explanation or []))
    print(f"{split.value:5} ftfy would still change {changed}/{sampled} sampled messages")
    for step, count in steps.most_common(6):
        print(f"        {step}: {count}")


if __name__ == "__main__":
    loader = Pan2012(Path(sys.argv[1]))
    print(f"ftfy {ftfy.__version__}")
    for split in (Split.TRAIN, Split.TEST):
        class_rates(loader, split)
    for split in (Split.TRAIN, Split.TEST):
        extra_fixes(loader, split)
