"""Spoken form of years, ordinals and numbers for the voice engine ("1981" -> "nineteen eighty-one").

Chatterbox reads raw digits unreliably (heard: "ninety eight two one" for 1981), so with
"voice": {"spoken": true} the digits are written out before synthesis. Captions, cue words and
timings keep the written form: spoken_tokens() returns one spoken string per written word.
Opt-in, so voices already made keep their files. English only.

  python -m src.spoken "April 10th, 1981."      print the spoken form
  python -m src.spoken --test                   run the checks
"""
import re

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
        "sixteen seventeen eighteen nineteen").split()
TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
            "nine": "ninth", "twelve": "twelfth"}
MONTHS = set("january february march april may june july august september october november december".split())
SCALES = {"hundred", "thousand", "million", "billion", "trillion"}
DIGITS = re.compile(r"\d")


def number(n):
    """Cardinal: 32767 -> thirty-two thousand seven hundred sixty-seven."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f"-{ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{ONES[n // 100]} hundred" + (f" {number(n % 100)}" if n % 100 else "")
    for size, name in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size:
            return f"{number(n // size)} {name}" + (f" {number(n % size)}" if n % size else "")


def ordinal(n):
    head, sep, last = re.match(r"(.*?)([ -]?)(\w+)$", number(n)).groups()
    last = ORDINALS.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return head + sep + last


def year(n):
    """1981 -> nineteen eighty-one, 1901 -> nineteen oh one, 2007 -> two thousand seven, 2026 -> twenty twenty-six."""
    if n % 1000 < 10:
        return number(n)
    if n % 100 == 0:
        return f"{number(n // 100)} hundred"
    return f"{number(n // 100)} " + (f"oh {ONES[n % 100]}" if n % 100 < 10 else number(n % 100))


def designation(s):
    """Digits of a machine name: 101 -> one oh one, 750 -> seven fifty, 8 -> eight."""
    if len(s) == 3 and s[0] != "0" and s[1:] != "00":
        return f"{ONES[int(s[0])]} " + (f"oh {ONES[int(s[2])]}" if s[1] == "0" else number(int(s[1:])))
    if s[0] == "0" or len(s) > 4:
        return " ".join(ONES[int(c)] for c in s)
    return year(int(s)) if len(s) == 4 else number(int(s))


def _plural(words):
    return words[:-1] + "ies" if words.endswith("y") else words + ("es" if words.endswith("x") else "s")


def _token(core, prev, nxt):
    """Spoken form of one written word without its outer punctuation."""
    if m := re.fullmatch(r"(\d+)(st|nd|rd|th)", core, re.I):
        return ordinal(int(m[1]))
    if m := re.fullmatch(r"(1[1-9]|20)(\d)0['’]?s", core):
        return _plural(year(int(m[1] + m[2] + "0")))
    if re.fullmatch(r"\d{4}", core) and 1100 <= int(core) <= 2099:
        return year(int(core))
    if re.fullmatch(r"\d{1,2}", core) and prev.lower() in MONTHS and 1 <= int(core) <= 31:
        return ordinal(int(core))
    if m := re.fullmatch(r"(\d{1,2}):([0-5]\d)", core):
        mn = int(m[2])
        return number(int(m[1])) + ("" if not mn else f" oh {ONES[mn]}" if mn < 10 else f" {number(mn)}")
    if m := re.fullmatch(r"([-−]?)([$€£]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%?)", core):
        out = ("minus " if m[1] else "") + number(int(m[3].replace(",", "")))
        if m[4]:
            out += " point " + " ".join(ONES[int(c)] for c in m[4])
        if m[5]:
            out += " percent"
        unit = {"$": "dollars", "€": "euros", "£": "pounds"}.get(m[2], "")
        if unit and nxt.lower() not in SCALES:
            out += f" {'dollar' if out == 'one' and unit == 'dollars' else unit}"
        return out
    # Mixed words: "64-bit", "STS-9", "AP-101", "RAD750", "800A", "Ariane-5's"
    out, last = "", 0
    for m in re.finditer(r"\d{1,3}(?:,\d{3})+|\d+", core):
        before, digits = core[last:m.start()], m[0].replace(",", "")
        name = bool(re.search(r"[A-Za-z]-?$", core[:m.start()]))
        out += (before[:-1] if name and before.endswith("-") else before)
        out += (" " if name else "") + (designation(digits) if name else number(int(digits)))
        last = m.end()
        if re.match(r"[A-Z]", core[last:]):
            out += " "
    return out + core[last:]


def spoken_tokens(text, say=None):
    """[spoken string of each word of text.split()]. `say`: {"written": "spoken"} for special names."""
    say = {k.lower(): v for k, v in (say or {}).items()}
    words, out, carry = text.split(), [], ""
    cores = [re.match(r"([^\w$€£−-]*)(.*?)([^\w%]*)$", w).groups() for w in words]
    for i, (a, core, z) in enumerate(cores):
        if core.lower() in say:
            s = say[core.lower()]
        elif DIGITS.search(core):
            nxt = cores[i + 1][1] if i + 1 < len(cores) else ""
            s = _token(core, cores[i - 1][1] if i else "", nxt)
            if core[0] in "$€£" and nxt.lower() in SCALES:  # "$5 billion" -> "five billion dollars"
                carry = {"$": " dollars", "€": " euros", "£": " pounds"}[core[0]]
                out.append(a + s + z)
                continue
        else:
            s = core
        out.append(a + s + carry + z)
        carry = ""
    return out


def spoken(text, say=None):
    return " ".join(spoken_tokens(text, say))


def raw_digits(texts, cfg):
    """Written words with digits that the voice would get as they are (warning before a render)."""
    if cfg.get("spoken") or cfg.get("tts") != "chatterbox":
        return []
    return [w for t in texts for w in t.split() if DIGITS.search(w) and "[pause" not in w]


def for_voice(text, cfg):
    """Spoken form used by the voice, or None when the option is off or changes nothing."""
    if not cfg.get("spoken"):
        return None
    out = spoken(text, cfg.get("say"))
    return out if out != " ".join(text.split()) else None


CHECKS = {
    "April 10th, 1981.": "April tenth, nineteen eighty-one.",
    "December 1983, mission STS-9.": "December nineteen eighty-three, mission STS nine.",
    "On December 8, 1901, 2007 and 2026": "On December eighth, nineteen oh one, two thousand seven and twenty twenty-six",
    "in 1900, 2000, 2010": "in nineteen hundred, two thousand, twenty ten",
    "the IBM AP-101.": "the IBM AP one oh one.",
    "a RAD750, an F-8 and an 800A": "a RAD seven fifty, an F eight and an eight hundred A",
    "a 64-bit number, 32,767.": "a sixty-four-bit number, thirty-two thousand seven hundred sixty-seven.",
    "Voyager 2's 1.8 kilos": "Voyager two's one point eight kilos",
    "248 days, 21st, 30th, 12th, 100th": "two hundred forty-eight days, twenty-first, thirtieth, twelfth, one hundredth",
    "the 1970s, 95% of $5 billion or $20": "the nineteen seventies, ninety-five percent of five billion dollars or twenty dollars",
    "at 7:05 or 18:00": "at seven oh five or eighteen",
    "“1,410” 6667 (1977)": "“one thousand four hundred ten” six thousand six hundred sixty-seven (nineteen seventy-seven)",
    "No digits, fly-by-wire.": "No digits, fly-by-wire.",
}


def test():
    bad = [(k, v, spoken(k)) for k, v in CHECKS.items() if spoken(k) != v]
    bad += [(k, "one string per word", "") for k in CHECKS if len(spoken_tokens(k)) != len(k.split())]
    bad += [(k, "no digit left", spoken(k)) for k in CHECKS if DIGITS.search(spoken(k))]
    if spoken("the GPC.", {"GPC": "G P C"}) != "the G P C.":
        bad.append(("say", "G P C", spoken("the GPC.", {"GPC": "G P C"})))
    for k, want, got in bad:
        print(f"[!] {k!r}\n    want {want!r}\n    got  {got!r}")
    print(f"[{'!' if bad else 'OK'}] spoken form: {len(CHECKS) + 1} checks, {len(bad)} problem(s)")
    return not bad


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--test"]:
        sys.exit(0 if test() else 1)
    print(spoken(" ".join(sys.argv[1:])))
