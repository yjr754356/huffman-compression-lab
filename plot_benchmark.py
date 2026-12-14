import csv
from pathlib import Path

import matplotlib.pyplot as plt


OUTPUT = Path("benchmark_output")
SIZES = (102400, 1048576, 5242880)
SIZE_LABELS = ("100 KiB", "1 MiB", "5 MiB")
KINDS = ("text", "source", "log")
ALGORITHMS = ("huffman", "lz77", "combined")


def plot_metric(rows, field, ylabel, filename, algorithms):
    figure, axes = plt.subplots(
        1, 3, figsize=(12, 4), constrained_layout=True
    )

    for axis, kind in zip(axes, KINDS):
        for algorithm in algorithms:
            values = {
                int(row["original_bytes"]): float(row[field])
                for row in rows
                if row["kind"] == kind and row["algorithm"] == algorithm
            }
            axis.plot(SIZE_LABELS, [values[size] for size in SIZES],
                      marker="o", label=algorithm)

        axis.set_title(kind)
        axis.set_xlabel("Input size")
        axis.set_ylabel(ylabel)
        axis.grid(alpha=0.25)
        axis.legend()

    figure.savefig(OUTPUT / filename, dpi=200)
    plt.close(figure)


def main():
    with (OUTPUT / "results.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    plot_metric(rows, "compression_ratio_pct", "Compressed / original (%)",
                "compression_ratio.png", ALGORITHMS)
    plot_metric(rows, "compress_ms", "Compression time (ms)",
                "compress_time.png", ALGORITHMS)
    plot_metric(rows, "decompress_ms", "Decompression time (ms)",
                "decompress_time.png", ALGORITHMS)
    plot_metric(rows, "huffman_avg_code_length", "Average code length (bits/byte)",
                "huffman_code_length.png", ("huffman",))


if __name__ == "__main__":
    main()