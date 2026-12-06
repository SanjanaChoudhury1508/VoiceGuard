import argparse
import json
from pathlib import Path

from voiceguard.policies.catalogue import POLICY_CATALOGUE
from voiceguard.policies.engine import evaluate_policies

POLICY_IDS = sorted(POLICY_CATALOGUE.keys())

def load_dataset(dataset_path: str) -> list[dict]:
    """Load and validate an evaluation dataset."""

    path = Path(dataset_path)

    with path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Dataset must be a JSON list.")

    seen_ids = set()

    for example in dataset:
        if not isinstance(example, dict):
            raise ValueError("Each example must be an object.")

        example_id = example.get("id")
        transcript = example.get("transcript")
        expected = example.get("expected_violations")

        if not isinstance(example_id, str) or not example_id:
            raise ValueError("Every example needs a valid ID.")

        if example_id in seen_ids:
            raise ValueError(f"Duplicate example ID: {example_id}")

        seen_ids.add(example_id)

        if not isinstance(transcript, list) or not transcript:
            raise ValueError(f"{example_id}: transcript must be nonempty.")

        if not isinstance(expected, list):
            raise ValueError(
                f"{example_id}: expected_violations must be a list."
            )

        if len(expected) != len(set(expected)):
            raise ValueError(
                f"{example_id}: duplicate expected policy IDs."
            )

        unknown = set(expected) - set(POLICY_IDS)

        if unknown:
            raise ValueError(
                f"{example_id}: unknown policy IDs: {sorted(unknown)}"
            )

        for message in transcript:
            if (
                not isinstance(message, dict)
                or message.get("speaker") not in {"customer", "agent"}
                or not isinstance(message.get("text"), str)
                or not message["text"].strip()
            ):
                raise ValueError(
                    f"{example_id}: invalid transcript message."
                )

    return dataset


def calculate_metrics(tp: int, fp: int, fn: int, tn: int) -> dict:
    """Calculate binary classification metrics."""

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    false_positive_rate = (
        fp / (fp + tn) if fp + tn else 0.0
    )

    accuracy = (
        (tp + tn) / (tp + fp + fn + tn)
        if tp + fp + fn + tn
        else 0.0
    )

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "false_positive_rate": false_positive_rate,
        "accuracy": accuracy,
    }


def evaluate_dataset(dataset: list[dict]) -> dict:
    """Evaluate the policy engine against labelled examples."""

    counts = {
        policy_id: {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for policy_id in POLICY_IDS
    }

    example_results = []

    for example in dataset:
        expected = set(example["expected_violations"])

        predicted_violations = evaluate_policies(
            example["transcript"]
        )

        predicted = {
            violation["policy_id"]
            for violation in predicted_violations
        }

        for policy_id in POLICY_IDS:
            actual_positive = policy_id in expected
            predicted_positive = policy_id in predicted

            if actual_positive and predicted_positive:
                counts[policy_id]["tp"] += 1
            elif not actual_positive and predicted_positive:
                counts[policy_id]["fp"] += 1
            elif actual_positive and not predicted_positive:
                counts[policy_id]["fn"] += 1
            else:
                counts[policy_id]["tn"] += 1

        example_results.append({
            "id": example["id"],
            "expected": sorted(expected),
            "predicted": sorted(predicted),
            "correct": expected == predicted,
        })

    per_policy = {
        policy_id: calculate_metrics(**values)
        for policy_id, values in counts.items()
    }

    totals = {
        metric: sum(values[metric] for values in counts.values())
        for metric in ("tp", "fp", "fn", "tn")
    }

    micro = calculate_metrics(**totals)

    macro = {
        metric: sum(
            result[metric] for result in per_policy.values()
        ) / len(per_policy)
        for metric in (
            "precision",
            "recall",
            "f1_score",
            "false_positive_rate",
            "accuracy",
        )
    }

    return {
        "examples_evaluated": len(dataset),
        "per_policy": per_policy,
        "micro_average": micro,
        "macro_average": macro,
        "example_results": example_results,
    }


def print_report(results: dict) -> None:
    """Print a readable evaluation report."""

    print("\nVOICEGUARD EVALUATION REPORT")
    print("=" * 75)
    print(f"Examples evaluated: {results['examples_evaluated']}")

    print("\nPER-POLICY METRICS")
    print("-" * 75)
    print(
        f"{'Policy':<12} {'TP':>4} {'FP':>4} {'FN':>4} "
        f"{'TN':>4} {'Precision':>11} {'Recall':>9} {'F1':>9} {'FPR':>9}"
    )

    for policy_id, metrics in results["per_policy"].items():
        print(
            f"{policy_id:<12} "
            f"{metrics['tp']:>4} "
            f"{metrics['fp']:>4} "
            f"{metrics['fn']:>4} "
            f"{metrics['tn']:>4} "
            f"{metrics['precision']:>11.3f} "
            f"{metrics['recall']:>9.3f} "
            f"{metrics['f1_score']:>9.3f} "
            f"{metrics['false_positive_rate']:>9.3f}"
        )

    for average_name in ("micro_average", "macro_average"):
        metrics = results[average_name]

        print(f"\n{average_name.upper().replace('_', ' ')}")

        for metric, value in metrics.items():
            if isinstance(value, float):
                print(f"{metric}: {value:.3f}")
            else:
                print(f"{metric}: {value}")

    incorrect = [
        result
        for result in results["example_results"]
        if not result["correct"]
    ]

    print(f"\nINCORRECT EXAMPLES: {len(incorrect)}")

    for result in incorrect:
        print(
            f"{result['id']}: "
            f"expected={result['expected']}, "
            f"predicted={result['predicted']}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate VoiceGuard policy detection."
    )

    parser.add_argument(
        "--dataset",
        default="evaluation/development.json",
        help="Path to the labelled evaluation dataset.",
    )

    args = parser.parse_args()

    dataset = load_dataset(args.dataset)
    results = evaluate_dataset(dataset)
    print_report(results)


if __name__ == "__main__":
    main()