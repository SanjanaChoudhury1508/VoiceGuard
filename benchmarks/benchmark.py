import argparse
import json
import statistics
import time
import tracemalloc
from pathlib import Path

from voiceguard.policies.engine import evaluate_policies

def load_dataset(path: str):
    """Load benchmark conversations from a JSON dataset."""
    with Path(path).open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Benchmark dataset must be a non-empty JSON list.")

    return dataset


def percentile(values, percentile_value):
    """Calculate a percentile using the nearest-rank method."""
    ordered = sorted(values)
    rank = max(1, int((percentile_value / 100) * len(ordered) + 0.999999))
    return ordered[rank - 1]



def benchmark(dataset, iterations):
    """Measure policy-engine latency, throughput, and traced memory."""
    transcripts = [example["transcript"] for example in dataset]

    if not transcripts:
        raise ValueError("No transcripts available for benchmarking.")

    # Warm up the engine.
    for transcript in transcripts:
        evaluate_policies(transcript)

    # Pass 1: latency and throughput, without memory tracing.
    latencies = []
    total_runs = 0

    benchmark_start = time.perf_counter()

    for iteration in range(iterations):
        transcript = transcripts[iteration % len(transcripts)]

        start = time.perf_counter()
        evaluate_policies(transcript)
        elapsed = time.perf_counter() - start

        latencies.append(elapsed * 1000)
        total_runs += 1

    total_elapsed = time.perf_counter() - benchmark_start

    # Pass 2: memory measurement, without retaining latency samples.
    tracemalloc.start()

    baseline_current, baseline_peak = tracemalloc.get_traced_memory()

    for iteration in range(iterations):
        transcript = transcripts[iteration % len(transcripts)]
        evaluate_policies(transcript)

    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "iterations": total_runs,
        "average_latency_ms": statistics.mean(latencies),
        "p50_latency_ms": percentile(latencies, 50),
        "p95_latency_ms": percentile(latencies, 95),
        "p99_latency_ms": percentile(latencies, 99),
        "throughput_per_second": total_runs / total_elapsed,
        "current_memory_kb": max(0, current_memory - baseline_current) / 1024,
        "peak_memory_kb": max(0, peak_memory - baseline_peak) / 1024,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark VoiceGuard policy-engine performance."
    )
    parser.add_argument(
        "--dataset",
        default="evaluation/development.json",
        help="JSON dataset containing benchmark transcripts.",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=1000,
        help="Number of policy-engine evaluations to perform.",
    )

    args = parser.parse_args()

    if args.iterations <= 0:
        parser.error("--iterations must be greater than zero.")

    dataset = load_dataset(args.dataset)
    results = benchmark(dataset, args.iterations)

    print("\nVOICEGUARD PERFORMANCE BENCHMARK")
    print("=" * 55)
    print(f"Dataset examples:       {len(dataset)}")
    print(f"Iterations:             {results['iterations']}")
    print(f"Average latency:        {results['average_latency_ms']:.4f} ms")
    print(f"P50 latency:            {results['p50_latency_ms']:.4f} ms")
    print(f"P95 latency:            {results['p95_latency_ms']:.4f} ms")
    print(f"P99 latency:            {results['p99_latency_ms']:.4f} ms")
    print(f"Throughput:             {results['throughput_per_second']:.2f} analyses/sec")
    print(f"Current memory:         {results['current_memory_kb']:.2f} KB")
    print(f"Peak memory:            {results['peak_memory_kb']:.2f} KB")
    print("=" * 55)


if __name__ == "__main__":
    main()
