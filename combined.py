from pathlib import Path

import huffman
import lz77

MAGIC = b"LZH1"


def compress_file(source_path, output_path):
    data = Path(source_path).read_bytes()
    inner = huffman.compress_bytes(lz77.serialize(lz77.encode(data)))
    Path(output_path).write_bytes(MAGIC + inner)


def decompress_file(source_path, output_path):
    blob = Path(source_path).read_bytes()

    if len(blob) < 4 or blob[:4] != MAGIC:
        raise ValueError("not a LZH1 file")

    inner = huffman.decompress_bytes(blob[4:])
    tokens = lz77.deserialize(inner)
    original = lz77.decode(tokens)

    Path(output_path).write_bytes(original)
