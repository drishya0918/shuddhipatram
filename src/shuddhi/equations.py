"""Works out which numbers on a page should add up.
In: the rows of text Patram returned. Out: Page(cells, equations).
A pattern (say, column 5 = columns 2 + 3 + 4) must be seen to hold on several lines before it is believed. It is then applied
to EVERY line, including the ones where it fails: those are the lines we are looking for. For bills, labels such as Subtotal
and CGST 9% propose the equation, and it is kept only if it holds or one simple slip explains why not."""
import re
from dataclasses import dataclass, field
from html import unescape
from . import decoder
from .grid import _from_markdown, _Tables, _expand, UNREADABLE
from .words import paise

NUM = re.compile(r"^\(?\s*(?:₹|rs\.?|inr)?\s*([-–−(]?)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*)(?:\.(\d{1,2}))?\s*(?:/-)?\s*\)?$", re.I)
TAIL = re.compile(r"(?:₹|rs\.?|inr)?\s*([-–−(]?)\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d{1,2})?)\s*(?:/-)?\s*\)?\s*$", re.I)
PERCENT = re.compile(r"(\d{1,2}(?:\.\d{1,2})?)\s*%")
TOTAL = re.compile(r"\b(total|persons|all|sum)\b", re.I)


@dataclass
class Cell:
    row: int; col: int; text: str; digits: str | None; decimals: int = 0; negative: bool = False; words: bool = False
    @property
    def value(self): return None if self.digits is None else int(self.digits)


@dataclass
class Equation:
    kind: str; terms: list; tolerance: int = 0; scale: int = 1; source: str = ""       # sum: sum(coef x cell) = 0;  product: a x b = scale x c
    def encode(self):
        return decoder.linear(self.terms, self.tolerance) if self.kind == "sum" else f"1 {self.tolerance} " + " ".join(str(k) for k, _ in self.terms) + f" {self.scale}"
    def off(self, v):
        """How far from holding; None if a number is missing."""
        x = [v[k] for k, _ in self.terms]
        if None in x: return None
        s = sum(a * c for a, (_, c) in zip(x, self.terms)) if self.kind == "sum" else x[0] * x[1] - self.scale * x[2]
        return 0 if abs(s) <= self.tolerance else s


@dataclass
class Page:
    rows: list; cells: list = field(default_factory=list); equations: list = field(default_factory=list)
    def at(self, r, c): return next((i for i, x in enumerate(self.cells) if (x.row, x.col) == (r, c)), None)


def rows_of(text):
    """Every table row, and every other line as a row of one, in reading order. Characters are not changed."""
    text = re.sub(r"^```\w*\s*|```\s*$", "", text.strip())
    if re.search(r"<t[dhr]\b", text, re.I):
        text = re.sub(r"<(style|script|head)\b.*?</\1>", "", text, flags=re.S | re.I); out = []
        for part in re.split(r"(<table\b.*?(?:</table>|$))", text, flags=re.S | re.I):
            if re.match(r"<table\b", part, re.I):
                p = _Tables(); p.feed(part); p.close(); out += [r for t in p.done for r in _expand(t)]
            else: out += [[s] for s in (unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.split(r"<br\s*/?>|</(?:p|div|h\d|li|tr)>|\n", part)) if s]
        return out
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.count("|") >= 2: out += next(iter(_from_markdown(s)), [])
        elif s: out.append([re.sub(r"^[#*\-\s]+|\*\*", "", s)])
    return out


def number(text):
    m = NUM.match(text.strip())
    return (re.sub(r"\D", "", m[2]), m[3], bool(m[1]) or text.strip().startswith("(")) if m else None


def one_slip(a, b):
    """Could one simple slip turn number a into b? Same rule for misreads and for printing mistakes."""
    a, b = str(a), str(b); drop = lambda x, y: any(x[:i] + x[i + 1:] == y for i in range(len(x)))
    return a == b or (len(a) == len(b) and sum(p != q for p, q in zip(a, b)) <= (1 if len(a) < 4 else 2)) or (len(a) == len(b) + 1 and drop(a, b)) or (len(b) == len(a) + 1 and drop(b, a))


# ------------------------------------------------------------------------------------------------ tables
def _patterns(V, targets_named):
    """V[line][place]. Find 'place c = sum of places S' that holds on several lines. Returns [(c, S, lines where it holds)]."""
    n = len(V[0]); found = {}
    def test(c, S):
        if c in S or len(S) < 2: return
        ok = valid = 0
        for v in V:
            x = [v[k] for k in S]
            if v[c] is None or None in x or sum(a > 0 for a in x) < 2 or v[c] < 10: continue
            valid += 1; ok += sum(x) == v[c]
        named = c in targets_named
        if ok >= 2 and ok >= .3 * valid or named and valid <= 2 and ok >= 1 and max(v[c] or 0 for v in V) >= 100: found.setdefault(c, {})[tuple(S)] = ok
    spans = [tuple(range(a, b)) for a in range(n) for b in range(a + 2, n + 1)]
    for c in range(n):
        for S in spans: test(c, S)
    for _ in range(2):                                            # totals of totals, and totals that skip over subtotals
        T = sorted(found)
        for c in range(n):
            for S in spans:
                test(c, tuple(k for k in S if k in T and k != c)); test(c, tuple(k for k in S if k not in T and k != c))
    out = []
    for c, ways in found.items():
        top = max(ways.values()); keep = sorted((S for S, ok in ways.items() if ok >= .6 * top), key=lambda S: (-ways[S], len(S)))[:2]; out += [(c, S, ways[S]) for S in keep]
    return out


def _table(page, rows, first):
    """Sums inside one table. `first` = index of its first row on the page."""
    w = max(map(len, rows)); G = [[page.at(first + r, c) for c in range(w)] for r in range(len(rows))]; val = lambda k: page.cells[k].value if k is not None and not page.cells[k].negative else None
    cols = [c for c in range(w) if sum(g[c] is not None for g in G) >= max(2, .5 * sum(any(x is not None for x in g) for g in G))]
    body = [r for r in range(len(rows)) if cols and sum(G[r][c] is not None for c in cols) >= max(1, .5 * len(cols))]
    if not cols or len(body) < 2: return
    label = lambda r: " ".join(t for c, t in enumerate(rows[r]) if G[r][c] is None)
    head = next((rows[r] for r in range(len(rows)) if r not in body and len(rows[r]) == w), [""] * w); eqs = {}
    def add(cells, whole, why):
        if None in cells or whole is None: return
        dec = {page.cells[k].decimals for k in cells + [whole]}
        if len(dec) == 1: eqs.setdefault(frozenset(cells + [whole]), Equation("sum", [(k, 1) for k in cells] + [(whole, -1)], source=why))
    V = [[val(G[r][c]) for c in cols] for r in body]
    for c, S, ok in _patterns(V, {i for i, c in enumerate(cols) if TOTAL.search(head[c])}):
        for r in body: add([G[r][cols[k]] for k in S], G[r][cols[c]], f"column {cols[c]} = sum of columns {[cols[k] for k in S]}, seen on {ok} lines")
    H = [list(x) for x in zip(*V)]
    for r, S, ok in _patterns(H, {i for i, r in enumerate(body) if TOTAL.search(label(r))}):
        for c in cols: add([G[body[k]][c] for k in S], G[body[r]][c], f"line {body[r]} = sum of lines {body[S[0]]} to {body[S[-1]]}, seen in {ok} columns")
    page.equations += eqs.values()


# ------------------------------------------------------------------------------------------------ bills
KINDS = [("words", None), ("round", r"round"), ("discount", r"discount|\bless\b"), ("tax", r"\b(c|s|i|ut)?gst\b(?!in)|\bcess\b|\bvat\b"),
         ("grand", r"grand\s*total|net\s*(amount|payable|total)|(amount|total)\s*payable|total\s*(amount\s*)?after|invoice\s*total|bill\s*total"),
         ("taxable", r"taxable|before\s*tax"), ("sub", r"sub\s*-?\s*total"), ("total", r"^\W*total(\s*amount)?\W*$")]


def _bill(page):
    """Quantity x rate = amount; subtotal; discount; GST; round-off; grand total; the same total in words."""
    val = [c.value for c in page.cells]; where = {(c.row, c.col): i for i, c in enumerate(page.cells)}; q = r = a = None; head_row = None
    for i, row in enumerate(page.rows):
        low = [t.lower() for t in row]; pick = lambda pat: next((j for j, t in enumerate(low) if re.search(pat, t)), None)
        if len(row) >= 4 and pick(r"\bqty|quantity|nos\b") is not None and pick(r"rate|price") is not None and pick(r"amount|value|total") is not None:
            q, r, a, head_row = pick(r"\bqty|quantity|nos\b"), pick(r"rate|price"), pick(r"amount|value|total"), i; break
    if head_row is None: return False
    items = []
    for i in range(head_row + 1, len(page.rows)):
        k = [where.get((i, c)) for c in (q, r, a)]
        if k[2] is not None and k[0] is not None and k[1] is not None: items.append(k)
        elif items: break
    if not items: return False
    lines = {}
    for i in range(items[-1][0] and page.cells[items[-1][0]].row + 1, len(page.rows)):
        row = page.rows[i]; text = " ".join(row); amounts = [k for k, c in enumerate(page.cells) if c.row == i]
        if not amounts: continue
        k = amounts[-1]; kind = "words" if page.cells[k].words else next((n for n, p in KINDS if p and re.search(p, text, re.I)), None)
        if kind: p = PERCENT.search(text); lines.setdefault(kind, []).append((k, p and p[1]))
    out = []; one = lambda n: lines[n][0][0] if len(lines.get(n, [])) == 1 else None
    for x, y, z in items:
        s = 10 ** (page.cells[x].decimals + page.cells[y].decimals - page.cells[z].decimals)
        if s >= 1: out.append(Equation("product", [(x, 1), (y, 1), (z, 1)], s // 2, s, "quantity x rate = amount"))
    amounts = [(k[2], 1) for k in items]; sub, taxable, grand = one("sub"), one("taxable"), one("grand")
    if grand is None: grand = one("total")
    elif sub is None and taxable is None: sub = one("total")
    if sub is not None: out.append(Equation("sum", amounts + [(sub, -1)], source="subtotal = sum of amounts"))
    before = [(sub, 1)] if sub is not None else amounts; off = [(k, -1) for k, _ in lines.get("discount", [])]
    for k, p in lines.get("discount", []):
        if p and sub is not None: out.append(_percent(k, sub, p, "discount"))
    if taxable is not None: out.append(Equation("sum", before + off + [(taxable, -1)], source="taxable value = subtotal - discount")); before, off = [(taxable, 1)], []
    if len(before) == 1 and not off:
        for k, p in lines.get("tax", []):
            if p: out.append(_percent(k, before[0][0], p, "tax"))
    unsure = any(page.cells[k].digits is None for k, _ in lines.get("round", []))        # an unreadable round-off could be plus or minus
    if grand is not None:
        rest = [(k, 1) for k, _ in lines.get("tax", [])] + [(k, -1 if page.cells[k].negative else 1) for k, _ in lines.get("round", [])]
        if not unsure and before != [(grand, 1)] and (rest or off or len(before) > 1): out.append(Equation("sum", before + off + rest + [(grand, -1)], source="grand total"))
        if one("words") is not None: out.append(Equation("sum", [(grand, 1), (one("words"), -1)], source="same total in words"))
    units = lambda e: e.kind == "product" or len({page.cells[k].decimals for k, _ in e.terms}) == 1
    page.equations += [e for e in out if units(e) and _believable(e, val)]; return True


def _percent(part, whole, p, name):
    e = decoder.percent(part, whole, p).split(); return Equation("sum", [(whole, int(e[5])), (part, int(e[7]))], int(e[1]), source=f"{name} = {p}% of the line above")


def _believable(e, v):
    d = e.off(v)
    if not d: return True                                         # holds, or a number is missing and the equation will supply it
    if e.kind == "product":
        a, b, c = (v[k] for k, _ in e.terms); s = e.scale
        return one_slip((a * b + s // 2) // s, c) or (b and c * s % b == 0 and one_slip(c * s // b, a)) or (a and one_slip(c * s // a, b))
    return any(v[k] - d // c >= 0 and one_slip(v[k] - d // c, v[k]) for k, c in e.terms)


# ------------------------------------------------------------------------------------------------ whole page
def find(rows) -> Page:
    page = Page(rows); wide = [r for r in rows if len(r) > 1]
    for i, row in enumerate(rows):
        for j, t in enumerate(row):
            n = number(t); w = None
            if n is None and re.search(r"[a-z]{3}", t, re.I):
                w = paise(t)
                if w is None and len(row) == 1 and any(p and re.search(p, t, re.I) for _, p in KINDS) and (m := TAIL.search(t)) and not t.strip().endswith("%"): n = number(m[0].strip())   # 'Grand Total: 1,180.00'
            if n: page.cells.append(Cell(i, j, t, n[0] + (n[1] or "").ljust(2, "0") if n[1] else n[0], 2 if n[1] else 0, n[2]))
            elif w is not None: page.cells.append(Cell(i, j, t, str(w), 2, words=True))
            elif len(row) > 1 and UNREADABLE.search(t): page.cells.append(Cell(i, j, t, None))
    last = lambda c: max((k.col for k in page.cells if k.row == c.row), default=-1) == c.col
    money = any(c.decimals and not c.words for c in page.cells)
    for c in page.cells:                                          # 750 beside 750.00 is the same kind of number
        mates = [k for k in page.cells if k.col == c.col and len(rows[k.row]) == len(rows[c.row]) > 1] or [k for k in page.cells if last(k)]
        if c.decimals == 0 and money and any(k.decimals for k in mates) and c.digits is not None: c.digits += "00"; c.decimals = 2
        elif c.digits is None and any(k.decimals for k in mates): c.decimals = 2
        elif c.words and not money: c.digits, c.decimals = (c.digits[:-2] or "0", 0) if c.digits.endswith("00") else (c.digits, 2)
    if not _bill(page) and wide:
        start = 0
        while start < len(rows):                                  # each run of rows of one width is a table
            end = start
            while end < len(rows) and len(rows[end]) == len(rows[start]): end += 1
            if len(rows[start]) > 1: _table(page, rows[start:end], start)
            start = end
    return page
