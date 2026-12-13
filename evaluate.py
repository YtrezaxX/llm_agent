"""Summarise graded benchmark results.

Each answer in the results file carries a "verdict":
    correct   matches the reference answer in data/dataset.json
    wrong     states something false as fact
    unknown   admits it does not know
    failure   the agent crashed or returned nothing

Score: correct +1, unknown 0, failure 0, wrong -1. A wrong answer stated as fact
costs more than admitting ignorance.

Usage: python evaluate.py data/benchmark_results_scraper_qwen3.5-9b.json
"""
import json
import sys
from collections import defaultdict
from statistics import mean, stdev

VERDICTS = ["correct", "wrong", "unknown", "failure"]
POINTS = {"correct": 1, "wrong": -1, "unknown": 0, "failure": 0}


def spread(values):
    """Mean and sample standard deviation over the runs."""
    return f"{mean(values):.1f} ± {stdev(values) if len(values) > 1 else 0:.1f}"


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print()


def main(path):
    with open(path, encoding="utf-8") as f:
        results = json.load(f)
    with open("data/dataset.json", encoding="utf-8") as f:
        questions = {q["id"]: q for q in json.load(f)}

    ungraded = [r for r in results if r["verdict"] not in VERDICTS]
    if ungraded:
        sys.exit(f"{len(ungraded)} answers have no valid verdict yet")

    configs = list(dict.fromkeys(r["config"] for r in results))
    by_run = defaultdict(list)
    for r in results:
        by_run[r["config"], r["run"]].append(r)
    runs = sorted({r["run"] for r in results})

    print(f"{results[0]['model']}, {results[0]['system']}: {len(questions)} questions, "
          f"{len(runs)} runs (mean ± standard deviation over the runs)\n")
    rows = []
    for config in configs:
        groups = [by_run[config, run] for run in runs]
        counts = [spread([sum(r["verdict"] == v for r in g) for g in groups]) for v in VERDICTS]
        score = spread([sum(POINTS[r["verdict"]] for r in g) for g in groups])
        seconds = spread([mean(r["duration"] for r in g) for g in groups])
        rows.append([config, *counts, score, seconds])
    table(["Configuration", *VERDICTS, "score", "seconds/question"], rows)

    # One letter per run, so unstable answers stand out.
    letters = {"correct": "C", "wrong": "W", "unknown": "?", "failure": "F"}
    rows = []
    for qid, q in questions.items():
        cells = []
        for config in configs:
            cells.append("".join(letters[r["verdict"]] for run in runs
                                 for r in by_run[config, run] if r["id"] == qid))
        rows.append([str(qid), q["difficulty"], *cells])
    print("C = correct, W = wrong, ? = unknown, F = failure, one letter per run\n")
    table(["Question", "Difficulty", *configs], rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
