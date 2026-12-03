#!/usr/bin/env python3
"""論文庫關係網：把 core_tags.tsv 的 relations 與查核過的引用層建成圖，給 find_paper 多跳查詢與演進圖用。"""
import collections, csv, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TR = os.path.join(ROOT, 'papers', 'triage')
REL = re.compile(r'(builds_on|improves|tradeoff):([A-Za-z0-9_\-]+)(?:\[([^\]]*)\])?')
RANK = {'improves': 0, 'builds_on': 1, 'tradeoff': 2, 'cite': 3}
ZH = {
    ('improves', 'out'): '改善', ('improves', 'in'): '被改善於',
    ('builds_on', 'out'): '基於', ('builds_on', 'in'): '被沿用於',
    ('tradeoff', 'out'): '比較', ('tradeoff', 'in'): '被比較於',
    ('cite', 'out'): '引用', ('cite', 'in'): '被引用於',
}
EN = {
    ('improves', 'out'): 'improves', ('improves', 'in'): 'improved by',
    ('builds_on', 'out'): 'builds on', ('builds_on', 'in'): 'built upon by',
    ('tradeoff', 'out'): 'trade-off with', ('tradeoff', 'in'): 'compared by',
    ('cite', 'out'): 'cites', ('cite', 'in'): 'cited by',
}


def _rows(fn):
    p = os.path.join(TR, fn)
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t')) if os.path.exists(p) else []


class Graph:
    def __init__(self):
        self.adj = collections.defaultdict(list)
        self.year = {}

    def add(self, s, t, typ, src):
        if s == t or any(x[0] == t and x[1] == typ and x[2] == 'out' for x in self.adj[s]):
            return
        self.adj[s].append((t, typ, 'out', src))
        self.adj[t].append((s, typ, 'in', src))

    @classmethod
    def load(cls, cites=True):
        g = cls()
        for r in _rows('triage.tsv'):
            g.year[r['id']] = r.get('year', '')
        ids = set(g.year)
        for r in _rows('core_tags.tsv'):
            ids.add(r['id'])
            for typ, t, src in REL.findall(r.get('relations', '')):
                g.add(r['id'], t, typ, src or '')
        if cites:
            ver = {(r['s'], r['t']): r for r in _rows('cite_verified.tsv')}
            no = {k for k, r in ver.items() if str(r.get('answer', '')).strip().lower() in ('否', 'no', 'n', '0', 'false')}
            yes = {k for k, r in ver.items() if k not in no}
            for r in _rows('cite_audit.tsv'):
                k = (r['s'], r['t'])
                if k in no or (r['class'] not in ('ok', 't_nooa') and k not in yes):
                    continue
                if r['s'] in ids and r['t'] in ids and not any(x[0] == r['t'] and x[2] == 'out' for x in g.adj[r['s']]):
                    g.add(r['s'], r['t'], 'cite', r.get('ev', ''))
        return g

    def edges(self, pid, cites=True):
        e = [x for x in self.adj.get(pid, []) if cites or x[1] != 'cite']
        return sorted(e, key=lambda x: (RANK[x[1]], x[2], self.year.get(x[0], '')))

    def neighbors(self, pid, depth=1, cites=True, limit=40):
        seen, out, frontier = {pid}, [], [(pid, None)]
        for d in range(1, depth + 1):
            nxt = []
            for u, via in frontier:
                for v, typ, dr, src in self.edges(u, cites):
                    if v in seen:
                        continue
                    seen.add(v)
                    out.append((d, v, typ, dr, src, u if d > 1 else None))
                    nxt.append((v, u))
            frontier = nxt
            if len(out) >= limit:
                break
        return out[:limit]

    def path(self, a, b, cites=True):
        prev, q = {a: None}, collections.deque([a])
        while q:
            u = q.popleft()
            if u == b:
                break
            for v, typ, dr, src in self.edges(u, cites):
                if v not in prev:
                    prev[v] = (u, typ, dr, src)
                    q.append(v)
        if b not in prev:
            return None
        out, x = [], b
        while prev[x]:
            u, typ, dr, src = prev[x]
            out.append((x, typ, dr, src))
            x = u
        return [(a, None, None, None)] + out[::-1]

    def stats(self):
        n = collections.Counter(x[1] for v in self.adj.values() for x in v if x[2] == 'out')
        iso = [i for i in self.year if not self.adj.get(i)]
        return n, iso


def label(typ, dr, lang=None):
    if lang is None:
        try:
            import lib_config as cfg
            lang = cfg.get_lang()
        except Exception:
            lang = 'zh-TW'
    table = EN if lang == 'en' else ZH
    return table.get((typ, dr), typ)
