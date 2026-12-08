"""Add swing modes to a SmartIR Daikin (ARC4xx, 280-bit protocol) code file.

Frame 3 (19 bytes): byte 8 low nibble = vertical louvre (0 stop, F swing),
byte 9 low nibble = horizontal louvre (0 stop, F swing), byte 18 = checksum
(sum of bytes 0-17 & 0xFF).
"""
import base64, json, sys

US = 269 / 8192 * 1000  # Broadlink tick length in microseconds

SWING_MODES = {          # name: (vertical nibble, horizontal nibble)
    "off": (0x0, 0x0),
    "vertical": (0xF, 0x0),
    "horizontal": (0x0, 0xF),
    "both": (0xF, 0xF),
}


def ticks(b64):
    d = base64.b64decode(b64)
    n = int.from_bytes(d[2:4], "little")
    p = d[4:4 + n]
    i = 0
    out = []
    while i < len(p):
        v = p[i]
        i += 1
        if v == 0:
            v = int.from_bytes(p[i:i + 2], "big")
            i += 2
        out.append(v)
    return d[:2], out, d[4 + n:]


def encode(head, t, tail):
    body = bytearray()
    for v in t:
        if v > 255:
            body += bytes([0]) + v.to_bytes(2, "big")
        else:
            body.append(v)
    return base64.b64encode(bytes(head) + len(body).to_bytes(2, "little") + bytes(body) + tail).decode()


def parse(t):
    """Frames as (index of each bit's space tick, decoded bytes)."""
    frames = []
    i = 0
    cur = None
    while i < len(t) - 1:
        m, s = t[i] * US, t[i + 1] * US
        if m > 2800 and 1300 < s < 2200:
            cur = []
            frames.append(cur)
            i += 2
            continue
        if cur is not None and m < 700:
            if s > 5000:
                cur = None
                i += 2
                continue
            cur.append(i + 1)
        i += 2
    out = []
    for idx in frames:
        bits = [1 if t[j] * US > 900 else 0 for j in idx]
        idx = idx[:len(bits) // 8 * 8]
        by = [sum(bits[k * 8 + j] << j for j in range(8)) for k in range(len(idx) // 8)]
        out.append((idx, by))
    return out


def set_louvres(b64, vertical, horizontal):
    head, t, tail = ticks(b64)
    idx, by = parse(t)[2]
    assert len(by) == 19 and by[0] == 0x11 and by[1] == 0xDA, by
    assert sum(by[:18]) & 0xFF == by[18], "checksum mismatch in source"
    bits = [(by[k // 8] >> (k % 8)) & 1 for k in range(len(idx))]
    one = next(t[j] for j, b in zip(idx, bits) if b)
    zero = next(t[j] for j, b in zip(idx, bits) if not b)
    nb = list(by)
    nb[8] = (nb[8] & 0xF0) | vertical
    nb[9] = (nb[9] & 0xF0) | horizontal
    nb[18] = sum(nb[:18]) & 0xFF
    for k in range(len(idx)):
        t[idx[k]] = one if (nb[k // 8] >> (k % 8)) & 1 else zero
    out = encode(head, t, tail)
    assert parse(ticks(out)[1])[2][1] == nb
    return out


def build(src, dst):
    d = json.load(open(src))
    c = d["commands"]
    new = {"off": c["off"]}
    n = 0
    for mode, fans in c.items():
        if mode == "off":
            continue
        new[mode] = {}
        for fan, temps in fans.items():
            new[mode][fan] = {}
            for swing, (v, h) in SWING_MODES.items():
                new[mode][fan][swing] = {temp: set_louvres(code, v, h) for temp, code in temps.items()}
            n += len(temps)
    out = {}
    for k, v in d.items():
        if k in ("swingModes", "commands"):
            continue
        out[k] = v
        if k == "fanModes":
            out["swingModes"] = list(SWING_MODES)
    out["commands"] = new
    json.dump(out, open(dst, "w"), indent=2)
    return n, n * len(SWING_MODES)


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]))
