'''
1. 定义函数 def count_bytes(path):。
2. 在函数里用 counts = [0] * 256 创建计数表。一个字节的值在 0 到 255 之间，可以直接拿字节值当下标。
3. 用 with open(path, "rb") as file: 打开文件，再用 file.read() 读出字节。rb 是二进制读取模式，文本和图片都能用同一种方式读取。
4. 遍历读出的字节。每读到一个 byte，就执行 counts[byte] += 1。循环结束后，在循环外写 return counts，然后保存。
比如 A 的字节值是 65，每读到一个 A，就给 counts[65] 加 1。'''

def count_data(data):
    counts = [0] * 256
    for byte in data:
        counts[byte] += 1
    return counts


def count_bytes(path, block_size=64 * 1024):
    counts = [0] * 256
    with open(path, "rb") as file:
        while True:
            block = file.read(block_size)
            if not block:
                break
            for byte in block:
                counts[byte] += 1
    return counts
