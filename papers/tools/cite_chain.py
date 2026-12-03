#!/usr/bin/env python3
"""引用鏈找新論文（階段 1 Survey）：用 OpenAlex 從種子篇往外走一層。

1. 種子＝core_a >= --min-a（預設 3）的論文，或用 --seeds / --blocks / --doi 指定；
2. 每篇種子取：參考文獻（往回）＋被引用前 --fwd 篇（往前，依被引數）；
3. 候選分數＝連到它的種子數（往回＋往前），同分依被引數；庫內已有排除。

用法：
  python papers/tools/cite_chain.py
  python papers/tools/cite_chain.py --seeds A01,A02 --top 50
  python papers/tools/cite_chain.py --doi 10.1109/JSSC.2011.2165235 --top 30
"""
import argparse, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import find_paper as fp  # noqa: E402
import lib_config as cfg  # noqa: E402
import lit_search as ls  # noqa: E402

DOI_IN = re.compile(r'10\.\d{4,9}/[^\s"\'<>]+')
SEL = 'id,doi,title,publication_year,authorships,primary_location,type,cited_by_count,referenced_works_count,referenced_works'


class Cache:
    def __init__(self, path):
        self.path = path
        try:
            self.d = json.load(open(path, encoding='utf-8'))
        except (OSError, ValueError):
            self.d = {}

    def get(self, url):
        if url not in self.d:
            self.d[url] = ls.get(url)
        return self.d[url]

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        json.dump(self.d, open(self.path, 'w', encoding='utf-8'))


def seed_doi(p):
    if not p.get('path'):
        return ''
    m = cfg.ROOT / p['path'] / 'meta.yaml'
    try:
        r = DOI_IN.search(m.read_text(encoding='utf-8'))
    except OSError:
        return ''
    return r.group(0).rstrip('.').lower() if r else ''


def resolve(p, C):
    doi = p.get('_doi') or seed_doi(p)
    if doi:
        w = C.get(f'{ls.OA}/https://doi.org/{urllib.parse.quote(doi)}?select={SEL}')
        if w:
            return w, 'doi'
    try:
        y = int(p['year'])
    except (TypeError, ValueError):
        y = None
    q = {'search': p['title'], 'per_page': 5, 'select': SEL}
    if y:
        q['filter'] = f'publication_year:{y - 1}-{y + 1}'
    res = (C.get(ls.OA + '?' + urllib.parse.urlencode(q)) or {}).get('results', [])
    best = max(((ls.lib_sim(w.get('title') or '', p['title']), w) for w in res), key=lambda t: t[0], default=(0, None))
    return (best[1], f'title {best[0]:.2f}') if best[0] >= 0.8 else (None, f'title best {best[0]:.2f}')


def wid(u):
    return (u or '').rsplit('/', 1)[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--min-a', type=int, default=3)
    ap.add_argument('--seeds', help='逗號分隔的論文 id，覆蓋 --min-a')
    ap.add_argument('--blocks', help='逗號分隔的 triage blocks；種子＝這些方塊、core_a >= --min-a 的 core 篇')
    ap.add_argument('--doi', help='逗號分隔的 DOI，額外當種子（例：還沒進庫的種子篇）')
    ap.add_argument('--fwd', type=int, default=50, help='每篇種子取被引用前幾篇')
    ap.add_argument('--top', type=int, default=60)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/paper_cite_chain.json'))
    a = ap.parse_args()
    C = Cache(a.cache)
    papers, _ = fp.load()
    if a.seeds:
        want = set(a.seeds.split(','))
        seeds = [p for p in papers if p['id'] in want]
    elif a.blocks:
        bl = set(a.blocks.split(','))
        seeds = [p for p in papers if p['core_a'] >= a.min_a and p['tier'] == 'core' and bl & set(p['blocks'])]
    else:
        seeds = [p for p in papers if p['core_a'] >= a.min_a]
    for d in (a.doi.split(',') if a.doi else []):
        seeds.append({'id': d.lower(), 'year': '', 'title': '', 'path': '', '_doi': d.lower()})
    if not seeds:
        sys.exit('沒有種子篇：請在 core_tags.tsv 標記 core_a >= 3 或用 --doi / --seeds 指定')
    lib = ls.library()

    resolved, failed, seed_ids = [], [], set()
    for p in seeds:
        w, how = resolve(p, C)
        if w:
            resolved.append((p, w, how))
            seed_ids.add(wid(w['id']))
        else:
            failed.append((p['id'], how))
    print(f'種子 {len(seeds)}：解析 {len(resolved)}、失敗 {len(failed)}', file=sys.stderr)

    back, fwd = {}, {}
    for p, w, _ in resolved:
        for r in w.get('referenced_works') or []:
            back.setdefault(wid(r), set()).add(p['id'])
        d = C.get(ls.OA + '?' + urllib.parse.urlencode({
            'filter': f"cites:{wid(w['id'])}",
            'sort': 'cited_by_count:desc',
            'per_page': a.fwd,
            'select': 'id',
        })) or {}
        for r in d.get('results', []):
            fwd.setdefault(wid(r['id']), set()).add(p['id'])
    cand = (set(back) | set(fwd)) - seed_ids
    pre = sorted(cand, key=lambda k: -(len(back.get(k, ())) + len(fwd.get(k, ()))))[:a.top * 3]
    meta = {}
    for k in range(0, len(pre), 50):
        d = C.get(ls.OA + '?' + urllib.parse.urlencode({
            'filter': 'ids.openalex:' + '|'.join(pre[k:k + 50]),
            'per_page': 50,
            'select': ls.OA_SEL,
        })) or {}
        for w in d.get('results', []):
            meta[wid(w['id'])] = ls.oa_brief(w)
    C.save()
    rows = []
    for k in pre:
        b = meta.get(k)
        if not b or not b['title']:
            continue
        if ls.in_lib(b['title'], lib):
            continue
        rows.append(dict(b, n_back=len(back.get(k, ())), n_fwd=len(fwd.get(k, ())),
                         seeds=sorted(back.get(k, set()) | fwd.get(k, set()))))
    rows.sort(key=lambda r: (-(r['n_back'] + r['n_fwd']), -(r['cited'] or 0)))
    rows = rows[:a.top]
    if a.json:
        print(json.dumps({'resolved': [(p['id'], wid(w['id']), how) for p, w, how in resolved], 'failed': failed,
                          'candidates': rows}, ensure_ascii=False, indent=1))
        return
    print(f'## 種子解析（{len(resolved)}/{len(seeds)}）\n\n失敗：' + ('、'.join(f'{i}（{h}）' for i, h in failed) or '無') + '\n')
    print(f'## 候選前 {len(rows)}（庫內已有已排除；回＝被幾篇種子引用、前＝引用了幾篇種子）\n')
    print('| # | 回 | 前 | 年 | 第一作者 | 標題 | 刊物 | 被引 | DOI | 連到的種子 |\n|---|---|---|---|---|---|---|---|---|---|')
    for i, r in enumerate(rows, 1):
        print(f"| {i} | {r['n_back']} | {r['n_fwd']} | {r['year']} | {r['first_author']} | {r['title'][:75]} | {r['venue'][:30]} | {r['cited']} | {r['doi'] or r['oa_id']} | {','.join(r['seeds'][:5])} |")


if __name__ == '__main__':
    main()
