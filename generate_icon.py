#!/usr/bin/env python3
"""Generate Pale Staff's mod menu icon: the whole pale oak staff, long and
diagonal from the bottom-left corner to the middle on a pale garden's dusky
night, its socket set with a sugar-blue gem, firing one straight stream of
swiftness's spell particles up into a creeper's face, the particles growing
and brightening as they go, two swirls of the effect coming off the creeper.

The staff is the mod's own item sprite with its plain gem laid in the socket
and tinted the way the game tints it, at four pixels to a texel so its whole
length fits, ringed in a dark rim so the pale wood holds its edge. The ground
is a dark plum, which keeps the pale oak reading warm rather than grey. The
stream is vanilla's spell particle frames 1 to 4, each a size up from the last,
and the swirls vanilla's effect frames, all tinted swiftness's colour (what
sugar, the first thing the README names, imbues); the creeper is the front of
vanilla's creeper head. Everything is at whole-number scale.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow,
the same script generated art approach as the rest of the suite. Deterministic:
re-running produces identical bytes. Source pixels are read straight out of the
vanilla Minecraft jar (and the mod's own textures) and scaled nearest
neighbour, never smoothed.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""

import glob
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "src/main/resources/assets/pale-staff-justfatlard/icon.png")

CLEAR = (0, 0, 0, 0)
_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    row.append((v, v, v, 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                row.append((out[i], out[i + 1], out[i + 2], 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                row.append((out[i], out[i], out[i], 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def scale(pixels, n):
    """Nearest neighbour only: these are pixel textures, never smooth them."""
    return [[px for px in row for _ in range(n)] for row in pixels for _ in range(n)]

def mod_texture(name):
    """Read one of the mod's own textures, under its assets/<id>/textures/."""
    with open(os.path.join(HERE, "src/main/resources/assets/pale-staff-justfatlard/textures/" + name), "rb") as f:
        return decode_png(f.read())


def paste(canvas, sprite, left, top):
    """Lay a sprite on the canvas, its transparent pixels left out."""
    for y, row in enumerate(sprite):
        for x, px in enumerate(row):
            if px[3] > 0 and 0 <= top + y < len(canvas) and 0 <= left + x < len(canvas[0]):
                canvas[top + y][left + x] = px


def crop(pixels, left, top, width, height):
    return [row[left:left + width] for row in pixels[top:top + height]]


def solid(width, height, colour):
    return [[colour] * width for _ in range(height)]


def outline(canvas, colour):
    """A one pixel rim round everything opaque, so a shape holds its edge when
    the mod menu draws the icon at 32px."""
    h, w = len(canvas), len(canvas[0])
    out = [row[:] for row in canvas]
    for y in range(h):
        for x in range(w):
            if canvas[y][x][3]:
                continue
            if any(0 <= y + dy < h and 0 <= x + dx < w and canvas[y + dy][x + dx][3]
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                out[y][x] = colour
    return out




DUSK = (0x24, 0x15, 0x2A, 0xFF)
RIM = (0x0B, 0x0A, 0x10, 0xFF)
SWIFTNESS = (0x33, 0xEB, 0xFF)


def tint(sprite, colour):
    """A grey texture multiplied by a colour, as the game tints the gem and
    the potion particles."""
    return [[(px[0] * colour[0] // 255, px[1] * colour[1] // 255, px[2] * colour[2] // 255, px[3])
             if px[3] else px for px in row] for row in sprite]


def pad(sprite, n):
    """Clear margin round a sprite, room for its rim."""
    width = len(sprite[0]) + 2 * n
    return ([[CLEAR] * width for _ in range(n)]
            + [[CLEAR] * n + row + [CLEAR] * n for row in sprite]
            + [[CLEAR] * width for _ in range(n)])


def rimmed(sprite, n):
    """A sprite with an n pixel dark rim round it."""
    sprite = pad(sprite, n)
    for _ in range(n):
        sprite = outline(sprite, RIM)
    return sprite


def paste_centred(canvas, sprite, cx, cy):
    """Lay a sprite with the middle of its opaque pixels at (cx, cy)."""
    xs = [x for row in sprite for x, px in enumerate(row) if px[3]]
    ys = [y for y, row in enumerate(sprite) for px in row if px[3]]
    paste(canvas, sprite, cx - (min(xs) + max(xs)) // 2, cy - (min(ys) + max(ys)) // 2)


def particle(name, n, colour):
    """A vanilla particle frame at n to a texel, tinted and rimmed."""
    return rimmed(tint(scale(vanilla("particle/%s.png" % name), n), colour), 1)


def build_icon():
    canvas = solid(128, 128, DUSK)
    # The whole staff, four to a texel, from the bottom-left corner to the
    # middle, its head pointing up and right, a gem in the socket.
    staff = mod_texture("item/pale_staff.png")
    paste(staff, tint(mod_texture("item/pale_staff_gem.png"), SWIFTNESS), 0, 0)
    paste(canvas, rimmed(scale(staff, 4), 2), 0 - 2, 64 - 2)
    # What it points at: a creeper, its face in the top-right corner.
    creeper = crop(vanilla("entity/creeper/creeper.png"), 8, 8, 8, 8)
    paste(canvas, rimmed(scale(creeper, 5), 2), 84 - 2, 4 - 2)
    # The bolt: one line of spell particles from the staff's head to the
    # creeper's chin, each a frame bigger and a step brighter than the last.
    for frame, cx, cy, bright in ((1, 68, 59, .55), (2, 75, 52, .7), (3, 82, 45, .85), (4, 90, 37, 1.0)):
        colour = tuple(int(c * bright) for c in SWIFTNESS)
        paste_centred(canvas, particle("spell_%d" % frame, 2, colour), cx, cy)
    # The effect taking hold: a swirl coming off either side of the creeper.
    for frame, cx, cy in ((5, 76, 14), (3, 118, 54)):
        paste_centred(canvas, particle("effect_%d" % frame, 2, SWIFTNESS), cx, cy)
    return canvas


if __name__ == "__main__":
    icon = build_icon()
    assert len(icon) == 128 and len(icon[0]) == 128, "mod menu icons are 128x128"
    write_png(OUT, icon)
