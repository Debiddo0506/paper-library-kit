#!/usr/bin/env python3
"""庫內互相引用查核（論文關係網）：四個獨立來源比對，只把對不起來的交給人／AI 複核。

來源（每一對 A→B＝A 引用 B）：
  H 人工 relations（core_tags.tsv；builds_on／improves／tradeoff）
  T 全文標題比對（嚴格＋寬鬆）
  O OpenAlex 參考文獻清單
  Y 作者＋年份（輔助證據）
用法：
  python papers/tools/cite_audit.py                 # 寫 cite_audit.tsv / cite_audit.md / cite_review.tsv
  python papers/tools/cite_audit.py --offline       # 只用快取（不打 API）
  python papers/tools/cite_audit.py --merge <回覆.md>  # 把人核回覆併入 triage/cite_verified.tsv
"""
import argparse, csv, os, random, re, sys, urllib.parse
from collections import Counter
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cite_chain as cc  # noqa: E402
import evo_graph as eg  # noqa: E402

ROOT = eg.ROOT
OUT_TSV = os.path.join(ROOT, 'papers', 'triage', 'cite_audit.tsv')
OUT_MD = os.path.join(ROOT, 'papers', 'triage', 'cite_audit.md')
OUT_REVIEW = os.path.join(ROOT, 'papers', 'triage', 'cite_review.tsv')
OUT_VERIFIED = os.path.join(ROOT, 'papers', 'triage', 'cite_verified.tsv')
VCOLS = ['s', 't', 'class', 'answer', 'ref_no', 'note', 'source', 'check']
BAD_AUTHOR = {'', 'authors', 'author', 'unknown', 'anonymous'}
STOP = {'a', 'an', 'the', 'of', 'for', 'and', 'with', 'in', 'on', 'to', 'by', 'using', 'based', 'via', 'from', 'at'}
LIG = str.maketrans({'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl', 'µ': 'u', 'μ': 'u'})
QUOTE = re.compile(r'[“"”]([^“"”]{15,300})[“"”]')


def merge(resp):
    t = open(resp, encoding='utf-8').read()
    ans = {r[0]: r[1:] for r in re.findall(r'^(\d+)\t(是|否|不確定)\t([^\t]*)\t(.*)$', t, re.M)}
    rows = list(csv.DictReader(open(OUT_REVIEW, encoding='utf-8'), delimiter='\t'))
    old = {}
    if os.path.exists(OUT_VERIFIED):
        old = {(r['s'], r['t']): r for r in csv.DictReader(open(OUT_VERIFIED, encoding='utf-8'), delimiter='\t')}
    miss = [r['n'] for r in rows if r['n'] not in ans and (r['A_id'], r['B_id']) not in old]
    if miss:
        sys.exit(f'回覆缺 {len(miss)} 列（n={",".join(miss[:10])}…）')
    for r in rows:
        if r['n'] not in ans:
            continue
        a, no, note = ans[r['n']]
        k = (r['A_id'], r['B_id'])
        old[k] = {
            's': k[0], 't': k[1], 'class': r['class'], 'answer': a,
            'ref_no': no if no != '-' else '', 'note': note.strip(),
            'source': os.path.basename(resp), 'check': '',
        }
    with open(OUT_VERIFIED, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, VCOLS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        for k in sorted(old):
            w.writerow(old[k])
    c = Counter((r['class'], r['answer']) for r in old.values())
    print(f'寫出 {os.path.relpath(OUT_VERIFIED, ROOT)}：{len(old)} 對')
    for k in sorted(c):
        print(f'  {k[0]:8s} {k[1]}：{c[k]}')


def clean(t):
    t = t.translate(LIG)
    t = re.sub(r'<[^>]{1,20}>', '', t)
    t = re.sub(r'[_*`]', '', t)
    return re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', t)


def ns(t):
    return re.sub(r'[^a-z0-9]', '', t.lower())


def content_words(t):
    return {x for x in eg._norm(clean(t)).split() if x not in STOP and len(x) > 2}


def fuzzy_entry(ents, b, need=0.8):
    bt = ns(clean(b['title']))
    w = content_words(b['title'])
    best = (0.0, None)
    for e in ents:
        if len(e) > 900:
            continue
        ce = clean(e)
        q = QUOTE.search(ce)
        if q:
            qt = ns(q.group(1))
            if not bt or abs(len(qt) - len(bt)) > 0.3 * len(bt):
                continue
            r = SequenceMatcher(None, qt, bt, autojunk=False).ratio()
            if r >= 0.85 and r > best[0]:
                best = (r, e)
        elif len(w) >= 6:
            r = len(w & set(eg._norm(ce).split())) / len(w)
            if r >= need and r > best[0]:
                best = (r, e)
    return (best[1], best[0]) if best[1] else (None, best[0])


def overlap(e, b):
    w = content_words(b['title'])
    return len(w & set(eg._norm(clean(e)).split())) / len(w) if w else 0


def ref_entries(t):
    parts = re.split(r'(?=\[\d{1,3}\]\s)|(?=\n\s*-?\s*\d{1,3}\.\s)', t)
    return [p for p in parts if p.strip()] or [t]


def ref_no(entry):
    m = re.match(r'\s*\[(\d{1,3})\]|\s*-?\s*(\d{1,3})\.\s', entry)
    return ('ref' + (m.group(1) or m.group(2))) if m else ''


def author_year_hit(entries, b):
    a = (b['author'] or '').strip()
    if a.lower() in BAD_AUTHOR or len(a) < 3 or not b['year']:
        return None
    pa = re.compile(r'\b' + re.escape(a) + r'\b', re.I)
    y = str(b['year'])
    for e in entries:
        if len(e) < 600 and pa.search(e) and y in e:
            return e
    return None


def best_line(entries, b):
    w = set(eg._norm(b['title']).split()) - {'a', 'an', 'the', 'of', 'for', 'and', 'with', 'in', 'on', 'to'}
    if not w:
        return ''
    sc = max(((len(w & set(eg._norm(e).split())), e) for e in entries if len(e) < 800), key=lambda x: x[0], default=(0, ''))
    return re.sub(r'\s+', ' ', sc[1]).strip()[:300] if sc[0] >= 2 else ''


def by_title(n, C):
    q = {'search': n['title'], 'per_page': 5, 'select': cc.SEL}
    if n['year']:
        q['filter'] = f'publication_year:{n["year"] - 1}-{n["year"] + 1}'
    res = (C.get(cc.ls.OA + '?' + urllib.parse.urlencode(q)) or {}).get('results', [])
    best = max(((cc.ls.lib_sim(w.get('title') or '', n['title']), w) for w in res), key=lambda t: t[0], default=(0, None))
    return (best[1], f'title {best[0]:.2f}') if best[0] >= 0.8 else (None, f'title best {best[0]:.2f}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/paper_cite_chain.json'))
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--merge', metavar='RESP_MD')
    a = ap.parse_args()
    if a.merge:
        return merge(a.merge)

    nodes, edges = eg.load()
    if not nodes:
        sys.exit('triage.tsv 尚無資料，請先入庫或建卡再跑 cite_audit.py')
    ids = {n['id']: n for n in nodes}
    H = {(e['s'], e['t']): e for e in edges if e['t'] in ids}
    T = {(e['s'], e['t']): e for e in eg.auto_cites(nodes, [])}
    refs = eg.ref_texts(nodes)
    entries = {k: ref_entries(v) for k, v in refs.items()}
    refs_ns = {k: ns(clean(v)) for k, v in refs.items()}

    C = cc.Cache(a.cache)
    if a.offline:
        C.get = lambda u, _d=C.d: _d.get(u)
    oa, how, oarefs, bad_doi = {}, {}, {}, []
    for i, n in enumerate(nodes):
        p = dict(n, _doi=n['doi'].lower())
        try:
            w, h = cc.resolve(p, C)
        except Exception as ex:
            w, h = None, f'error {ex.__class__.__name__}'
        if w and h == 'doi':
            sim = cc.ls.lib_sim(w.get('title') or '', n['title'])
            if sim < 0.8:
                wt = (w.get('title') or '')[:90]
                try:
                    w, h = by_title(n, C)
                except Exception:
                    w, h = None, 'error'
                sug = (w.get('doi') or '').replace('https://doi.org/', '') if w else ''
                bad_doi.append((n['id'], n['doi'], f'{sim:.2f}', wt, sug or '（OpenAlex 找不到）'))
                if not w:
                    h = f'doi 不符 {sim:.2f}'
        how[n['id']] = h
        if w:
            oa[cc.wid(w['id'])] = n['id']
            oarefs[n['id']] = {cc.wid(u) for u in (w.get('referenced_works') or [])}
        if i % 50 == 49:
            C.save()
    C.save()
    O = {(s, oa[r]) for s, rs in oarefs.items() for r in rs if r in oa and oa[r] != s}

    pairs = set(H) | set(T) | O
    F = {}
    for s in ids:
        for t, b in ids.items():
            if s == t or (s, t) in T:
                continue
            if ids[s]['year'] and b['year'] and b['year'] > ids[s]['year'] + 1:
                continue
            ns_title = ns(' '.join(eg._norm(clean(b['title'])).split()[:9]))
            if (s, t) not in pairs and not (len(ns_title) >= 25 and ns_title[:25] in refs_ns[s]):
                continue
            e, r = fuzzy_entry(entries[s], b)
            if e:
                F[(s, t)] = (e, r)
    bestof = {}
    for (s_, t_), (e, r) in F.items():
        k = (s_, e)
        if k not in bestof or r > bestof[k][1]:
            bestof[k] = (t_, r)
    F = {(s_, t_): (e, r) for (s_, t_), (e, r) in F.items() if bestof[(s_, e)][0] == t_}
    skey = {n['id']: re.compile('(?i)' + r'[^a-zA-Z0-9]+'.join(map(re.escape, eg._norm(n['title']).split()[:9])))
            for n in nodes if len(eg._norm(n['title']).split()) >= 5}
    F = {(s_, t_): v for (s_, t_), v in F.items()
         if not any(t2 != t_ and t2 in skey and skey[t2].search(v[0]) for (s2, t2) in T if s2 == s_)}
    pairs |= set(F)

    Y = {}
    for s in ids:
        if not refs[s]:
            continue
        for t, b in ids.items():
            if s == t or (s, t) in T:
                continue
            if ids[s]['year'] and b['year'] and b['year'] > ids[s]['year'] + 1:
                continue
            if (s, t) not in pairs and s in oarefs and oarefs[s]:
                continue
            e = author_year_hit(entries[s], b)
            if e and overlap(e, b) >= 0.5:
                Y[(s, t)] = e
    pairs |= set(Y)

    rows = []
    for s, t in sorted(pairs):
        h, tt, o, y = (s, t) in H, (s, t) in T or (s, t) in F, (s, t) in O, (s, t) in Y
        n = h + tt + o
        cls = 'ok' if n >= 2 else ('o_fill' if o else (('t_only' if oarefs.get(s) else 't_nooa') if tt else ('h_only' if h else 'y_only')))
        fe = F.get((s, t))
        ev = (T[(s, t)]['ev'] if (s, t) in T else '') or (ref_no(fe[0]) if fe else '') or (ref_no(Y[(s, t)]) if y else '')
        src = fe[0] if fe else (Y[(s, t)] if y else None)
        line = re.sub(r'\s+', ' ', src).strip()[:300] if src else (best_line(entries[s], ids[t]) if cls != 'ok' else '')
        tm = 'strict' if (s, t) in T else (f'fuzzy {fe[1]:.2f}' if fe else '')
        rows.append({'s': s, 't': t, 'class': cls, 'H': H[(s, t)]['type'] if h else '', 'T': tm, 'O': int(o), 'Y': int(y),
                     'ev': ev, 's_oa': how[s], 't_oa': how[t], 'b_title': ids[t]['title'][:120], 'line': line})

    cols = ['s', 't', 'class', 'H', 'T', 'O', 'Y', 'ev', 's_oa', 't_oa', 'b_title', 'line']
    with open(OUT_TSV, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter='\t')
        w.writeheader()
        w.writerows(rows)

    cnt = Counter(r['class'] for r in rows)
    res = Counter('doi' if h == 'doi' else ('title' if h.startswith(('title 0.', 'title 1')) else 'none') for h in how.values())
    review = [r for r in rows if r['class'] in ('t_only', 'h_only', 'y_only') or (r['class'] == 'o_fill' and not r['Y'])]
    lines = [
        '# 庫內互相引用查核（自動產生，勿手改）',
        '',
        '> 產生器 `papers/tools/cite_audit.py`；明細 `cite_audit.tsv`。來源：H 人工 relations、T 全文標題、O OpenAlex、Y 作者年份。',
        '',
        f'- 篇數 {len(nodes)}；OpenAlex 解析：DOI {res["doi"]}、標題 {res["title"]}、解析不到 {res["none"]}',
        f'- 配對總數 {len(rows)}：H {len(H)}、T {len(T)}＋{len(F)}、O {len(O)}、Y {len(Y)}',
        '',
        '| 類別 | 對數 | 意思 | 處理 |',
        '|---|---|---|---|',
        f'| ok | {cnt["ok"]} | ≥ 2 個來源同意 | 確認 |',
        f'| o_fill | {cnt["o_fill"]} | 只有 OpenAlex | 有 Y 抽驗；無 Y 人看 |',
        f'| t_only | {cnt["t_only"]} | 只有全文比對，OpenAlex 沒列 | 人看 |',
        f'| t_nooa | {cnt["t_nooa"]} | 只有全文比對，OpenAlex 無資料 | 抽驗 |',
        f'| h_only | {cnt["h_only"]} | 只有人工 | 人看 |',
        f'| y_only | {cnt["y_only"]} | 只有作者＋年份 | 抽驗 |',
        '',
        f'要人看 {len(review)} 對。',
        '',
        f'## meta.yaml 的 DOI 解析到別篇（{len(bad_doi)} 篇）',
        '',
        '| id | meta DOI | 標題相似度 | DOI 實際指向 | 建議 DOI |',
        '|---|---|---|---|---|',
    ] + [f'| {i} | {d} | {r} | {t} | {g} |' for i, d, r, t, g in bad_doi]

    rnd = random.Random(1111)
    def samp(c, k, cond=lambda r: True):
        xs = [r for r in rows if r['class'] == c and cond(r)]
        return rnd.sample(xs, min(k, len(xs)))
    chk = [dict(r, why='review') for r in review] + [dict(r, why='sample') for r in
           samp('ok', 15) + samp('t_nooa', 10) + samp('o_fill', 5, lambda r: r['Y'])]
    with open(OUT_REVIEW, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['n', 'why', 'class', 'A_id', 'A_path', 'B_id', 'B_title', 'B_year', 'B_author', 'H', 'hint_ref', 'hint_line',
                    'answer', 'ref_no', 'note'])
        for i, r in enumerate(chk, 1):
            b = ids[r['t']]
            w.writerow([i, r['why'], r['class'], r['s'], ids[r['s']]['path'], r['t'], b['title'], b['year'], b['author'], r['H'],
                        r['ev'], r['line'], '', '', ''])
    lines += ['', f'給人核：`cite_review.tsv` {len(chk)} 列。']
    open(OUT_MD, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'寫出 {os.path.relpath(OUT_TSV, ROOT)}、{os.path.relpath(OUT_MD, ROOT)}（{len(rows)} 對，待核 {len(chk)} 列）')


if __name__ == '__main__':
    main()
