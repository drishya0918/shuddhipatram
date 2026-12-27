"""Amounts in words -> digits. A fixed word list, no guessing: any unknown word means None.
'Rupees One Lakh Two Thousand Three Hundred Four and Paise Fifty Only' -> 1,02,304.50, given back in paise: 10230450"""
import re
ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)} | {"fourty": 40}
BIG = {"thousand": 1000, "lakh": 10 ** 5, "lakhs": 10 ** 5, "lac": 10 ** 5, "lacs": 10 ** 5, "crore": 10 ** 7, "crores": 10 ** 7, "million": 10 ** 6}


def _whole(words):
    total = part = 0; last = None
    for w in words:
        if w in ONES: part += ONES[w]
        elif w in TENS: part += TENS[w]
        elif w == "hundred": part = (part or 1) * 100
        elif w in BIG:
            if last is not None and BIG[w] >= last: return None                 # 'thousand lakh' is not a number we understand
            total += (part or 1) * BIG[w]; part, last = 0, BIG[w]
        else: return None
    return total + part


def paise(text):
    w = [x for x in re.findall(r"[a-z]+", text.lower().replace("-", " ")) if x not in ("and", "only", "rs", "inr", "in", "words", "amount", "total", "indian")]
    if not any(x in ONES or x in TENS for x in w): return None
    w = [{"rupee": "rupees", "paisa": "paise"}.get(x, x) for x in w]
    if "paise" in w:
        i = w.index("paise"); after = w[i + 1:]
        if after: p, r = _whole(after), [x for x in w[:i] if x != "rupees"]                    # Rupees ... Paise Fifty
        elif "rupees" in w[1:]: k = len(w) - 1 - w[::-1].index("rupees"); p, r = _whole(w[k + 1:i]), w[:k]   # One Rupees Fifty Paise
        else: return None
    else: p, r = 0, [x for x in w if x != "rupees"]
    r = _whole(r); return None if r is None or p is None or p > 99 else r * 100 + p
