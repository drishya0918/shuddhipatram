"""Writes the proof file for a page: every reading, every equation, the answer, and one slip per number.
In: a pipeline.Result. Out: a plain dictionary (JSON). verify/check_proof.py checks it without using any code from here."""
from .decoder import encode
from .looks import NAMES


def write(result, document):
    d, p = result.decoded, result.page; tied = {}
    for i, e in enumerate(p.equations):
        for k, _ in e.terms: tied.setdefault(k, []).append(i)
    body = encode(result.models, [], []).split("\n")[1:1 + len(result.models)]
    story = lambda up: None if up is None else {str(k): list(v) for k, v in up.items()}
    return dict(
        document=document, settings=result.settings, models=[[float(x) for x in m.split()] for m in body], looks=NAMES,
        cells=[dict(row=c.row, col=c.col, decimals=c.decimals, words=c.words,
                    reads=[dict(look=r.look, text=r.text, digits=r.digits, answer=r.answer) for r in q]) for c, q in zip(p.cells, result.reads)],
        equations=[dict(kind=e.kind, terms=[list(t) for t in e.terms], tolerance=e.tolerance, scale=e.scale, source=e.source) for e in p.equations],
        printed=d.printed, expected=d.expected, cost=d.cost, proven=d.proven, margins_exact=d.unproven_margins == 0,
        slips=[dict(cell=k, status=s, basis=b, printed=d.printed[k], expected=d.expected[k], margin=d.margin[k], flag_margin=d.flag_margin[k], equations=tied.get(k, []),
                    runner_up=story(d.runner_up[k]), flag_runner_up=story(d.flag_runner_up[k])) for k, (s, b) in enumerate(result.verdicts)])


def errata(result, page_name="1"):
    """The errata sheet: Page, Line, Column, For (printed), Read (what adds up). It lists figures, never people or reasons."""
    out = []; p = result.page
    show = lambda v, c: f"{v / 100:.2f}" if c.decimals else str(v)
    for k, (s, _) in enumerate(result.verdicts):
        if s == "paper":
            c = p.cells[k]; label = next((t for t in p.rows[c.row] if any(x.isalpha() for x in t)), f"line {c.row + 1}"); head = next((r[c.col] for r in p.rows[:c.row][::-1] if len(r) > c.col and any(x.isalpha() for x in r[c.col]) and not any(x.isdigit() for x in r[c.col])), f"column {c.col + 1}")
            out.append(dict(page=page_name, line=label, column=head, printed=show(result.decoded.printed[k], c), adds_up_to=show(result.decoded.expected[k], c)))
    return out
