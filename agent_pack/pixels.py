"""Integer pixel grid shared by sprites and emblems."""

from PIL import Image

SIZE = 24
INK = {
    ".": "00000000",
    "k": "121020",  # eyes
    "w": "ffffff",
    "s": "ffe4cb",  # face
    "b": "ff9389",  # cheeks
    "i": "e5dfff",  # frost
    "l": "bda4ff",
    "v": "8160c4",
    "p": "59459a",
    "a": "ffb05d",  # marigold
    "o": "fb803b",
    "r": "cf4c30",
    "d": "7d302b",
    "y": "ffe17c",
    "c": "fff2c4",
    "n": "393045",
}
RGBA = {k: tuple(bytes.fromhex(v + ("ff" if len(v) == 6 else ""))) for k, v in INK.items()}


class Pixels:
    """A transparent pixel grid. Out-of-bounds strokes fail the build."""

    def __init__(self, mirror=False, palette=None):
        self.colours = RGBA if palette is None else palette
        self.grid = [["." for _ in range(SIZE)] for _ in range(SIZE)]
        self.mirror = mirror

    def stamp(self, x, y, *rows):
        for j, row in enumerate(rows):
            for i, value in enumerate(row):
                if value in (" ", "."):
                    continue
                px, py = SIZE - 1 - x - i if self.mirror else x + i, y + j
                if value not in self.colours or not (0 <= px < SIZE and 0 <= py < SIZE):
                    raise ValueError((value, px, py, row))
                self.grid[py][px] = value

    def box(self, x, y, w, h, colour):
        self.stamp(x, y, *([colour * w] * h))

    def image(self):
        out = Image.new("RGBA", (SIZE, SIZE))
        out.putdata([self.colours[c] for row in self.grid for c in row])
        return out
