import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from huffman import compress_file, decompress_file


class HuffmanTests(unittest.TestCase):
    def test_round_trip(self):
        cases = {
            "普通样本": b"ABAC",
            "空文件": b"",
            "单一字节": b"\x00" * 13,
            "全部字节值": bytes(range(256)),
        }

        with TemporaryDirectory() as folder:
            source = Path(folder) / "source.bin"
            compressed = Path(folder) / "compressed.huf"
            restored = Path(folder) / "restored.bin"

            for name, data in cases.items():
                with self.subTest(case=name):
                    source.write_bytes(data)
                    compress_file(source, compressed)
                    decompress_file(compressed, restored)
                    self.assertEqual(restored.read_bytes(), data)

    def test_truncated_file(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "source.bin"
            compressed = Path(folder) / "compressed.huf"
            restored = Path(folder) / "restored.bin"

            source.write_bytes(b"ABAC")
            compress_file(source, compressed)
            compressed.write_bytes(compressed.read_bytes()[:-1])

            with self.assertRaises(ValueError):
                decompress_file(compressed, restored)

            self.assertFalse(restored.exists())