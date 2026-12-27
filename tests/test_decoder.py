"""Quick decoder checks. The full 500-case check is `python -m tests.brute_force 500`."""
import random
import pytest
from shuddhi.decoder import BINARY, decode, percent, product, same, total
from tests.brute_force import check

pytestmark = pytest.mark.skipif(not BINARY.exists(), reason="build the decoder first: see README")
MIX = [[.95 if i == j else .05 / 9 for j in range(10)] for i in range(10)]; LOOK = (MIX, [.92, .02, .02, .02, .01, .01])
one = lambda reads, eqs, **k: decode([([LOOK], [[(0, r)] if isinstance(r, str) else [(0, x) for x in r] for r in reads], eqs)], **k)[0]
TABLE = [total([0, 1], 2), total([3, 4], 5), total([6, 7], 8), total([0, 3], 6), total([1, 4], 7), total([2, 5], 8)]


@pytest.mark.parametrize("seed", range(20000, 20016))
def test_matches_brute_force(seed):
    bad = check(seed)[2]; assert not [m for m in bad if not m.startswith("unproven")]


def test_repairs_a_misread():
    d = one(["120", "350", "470", "210", "140", "350", "330", "498", "820"], TABLE)
    assert d.printed[7] == 490 and d.paper_mistakes == [] and d.proven


def test_paper_mistake_is_kept_not_repaired_away():
    d = one(["120", "350", "470", "210", "140", "350", "330", ["690"] * 4, "820"], TABLE)      # four looks all say 690
    assert d.printed[7] == 690 and d.expected[7] == 490 and d.paper_mistakes == [7]


def test_bill():
    # 3 x 250 = 750, 2 x 125 = 250, taxable 1000, 9% + 9%, total 1180, and the same total in words. One tax is misread.
    eqs = [product(0, 1, 2), product(3, 4, 5), total([2, 5], 6), percent(7, 6, 9), percent(8, 6, 9), total([6, 7, 8], 9), same(9, 10)]
    d = one(["3", "250", "750", "2", "125", "250", "1000", "96", "90", "1180", "1180"], eqs); assert d.printed[7] == 90 and d.paper_mistakes == []


def test_a_number_in_no_equation_and_a_blank():
    d = one(["120", "350", "470", "77", ""], [total([0, 1], 2)]); assert d.printed[3] == 77 and d.printed[4] == -1
    d = one(["120", "", "470"], [total([0, 1], 2)]); assert d.printed[1] == 350


def test_big_table_is_quick_and_repeatable():
    rng = random.Random(3); R, C = 14, 6; g = [[rng.randint(100, 20000) for _ in range(C)] for _ in range(R)]; g = [r + [sum(r)] for r in g]; g.append([sum(c) for c in zip(*g)])
    reads = [str(v) for r in g for v in r]; true = [int(v) for v in reads]; reads[10] = reads[10][:-1]; reads[40] = "9" + reads[40][1:]; reads[77] = ""; w = C + 1
    eqs = [total([i * w + j for j in range(C)], i * w + C) for i in range(R + 1)] + [total([i * w + j for i in range(R)], R * w + j) for j in range(w)]
    a, b = one(reads, eqs), one(reads, eqs); assert a.printed == true and a == b
