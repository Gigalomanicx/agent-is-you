"""Cast poses drawn on a shared 24-pixel skeleton.

A character has a silhouette behind the body, a costume, a face, and
a foreground accessory. Left-facing poses mirror the entire drawing.
"""

from .pixels import RGBA, Pixels

# Hair highlight/light, main hair, lower locks, trim, jacket, shadow, accent.
# The main silhouettes do not depend on palette differences.
PIGMENTS = {
    "glm": "9091ba 494966 34314e e9efff 45435e 232339 7cbfff",
    "deepseek": "98d9ff 569df3 3456b6 e8f5ff 324c9a 233563 6dd4ff",
    "ernie": "999aff 5759d6 323389 d4e9ff 4c53ab 23245d 65d4ff",
    "qwen": "dadbff 999be9 6b65ba fdf5ff 57529e 343064 ffda79",
    "kimi": "ffffff e9e7fa a3acde faf4ff 43436e 2b284b 73daff",
    "doubao": "e8c3ff ad7bff 6650bf f4f4ff 5b7fea 353565 4ce5f1",
    "minimax": "ffc894 fe8a77 e34e57 fff4de fba882 8f4457 ff536d",
    "grok": "fff2bb ffd37b d68856 ffc85a 99314e 432441 ff4163",
    "gemini": "ffc4f9 b58aff 7058cc ffe3f9 6453ac 393260 ff83d1",
    "mimo": "ffffff fff2e8 d2b9c3 fff8ea ff841e 32303f ffad38",
    "longcat": "ffffff f3ffe9 b7dbc5 fff6d8 ffcc31 303041 63e358",
    "mistral": "ffe69f ffab48 ef583c fff0cb d32e3c 8d2037 ffd23f",
    "muse": "ffffff ffe5e1 357bff f4fbff 5995ff 2449aa 89e4ff",
}


def palette(values):
    return {
        **RGBA,
        **{
            ch: tuple(bytes.fromhex(hexcode + "ff"))
            for ch, hexcode in zip("lhmtuda", values.split(), strict=True)
        },
    }


PALETTE = {name: palette(values) for name, values in PIGMENTS.items()}


def boots(p, side, step):
    if step in (0, 2):
        left = (9 if side else 8) - int(step == 2)
        right = 14 if side or step == 2 else 13
        for x in (left, right):
            p.stamp(x, 19, "ttt", "ttt", "uuu", "aaa")
    elif side:
        p.stamp(5, 18, "..ddd", ".dddd", "ddd", "aaa")
        p.stamp(13, 18, "ttt", "tttt", ".uuuu", "..aaa")
        if step == 3:
            p.stamp(5, 18, "..ttt", ".tttt", "uuu")
            p.stamp(13, 18, "ddd", "dddd", ".dddd")
    else:
        raised = 8 if step == 1 else 13
        p.stamp(raised, 19, "ttt", "uuu", "aaa")
        p.stamp(21 - raised, 19, "ttt", "ttt", "ddd", "aaa")


def wheel(p, step):
    # Four spoke positions and a pivot, with a small caster in front.
    p.stamp(
        3,
        14,
        "..tttt..",
        ".tddddt.",
        "tddddddt",
        "tddddddt",
        "tddddddt",
        "tddddddt",
        ".tddddt.",
        "..tttt..",
    )
    spoke = (
        ("..aa..", "..aa..", "aaaaaa", "aaaaaa", "..aa..", "..aa.."),
        ("...aa.", "a..a..", "aaa...", "...aaa", "..a..a", ".aa..."),
        ("a....a", ".a..a.", "..aa..", "..aa..", ".a..a.", "a....a"),
        (".aa...", "..a..a", "...aaa", "aaa...", "a..a..", "...aa."),
    )
    p.stamp(4, 15, *spoke[step])
    p.box(6, 17, 2, 2, "w")
    p.stamp(15, 20, "uu.dd", ".tttt", ".d.dd")


def chair(p, side, back, step):
    if side:
        p.stamp(
            3,
            12,
            "tt",
            "ttd",
            "dud",
            "dud",
            "duduuutttttttt",
            "dddduuuuudddtt",
            "...ddddddddduuu",
            "............ttt",
        )
        return
    if back:
        p.stamp(
            6,
            13,
            "dddddddddddd",
            "duuuuuuuuuud",
            "duuuuaauuuud",
            "duuuaaaauuud",
            "duuuuaauuuud",
            "dddddddddddd",
            ".tttttttttt",
        )
    else:
        p.stamp(
            7, 17, "uuuttuttuu", "tttttttttt", "ttuuttuuut", ".ddd..ddd", ".ttt..ttt", "tttttttttt"
        )
    for x in (3, 18):
        p.stamp(x, 13, ".t.", "tdt", "udu", "udu", "udu", "udu", "udu", "udu", "tdt", ".d.")
        p.stamp(x, 15 + step, "aaa")


def costume(p, name, side, back, step, bob):
    if name != "ernie":
        boots(p, side, step)
    y = 14 + bob
    if name in ("glm", "qwen", "deepseek"):
        p.stamp(
            5,
            y,
            "..uuuuuuuu",
            ".uuttuttuuuu",
            ".uuutttttuuu",
            "udutttttttudu",
            "udtttttttttudu",
            "uutttttttttutu",
            ".ddddttttdddd",
        )
        p.stamp(10, y + 1, "a..a", ".aa.", ".dd.", "d..d")
        if name == "qwen" and not back:
            p.stamp(15, y + 2, "..ttt", ".hththa", "hhthth", "..hhh", "...a")
    elif name in ("grok", "mistral"):
        p.stamp(
            5,
            y,
            "..dddddddd",
            "..duuaauud",
            ".dututtuudud",
            ".uduttttuddu",
            "uuddttttttdduu",
            "uduttttttttudu",
            ".uuuuuaauuuuu",
        )
        p.stamp(9, y + 1, "auuuua", ".uwwu", "..aa")
    elif name in ("kimi", "minimax", "gemini"):
        p.stamp(
            5,
            y,
            "..tttttttttt",
            ".utttuuttttu",
            ".uuttddttuuu",
            ".tuuttuuuuttu",
            "ttuudduudduutt",
            ".uuuuuuuuuuuu",
            "..dttddttddt",
        )
        p.stamp(10, y + 1, "adda", ".aa.", ".ta")
    else:
        p.stamp(
            5,
            y,
            ".uuuuuuuuuuu",
            "uuaatttttaauu",
            "uutttddttttuuu",
            "uututddtutuuuu",
            "uttutttttutttu",
            "udddaddadddddu",
            ".dttttttttttd",
        )
    if back:
        p.stamp(7, y, "uuuuuuuuuu", "uuttuutttu", "uuttttttuu", ".uddddddu", "..uttutu")
    elif side:
        reach = (0, 1, 0, -1)[step]
        p.stamp(9 + reach, y + 1, "uuut", "uuut", "uutt", ".tts", "..ss")
        p.stamp(16 - reach, y + 1, "uu", ".tt", ".ss")
    else:
        p.stamp(5, y + 1 + int(step == 1), "uut", "utt", "tt", "ss")
        p.stamp(16, y + 1 + int(step == 3), "tuu", "ttu", ".tt", ".ss")
    if name == "ernie":
        chair(p, side, back, step)


def long_locks(p, x, y, wave, sway, tip="m"):
    # Loose S-shaped side curls. Each side rises on a different idle frame.
    left = (
        "..hhh",
        ".lhhh",
        ".hhhm",
        "hhhm.",
        "hhhm.",
        "hmm..",
        "mm...",
        "mmm..",
        ".mmm.",
        "..mm.",
        "..m..",
    )
    for offset, flip in ((0, False), (15, True)):
        rows = []
        for n, row in enumerate(left):
            if n >= 6:
                row = row.replace("m", tip)
            rows.append(row[::-1] if flip else row)
        p.stamp(x + offset + sway, y + max(0, -wave if flip else wave), *rows)


def ponytail(p, name, side, back, y, wave, sway):
    x = 1 + sway if side else 16 + sway
    rows = (
        "..hhhh",
        ".llhhh",
        "llhhhhh",
        "lhhhmmm",
        "hhhmmhh",
        "hhh..hh",
        ".hh..hh",
        ".....hh",
        "....hhm",
        "...hhmm",
        "..hhmm.",
        "..hma..",
        ".maa...",
        "aaa....",
        "aa.....",
    )
    if name == "longcat":
        rows = tuple(row.replace("m", "a") for row in rows)
    if side:
        rows = tuple(row[::-1] for row in rows)
    p.stamp(x, y - 1 + max(0, wave), *rows)


def silhouette(p, name, side, back, y, wave, sway, sleep):
    if sleep:
        p.stamp(
            4,
            17,
            "..hhhhhhhhhhh",
            ".hhuuutttuuhhh",
            "hhuttuuttuuuuhh",
            "mmuuttttttttuumm",
            ".ddttttttttttdd",
        )
        return
    if name in ("glm", "deepseek", "ernie", "qwen", "kimi", "gemini", "mistral"):
        p.stamp(
            4,
            9,
            "..hhhhhhhhhhhh",
            ".hhhhhhhhhhhhhh",
            "hhhhhhhhhhhhhhhh",
            "hhhmmhhhhhhmmhhh",
            "hhmmhhhmmhhhmmhh",
            "hmmmhmmhhmmhmmmh",
            "hmmhmmhhhhmmhmmh",
            "hmmhmmhhhhmmhmmh",
            "mmmmmmmmmmmmmmmm",
            "mmm.mmm..mmm.mmm",
            ".mm..........mm",
        )
    if name in ("deepseek", "qwen", "kimi", "gemini", "mistral"):
        long_locks(p, 2, 9, wave, sway, "a" if name == "gemini" else "m")
    elif name in ("doubao", "longcat"):
        ponytail(p, name, side, back, y, wave, sway)
    elif name in ("grok", "mimo"):
        for x, flip in ((1, False), (17, True)):
            locks = (
                ".hhll.",
                "hhhlhh",
                "hhm.hh",
                "hhm..h",
                "lhhm..",
                "hhmm..",
                "hmm...",
                "mhm...",
                "mhhm..",
                ".lhh..",
                "..hm..",
                ".mm...",
            )
            if name == "mimo":
                locks = tuple(
                    row.replace("m", "a") if i > 6 else row for i, row in enumerate(locks)
                )
            p.stamp(
                x + sway,
                8 + int(wave == (-1 if flip else 1)),
                *(r[::-1] if flip else r for r in locks)
            )
    if name == "glm":
        p.stamp(1, 13 + wave, ".ww.", "www.", "wthh", "whhh", "hhhm", "hhmmm", "mhhhmm", "..mmmmd")
    elif name in ("longcat", "gemini", "mistral"):
        p.stamp(
            0,
            12 + wave,
            ".aa.",
            "aaaa",
            ".aa.",
            "..dd",
            "..dd",
            ".dd.",
            ".dd.",
            ".ddd",
            "..ddddddd",
        )


def hair(p, name, x, y, side, back, wave, asleep):
    p.stamp(
        x,
        y,
        ".....hhhhhh",
        "...llhhhhhhhh",
        "..lllhhhhhhhhh",
        ".llhhhhhhhhhhhh",
        ".lhhhhhhhhhhhhm",
        "hhhhhhhhhhhhhhhm",
        "hhhhhhhhhhhhhhhm",
        "hhhhhhhhhhhhhhhm",
        "hhhhhhhhhhhhhhmm",
        "hhhmhhhhhhhhhhmm",
        "hhmmhhhhhhhhhhmm",
        ".hmmhhhhhhhhhmm",
        "..mmhhhhhhhhmm",
    )
    if back:
        p.stamp(
            x + 1,
            y + 4,
            "..llh....l",
            "..l.hh...hh..l",
            ".l..hh.hh.h..l",
            "..hhh.h..mhh..",
            "..hhm.h.mhhh.m",
            "..hm.hh.mh.m.m",
            "m.mm.hhm.h.mmm",
            "mmm.m.mmm.mmmm",
            ".mm.m.mm.m.mm",
        )
        if name in ("muse", "minimax", "doubao"):
            p.stamp(
                x + 1, y + 9, ".mmmm.hhh.mmm", "mmmhmmmmhmmmm", "mmhmmmhmmmhmmm", ".mmm.mmm.mmm"
            )
        return
    if side:
        p.stamp(
            x + 5,
            y + 4,
            ".....hh..s",
            "...shhssss",
            "..shhssssss",
            ".ssshssssss",
            ".ssssssssss",
            "sssssssssss",
            "sssssssssss",
            ".sssssssss",
            "..sssssss",
        )
        p.stamp(x, y + 5, "hhhl.", "hhhlh", "hhhmm", "lhhmm", "lhhm.", "hhmm.", "mmm..", ".mm..")
    else:
        p.stamp(
            x + 2,
            y + 4,
            "...ss..ss",
            "..sss.ssss",
            ".ssssssssss",
            "ssssssssssss",
            "ssssssssssss",
            "ssssssssssss",
            "ssssssssssss",
            ".ssssssssss",
            "..ssssssss",
        )
    start = x + (5 if side else 2)
    if name in ("mimo", "minimax", "doubao", "ernie"):
        p.stamp(start, y + 4, "hhhhhhhhhh", "lhhhhhhhhl", "hhh.hhhh.h", ".h...m.h..")
    elif name in ("grok", "mistral", "glm"):
        p.stamp(start, y + 4, "hhhhhhhhh", "hhhhhshhhh", "hhhh..shhh", ".hh....smh")
    elif name in ("muse", "qwen", "longcat"):
        p.stamp(start, y + 4, ".llhhhhhhh", "..lhhhhhhh", "....hhhm.h", ".....hm")
    else:
        p.stamp(start, y + 4, "..hhhhhh..", ".hhh..hhh.", ".hh....hh.", "hm.....shh")
    ex, ey = x + (7 if side else 4), y + 8
    spacing = 5 if side else 6
    for i in range(2):
        ox = ex + spacing * i
        if asleep:
            p.stamp(ox - 1 + i, ey + 1, "kkk")
        else:
            p.box(ox, ey, 2, 3, "k")
        p.stamp(ox - 1 + 2 * i, ey + 3, "b" if side and i else "bb")
    if name == "muse" and not asleep:
        # Thin blue frames around the eyes; the eyes stay legible at native size.
        for ox in (ex - 1, ex + spacing - 1):
            p.stamp(ox, ey - 1, "dddd", "d..d", "d..d", "d..d", ".dd")
        p.stamp(ex + 3, ey, "d" * (spacing - 4))
    if not side:
        p.stamp(x, y + 9 + int(wave > 0), "hh", "hm", "mm", ".m")
        p.stamp(x + 14, y + 9 + int(wave < 0), "hh", "hm", "mm", "m.")


def headdress(p, name, x, y, side, back, wave):
    if name == "glm":
        # Outspread fennec ears with a white edge.
        p.stamp(0, y + wave, "...lllll", "lllhhhhh", "hhhwwmhh", ".hhwwwhh", "..hhhhhh", "....mhmh")
        p.stamp(16, y - wave, "lllll", "hhhhhlll", "hhmwwhhh", "hhwwwhh", "hhhhhh", "hmhm")
        p.stamp(x + 2, y, "..tttttttt", ".t.hhllhhtt", "t.........tt")
        p.stamp(x + 1, y + 4, ".ta", "tat", "dt", "d")
    elif name == "deepseek":
        p.stamp(x + 6 + wave, y - 2, ".aa.a", "..aaa")
        p.stamp(x + 2, y, "..t.tt.t", ".ttttttttt", "tt.hhh.hhtt", "t.........tt")
        p.stamp(x - 2, y + 6 + int(wave < 0), "...mm", "..mhh", ".mmhh", "mm...")
        if not side:
            p.stamp(x + 13, y + 6 + int(wave > 0), "mm", "hhm", "hhmm", "...mm")
    elif name == "ernie":
        p.stamp(x + 8 + wave, y - 1, ".llh", "lhhhl", "..h")
        p.stamp(x + 1, y + 3, ".aa.", "awwa", "awwa", ".aa.", "..u", "..u")
    elif name == "qwen":
        p.stamp(
            x - 1 + wave,
            y - 1,
            ".....tdddt",
            "...tduuuud",
            "..tduuuud",
            ".tduuudd",
            "tduuud",
            "tdudd",
            ".dd",
        )
        p.stamp(x, y + 3, ".ta", "awa", "at", "..a")
    elif name == "kimi":
        p.stamp(x + 1 + wave, y - 1 + int(wave > 0), ".yy", "yy", "yy", ".yyy")
        p.stamp(x - 1, y + 3, "d...d", "dd.dd", "udadu", "dd.dd", ".d.d", "d..d")
        p.stamp(x + 2, y + 5, "aa", "ll", "mm")
    elif name == "doubao":
        p.stamp(
            x + 1 if side else x + 11,
            y + int(wave > 0),
            "..aa.",
            ".alla",
            "auuha",
            "auuaa",
            ".aaa.",
        )
        p.stamp(x, y + 6 + int(wave < 0), ".aa", "aua", "aua", ".aa")
    elif name == "minimax":
        p.stamp(
            x - 1 + wave,
            y - 1,
            ".....tttttttt",
            "...ttttwttttttt",
            "..tttttttttttttt",
            ".ttttttttttttttt",
            "ttttttttttttttttt",
            "ttttuuuuuuuuuuuut",
            ".uuuummmmmmmmmm",
        )
        p.stamp(x + 11, y + 1, ".a", "aaa", ".a")
        p.stamp(x - 1, y + 3, "a.a", ".a.", "ama")
    elif name == "grok":
        p.stamp(x + 6 + wave, y - 2, ".yy.", "yy..", "yyyy", ".dd.")
        p.stamp(x + 2, y + 1, "..duuudduu", ".d........d", "d..........d")
        for ax in (x - 2, x + 11):
            p.stamp(
                ax,
                y + 1 + int(wave > 0),
                "dd...dd",
                "ddd.ddd",
                ".dudad.",
                ".uuaud.",
                "dd...dd",
                "d.....d",
            )
    elif name in ("gemini", "longcat", "muse"):
        for offset, flip in ((0, False), (10, True)):
            ear = ("h......", "hh.....", "hlhh...", "hlbbhh.", "hlbbblh", "hhllhh.")
            if name == "longcat":
                ear = tuple(row.replace("h", "a").replace("b", "t") for row in ear)
            p.stamp(
                x + offset,
                y - 2 + int(wave == (-1 if flip else 1)),
                *(r[::-1] if flip else r for r in ear)
            )
        if name == "gemini":
            p.stamp(x + 6 + wave, y - 2, "..a", "..t", "atwta", "..t", "..a")
        elif name == "longcat":
            p.stamp(x - 1, y + 3, "duuud", ".daa.", "dauad", ".aaa.", "..d")
        else:
            p.stamp(x - 1, y + 3, ".mm.mm", "mm.m.mm", ".mm.mm")
    elif name == "mimo":
        p.stamp(
            x, y - 5 + int(wave > 0), "ll", "laal", ".laal", ".laal", "..laal", "..lhhl", ".ddddd"
        )
        p.stamp(
            x + 10,
            y - 5 + int(wave < 0),
            "....ll",
            "..laal",
            ".laal.",
            ".laal.",
            "laal..",
            "lhhl..",
            ".ddddd",
        )
        p.stamp(x + 1, y + 3, "a.a", ".a.", "a.a")
    elif name == "mistral":
        p.stamp(
            1,
            y - 2,
            ".......uuuuuuuu...uuu",
            "......uuuaauuuuuuuuuuu",
            "......uudaaudduuuuuudd",
            ".....uuaauuuuuuuudddd",
            "...uuuuuuuudddddd",
            "uuuuuuuudddd",
            "ddddddd",
        )
        p.stamp(
            1 + int(wave < 0),
            y - 2 + int(wave > 0),
            ".ttttt",
            "ttllttt",
            "t...ttt",
            "....ttu",
            ".....a",
        )
        p.stamp(16, y + 1, ".h", "hlh", "hbhh", "thhh")


def cast_actor(name, direction, step, frame):
    p = Pixels(direction == 2, PALETTE[name])
    wave = (0, 1, -1)[frame - 1]
    side, back = direction in (0, 2), direction == 1
    sleep = step == -1
    bob = -int(step in (1, 3) and name != "ernie")
    sway = (0, -1, 0, 1)[step] if not sleep else 0
    x = 5 if side else 4
    y = 8 if sleep else (6 if name == "mimo" else 3) + bob
    if name == "ernie" and not sleep:
        y -= int(step == 2)
    silhouette(p, name, side, back, y, wave, sway, sleep)
    if not sleep:
        costume(p, name, side, back, step, bob)
    hair(p, name, x, y, side, back, wave, sleep)
    headdress(p, name, x, y, side, back, wave)
    if name == "ernie" and side and not sleep:
        wheel(p, step)
    if name == "deepseek" and not sleep:
        p.stamp(
            0, 14 + wave, "ll...ll", "lhh.hhl", "hhhhhmm", ".mmmm..", "..mhh", "..mhhh", "...mmmm"
        )
    if name == "mimo" and not sleep:
        p.stamp(5, 17 + bob, ".u", "uua", "uua", "du")
        p.stamp(16, 17 + bob, ".u", "auu", "auu", ".ud")
        p.stamp(9, 19 + bob, "duuuud", "duuudd")
    if name == "minimax" and not sleep and not back:
        p.stamp(17 + int(side), 15 + bob, ".dd.", "dddd", "dttd", ".dd.", ".ss.", ".dd.")
    if name == "ernie" and not sleep and step in (1, 3):
        p.stamp(3 if step == 1 else 18, 16, "sss")
    return p.image()
