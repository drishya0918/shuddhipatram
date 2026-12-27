// Finds the most likely printed numbers, and the fewest paper mistakes, for ANY list of equations.
// In (stdin): error models, what was read in each cell, and the equations. Out (stdout): one line per page.
//
// For each cell, p = what is printed and t = what should be there. We minimise
//     sum of  w * -log P(reads | p)   +   lambda * (number of cells with p != t)     so that every equation holds for t.
// A cell therefore costs min( cost(t), lambda + cheapest cost ): beyond some price its value is free ("wild").
//
// The search is exact, not random: find an equation that fails, try every way ONE of its cells could change, repeat, and cut
// any branch that cannot beat the best answer so far. All costs are whole numbers (millionths), so every machine and every
// compiler gives the same answer. If the step limit is hit, the answer is marked "not proven best".
#include <algorithm>
#include <bitset>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
typedef int64_t ll;
const int MAXN = 512;
typedef bitset<MAXN> Set;
const ll INF = (ll)1e15, UNIT = 1000000, TEN = 2302585;      // TEN = log(10)
ll nats(double x) { return (ll)llround(x * UNIT); }
ll floordiv(ll a, ll b) { ll q = a / b; return q - ((a % b != 0) && ((a < 0) != (b < 0))); }
ll ceildiv(ll a, ll b) { return -floordiv(-a, b); }

struct Look { ll mix[10][10], ok, drop, add, junk, trail1, trail2; };
struct Read { int look; string s; };
struct Cand { ll v, c; };
struct Cell { vector<Read> reads; double w; vector<Cand> byCost; ll junk; };      // junk: price of printing any value at all
struct Eq { int kind; vector<int> cell; vector<ll> coef; ll tol, add, scale; };   // 0: |sum coef*t + add| <= tol   1: |a*b - scale*c| <= tol
struct Range { ll lo, hi; bool empty() const { return lo > hi; } };

ll MAXV;

// ---------------------------------------------------------------- how badly does read r fit printed value v?
ll readCost(const Look& L, const string& r, const string& b) {
  int n = b.size(), m = r.size(); ll best = L.junk + TEN * m;
  auto mix = [&](int i, int j) { return L.mix[b[i] - '0'][r[j] - '0']; };
  if (n == m) { ll c = L.ok; for (int i = 0; i < n; i++) c += mix(i, i); best = min(best, c); }
  else if (n == m + 1) {
    ll c = L.drop + nats(log((double)n)); for (int i = 0; i < m; i++) c += mix(i + 1, i);
    best = min(best, c); for (int i = 0; i < m; i++) { c += mix(i, i) - mix(i + 1, i); best = min(best, c); }
  } else if (n == m - 1) {
    ll c = L.add + nats(log((double)m)) + TEN, pre = 0; for (int i = 0; i < n; i++) c += mix(i, i + 1);
    best = min(best, c); for (int i = 0; i < n; i++) { c += mix(i, i) - mix(i, i + 1); pre += mix(i, i); best = min(best, c); }
    best = min(best, L.trail1 + TEN + pre);
  } else if (n == m - 2) { ll pre = 0; for (int i = 0; i < n; i++) pre += mix(i, i); best = min(best, L.trail2 + 2 * TEN + pre); }
  return best;
}
ll cellCost(const vector<Look>& L, const Cell& c, ll v) {
  string b = to_string(v); ll s = 0; for (auto& r : c.reads) s += readCost(L[r.look], r.s, b);
  return (ll)llround(c.w * (double)s);
}
// Every value that read r could be a slip of, for at most `limit`. src[i] = which read digit value digit i was read as (-1: dropped).
void slips(const Look& L, const string& r, const vector<int>& src, size_t i, ll cost, ll limit, ll v, set<ll>& out, int left = 3) {   // at most 3 wrong digits
  if (cost > limit || v > MAXV || left < 0) return;
  if (i == src.size()) { out.insert(v); return; }
  for (int d = 0; d < 10; d++) {
    if (i == 0 && d == 0 && src.size() > 1) continue;
    slips(L, r, src, i + 1, cost + (src[i] < 0 ? 0 : L.mix[d][r[src[i]] - '0']), limit, v * 10 + d, out, left - (src[i] >= 0 && d != r[src[i]] - '0'));
  }
}
void candidates(const vector<Look>& L, Cell& c, double rho, ll reach) {
  int n = c.reads.size(); c.w = n ? (1 + rho * (n - 1)) / n : 1; c.junk = 0; if (!n) return;
  double js = 0; for (auto& r : c.reads) js += L[r.look].junk + TEN * (ll)r.s.size();
  c.junk = (ll)llround(c.w * js);
  ll c0 = c.junk; for (auto& r : c.reads) { ll v = atoll(r.s.c_str()); if (v <= MAXV) c0 = min(c0, cellCost(L, c, v)); }
  double total = (double)(min(c0 + reach, c.junk)) / c.w, each = total / n; bool cheapJunk = false;
  for (auto& r : c.reads) if (L[r.look].junk + TEN * (ll)r.s.size() <= each) cheapJunk = true;
  set<ll> vs;
  for (auto& r : c.reads) {
    const Look& k = L[r.look]; int m = r.s.size(); ll lim = min((ll)ceil(cheapJunk ? total : each), k.junk + TEN * m); vector<int> s;
    for (int i = 0; i < m; i++) s.push_back(i);
    slips(k, r.s, s, 0, k.ok, lim, 0, vs);
    for (int q = 0; q <= m; q++) { auto t = s; t.insert(t.begin() + q, -1); slips(k, r.s, t, 0, k.drop + nats(log(m + 1.0)), lim, 0, vs); }
    if (m > 1) { for (int q = 0; q < m; q++) { auto t = s; t.erase(t.begin() + q); slips(k, r.s, t, 0, k.add + nats(log((double)m)) + TEN, lim, 0, vs); }
      auto t = s; t.pop_back(); slips(k, r.s, t, 0, k.trail1 + TEN, lim, 0, vs); if (m > 2) { t.pop_back(); slips(k, r.s, t, 0, k.trail2 + 2 * TEN, lim, 0, vs); } }
  }
  for (ll v : vs) { ll x = cellCost(L, c, v); if (x < c.junk && x < c0 + reach) c.byCost.push_back({v, x}); }
  sort(c.byCost.begin(), c.byCost.end(), [](const Cand& a, const Cand& b) { return a.c != b.c ? a.c < b.c : a.v < b.v; });
}

// ---------------------------------------------------------------- one search
struct Var { ll base, wild, least; bool free; vector<Cand> byCost, byValue; };   // costs here are on top of the base value's cost
struct Node { vector<ll> t; vector<char> st; ll cost; };                           // st: 0 at base, may change  1 settled  2 wild
struct Clash { Set who; ll lb; int eq; ll one; };                                  // at least one of `who` must change, for at least lb;
                                                                                   // one = price of mending it with a single change

struct Solver {
  const vector<Eq>& eqs; const vector<vector<int>>& of; vector<Var> x; int n; ll lambda;
  int banned = -1; ll bannedValue = 0, bannedExtra = 0;       // margin runs: cell `banned` may not be PRINTED as bannedValue
  ll best = INF; Node bestNode; bool found = false; long steps = 0, maxSteps = 0; bool cut = false;

  Solver(const vector<Eq>& e, const vector<vector<int>>& o, ll lam) : eqs(e), of(o), n(o.size()), lambda(lam) {}

  static ll sum(const Eq& e, const vector<ll>& t) { ll s = e.add; for (size_t i = 0; i < e.cell.size(); i++) s += e.coef[i] * t[e.cell[i]]; return s; }
  // Values of one cell that make the equation hold. `known`: the equation's current sum, if the caller already has it.
  Range implied(const Eq& e, int slot, const vector<ll>& t, const ll* known = nullptr) const {
    Range r;
    if (e.kind == 0) {
      ll a = e.coef[slot], rest = (known ? *known : sum(e, t)) - a * t[e.cell[slot]]; r = a > 0 ? Range{ceildiv(-rest - e.tol, a), floordiv(-rest + e.tol, a)} : Range{ceildiv(rest - e.tol, -a), floordiv(rest + e.tol, -a)};
    } else if (slot == 2) { ll q = t[e.cell[0]] * t[e.cell[1]]; r = Range{ceildiv(q - e.tol, e.scale), floordiv(q + e.tol, e.scale)}; }
    else { ll o = t[e.cell[1 - slot]], q = e.scale * t[e.cell[2]]; if (o == 0) r = llabs(q) <= e.tol ? Range{0, MAXV} : Range{1, 0}; else r = Range{ceildiv(q - e.tol, o), floordiv(q + e.tol, o)}; }
    r.lo = max(r.lo, (ll)0); r.hi = min(r.hi, MAXV); return r;
  }
  // Cheapest single change that makes e hold now that cell number `slot` has moved. With `rank`, only cells ranked after `after` count.
  ll partner(const Eq& e, const Node& a, int slot, int after, const vector<int>* rank) const {
    ll s = e.kind ? 0 : sum(e, a.t); const ll* at = e.kind ? nullptr : &s;
    if (e.kind ? holds(e, a.t) : llabs(s) <= e.tol) return 0;
    ll p = INF;
    for (size_t i = 0; i < e.cell.size(); i++) if ((int)i != slot && !a.st[e.cell[i]] && (!rank || (*rank)[e.cell[i]] > after)) p = min(p, priceIn(x[e.cell[i]], implied(e, i, a.t, at)));
    return p;
  }
  bool holds(const Eq& e, const vector<ll>& t) const {
    ll s; if (e.kind == 0) { s = e.add; for (size_t i = 0; i < e.cell.size(); i++) s += e.coef[i] * t[e.cell[i]]; } else s = t[e.cell[0]] * t[e.cell[1]] - e.scale * t[e.cell[2]];
    return llabs(s) <= e.tol;
  }
  ll priceIn(const Var& v, const Range& r) const {             // cheapest way for a cell to land in r, r not containing its base
    if (r.empty()) return INF; ll p = v.wild;
    auto it = lower_bound(v.byValue.begin(), v.byValue.end(), r.lo, [](const Cand& c, ll q) { return c.v < q; });
    for (; it != v.byValue.end() && it->v <= r.hi; ++it) p = min(p, it->c);
    return p;
  }
  // Values for the wild cells that the simple step below could not settle (several blanks, or rounding that allows a few values).
  // Narrow every range, then try values of the narrowest one. `avoid`: do not use the banned value.
  mutable Set tied;                                           // cells that force the banned cell back to its banned value
  mutable bool gaveUp = false;                                // true if too many values were left to try: the result is then "not proven"
  bool fill(vector<Range> d, const vector<int>& open, vector<ll>& t, bool avoid, int& budget) const {
    if (--budget < 0) { gaveUp = true; return false; }
    for (int round = 0, moved = 1; moved && round < 60; round++) { moved = 0;
      for (int w : open) for (int q : of[w]) { const Eq& e = eqs[q]; int slot = 0, others = 0; for (size_t i = 0; i < e.cell.size(); i++) { if (e.cell[i] == w) slot = i; else if (d[e.cell[i]].lo != d[e.cell[i]].hi) others++; }
        Range r{0, MAXV};
        if (e.kind == 0) { ll lo = e.add, hi = e.add; for (size_t i = 0; i < e.cell.size(); i++) if ((int)i != slot) { const Range& z = d[e.cell[i]]; ll a = e.coef[i]; lo += a > 0 ? a * z.lo : a * z.hi; hi += a > 0 ? a * z.hi : a * z.lo; }
          ll a = e.coef[slot]; r = a > 0 ? Range{ceildiv(-hi - e.tol, a), floordiv(-lo + e.tol, a)} : Range{ceildiv(lo - e.tol, -a), floordiv(hi + e.tol, -a)}; }
        else if (!others) { for (int k : e.cell) if (k != w) t[k] = d[k].lo; r = implied(e, slot, t); }
        if (r.lo > d[w].lo) { d[w].lo = r.lo; moved = 1; } if (r.hi < d[w].hi) { d[w].hi = r.hi; moved = 1; }
        if (d[w].empty()) return false; } }
    int pick = -1; for (int w : open) { if (avoid && w == banned && d[w].lo == bannedValue && d[w].hi == bannedValue) return false; if (d[w].lo != d[w].hi && (pick < 0 || d[w].hi - d[w].lo < d[pick].hi - d[pick].lo)) pick = w; }
    if (pick < 0) { for (int w : open) t[w] = d[w].lo; for (int w : open) for (int q : of[w]) if (!holds(eqs[q], t)) return false; return true; }
    Range r = d[pick]; ll first = max(r.lo, min(r.hi, x[pick].base)); int tries = 0;
    auto test = [&](ll v) { if (avoid && pick == banned && v == bannedValue) return false; auto e = d; e[pick] = Range{v, v}; return fill(e, open, t, avoid, budget); };
    if (test(first) || (r.lo != first && test(r.lo)) || (r.hi != first && test(r.hi))) return true;
    for (ll v = r.lo + 1; v < r.hi; v++) { if (v == first) continue; if (++tries > 200) { gaveUp = true; return false; } if (test(v)) return true; }
    return false;
  }
  // Fill in wild cells from the equations, then list what still clashes. Returns false if nothing can be done about a clash.
  bool view(Node& a, vector<Clash>& out, ll& extra) const {
    out.clear(); extra = 0; vector<Set> dep; vector<char> known(n, 1); vector<int> open;
    for (int k = 0; k < n; k++) if (a.st[k] == 2) { if (of[k].empty()) a.t[k] = -1; else { known[k] = 0; open.push_back(k); } }
    if (!open.empty()) dep.resize(n);
    vector<char> used(eqs.size(), 0);
    auto cellsOf = [&](const Eq& e, Set& s) { for (int k : e.cell) { if (a.st[k] == 0) s.set(k); else if (a.st[k] == 2) s |= dep[k]; } };
    for (bool moved = true; moved;) { moved = false;
      for (int k : open) if (!known[k]) {
        Range r{0, MAXV}; Set s; vector<int> by;
        for (int q : of[k]) { const Eq& e = eqs[q]; int others = 0, slot = -1; for (size_t i = 0; i < e.cell.size(); i++) { if (e.cell[i] == k) slot = i; else if (!known[e.cell[i]]) others++; }
          if (others) continue;
          Range z = implied(e, slot, a.t); r.lo = max(r.lo, z.lo); r.hi = min(r.hi, z.hi); cellsOf(e, s); by.push_back(q); }
        if (by.empty() || r.lo < r.hi) continue;               // not settled yet
        for (int q : by) used[q] = 1;
        dep[k] = s; known[k] = 1; moved = true;
        if (r.empty()) { out.push_back({s, 0, -1, 0}); a.t[k] = max((ll)0, min(MAXV, r.lo)); }
        else a.t[k] = r.lo;
      } }
    vector<int> rest; for (int k : open) if (!known[k]) rest.push_back(k);
    while (!rest.empty()) {                                     // one connected group of unsettled cells at a time
      vector<int> group{rest[0]}, left; Set in, s; in.set(rest[0]);
      for (size_t i = 0; i < group.size(); i++) for (int q : of[group[i]]) { used[q] = 1; cellsOf(eqs[q], s); for (int k : eqs[q].cell) if (!known[k] && !in[k]) { in.set(k); group.push_back(k); } }
      for (int k : rest) if (!in[k]) left.push_back(k);
      rest = left; vector<Range> d(n); for (int k = 0; k < n; k++) d[k] = in[k] ? Range{0, MAXV} : Range{a.t[k], a.t[k]};
      vector<ll> t = a.t; int budget = 400; bool has = banned >= 0 && in[banned]; bool ok = fill(d, group, t, has, budget);
      if (!ok && has) { budget = 400; ok = fill(d, group, t, false, budget); }
      for (int k : group) { if (ok) a.t[k] = t[k]; dep[k] = s; }
      if (!ok) out.push_back({s, 0, -1, 0});
    }
    if (banned >= 0 && a.st[banned] == 2 && a.t[banned] == bannedValue) { extra = bannedExtra; tied = Set(); if (!of[banned].empty()) tied = dep[banned]; }
    for (size_t q = 0; q < eqs.size(); q++) if (!used[q] && !holds(eqs[q], a.t)) {
      Clash c; c.eq = q; for (int k : eqs[q].cell) if (a.st[k] == 2) c.eq = -1; cellsOf(eqs[q], c.who); out.push_back(c); }
    for (auto& c : out) {
      if (c.who.none()) return false;
      ll one = INF, a1 = INF, a2 = INF;
      if (c.eq >= 0) {                                         // mended by one change, by exactly two, or by three or more
        const Eq& e = eqs[c.eq]; ll a3 = INF;
        for (size_t i = 0; i < e.cell.size(); i++) { int k = e.cell[i]; if (a.st[k]) continue; one = min(one, priceIn(x[k], implied(e, i, a.t)));
          ll m = x[k].least; if (m < a1) { a3 = a2; a2 = a1; a1 = m; } else if (m < a2) { a3 = a2; a2 = m; } else a3 = min(a3, m); }
        ll two = min(one, min(INF, a1 + a2 + a3));
        if (a1 + a2 < two) for (size_t i = 0; i < e.cell.size(); i++) { int k = e.cell[i]; if (a.st[k]) continue; ll old = a.t[k];
          for (auto& q : x[k].byCost) { if (q.c + a1 >= two) break; a.t[k] = q.v; two = min(two, q.c + partner(e, a, i, -1, nullptr)); }
          a.t[k] = old;
          if (implied(e, i, a.t).empty()) two = min(two, x[k].wild + a1); }     // e.g. both factors of a product must change
        c.lb = two; c.one = min(one, 2 * lambda); if (c.lb >= INF) return false; }
      else { for (int k = 0; k < n; k++) if (c.who[k]) a1 = min(a1, x[k].least); c.lb = a1; c.one = lambda; }
    }
    sort(out.begin(), out.end(), [](const Clash& p, const Clash& q) { return p.lb != q.lb ? p.lb > q.lb : p.who.count() < q.who.count(); });
    return true;
  }
  bool hasty = false;                                         // quick mode: assume one change per clash. Good answers fast, but proves nothing
// Least price of all clashes together: add up clashes that share no cell. Rows share cells with columns, so start the
  // adding from every clash in turn (rows first, columns first, ...) and keep the largest sum.
  ll packed(const vector<Clash>& c, size_t from, const Set& taken) const {
    vector<int> free; for (size_t i = from; i < c.size(); i++) if ((c[i].who & taken).none()) free.push_back(i);
    ll top = 0; for (int first : free) { ll s = 0; Set t; auto add = [&](int i) { if ((c[i].who & t).none()) { s += hasty ? c[i].one : c[i].lb; t |= c[i].who; } }; add(first); for (int i : free) add(i); top = max(top, s); }
    return top;
  }

  static ll guess(const vector<Clash>& c) { ll s = 0; Set taken; for (auto& q : c) if ((q.who & taken).none()) { s += q.one; taken |= q.who; } return s; }

  struct Child { int k; ll v, price; char st; int rank; };
  void children(const Node& a, const vector<Clash>& c, ll limit, vector<int>& order, vector<Child>& out) const {
    const Clash& f = c[0]; ll rest = packed(c, 1, f.who); vector<pair<ll, int>> o; vector<Range> fix(n);
    for (int k = 0; k < n; k++) if (f.who[k]) { ll p = x[k].least; if (f.eq >= 0) { const Eq& e = eqs[f.eq]; for (size_t i = 0; i < e.cell.size(); i++) if (e.cell[i] == k) fix[k] = implied(e, i, a.t); p = priceIn(x[k], fix[k]); } o.push_back({p, k}); }
    sort(o.begin(), o.end()); order.clear(); for (auto& p : o) order.push_back(p.second);
    vector<ll> later(o.size() + 1, INF), pair(o.size() + 1, INF); vector<int> rank(n, -1); Node b = a;   // later: cheapest change further down the order; pair: cheapest two
    for (int i = (int)o.size() - 1; i >= 0; i--) { ll m = x[order[i]].least; rank[order[i]] = i; pair[i] = min(pair[i + 1], m + later[i + 1]); later[i] = min(later[i + 1], m); }
    out.clear();
    for (size_t i = 0; i < order.size(); i++) { int k = order[i]; const Var& v = x[k]; int slot = -1; if (f.eq >= 0) for (size_t j = 0; j < eqs[f.eq].cell.size(); j++) if (eqs[f.eq].cell[j] == k) slot = j;
      for (auto& q : v.byCost) { if (a.cost + q.c + rest >= limit) break; ll need = 0;
        if (f.eq >= 0 && (q.v < fix[k].lo || q.v > fix[k].hi)) { need = later[i + 1]; if (a.cost + q.c + need + rest >= limit) continue; b.t[k] = q.v; need = min(pair[i + 1], partner(eqs[f.eq], b, slot, i, &rank)); }
        if (a.cost + q.c + need + rest < limit) out.push_back({k, q.v, q.c + need, 1, (int)i}); }
      b.t[k] = a.t[k];
      if (a.cost + v.wild + rest < limit) out.push_back({k, a.t[k], v.wild, 2, (int)i}); }
    stable_sort(out.begin(), out.end(), [](const Child& p, const Child& q) { return p.price < q.price; });
  }
  Node make(const Node& a, const vector<int>& order, const Child& c, bool settle = true) const {
    Node b = a; if (settle) for (int i = 0; i < c.rank; i++) b.st[order[i]] = 1;   // each way of changing is tried once
    b.t[c.k] = c.v; b.st[c.k] = c.st; b.cost += c.st == 2 ? x[c.k].wild : lookup(c.k, c.v); return b;
  }
  ll lookup(int k, ll v) const { auto it = lower_bound(x[k].byValue.begin(), x[k].byValue.end(), v, [](const Cand& c, ll q) { return c.v < q; }); return it->c; }
  void keep(const Node& a, ll cost) { if (cost < best) { best = cost; bestNode = a; found = true; } }

  void beam(Node root, size_t width, bool wildOnly = false) {                          // a quick good answer, so the exact search can cut early
    struct Item { ll f; Node a; vector<Clash> c; }; vector<Item> now, next; vector<Clash> c; ll ex;
    if (!view(root, c, ex)) return; if (c.empty()) { keep(root, root.cost + ex); return; }
    now.push_back({root.cost, root, c}); vector<int> order; vector<Child> kids;
    while (!now.empty()) { next.clear(); set<pair<vector<ll>, vector<char>>> seen;
      for (auto& it : now) { children(it.a, it.c, best, order, kids); size_t made = 0;
        for (auto& k : kids) { if (k.st != 2 && (wildOnly || made++ >= width * 2)) continue; Node b = make(it.a, order, k, false); if (!view(b, c, ex)) continue;
          if (c.empty()) { keep(b, b.cost + ex); continue; } if (b.cost + packed(c, 0, Set()) >= best) continue; ll f = b.cost + guess(c);
          vector<char> w(n); for (int i = 0; i < n; i++) w[i] = b.st[i] == 2; if (!seen.insert({b.t, w}).second) continue; next.push_back({f, b, c}); } }
      stable_sort(next.begin(), next.end(), [](const Item& p, const Item& q) { return p.f < q.f; }); if (next.size() > width) next.resize(width); now.swap(next); }
  }
  ll price(int k, ll v) const {
    const Var& q = x[k]; if (q.free || v == q.base) return 0;
    auto it = lower_bound(q.byValue.begin(), q.byValue.end(), v, [](const Cand& c, ll w) { return c.v < w; }); return it != q.byValue.end() && it->v == v ? it->c : q.wild;
  }
  bool isWild(int k, ll v) const { return !x[k].free && v != x[k].base && price(k, v) == x[k].wild; }
  // Improve an answer piece by piece: hold the page still except for a few equations, solve those exactly, move on.
  void polish(const Node& root, int rounds, long each, uint64_t seed) {
    uint64_t z = seed; auto rnd = [&]() { z ^= z << 13; z ^= z >> 7; z ^= z << 17; return (int)((z >> 20) & 0xffffff); };
    for (int r = 0, quiet = 0; r < rounds && quiet < rounds / 2; r++) {
      vector<char> open(n, 0); int pieces = 2 + r % 4;
      for (int i = 0; i < pieces; i++) for (int k : eqs[rnd() % eqs.size()].cell) open[k] = 1;
      Node a = root; for (int k = 0; k < n; k++) if (!open[k]) { a.t[k] = bestNode.t[k]; if (!of[k].empty()) a.st[k] = 1; a.cost += price(k, a.t[k]); }
      ll was = best; steps = 0; cut = false; maxSteps = each; climb(a, a.cost, 2 * UNIT, INF); quiet = best < was ? 0 : quiet + 1;
    }
    steps = 0; cut = false;
  }
  // Starting answer for very noisy pages: random moves with a fixed seed (the prototype's idea, for any equations).
  // A broken equation costs lambda; the best state with none broken is kept.
  void wander(int moves, uint64_t seed) {
    uint64_t z = seed; auto rnd = [&]() { z ^= z << 13; z ^= z >> 7; z ^= z << 17; return z; };
    vector<ll> t(n), good; for (int k = 0; k < n; k++) t[k] = max((ll)0, x[k].base);
    vector<char> bad(eqs.size()); int broken = 0; for (size_t q = 0; q < eqs.size(); q++) broken += bad[q] = !holds(eqs[q], t);
    ll cost = lambda * broken; if (eqs.empty()) return; const vector<ll> t0 = t; ll heat = 4 * UNIT;
    for (int i = 0; i < moves; i++) {
      if (i % (moves / 256) == 0) heat -= heat / 65;             // cools from 4 to about 0.08, in whole numbers
      int q = rnd() % eqs.size(); const Eq& e = eqs[q];
      int s1 = rnd() % e.cell.size(), k1 = e.cell[s1], k2 = -1; ll v1, v2 = 0, old1 = t[k1], old2 = 0;
      int move = rnd() % 20; if (!bad[q] && move < 14) continue;
      if (move < 14) { Range r = implied(e, s1, t); if (r.empty()) continue; v1 = max(r.lo, min(r.hi, old1));
        int g = of[k1][rnd() % of[k1].size()];                    // half the time, keep another equation of this cell balanced too
        if (g != q && move < 9) { const Eq& e2 = eqs[g]; int s2 = rnd() % e2.cell.size(); k2 = e2.cell[s2]; if (k2 == k1) { k2 = -1; continue; }
          t[k1] = v1; Range z = implied(e2, s2, t); t[k1] = old1; if (z.empty()) continue; old2 = t[k2]; v2 = max(z.lo, min(z.hi, old2)); } }                              // mend this equation
      else {                                                                                                                              // change one cell, let another absorb it
        const Var& w = x[k1]; int c = w.byCost.size() + 1, u = rnd() % c; v1 = u ? w.byCost[u - 1].v : t0[k1]; if (move >= 17) { int s2 = rnd() % e.cell.size(); if (s2 == s1) continue;
        t[k1] = v1; Range r = implied(e, s2, t); t[k1] = old1; if (r.empty()) continue; k2 = e.cell[s2]; if (k2 == k1) { k2 = -1; continue; } old2 = t[k2]; v2 = max(r.lo, min(r.hi, old2)); } }
      if (v1 == old1 && (k2 < 0 || v2 == old2)) continue;
      ll d = price(k1, v1) - price(k1, old1) + (k2 >= 0 ? price(k2, v2) - price(k2, old2) : 0); t[k1] = v1; if (k2 >= 0) t[k2] = v2; int now = broken; vector<int> flip;
      for (int pass = 0; pass < 2; pass++) { int k = pass ? k2 : k1; if (k < 0) continue; for (int g : of[k]) { bool b = !holds(eqs[g], t); if (b != (bool)bad[g]) { bad[g] = b; now += b ? 1 : -1; flip.push_back(g); } } }
      d += lambda * (now - broken); ll luck = (ll)llround(-log(((rnd() >> 11) + 1) / 9007199254740993.0) * 1024);
      if (d <= 0 || d < heat / 1024 * luck) { cost += d; broken = now; ll total = cost; if (!broken && total < best) { best = total; found = true; bestNode = Node{t, vector<char>(n, 1), total}; for (int k = 0; k < n; k++) if (x[k].free || (t[k] != x[k].base && price(k, t[k]) == x[k].wild)) bestNode.st[k] = 2; } }
      else { t[k1] = old1; if (k2 >= 0) t[k2] = old2; for (int g : flip) bad[g] = !bad[g]; }
    }
  }
  // Exact search under a cost limit that rises step by step, so a poor first guess cannot send it wandering.
  // Returns the limit below which it is PROVEN that nothing exists (= best, if the search finished).
  ll climb(const Node& root, ll from, ll step, ll ceiling) {
    ll done = from, top = min(best, ceiling);
    while (done < top) {
      ll limit = min(top, done + step), was = best; Node keepNode = bestNode; bool had = found;
      best = limit; found = false; dfs(root);
      if (found) { if (!cut) return best; return done; }
      best = was; bestNode = keepNode; found = had; if (cut) return done;
      done = limit; step += step / 2;
    }
    return done;
  }
  void dfs(Node a) {
    if (cut || ++steps > maxSteps) { cut = true; return; }
    vector<Clash> c; ll ex; if (!view(a, c, ex)) return;
    if (c.empty()) {
      keep(a, a.cost + ex); if (!ex || tied.none()) return;
      ll m = INF; for (int k = 0; k < n; k++) if (tied[k]) m = min(m, x[k].least);   // changing a neighbour may be cheaper than paying ex
      c.push_back({tied, m, -1, m});
    }
    if (a.cost + packed(c, 0, Set()) >= best) return;
    vector<int> order; vector<Child> kids; children(a, c, best, order, kids); ll rest = packed(c, 1, c[0].who);
    for (auto& k : kids) { if (a.cost + k.price + rest >= best) break; dfs(make(a, order, k)); if (cut) return; }
  }
};

Var plain(const Cell& c, ll lambda, int skipIndex = -1) {
  Var v; v.free = c.byCost.empty() || (skipIndex == 0 && c.byCost.size() == 1); ll zero;
  if (v.free) { v.base = -1; v.wild = v.least = 0; return v; }
  size_t b = skipIndex == 0 ? 1 : 0; v.base = c.byCost[b].v; zero = c.byCost[b].c; v.wild = min(lambda, c.junk - zero);
  for (size_t i = b + 1; i < c.byCost.size(); i++) if ((int)i != skipIndex && c.byCost[i].c - zero < v.wild) v.byCost.push_back({c.byCost[i].v, c.byCost[i].c - zero});
  v.byValue = v.byCost; sort(v.byValue.begin(), v.byValue.end(), [](const Cand& a, const Cand& b) { return a.v < b.v; });
  v.least = v.byCost.empty() ? v.wild : min(v.wild, v.byCost[0].c); return v;
}

int main() {
  ios::sync_with_stdio(false); int pages; cin >> pages;
  while (pages--) {
    int n, nl, ne; double lam, rho, cp; long steps, marginSteps; cin >> n >> nl >> lam >> rho >> cp >> MAXV >> steps >> marginSteps;
    if (!cin || n > MAXN) { cerr << "bad input or too many cells\n"; return 1; }
    ll lambda = nats(lam), cap = nats(cp); vector<Look> L(nl); auto lg = [&]() { double p; cin >> p; return nats(-log(p)); };
    for (auto& l : L) { for (auto& r : l.mix) for (ll& q : r) q = lg(); l.ok = lg(); l.drop = lg(); l.add = lg(); l.junk = lg(); l.trail1 = lg(); l.trail2 = lg(); }
    vector<Cell> cells(n); for (auto& c : cells) { int q; cin >> q; while (q--) { int k; string s; cin >> k >> s; if (s != "-") c.reads.push_back({k, s}); } candidates(L, c, rho, max(lambda, cap)); }
    cin >> ne; vector<Eq> eqs(ne); vector<vector<int>> of(n);
    for (int q = 0; q < ne; q++) { Eq& e = eqs[q]; int m; cin >> e.kind >> e.tol; if (e.kind == 0) { cin >> e.add >> m; while (m--) { int k; ll a; cin >> k >> a; e.cell.push_back(k); e.coef.push_back(a); } } else { e.cell.resize(3); cin >> e.cell[0] >> e.cell[1] >> e.cell[2] >> e.scale; } for (int k : e.cell) of[k].push_back(q); }

    Solver s(eqs, of, lambda); Node root{vector<ll>(n), vector<char>(n, 0), 0}; ll zero = 0;
    auto start = [&](const Var& v, int k, Node& a) { a.t[k] = max((ll)0, v.base); a.st[k] = v.free ? 2 : 0; };
    for (int k = 0; k < n; k++) { s.x.push_back(plain(cells[k], lambda)); start(s.x[k], k, root); zero += cells[k].byCost.empty() ? cells[k].junk : cells[k].byCost[0].c; }
    vector<Clash> c0; ll e0; Node r0 = root; ll low = s.view(r0, c0, e0) ? s.packed(c0, 0, Set()) : 0;
    s.hasty = true; s.maxSteps = steps / 4; s.climb(r0, low, UNIT, INF / 2); s.hasty = s.cut = false; s.steps = 0;
    s.maxSteps = steps / 10; if (s.climb(root, low, UNIT, INF) < s.best) {
      ll top = s.best; Node topNode = s.bestNode; bool any = s.found;       // several separate starts: one start can get stuck
      for (int r = 1; r <= 6; r++) {
        s.best = INF; s.found = false; s.wander(200000, 88172645463325252ULL * r); if (!s.found) continue;
        s.polish(root, 150, max(50L, steps / 133), 88172645463325252ULL + r); if (s.best < top) { top = s.best; topNode = s.bestNode; any = true; } }
      s.best = top; s.bestNode = topNode; s.found = any; if (any) s.polish(root, 150, max(200L, steps / 33), 362436069ULL); }
    s.cut = false; s.steps = 0;
    if (!s.found) s.beam(root, 40);
    if (!s.found) s.beam(root, 40, true);
    s.maxSteps = steps; ll proven = s.climb(root, low, UNIT, INF); long used = s.steps; bool sure = proven >= s.best && !s.gaveUp;
    if (!s.found) { cout << "none" << (s.gaveUp ? " gave-up" : "") << (s.cut ? " cut" : "") << "\n"; continue; }
    // What is printed, given what should be there: a wild cell is a paper mistake unless "misread beyond recognition" is cheaper.
    auto printedIn = [&](const Solver& z, int k, ll v) -> ll {
      const Cell& c = cells[k]; if (z.x[k].free || !z.isWild(k, v)) return z.x[k].free && k == z.banned && v == z.bannedValue ? (v ? v - 1 : 1) : v;
      ll zero = 0; for (auto& q : c.byCost) if (q.v == z.x[k].base) zero = q.c;
      return c.junk - zero > lambda || (k == z.banned && v == z.bannedValue) ? z.x[k].base : v; };
    vector<ll> p(n), t = s.bestNode.t; for (int k = 0; k < n; k++) p[k] = printedIn(s, k, t[k]);
    // The runner-up behind a margin, as a list of cells that differ, so that a checker can price it independently.
    ostringstream alt; auto runnerUp = [&](const Solver& z, int k, bool sameTrue) {
      if (!z.found) { alt << " -1"; return; } vector<ll> q(n); int m = 0;
      for (int i = 0; i < n; i++) { q[i] = i == k && sameTrue ? z.bestNode.t[i] : printedIn(z, i, z.bestNode.t[i]); m += q[i] != p[i] || z.bestNode.t[i] != t[i]; }
      alt << ' ' << m; for (int i = 0; i < n; i++) if (q[i] != p[i] || z.bestNode.t[i] != t[i]) alt << ' ' << i << ' ' << q[i] << ' ' << z.bestNode.t[i]; };
    ostringstream mg; int unproven = 0;
    for (int k = 0; k < n; k++) {
      if (!marginSteps || p[k] < 0) { mg << " 0"; alt << " -1"; continue; }
      if (!sure) { mg << " 0"; alt << " -1"; unproven++; continue; }           // the answer itself is not proven best, so no number on the page is called safe
      const Cell& c = cells[k]; int at = -1; for (size_t i = 0; i < c.byCost.size(); i++) if (c.byCost[i].v == p[k]) at = i;
      Solver m(eqs, of, lambda); m.x = s.x; m.x[k] = plain(c, lambda, at); m.banned = k; m.bannedValue = p[k]; m.maxSteps = marginSteps; Node r = root; start(m.x[k], k, r);
      ll first = c.byCost.empty() ? c.junk : c.byCost[0].c, now = m.x[k].free ? c.junk : c.byCost[at == 0 ? 1 : 0].c;
      r.cost = now - first; m.bannedExtra = max((ll)0, lambda - m.x[k].wild); ll sureTo = m.climb(r, min(proven, s.best), UNIT, s.best + cap);
      unproven += sureTo < min(m.best, s.best + cap) || m.gaveUp; used += m.steps; ll d = m.gaveUp ? 0 : max((ll)0, min(cap, sureTo - s.best));   // never claims more safety than was proven
      mg << ' ' << d / 1e6; runnerUp(m, k, false);
    }
    const ll fcap = min(cap, 4 * UNIT);                        // counting stops at 4: far above any cutoff we use, and quick to compute
    // Flag margin: how much worse is the best story in which THIS cell is not a paper mistake? Low means another cell may be to blame.
    for (int k = 0; k < n; k++) {
      if (!marginSteps || !sure || p[k] == t[k]) { mg << " 0"; alt << " -1"; continue; }
      Cell c = cells[k]; c.byCost.clear(); candidates(L, c, rho, lambda + fcap); Solver m(eqs, of, lambda); m.x = s.x; m.x[k] = plain(c, lambda + fcap); m.maxSteps = marginSteps; m.best = s.best + fcap;
      Node r = root; start(m.x[k], k, r); ll sureTo = m.climb(r, min(proven, s.best), UNIT, s.best + fcap); used += m.steps;
      unproven += sureTo < min(m.best, s.best + fcap) || m.gaveUp; ll d = m.gaveUp ? 0 : max((ll)0, min(fcap, sureTo - s.best)); mg << ' ' << d / 1e6; runnerUp(m, k, true);
    }
    cout << (zero + s.best) / 1e6 << ' ' << sure << ' ' << unproven << ' ' << used;
    for (ll v : p) cout << ' ' << v; for (ll v : t) cout << ' ' << v; cout << mg.str() << alt.str() << "\n";
  }
}
