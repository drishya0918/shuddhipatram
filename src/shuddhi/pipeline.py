"""Runs one page: read, find what should add up, decode, look again at the doubtful cells, decode again, decide.
In: Patram's text for the page, one error model per look, settings, and `look_again(look, row, col, count)`, which returns
(answer key, text) for a new crop or None. Out: a Result, which proof.py turns into proof slips.

Verdicts: accept | repaired | paper (printed figure does not add up) | review | abstain.
Basis: 'arithmetic' if equations protect the number, 'looks agree' if it is in no equation and three separate looks match."""
from dataclasses import dataclass
from . import equations as eq
from .decoder import decode
from .looks import BLIND, BLIND_A, BLIND_B, COLUMN, PAGE, ROW, numbers_in


@dataclass
class Read: look: int; text: str | None; digits: str | None; answer: str


@dataclass
class Result: page: object; reads: list; decoded: object; verdicts: list; models: list; settings: dict; asked: int


def digits(text, decimals):
    n = eq.number(text) if text else None
    return None if n is None or (n[1] and not decimals) else n[0] + (n[1] or "").ljust(2, "0") if decimals else n[0]


def judge(first, blind, printed, expected, margin, flag_margin, tied, s):
    """The whole verdict rule. verify/check_proof.py has its own copy of this rule, written separately."""
    seen = [b for b in blind if b is not None]; both = len(seen) == 2 and seen[0] == seen[1]
    if not tied:
        if first is None and not seen: return "abstain", "none"
        return ("accept", "looks agree") if both and first is not None and int(first) == int(seen[0]) else ("review", "none")
    if printed < 0: return "abstain", "none"
    if both and int(seen[0]) != printed: return "review", "none"                  # two blind looks contradict the decoder
    if printed != expected: return ("paper", "arithmetic") if both and margin >= s["margin_cut"] and flag_margin >= s["flag_cut"] else ("review", "none")
    if margin >= s["margin_cut"]: return ("accept" if first is not None and int(first) == printed else "repaired"), "arithmetic"
    return ("abstain" if first is None and not seen else "review"), "none"


def run(text, models, settings, look_again=lambda *a: None, answer="page"):
    page = eq.find(eq.rows_of(text)); cells = page.cells; n = len(cells); asked, done = 0, set()
    reads = [[Read(PAGE, c.text, c.digits, answer)] for c in cells]; coded = [e.encode() for e in page.equations]; tied = {k for e in page.equations for k, _ in e.terms}
    go = lambda: decode([(models, [[(r.look, r.digits or "-") for r in q] for q in reads], coded)], workers=1, lam=settings["lam"], rho=settings["rho"], cap=settings["cap"], max_value=settings["max_value"], steps=settings["steps"], margin_steps=settings["margin_steps"])[0]
    line = lambda k, along: [i for i, c in enumerate(cells) if not c.words and (c.row == cells[k].row if along == ROW else c.col == cells[k].col and len(page.rows[c.row]) == len(page.rows[cells[k].row]))]
    if not n: return Result(page, reads, None, [], models, settings, 0)
    d = go()
    for _ in range(settings["rounds"]):
        doubt = set(range(n)) - tied | {k for k in tied if d.margin[k] < settings["margin_cut"] or cells[k].digits is None or d.printed[k] != int(cells[k].digits)}
        for e in page.equations:                                  # beside a suspected paper mistake, look again at everyone involved
            if any(d.printed[k] != d.expected[k] for k, _ in e.terms): doubt |= {k for k, _ in e.terms}
        want = []
        for k in sorted(doubt):
            if cells[k].words: continue
            want += [(b, k, [k]) for b in BLIND]
            if k in tied: want += [(ROW, ("r", cells[k].row), line(k, ROW)), (COLUMN, ("c", line(k, COLUMN)[0]), line(k, COLUMN))]
        new = 0
        for look, name, group in want:
            if (look, name) in done or not group: continue
            done.add((look, name)); r = look_again(look, cells[group[0]].row, cells[group[0]].col, len(group))
            if r is None: continue
            asked += 1; new += 1
            for k, t in zip(group, numbers_in(r[1], len(group))): reads[k].append(Read(look, t, digits(t, cells[k].decimals), r[0]))
        if not new: break
        d = go()
    out = []
    for k in range(n):
        by = {r.look: r.digits for r in reads[k]}
        if cells[k].words and k in tied and d.printed[k] != d.expected[k]: out.append(("review", "none")); continue
        out.append(judge(cells[k].digits, [by.get(BLIND_A), by.get(BLIND_B)], d.printed[k], d.expected[k], d.margin[k], d.flag_margin[k], k in tied, settings))
    return Result(page, reads, d, out, models, settings, asked)
