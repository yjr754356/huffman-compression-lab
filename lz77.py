#滑动窗口匹配

def find_match(data, pos, window_size, max_length, candidates=None):
    if pos <= 0 or window_size <= 0 or max_length <= 0:
        return (0, 0)

    room = min(max_length, len(data) - pos)
    if room <= 0:
        return (0, 0)

    start_limit = max(0, pos - window_size)

    if candidates is None:
        starts = range(pos - 1, start_limit - 1, -1)
    else:
        starts = reversed(candidates)

    best_distance = 0
    best_length = 0

    for start in starts:
        if start < start_limit:
            break

        limit = pos - start
        if limit > room:
            limit = room
        if limit <= best_length:
            continue

        length = 0
        while length < limit and data[start + length] == data[pos + length]:
            length += 1

        if length > best_length:
            best_length = length
            best_distance = pos - start
            if best_length == room:
                break

    if best_length == 0:
        return (0, 0)
    return (best_distance, best_length)


    if best_length == 0:
        return (0, 0)
    return (best_distance, best_length)



WINDOW_SIZE = 4096
MAX_MATCH_LENGTH = 258
MIN_MATCH_LENGTH = 3


def encode(data, window_size=WINDOW_SIZE, max_length=MAX_MATCH_LENGTH, min_match=MIN_MATCH_LENGTH):
    tokens = []
    pos = 0
    size = len(data)

    while pos < size:
        distance, length = find_match(data, pos, window_size, max_length)

        if length >= min_match:
            tokens.append(("match", distance, length))
            pos += length
        else:
            tokens.append(("literal", data[pos]))
            pos += 1

    return tokens

def decode(tokens):
    output = bytearray()

    for token in tokens:
        if not isinstance(token, tuple) or not token:
            raise ValueError(f"malformed token: {token!r}")

        kind = token[0]

        if kind == "literal":
            if len(token) != 2:
                raise ValueError(f"literal must have 2 fields: {token!r}")
            output.append(token[1])

        elif kind == "match":
            if len(token) != 3:
                raise ValueError(f"match must have 3 fields: {token!r}")
            _, distance, length = token

            if not (1 <= distance <= len(output)):
                raise ValueError(f"distance {distance} out of range at output length {len(output)}")
            if not (1 <= length <= distance):
                raise ValueError(f"length {length} must satisfy 1 <= length <= distance {distance}")

            start = len(output) - distance
            output.extend(output[start:start + length])

        else:
            raise ValueError(f"unknown token type: {kind!r}")

    return bytes(output)

LITERAL_TAG = 0x00
MATCH_TAG = 0x01
LZ77_MAGIC = b"LZ01"


def serialize(tokens):
    out = bytearray(LZ77_MAGIC)

    for token in tokens:
        kind = token[0]
        if kind == "literal":
            value = token[1]
            if not (0 <= value <= 255):
                raise ValueError(f"literal value out of range: {value}")
            out.append(LITERAL_TAG)
            out.append(value)
        elif kind == "match":
            _, distance, length = token
            if not (1 <= distance <= 0xFFFF):
                raise ValueError(f"distance out of 16-bit range: {distance}")
            if not (1 <= length <= 0xFF):
                raise ValueError(f"length out of 8-bit range: {length}")
            out.append(MATCH_TAG)
            out.extend(distance.to_bytes(2, "little"))
            out.append(length)
        else:
            raise ValueError(f"unknown token type: {kind!r}")

    return bytes(out)


def deserialize(data):
    if len(data) < 4 or data[:4] != LZ77_MAGIC:
        raise ValueError("not a LZ01 file")

    tokens = []
    offset = 4

    while offset < len(data):
        tag = data[offset]

        if tag == LITERAL_TAG:
            if offset + 2 > len(data):
                raise ValueError(f"truncated literal at offset {offset}")
            tokens.append(("literal", data[offset + 1]))
            offset += 2

        elif tag == MATCH_TAG:
            if offset + 4 > len(data):
                raise ValueError(f"truncated match at offset {offset}")
            distance = int.from_bytes(data[offset + 1:offset + 3], "little")
            length = data[offset + 3]
            if distance == 0 or length == 0:
                raise ValueError(f"invalid match ({distance}, {length}) at offset {offset}")
            tokens.append(("match", distance, length))
            offset += 4

        else:
            raise ValueError(f"unknown tag 0x{tag:02x} at offset {offset}")

    return tokens

from pathlib import Path

#记录和原始字节都能完整还原
def compress_file(source_path, output_path):
    data = Path(source_path).read_bytes()
    tokens = encode(data)
    blob = serialize(tokens)
    Path(output_path).write_bytes(blob)


def decompress_file(source_path, output_path):
    data = Path(source_path).read_bytes()
    tokens = deserialize(data)
    original = decode(tokens)
    Path(output_path).write_bytes(original)

