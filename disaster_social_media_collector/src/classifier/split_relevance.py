"""
Split reddit_relevance.ndjson into one file per classification.

Each output record holds only the fields that were sent to the API
(post_id, subreddit, title, body after cleanup/truncation) plus the
model's classification and confidence. A report file lists the post
count and average confidence for each classification.

Usage:
    python src/classifier/split_relevance.py
    python src/classifier/split_relevance.py --input path/to/file.ndjson
"""

import argparse
import json
import logging
from pathlib import Path

# prepare_post builds exactly the payload sent to the API, so reusing it
# keeps these files in sync with what the model actually saw.
from relevance_prompt import (
    CLASSIFICATIONS,
    DATA_DIR,
    OUTPUT_PATH,
    prepare_post,
)

logger = logging.getLogger(__name__)

SPLIT_DIR = DATA_DIR / "relevance_split"
REPORT_PATH = SPLIT_DIR / "relevance_report.txt"


def split_file(input_path, output_dir):
    """
    Write one NDJSON file per classification and return
    per-classification counts and confidence totals.
    """

    output_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        label: {"count": 0, "confidence_sum": 0.0}
        for label in CLASSIFICATIONS
    }

    handles = {
        label: (output_dir / f"{label}_sep.ndjson").open(
            "w", encoding="utf-8"
        )
        for label in CLASSIFICATIONS
    }

    skipped = 0

    try:
        with input_path.open("r", encoding="utf-8") as f:

            for line_number, line in enumerate(f, start=1):

                if not line.strip():
                    continue

                try:
                    record = json.loads(line)
                    relevance = record["relevance"]
                    label = relevance["classification"]
                    confidence = float(relevance["confidence"])
                    sent = prepare_post(record["post"])

                except (json.JSONDecodeError, KeyError,
                        TypeError, ValueError):
                    logger.warning(
                        "Skipping invalid record at line %s",
                        line_number
                    )
                    skipped += 1
                    continue

                if label not in handles:
                    logger.warning(
                        "Unknown classification %r at line %s",
                        label,
                        line_number
                    )
                    skipped += 1
                    continue

                sent["classification"] = label
                sent["confidence"] = confidence

                handles[label].write(
                    json.dumps(sent, ensure_ascii=False) + "\n"
                )

                stats[label]["count"] += 1
                stats[label]["confidence_sum"] += confidence

    finally:
        for handle in handles.values():
            handle.close()

    return stats, skipped


def write_report(stats, skipped, input_path, report_path):
    """Write counts and average confidence per classification."""

    total = sum(s["count"] for s in stats.values())

    lines = [
        "Reddit relevance classification report",
        f"Input: {input_path}",
        f"Total classified posts: {total}",
        f"Skipped invalid records: {skipped}",
        "",
        f"{'classification':<22}{'posts':>8}{'share':>9}"
        f"{'avg confidence':>17}",
    ]

    for label in CLASSIFICATIONS:
        count = stats[label]["count"]
        share = count / total if total else 0
        avg = (
            f"{stats[label]['confidence_sum'] / count:.3f}"
            if count else "n/a"
        )

        lines.append(
            f"{label:<22}{count:>8}{share:>9.1%}{avg:>17}"
        )

    report = "\n".join(lines) + "\n"

    report_path.write_text(report, encoding="utf-8")

    return report


def main():

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    _ = parser.add_argument(
        "--input",
        type=Path,
        default=OUTPUT_PATH,
        help=f"Classified NDJSON file (default: {OUTPUT_PATH})"
    )
    _ = parser.add_argument(
        "--output-dir",
        type=Path,
        default=SPLIT_DIR,
        help=f"Directory for split files and report (default: {SPLIT_DIR})"
    )
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(f"Input file not found: {args.input}")

    stats, skipped = split_file(args.input, args.output_dir)

    report = write_report(
        stats,
        skipped,
        args.input,
        args.output_dir / REPORT_PATH.name
    )

    print(report)
    logger.info("Split files written to %s", args.output_dir)


if __name__ == "__main__":
    main()
