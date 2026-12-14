import math

from huffman import parse_huf


def analyze_huf(path):
    with open(path, "rb") as file:
        data = file.read()

    counts, bit_count, _payload = parse_huf(data)

    original_bytes = sum(counts)
    compressed_bytes = len(data)

    if original_bytes == 0:
        return {"entropy": 0.0, "avg_code_length": 0.0, "compression_ratio": None}

    entropy = 0.0
    for frequency in counts:
        if frequency > 0:
            p = frequency / original_bytes
            entropy -= p * math.log2(p)
    if entropy == 0:
        entropy = 0.0                      # avoid -0.0 for a single symbol

    avg_code_length = bit_count / original_bytes
    compression_ratio = compressed_bytes / original_bytes * 100

    return {
        "entropy": entropy,
        "avg_code_length": avg_code_length,
        "compression_ratio": compression_ratio,
    }

def entropy_from_counts(counts):
    total = sum(counts)
    if total == 0:
        return 0.0

    entropy = 0.0
    for frequency in counts:
        if frequency > 0:
            p = frequency / total
            entropy -= p * math.log2(p)

    return 0.0 if entropy == 0 else entropy


