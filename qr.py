"""A QR code for a short URL, as inline SVG, with the standard library only.

build.py draws the tools' "scan with your iPhone" codes with it at build time,
so the pages fetch nothing and run no script for them. Byte mode, error
correction level M, versions 1 to 10 (up to 213 bytes), after Project Nayuki's
reference design (MIT).
"""

# Index = version; [0] is unused. Codewords of error correction per block, and blocks, at level M.
ECC_PER_BLOCK = (-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26)
BLOCKS = (-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5)
FORMAT_M = 0  # level M's two format bits


def raw_modules(version):
    """Modules left for data and error correction once the fixed patterns are drawn."""
    result = (16 * version + 128) * version + 64
    if version >= 2:
        align = version // 7 + 2
        result -= (25 * align - 10) * align - 55
        if version >= 7:
            result -= 36
    return result


def data_codewords(version):
    return raw_modules(version) // 8 - ECC_PER_BLOCK[version] * BLOCKS[version]


def gf_multiply(x, y):
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = gf_multiply(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = gf_multiply(root, 0x02)
    return result


def rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for i, coefficient in enumerate(divisor):
            result[i] ^= gf_multiply(coefficient, factor)
    return result


def codewords(text):
    """The data in byte mode, padded, with error correction, interleaved; and its version."""
    data = text.encode("utf-8")
    for version in range(1, 11):
        count_bits = 8 if version < 10 else 16
        if 4 + count_bits + 8 * len(data) <= data_codewords(version) * 8:
            break
    else:
        raise ValueError(f"too long for a version 10 QR code: {len(data)} bytes")
    bits = [int(b) for b in f"{0b0100:04b}{len(data):0{count_bits}b}"]
    for byte in data:
        bits += [(byte >> i) & 1 for i in reversed(range(8))]
    capacity = data_codewords(version) * 8
    bits += [0] * min(4, capacity - len(bits))
    bits += [0] * (-len(bits) % 8)
    body = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(body) < data_codewords(version):
        body.append(pad)
        pad ^= 0xEC ^ 0x11
    blocks_n, ecc_n = BLOCKS[version], ECC_PER_BLOCK[version]
    raw = raw_modules(version) // 8
    short_blocks = blocks_n - raw % blocks_n
    short_len = raw // blocks_n
    divisor = rs_divisor(ecc_n)
    blocks, k = [], 0
    for i in range(blocks_n):
        chunk = body[k:k + short_len - ecc_n + (0 if i < short_blocks else 1)]
        k += len(chunk)
        ecc = rs_remainder(chunk, divisor)
        if i < short_blocks:
            chunk = chunk + [0]
        blocks.append(chunk + ecc)
    out = []
    for i in range(len(blocks[0])):
        for j, block in enumerate(blocks):
            if i != short_len - ecc_n or j >= short_blocks:
                out.append(block[i])
    return version, out


MASKS = (
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


class Matrix:
    def __init__(self, version):
        self.version = version
        self.size = version * 4 + 17
        self.dark = [[False] * self.size for _ in range(self.size)]
        self.fixed = [[False] * self.size for _ in range(self.size)]

    def put(self, x, y, dark):
        self.dark[y][x] = dark
        self.fixed[y][x] = True

    def alignment_positions(self):
        if self.version == 1:
            return []
        align = self.version // 7 + 2
        step = (self.version * 8 + align * 3 + 5) // (align * 4 - 4) * 2
        return sorted([self.size - 7 - i * step for i in range(align - 1)] + [6])

    def patterns(self):
        n = self.size
        for i in range(n):
            self.put(6, i, i % 2 == 0)
            self.put(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n:
                        self.put(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        positions = self.alignment_positions()
        last = len(positions) - 1
        for i, ax in enumerate(positions):
            for j, ay in enumerate(positions):
                if (i, j) in ((0, 0), (0, last), (last, 0)):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.put(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)
        self.format_bits(0)
        if self.version >= 7:
            rem = self.version
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            bits = self.version << 12 | rem
            for i in range(18):
                bit = (bits >> i) & 1 == 1
                a, b = n - 11 + i % 3, i // 3
                self.put(a, b, bit)
                self.put(b, a, bit)

    def format_bits(self, mask):
        data = FORMAT_M << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        bit = lambda i: (bits >> i) & 1 == 1
        n = self.size
        for i in range(6):
            self.put(8, i, bit(i))
        self.put(8, 7, bit(6))
        self.put(8, 8, bit(7))
        self.put(7, 8, bit(8))
        for i in range(9, 15):
            self.put(14 - i, 8, bit(i))
        for i in range(8):
            self.put(n - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.put(8, n - 15 + i, bit(i))
        self.put(8, n - 8, True)

    def place(self, words):
        n, i, total = self.size, 0, len(words) * 8
        right = n - 1
        while right >= 1:
            if right == 6:
                right = 5
            for vert in range(n):
                for j in range(2):
                    x = right - j
                    upward = (right + 1) & 2 == 0
                    y = n - 1 - vert if upward else vert
                    if not self.fixed[y][x] and i < total:
                        self.dark[y][x] = (words[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1
            right -= 2

    def apply_mask(self, mask):
        test = MASKS[mask]
        for y in range(self.size):
            for x in range(self.size):
                if not self.fixed[y][x] and test(x, y):
                    self.dark[y][x] = not self.dark[y][x]

    def penalty(self):
        n, score, grid = self.size, 0, self.dark
        lines = [row for row in grid] + [[grid[y][x] for y in range(n)] for x in range(n)]
        finder = [True, False, True, True, True, False, True]
        for line in lines:
            run = 1
            for a, b in zip(line, line[1:]):
                if a == b:
                    run += 1
                else:
                    if run >= 5:
                        score += 3 + run - 5
                    run = 1
            if run >= 5:
                score += 3 + run - 5
            padded = [False] * 4 + line + [False] * 4
            for k in range(len(padded) - 6):
                if padded[k:k + 7] == finder:
                    before, after = padded[max(0, k - 4):k], padded[k + 7:k + 11]
                    if len(before) == 4 and not any(before) or len(after) == 4 and not any(after):
                        score += 40
        for y in range(n - 1):
            for x in range(n - 1):
                if grid[y][x] == grid[y][x + 1] == grid[y + 1][x] == grid[y + 1][x + 1]:
                    score += 3
        dark = sum(map(sum, grid))
        score += abs(dark * 20 - n * n * 10) // (n * n) * 10
        return score


def matrix(text):
    version, words = codewords(text)
    m = Matrix(version)
    m.patterns()
    m.place(words)
    best = None
    for mask in range(8):
        m.apply_mask(mask)
        m.format_bits(mask)
        score = m.penalty()
        if best is None or score < best[0]:
            best = (score, mask)
        m.apply_mask(mask)
    m.apply_mask(best[1])
    m.format_bits(best[1])
    return m.dark


def svg(text, label, size=148):
    """The code as an <svg> with a four-module quiet zone, dark on white, and an accessible name."""
    grid = matrix(text)
    n = len(grid)
    path = []
    for y, row in enumerate(grid):
        x = 0
        while x < n:
            if row[x]:
                start = x
                while x < n and row[x]:
                    x += 1
                path.append(f"M{start + 4} {y + 4}h{x - start}v1h-{x - start}z")
            else:
                x += 1
    side = n + 8
    return (f'<svg class="qr" role="img" aria-label="{label}" width="{size}" height="{size}" '
            f'viewBox="0 0 {side} {side}" shape-rendering="crispEdges"><rect width="{side}" height="{side}" fill="#fff"/>'
            f'<path fill="#101722" d="{"".join(path)}"/></svg>')
