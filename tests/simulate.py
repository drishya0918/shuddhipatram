"""A pretend reader with known slips, for testing the loop. Its numbers say nothing about Patram."""
import random
from bench.equation_test import census, plain, slip
from bench.make_bills import bill, reprint
from bench.make_pages import change_digit, indian
from shuddhi.errors import learn

MODELS = [learn([]) for _ in range(5)]


def page(rng, maker=None, noise=.06, wrong=.5, blind_noise=.04):
    """Returns (text Patram might give, look_again, printed, true, planted place)."""
    maker = maker or rng.choice([plain, census, bill]); rows, T, _ = maker(rng); rows = [list(r) for r in rows]; P = dict(T); planted = None
    show = lambda k, v: reprint(rows[k[0]][k[1]], T[k], v) if maker is bill else indian(v)
    if rng.random() < wrong: planted = rng.choice([k for k in T if len(rows[k[0]]) > 1]); P[planted] = change_digit(rng, T[planted])
    noisy = lambda k, rate: show(k, slip(rng, P[k]) if rng.random() < rate else P[k])
    seen = [list(r) for r in rows]
    for k in T:
        if len(rows[k[0]]) > 1: seen[k[0]][k[1]] = noisy(k, noise)
    text = "<table>" + "".join("<tr>" + "".join(f"<td>{t}</td>" for t in r) + "</tr>" for r in seen if len(r) > 1) + "</table>" + "".join(f"<p>{r[0]}</p>" for r in seen if len(r) == 1 and "Rupees" in r[0])
    skip = sum(len(r) == 1 and "Rupees" not in r[0] for r in rows)                  # shop name lines are left out of the text, so rows move up

    def look_again(look, row, col, count):
        r = row + skip; ks = {1: [k for k in T if k[0] == r], 2: [k for k in T if k[1] == col and len(rows[k[0]]) == len(rows[r])]}.get(look, [(r, col)])
        ks = [k for k in ks if k in T]
        return (f"sim-{look}-{row}-{col}", "\n".join(noisy(k, blind_noise) for k in sorted(ks))) if ks else None
    move = lambda d: {(r - skip, c): v for (r, c), v in d.items()}
    return text, look_again, move(P), move(T), planted and (planted[0] - skip, planted[1])
