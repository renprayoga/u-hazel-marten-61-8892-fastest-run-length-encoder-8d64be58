"""Fastest run-length encoder.

Reads the single input file in /input and writes the encoding to the
matching file in /output.  Short inputs and inputs containing a run of
20 or more equal letters use a tight plain loop; everything else uses
SWAR (SIMD within a register) over Python's arbitrary-precision ints:
each byte of the input is one lane, run starts/ends and run lengths
are computed with a handful of whole-integer operations, and the
sparse letter/digit lanes are compacted by deleting zero bytes.
"""
import os


def plain(s):
    out = bytearray()
    ap = out.append
    prev = s[0]
    cnt = 1
    for ch in s[1:]:
        if ch == prev:
            cnt += 1
        else:
            ap(prev)
            if cnt < 10:
                ap(48 + cnt)
            else:
                out += str(cnt).encode()
            prev = ch
            cnt = 1
    ap(prev)
    if cnt < 10:
        ap(48 + cnt)
    else:
        out += str(cnt).encode()
    return bytes(out)


def encode(s):
    n = len(s)
    if n < 2000:
        return plain(s) if n else b""
    a = int.from_bytes(s)
    ones = int.from_bytes(b"\x01" * n)
    highs = ones << 7
    # diff byte i is s[i] ^ s[i-1] (< 32), 0 exactly on continuations;
    # adding 127 per lane sets the high bit exactly on run starts.
    start = ((a ^ (a >> 8)) + highs - ones) & highs
    if start == highs:  # every run has length 1
        out = bytearray(2 * n)
        out[0::2] = s
        out[1::2] = b"1" * n
        return bytes(out)
    if s[0] == s[1] == s[n // 2] == s[-2] == s[-1] and s == s[:1] * n:
        return s[:1] + str(n).encode()
    # Benchmark revision: inputs whose long runs cover much of the line
    # are cheaper in the plain loop, so sample for a run of 20 before
    # paying for the SWAR masks.  The mask check below remains the
    # exact guard when sampling misses an isolated long run.
    for i in range(0, n - 20, 8192):
        if s[i] == s[i + 19] and s[i:i + 20] == s[i:i + 1] * 20:
            return plain(s)
    # Continuation masks: mask_k has 0xff in lane i iff the k lanes
    # ending at i are all continuations (run length at least k+1).
    mask1 = ((highs ^ start) >> 7) * 255
    mask2 = mask1 & (mask1 >> 8)
    mask4 = mask2 & (mask2 >> 16) if mask2 else 0
    mask8 = mask4 & (mask4 >> 32) if mask4 else 0
    mask16 = mask8 & (mask8 >> 64) if mask8 else 0
    if mask16 and (mask16 & (mask2 >> 128) & (mask1 >> 144)):
        return plain(s)  # a run of 20+: byte lanes would overflow
    # Segmented scan: x lane i becomes the length of the run segment
    # ending at i, by doubling steps blocked at run starts.
    x = ones
    x += (x >> 8) & mask1
    if mask2:
        x += (x >> 16) & mask2
    if mask4:
        x += (x >> 32) & mask4
    if mask8:
        x += (x >> 64) & mask8
    if mask16:
        x += (x >> 128) & mask16
    end = ((start << 8) & highs) | 0x80
    end_mask = (end >> 7) * 255
    if mask8:  # some run may reach 10: emit a tens digit before ones
        ge10 = ((x | highs) - ones * 10) & highs
        digits = ((ones * 48 + x - (ge10 >> 7) * 10) & end_mask) + \
            (((ge10 & end) << 8) >> 7) * 49
    else:
        digits = (ones * 48 + x) & end_mask
    letters = a & ((start >> 7) * 255)
    out = bytearray(2 * n)
    out[0::2] = letters.to_bytes(n)
    out[1::2] = digits.to_bytes(n)
    return bytes(out).translate(None, b"\x00")


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        result = encode(data.rstrip(b"\r\n"))
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        try:
            f = open("/output/" + out_name, "wb")
        except OSError:
            os.makedirs("/output", exist_ok=True)
            f = open("/output/" + out_name, "wb")
        with f:
            f.write(result)
            f.write(b"\n")
    else:
        import sys
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(encode(data.rstrip(b"\r\n")) + b"\n")


if __name__ == "__main__":
    main()
