"""Learns how one kind of look goes wrong. In: (printed, read) pairs with known answers, from dev pages only.
Out: (mix, events): mix[a][b] = chance that digit a is read as b; events = chance of right length, one digit dropped, one inserted,
junk, one trailing extra, two trailing extras. A small prior keeps rare slips possible. Blank readings teach nothing here."""
PRIOR_EVENTS = [.93, .02, .015, .01, .015, .01]


def _slips(a, b): return sum(x != y for x, y in zip(a, b))


def _place(printed, read):
    """Which kind of slip is this, and which printed digit became which read digit?"""
    n, m = len(printed), len(read); same = [(a, b) for a, b in zip(printed, read)]
    if n == m: return (0, same) if _slips(printed, read) <= max(1, n // 2) else (3, [])
    if m == n + 1 and _slips(printed, read) <= 0: return 4, same
    if m == n + 2 and _slips(printed, read) <= 0: return 5, same
    if m == n - 1:
        i = min(range(n), key=lambda i: _slips(printed[:i] + printed[i + 1:], read)); rest = printed[:i] + printed[i + 1:]
        return (1, list(zip(rest, read))) if _slips(rest, read) <= 1 else (3, [])
    if m == n + 1:
        i = min(range(m), key=lambda i: _slips(printed, read[:i] + read[i + 1:])); rest = read[:i] + read[i + 1:]
        return (2, list(zip(printed, rest))) if _slips(printed, rest) <= 1 else (3, [])
    return 3, []


def learn(pairs, strength=20.):
    mix = [[strength * (.97 if a == b else .03 / 9) for b in range(10)] for a in range(10)]; events = [strength * e for e in PRIOR_EVENTS]
    for printed, read in pairs:
        if not read: continue
        kind, digits = _place(printed, read); events[kind] += 1
        for a, b in digits: mix[int(a)][int(b)] += 1
    return [[x / sum(r) for x in r] for r in mix], [e / sum(events) for e in events]
