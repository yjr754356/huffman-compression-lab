import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import combined
import lz77

class StageThreeTests(unittest.TestCase):
    def test_file_round_trip(self):
        cases = (b"", b"ABCABCABC", b"\x00" * 40, bytes(range(256)))

        for codec in (lz77, combined):
            for data in cases:
                with self.subTest(codec=codec.__name__, size=len(data)):
                    with TemporaryDirectory() as folder:
                        source = Path(folder) / "source.bin"
                        packed = Path(folder) / "packed.bin"
                        restored = Path(folder) / "restored.bin"

                        source.write_bytes(data)
                        codec.compress_file(source, packed)
                        codec.decompress_file(packed, restored)

                        self.assertEqual(restored.read_bytes(), data)