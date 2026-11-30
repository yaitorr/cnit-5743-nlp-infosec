"""An in-memory loader that satisfies the DatasetLoader protocol without inheriting from it.

If this passes the contract tests, a PANC or CONDA loader can too: the contract does not
depend on anything PAN-2012-specific.
"""

from collections.abc import Iterator

from grooming_eval.data import Conversation, Message, Split


class InMemoryLoader:
    name = "in-memory"

    def __init__(self, by_split: dict[Split, list[Conversation]]) -> None:
        self._by_split = by_split

    def conversations(self, split: Split) -> Iterator[Conversation]:
        if split not in (Split.TRAIN, Split.TEST):
            raise ValueError(f"loaders serve only train and test, not {split.value}")
        return iter(self._by_split.get(split, []))


def make_conversation(
    cid: str,
    split: Split,
    texts: list[str],
    *,
    label: bool = False,
    authors: tuple[str, ...] = ("a", "b"),
    suspicious: frozenset[int] | None = None,
) -> Conversation:
    messages = tuple(
        Message(index=i, line=i, author=authors[(i - 1) % len(authors)], text=text)
        for i, text in enumerate(texts, start=1)
    )
    return Conversation(id=cid, split=split, messages=messages, label=label, suspicious=suspicious)


def sample_loader() -> InMemoryLoader:
    return InMemoryLoader(
        {
            Split.TRAIN: [
                make_conversation("m-1", Split.TRAIN, ["x"] * 7, label=True),
                make_conversation("m-2", Split.TRAIN, ["y"] * 2),
            ],
            Split.TEST: [
                make_conversation("m-3", Split.TEST, ["z"] * 3, suspicious=frozenset({2})),
            ],
        }
    )
