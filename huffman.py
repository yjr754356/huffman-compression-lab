#实现哈夫曼压缩和解压
from pathlib import Path
from min_heap import MinHeap
from frequency import count_bytes, count_data

class HuffmanNode:
    def __init__(self,frequency, byte_value=None, left=None, right=None):
        self.frequency = frequency
        self.byte_value = byte_value
        self.left = left
        self.right = right

        if byte_value is not None:
            self.min_byte = byte_value
        else:
            self.min_byte = min(left.min_byte, right.min_byte)

    def __lt__(self, other):
        return (self.frequency, self.min_byte) < (other.frequency, other.min_byte)

#用频次表构建哈夫曼树
def build_huffman_tree(counts):
    leaves=[
        HuffmanNode(frequency, byte_value)
        for byte_value,frequency in enumerate(counts)
        if frequency > 0
    ]
    if not leaves:
        return None
    heap = MinHeap()
    heap.build(leaves)

    while len(heap.data) > 1:
        left = heap.pop_min()
        right = heap.pop_min()
        parent = HuffmanNode(left.frequency + right.frequency, left=left, right=right)
        heap.push(parent)

    return heap.pop_min()

#把树转成编码表
def build_codebook(root):
    codes = [None] * 256
    if root is None:
        return codes
    def visit(node, prefix):
        if node.byte_value is not None:
            codes[node.byte_value] = prefix or "0"
            return
        visit(node.left,prefix + "0")
        visit(node.right, prefix +"1")

    visit(root, "")
    return codes

#把编码表里的 0 和 1 真正压进字节
def pack_bits(data, codes):
    out = bytearray()
    buffer = 0
    used = 0
    bit_count = 0
    for byte_value in data:
        code = codes[byte_value]
        if code is None:
            raise ValueError(f"byte{byte_value} has no code")
        for bit in code:
            buffer = (buffer << 1) | int (bit)
            used += 1
            bit_count += 1
            if used == 8:
                out.append(buffer)
                buffer = 0
                used = 0
    if used > 0:
        out.append(buffer << (8 - used))

    return bytes(out), bit_count

def compress_bytes(data):
    counts = count_data(data)
    root = build_huffman_tree(counts)
    codes = build_codebook(root)
    packed, bit_count = pack_bits(data, codes)

    symbols = [(byte_value, frequency)
               for byte_value, frequency in enumerate(counts)
               if frequency > 0]

    out = bytearray(b"HUF1")
    out.extend(bit_count.to_bytes(8, "little"))
    out.extend(len(symbols).to_bytes(2, "little"))
    for byte_value, frequency in symbols:
        out.append(byte_value)
        out.extend(frequency.to_bytes(8, "little"))
    out.extend(packed)
    return bytes(out)

def decompress_bytes(data):
    counts, bit_count, payload = parse_huf(data)
    root = build_huffman_tree(counts)
    return decode_payload(root, payload, bit_count)

#把压缩数据保存成 .huf 文件
def compress_file(source_path, target_path, block_size=64 * 1024):
    counts = count_bytes(source_path, block_size=block_size)
    root = build_huffman_tree(counts)
    codes = build_codebook(root)

    bit_count = sum(
        counts[byte_value] * len(codes[byte_value])
        for byte_value in range(256)
        if counts[byte_value] > 0
    )

    symbols = [(byte_value, frequency)
               for byte_value, frequency in enumerate(counts)
               if frequency > 0]

    with open(source_path, "rb") as source, open(target_path, "wb") as output:
        output.write(b"HUF1")
        output.write(bit_count.to_bytes(8, "little"))
        output.write(len(symbols).to_bytes(2, "little"))
        for byte_value, frequency in symbols:
            output.write(bytes([byte_value]))
            output.write(frequency.to_bytes(8, "little"))

        chunks = iter(lambda: source.read(block_size), b"")
        for packed_block in pack_bits_stream(chunks, codes):
            output.write(packed_block)


#从 .huf 文件读回频次表和压缩数据
def parse_huf(data):
    if len(data) < 14:
        raise ValueError("file too short: the fixed header needs 14 bytes")
    if data[:4] != b"HUF1":
        raise ValueError("bad magic: not a HUF1 file")

    bit_count = int.from_bytes(data[4:12], "little")
    symbol_count = int.from_bytes(data[12:14], "little")

    if symbol_count > 256:
        raise ValueError(f"too many symbols: {symbol_count}")

    records_end = 14 + 9 * symbol_count
    if len(data) < records_end:
        raise ValueError(
            f"truncated header: need {records_end} bytes, got {len(data)}"
        )

    counts = [0] * 256
    offset = 14

    for _ in range(symbol_count):
        byte_value = data[offset]
        frequency = int.from_bytes(data[offset + 1:offset + 9], "little")

        if frequency <= 0:
            raise ValueError(f"invalid frequency {frequency} for byte {byte_value}")
        if counts[byte_value] != 0:
            raise ValueError(f"duplicate record for byte {byte_value}")

        counts[byte_value] = frequency
        offset += 9

    payload = data[offset:]

    expected = (bit_count + 7) // 8
    if len(payload) != expected:
        raise ValueError(
            f"payload size mismatch: expected {expected} bytes, got {len(payload)}"
        )

    return counts, bit_count, payload

#解码函数
def decode_payload(root, payload, bit_count):
    if root is None:                                  # empty original file
        if bit_count != 0:
            raise ValueError("empty tree but bit_count > 0")
        return b""

    if root.byte_value is not None:                    # only one distinct byte
        if bit_count != root.frequency:
            raise ValueError("bit_count does not match the single symbol count")
        if any(payload):
            raise ValueError("payload should be all zeros for a single symbol")
        return bytes([root.byte_value]) * root.frequency

    needed = (bit_count + 7) // 8
    if len(payload) < needed:
        raise ValueError(f"payload too short: need {needed} bytes, got {len(payload)}")

    result = bytearray()
    node = root

    for i in range(bit_count):
        byte = payload[i // 8]
        bit = (byte >> (7 - (i % 8))) & 1
        node = node.left if bit == 0 else node.right
        if node is None:
            raise ValueError("bit stream ran off the tree")

        if node.byte_value is not None:                # leaf: emit and restart
            result.append(node.byte_value)
            node = root

    if node is not root:                               # ended mid-code
        raise ValueError("bit stream ends in the middle of a code")

    if len(result) != root.frequency:
        raise ValueError(
            f"decoded {len(result)} bytes but the tree expects {root.frequency}"
        )

    return bytes(result)

#生成还原文件
def decompress_file(source_path, output_path):
    with open(source_path, "rb") as file:
        data = file.read()
    original = decompress_bytes(data)
    Path(output_path).write_bytes(original)


def pack_bits_stream(chunks, codes):
    out = bytearray()
    buffer = 0
    used = 0
    bit_count = 0

    for chunk in chunks:
        for byte_value in chunk:
            code = codes[byte_value]
            if code is None:
                raise ValueError(f"byte {byte_value} has no code")

            for bit in code:
                buffer = (buffer << 1) | int(bit)
                used += 1
                bit_count += 1
                if used == 8:
                    out.append(buffer)
                    buffer = 0
                    used = 0

        if out:
            yield bytes(out)
            out.clear()

    if used > 0:
        out.append(buffer << (8 - used))
        yield bytes(out)

    return bit_count
