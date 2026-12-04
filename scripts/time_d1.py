#!/usr/bin/env python3
"""Time d1-omni-600M on CPU (float32) and MPS (float16) with neutral synthetic text (TASK-6, AC 3).

Run it in the d1 environment, offline, once the snapshot is fetched:

    HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-d1 uv run python scripts/time_d1.py

It loads the pinned snapshot by path. It refuses to run unless the snapshot is the pinned, reviewed
one (``fetch_d1.snapshot_problems``, the same gate as the smoke test), and checks after loading that
the code transformers actually executes is the reviewed code too. For each device it prints, as
markdown tables you can paste into docs/d1-environment.md:

- the load time;
- the time of one ``system_one`` call, at three input lengths (the median, min and max of N calls
  after a warm-up), because latency grows with the number of tokens and a real conversation is far
  longer than one sentence. Longer texts repeat one neutral sentence; only the token count matters;
- the time per text when 24 short texts are sent in one ``system_one_batch`` call;
- the largest gap between a batched answer and the same text sent alone;
- after both devices have run, the largest gap between CPU float32 and MPS float16 answers, and
  whether the yes/no decisions (probability above 0.5) agree.

Only aggregates are printed. The texts are synthetic (cooking and weather); no chat data is read.
Timings depend on the machine, its load and its temperature, so treat them as approximate.
"""

from __future__ import annotations

import argparse
import gc
import importlib.util
import inspect
import platform
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import fetch_d1  # the sibling script: the pinned snapshot's path and its integrity checks

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_synthetic_topics():
    """The hand-written sentences live with the tests; load them by path, leaving sys.path alone."""
    spec = importlib.util.spec_from_file_location(
        "synthetic_topics", REPO_ROOT / "tests" / "synthetic_topics.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_topics = load_synthetic_topics()
COOKING, WEATHER = _topics.COOKING, _topics.WEATHER
TEXTS = COOKING + WEATHER

# float32 on CPU is the portable reference; float16 on MPS is what the model card recommends on an
# accelerator (bfloat16 is discouraged there).
DEVICES = {"cpu": "float32", "mps": "float16"}
QUESTION = {"q": {"type": "noul", "instructions": "Is this text about cooking?"}}
SENTENCE = COOKING[0]
SENTENCE_COUNTS = (1, 25, 200)  # the number of repeats of SENTENCE in the three input lengths
WARMUP = 3
BATCH_REPEATS = 5


@dataclass(frozen=True)
class DeviceResult:
    load_s: float
    answers: list[float]  # P(yes) for each of TEXTS, one call per text
    batch_gap: float  # largest |batched answer - single-call answer|
    lengths: list[tuple[int, list[float]]]  # (input tokens, call times in ms)
    batch_ms_per_text: list[float]


def p_yes(result: dict) -> float:
    return result["answers"]["q"]["noul"]


def time_ms(call, repeats: int) -> list[float]:
    """Wall-clock milliseconds of ``repeats`` calls, after ``WARMUP`` untimed ones.

    The answer is read as Python floats inside the model, which waits for the device, so the clock
    covers the whole computation on MPS too.
    """
    for _ in range(WARMUP):
        call()
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        call()
        times.append((time.perf_counter() - start) * 1000)
    return times


def measure(device: str, dtype_name: str, repeats: int) -> DeviceResult:
    # Imported here so the module can be loaded (by a test) without torch installed.
    import torch
    from transformers import AutoModel

    dtype = getattr(torch, dtype_name)
    start = time.perf_counter()
    model = AutoModel.from_pretrained(str(fetch_d1.DEST), trust_remote_code=True, dtype=dtype)
    model = model.to(device).eval()
    load_s = time.perf_counter() - start

    # transformers runs a copy of the code from its own cache, so check that copy, not only the
    # snapshot directory.
    changed = fetch_d1.code_files_changed(Path(inspect.getfile(type(model))).parent)
    if changed:
        raise RuntimeError(f"the code transformers executes differs from the reviewed: {changed}")

    single = [p_yes(model.system_one(text, QUESTION)) for text in TEXTS]
    batch_request = [(text, QUESTION) for text in TEXTS]
    batched = [p_yes(r) for r in model.system_one_batch(batch_request)]

    lengths = []
    for count in SENTENCE_COUNTS:
        text = " ".join([SENTENCE] * count)
        tokens = model.system_one(text, QUESTION)["usage"]["input_tokens"]
        lengths.append(
            (tokens, time_ms(lambda text=text: model.system_one(text, QUESTION), repeats))
        )

    batch_ms = time_ms(lambda: model.system_one_batch(batch_request), BATCH_REPEATS)

    return DeviceResult(
        load_s=load_s,
        answers=single,
        batch_gap=max(abs(a - b) for a, b in zip(single, batched, strict=True)),
        lengths=lengths,
        batch_ms_per_text=[t / len(TEXTS) for t in batch_ms],
    )


def release(device: str) -> None:
    """Free the model that ``measure`` has just returned from, before the next device loads."""
    import torch

    gc.collect()
    if device == "mps":
        torch.mps.empty_cache()


def fmt(values: list[float]) -> str:
    return f"{statistics.median(values):.1f} | {min(values):.1f} | {max(values):.1f}"


def chip() -> str:
    try:
        out = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return platform.processor() or platform.machine()


def report_environment(repeats: int) -> None:
    import torch
    import transformers

    print("## Environment\n")
    print(f"- machine: {chip()}, {platform.system()} {platform.mac_ver()[0] or platform.release()}")
    print(f"- python {platform.python_version()}, torch {torch.__version__}, ", end="")
    print(f"transformers {transformers.__version__}, CPU threads {torch.get_num_threads()}")
    print(f"- model: {fetch_d1.REPO_ID}@{fetch_d1.REVISION}")
    print(
        f"- {WARMUP} warm-up calls, then N = {repeats} timed calls (batch: N = {BATCH_REPEATS})\n"
    )


def report_device(device: str, dtype_name: str, result: DeviceResult) -> None:
    print(f"## {device} {dtype_name}\n")
    print(f"Load: {result.load_s:.1f} s (the disk cache state is not controlled).\n")
    print("| Input tokens | Median ms | Min ms | Max ms |")
    print("|---:|---:|---:|---:|")
    for tokens, times in result.lengths:
        print(f"| {tokens} | {fmt(times)} |")
    print()
    print(f"Batch of {len(TEXTS)} short texts, ms per text (median | min | max): ", end="")
    print(f"{fmt(result.batch_ms_per_text)}")
    print(f"Largest gap, batched vs single-call answer: {result.batch_gap:.2e}\n")


def report_agreement(results: dict[str, DeviceResult]) -> None:
    if len(results) < 2:
        print("## Device comparison\n\nNot made: fewer than two devices ran.")
        return
    (name_a, a), (name_b, b) = results.items()
    gap = max(abs(x - y) for x, y in zip(a.answers, b.answers, strict=True))
    decisions = [x > 0.5 for x in a.answers] == [y > 0.5 for y in b.answers]
    print(f"## {name_a} vs {name_b}\n")
    print(f"Largest gap in P(yes) over {len(a.answers)} texts: {gap:.2e}. ", end="")
    print(f"Yes/no decisions at 0.5 {'agree on every text' if decisions else 'DIFFER'}.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--repeats", type=int, default=20, help="timed calls per input length")
    args = parser.parse_args()

    problems = fetch_d1.snapshot_problems()
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    if problems:
        return 1

    import torch

    report_environment(args.repeats)
    results = {}
    for device, dtype_name in DEVICES.items():
        if device == "mps" and not torch.backends.mps.is_available():
            print(f"## {device} {dtype_name}\n\nSkipped: MPS is not available on this machine.\n")
            continue
        results[device] = measure(device, dtype_name, args.repeats)
        release(device)
        report_device(device, dtype_name, results[device])
    report_agreement(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
