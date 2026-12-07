import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from frequency import count_bytes
from min_heap import MinHeap


class StageOneTests(unittest.TestCase):
    def test_byte_frequency(self):
        with TemporaryDirectory() as folder:
            sample = Path(folder) / "sample.bin"
            sample.write_bytes(b"ABRACADABRA")
            counts = count_bytes(sample)

            self.assertEqual(len(counts), 256)
            self.assertEqual([counts[b] for b in b"ABCDR"], [5, 2, 1, 1, 2])
            self.assertEqual(sum(counts), 11)

    def test_heap_push(self):
        heap = MinHeap()
        for value in (5, 1, 4, 0):
            heap.push(value)

        self.assertEqual([heap.pop_min() for _ in range(4)], [0, 1, 4, 5])

    def test_heap_build(self):
        heap = MinHeap()
        heap.build([5, 1, 4, 0, 1])

        self.assertEqual([heap.pop_min() for _ in range(5)], [0, 1, 1, 4, 5])
        self.assertEqual(heap.data, [])
        with self.assertRaises(IndexError):
            heap.pop_min()
            