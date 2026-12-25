"""The order below is stable across releases and sets the gallery order."""

# Character, emblem, lit character word, lit emblem word.
CAST = (
    ("gpt", "blossom", "#d9c9ff", "#ffffff"),
    ("claude", "burst", "#ff9d5c", "#fb803b"),
    ("glm", "zed", "#ced9ff", "#eedfff"),
    ("deepseek", "whale", "#7fbfff", "#4d99ff"),
    ("ernie", "cube", "#909cff", "#6590ff"),
    ("qwen", "triad", "#b7baff", "#aa83ff"),
    ("kimi", "luna", "#e7ecff", "#a5dbff"),
    ("doubao", "loop", "#bc97ff", "#69e8f7"),
    ("minimax", "wave", "#ffaca1", "#ff697d"),
    ("grok", "orbit", "#ffda88", "#f8f4ff"),
    ("gemini", "gleam", "#eaadff", "#97b7ff"),
    ("mimo", "cross", "#ffc58c", "#ff8935"),
    ("longcat", "paw", "#b9f88a", "#7fe561"),
    ("mistral", "ember", "#ffc65c", "#ff8c34"),
    ("muse", "ribbon", "#9ceaff", "#6eafff"),
)
HEROES = tuple(pair[0] for pair in CAST)
SYMBOLS = tuple(pair[1] for pair in CAST)
COLOURS = {name: row[i + 2] for row in CAST for i, name in enumerate(row[:2])}
# The original two pairs keep their original editor IDs and positions.
NOUNS = HEROES[:2] + SYMBOLS[:2] + tuple(name for row in CAST[2:] for name in row[:2])
LEVEL_COUNT = 8
