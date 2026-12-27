"""Turns Patram's text (HTML, Markdown or JSON) into a plain table of strings, without changing any character of a cell.
In: Patram's text. Out: Table(rows, widths): `rows` is a rectangular list of lists; `widths` is how wide each row was
before padding, so a row that lost a cell can be noticed instead of being silently shifted."""
import json, re
from dataclasses import dataclass, field
from html.parser import HTMLParser

UNREADABLE = re.compile(r"illegible|unreadable|unclear|not legible|i don'?t know|cannot (be )?read|can't read", re.I)
NUMBER = re.compile(r"^[₹\s]*(\d[\d,\s]*)$")


@dataclass
class Table:
    rows: list = field(default_factory=list)
    widths: list = field(default_factory=list)


class _Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.done, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.stack.append(dict(rows=[], cell=None))
        elif self.stack:
            t = self.stack[-1]
            if tag == "tr":
                self._close(t); t["rows"].append([])
            elif tag in ("td", "th"):
                self._close(t)
                if not t["rows"]:
                    t["rows"].append([])
                a = dict(attrs)
                span = lambda n: min(50, int(a.get(n))) if str(a.get(n) or "").isdigit() and int(a.get(n)) else 1
                t["cell"] = ["", span("colspan"), span("rowspan")]
            elif tag == "br" and t["cell"]:
                t["cell"][0] += " "

    def _close(self, t):
        if t["cell"]:
            t["rows"][-1].append((" ".join(t["cell"][0].split()), *t["cell"][1:])); t["cell"] = None

    def _finish(self):
        t = self.stack.pop(); self._close(t); self.done.append([r for r in t["rows"] if r])

    def handle_endtag(self, tag):
        if self.stack:
            if tag in ("td", "th", "tr"):
                self._close(self.stack[-1])
            elif tag == "table":
                self._finish()

    def handle_data(self, data):
        if self.stack and self.stack[-1]["cell"]:
            self.stack[-1]["cell"][0] += data

    def close(self):
        super().close()
        while self.stack:      # output cut off before </table>
            self._finish()


def _expand(raw):
    """Apply colspan/rowspan. A merged value sits in its first slot; the other slots are empty strings."""
    rows, carry = [], {}
    for cells in raw:
        out, j, todo = [], 0, list(cells)
        while todo or carry.get(j, 0):
            if carry.get(j, 0):
                carry[j] -= 1; out.append(""); j += 1
                continue
            text, cs, rs = todo.pop(0)
            for q in range(cs):
                out.append(text if q == 0 else "")
                if rs > 1:
                    carry[j] = rs - 1
                j += 1
        rows.append(out)
    return rows


def _from_json(text):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    try:
        data = json.loads(m.group(1) if m else text)
    except ValueError:
        return []
    found = []

    def walk(x):
        if isinstance(x, list) and x and all(isinstance(r, list) for r in x):
            found.append([["" if c is None else str(c) for c in r] for r in x])
        elif isinstance(x, list) and x and all(isinstance(r, dict) for r in x):
            keys = list(dict.fromkeys(k for r in x for k in r))
            if all(not isinstance(v, (dict, list)) for r in x for v in r.values()):
                found.append([keys] + [["" if r.get(k) is None else str(r[k]) for k in keys] for r in x])
            else:
                for r in x: walk(r)
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(data)
    return found


def _from_markdown(text):
    tables, cur = [], []
    for line in text.splitlines() + [""]:
        s = line.strip()
        if s.count("|") >= 2:
            cells = [c.strip().replace("**", "") for c in s.strip("|").split("|")] if s.startswith("|") else [c.strip() for c in s.split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                cur.append(cells)
        elif cur:
            tables.append(cur); cur = []
    return tables


def parse_table(text) -> Table:
    """The largest table in the text, or an empty Table."""
    p = _Tables(); p.feed(text); p.close()
    tables = [_expand(t) for t in p.done if t] or _from_json(text) or _from_markdown(text)
    if not tables:
        return Table()
    rows = max(tables, key=lambda t: sum(map(len, t)))
    w = max(map(len, rows))
    return Table([r + [""] * (w - len(r)) for r in rows], [len(r) for r in rows])


def read_cell(text):
    """('number', digits) | ('unreadable', None) | ('blank', None) | ('other', None). Never guesses: '1O5' is 'other'."""
    t = text.strip()
    if not t or t in "-–—?":
        return "blank", None
    if UNREADABLE.search(t):
        return "unreadable", None
    m = NUMBER.match(t)
    return ("number", re.sub(r"\D", "", m.group(1))) if m else ("other", None)
