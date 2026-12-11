#!/usr/bin/env python3
"""查論文（階段 5 檢索）：依標籤詞彙、研究問題編號、方塊或關鍵字，從論文庫找最相關的幾篇。

用法：
  python papers/tools/find_paper.py search scalability latency-overhead
  python papers/tools/find_paper.py search SYS-P01
  python papers/tools/find_paper.py search 擴展性 記憶體 -n 5
  python papers/tools/find_paper.py search --text "$(段落)" -n 3
  python papers/tools/find_paper.py show A01
  python papers/tools/find_paper.py vocab
  python papers/tools/find_paper.py neighbors A01 --depth 2 [--no-cites]
  python papers/tools/find_paper.py path A01 A05 [--no-cites]
"""
import argparse, collections, csv, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402

ROOT = str(cfg.ROOT)
TRI = os.path.join(ROOT, 'papers', 'triage', 'triage.tsv')
TAG = os.path.join(ROOT, 'papers', 'triage', 'core_tags.tsv')
ALIAS = cfg.alias_map()
W_PROB, W_SYM, W_BLK, W_KW = 6, 3, 1, 1
PID = re.compile(r'^[A-Z]{2,6}-P?\d+$')


def load():
    tri = {r['id']: r for r in csv.DictReader(open(TRI, encoding='utf-8'), delimiter='\t')}
    tag = {r['id']: r for r in csv.DictReader(open(TAG, encoding='utf-8'), delimiter='\t')}
    vocab = cfg.vocab_set() | {s for r in tag.values() for s in r.get('symptoms', '').split(';') if s and s != '-'}
    papers = []
    for pid, r in tri.items():
        if r['tier'] == 'noise':
            continue
        t = tag.get(pid, {})
        papers.append({
            'id': pid, 'year': r['year'], 'title': r['title_short'], 'tier': r['tier'],
            'blocks': [b for b in r['blocks'].split(';') if b and b != 'none'],
            'path': r['path'], 'reason': r['reason'],
            'symptoms': [s for s in t.get('symptoms', '').split(';') if s and s not in ('-', 'none')],
            'problems': [s for s in t.get('problems', '').split(';') if s and s != '-'],
            'key_numbers': [k.strip() for k in t.get('key_numbers', '').split('»;') if k.strip() and k.strip() != '?'],
            'relations': t.get('relations', ''),
            'core_a': int(t['core_a']) if t.get('core_a', '').isdigit() else 0,
            'core_a_reason': t.get('core_a_reason', ''), 'evidence': t.get('evidence', ''),
        })
    return papers, vocab


def problem_titles():
    d = {}
    dp = cfg.problems_path()
    if dp.exists():
        for ln in dp.read_text(encoding='utf-8').splitlines():
            m = re.match(r'^###\s+([A-Z]{2,6}-P?\d+)\s*(.*)', ln)
            if m:
                d[m.group(1)] = m.group(2).strip()
    return d


def classify(terms, vocab):
    probs, syms, kws = [], [], []
    for t in terms:
        tl = t.lower()
        if PID.match(t.upper()):
            probs.append(t.upper())
        elif tl in vocab:
            syms.append(tl)
        else:
            ks = [k for k in ALIAS if k in tl or (len(tl) >= 2 and tl in k)]
            ks = [k for k in ks if not any(k != j and k in j for j in ks)]
            syms += [ALIAS[k] for k in ks]
            kws.append(tl)
    return probs, sorted(set(syms)), kws


def terms_from_text(text, vocab):
    tl = text.lower()
    out = sorted(set(re.findall(r'\b[A-Z]{2,6}-P?\d+\b', text)))
    out += [w for w in sorted(vocab) if w != 'none' and w in tl]
    ks = [k for k in ALIAS if k in tl]
    ks = [k for k in ks if not any(k != j and k in j for j in ks)]
    out += sorted({ALIAS[k] for k in ks} - set(out))
    return out


def search(papers, vocab, terms, block=None, n=5, exclude=()):
    probs, syms, kws = classify(terms, vocab)
    out = []
    for p in papers:
        if (block and block not in p['blocks']) or p['id'] in exclude:
            continue
        hit, s = [], 0
        for x in probs:
            if x in p['problems']:
                s += W_PROB
                hit.append(x)
        for x in syms:
            if x in p['symptoms']:
                s += W_SYM
                hit.append(x)
        text = ' '.join([p['title'], p['reason'], p['core_a_reason'], ' '.join(p['key_numbers'])]).lower()
        kwhit = [k for k in kws if k in text]
        s += W_KW * len(kwhit)
        hit += [f'"{k}"' for k in kwhit]
        for b in terms:
            if b.lower() in p['blocks']:
                s += W_BLK
                hit.append(f'block:{b.lower()}')
        if block and not terms:
            s, hit = 1, [f'block:{block}']
        if s == 0:
            continue
        if p['tier'] == 'background':
            if not kwhit and not (block and not terms):
                continue
            s *= 0.5
        else:
            s *= 1 + p['core_a']
        best = next((k for k in p['key_numbers'] if any(w in k.lower() for w in kws)), p['key_numbers'][0] if p['key_numbers'] else '')
        out.append(dict(p, score=round(s, 1), hit=hit, best_number=best))
    out.sort(key=lambda r: (-r['score'], -r['core_a'], -len(r['problems']), -int(r['year'] or 0), r['id']))
    return {'query': {'problems': probs, 'symptoms': syms, 'keywords': kws, 'block': block}, 'results': out[:n], 'total': len(out)}


_G = None


def graph():
    global _G
    if _G is None:
        from paper_graph import Graph
        _G = Graph.load(cites=True)
    return _G


def label(t, dr, lang=None):
    from paper_graph import label as _l
    return _l(t, dr, lang)


def links(g, pid, k=6):
    return [dict(id=v, type=t, dir=dr, label=label(t, dr)) for v, t, dr, src in g.edges(pid)[:k]]


def links_line(g, pid, k=6):
    lang = cfg.get_lang()
    by = collections.OrderedDict()
    for x in links(g, pid, k):
        by.setdefault(x['label'], []).append(x['id'])
    if lang == 'en':
        return '; '.join(f"{l} {', '.join(v)}" for l, v in by.items())
    return '；'.join(f"{l} {'、'.join(v)}" for l, v in by.items())


def short_num(k, w=110):
    k = re.sub(r'\s*«.*', '', k)
    return k if len(k) <= w else k[:w] + '…'


_FT_TOK = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]')


def _ft_tokens(text):
    return _FT_TOK.findall(text.lower())


def fulltext_search(papers, terms, n=5):
    """全文備援檢索：在各篇易讀版 .md 正文以純 Python BM25 排序，回傳分數、命中次數、頁碼與片段。"""
    kws = [t.lower() for t in terms if len(t) >= 2]
    q_toks = list(dict.fromkeys(tok for t in terms for tok in _ft_tokens(t)))
    if not kws and not q_toks:
        return []
    docs = []
    for p in papers:
        folder = os.path.join(ROOT, p['path'])
        if not os.path.isdir(folder):
            continue
        mds = sorted(f for f in os.listdir(folder) if f.endswith('.md') and f != 'summary.md')
        if not mds:
            continue
        fp = os.path.join(folder, mds[0])
        text = open(fp, encoding='utf-8', errors='ignore').read()
        tokens = _ft_tokens(text)
        tf = collections.Counter(tokens)
        page, cnt, snippets = 0, 0, []
        for lno, ln in enumerate(text.splitlines(), 1):
            m = re.match(r'===\s*p\.(\d+)\s*===', ln)
            if m:
                page = int(m.group(1))
                continue
            low = ln.lower()
            matched = sum(low.count(k) for k in kws)
            if not matched and q_toks:
                ln_toks = set(_ft_tokens(low))
                matched = sum(1 for qt in q_toks if qt in ln_toks)
            if matched:
                cnt += matched
                if len(snippets) < 2:
                    snippets.append((page, lno, ln.strip()[:120]))
        docs.append((p, tf, len(tokens), cnt, snippets))
    if not docs:
        return []
    total_docs = len(docs)
    avgdl = sum(d[2] for d in docs) / max(total_docs, 1)
    k1, b = 1.5, 0.75
    idfs = {}
    for qt in q_toks:
        df = sum(1 for _, tf, _, _, _ in docs if tf.get(qt, 0) > 0)
        idfs[qt] = math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0)
    hits = []
    for p, tf, dl, cnt, snippets in docs:
        bm25 = 0.0
        for qt, idf in idfs.items():
            f = tf.get(qt, 0)
            if f > 0:
                bm25 += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * (dl / max(avgdl, 1.0))))
        if bm25 == 0.0 and cnt > 0:
            bm25 = 0.1 * cnt
        if bm25 > 0.0 or cnt > 0:
            hits.append(dict(p, bm25_score=round(bm25, 3), ft_hits=cnt, snippets=snippets))
    hits.sort(key=lambda r: (-r['bm25_score'], -r['ft_hits'], -r['core_a'], -int(r['year'] or 0), r['id']))
    return hits[:n]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lang', choices=['en', 'zh-TW'], default=None, help='Output language (en / zh-TW)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search')
    s.add_argument('terms', nargs='*')
    s.add_argument('-n', type=int, default=5)
    s.add_argument('--block', help='Filter by block (triage blocks column)')
    s.add_argument('--text', help='Free text: extract problem IDs/vocab and exclude cited IDs')
    s.add_argument('--fulltext', action='store_true', help='Full-text keyword search across paper Markdown')
    s.add_argument('--json', action='store_true')
    s.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    h = sub.add_parser('show')
    h.add_argument('id')
    h.add_argument('--json', action='store_true')
    h.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    v = sub.add_parser('vocab')
    v.add_argument('--json', action='store_true')
    v.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    nb = sub.add_parser('neighbors')
    nb.add_argument('id')
    nb.add_argument('--depth', type=int, default=1)
    nb.add_argument('--no-cites', action='store_true')
    nb.add_argument('--json', action='store_true')
    nb.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    pa = sub.add_parser('path')
    pa.add_argument('a')
    pa.add_argument('b')
    pa.add_argument('--no-cites', action='store_true')
    pa.add_argument('--json', action='store_true')
    pa.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    a = ap.parse_args()
    en = cfg.get_lang(a.lang) == 'en'
    papers, vocab = load()
    title = {p['id']: p['title'] for p in papers}

    if a.cmd in ('neighbors', 'path'):
        g = graph()
        cites = not a.no_cites
        ids = [a.id] if a.cmd == 'neighbors' else [a.a, a.b]
        for i in ids:
            if i not in g.year and i not in g.adj and i not in title:
                sys.exit(f'Paper not found: {i}' if en else f'找不到 {i}')
        if a.cmd == 'neighbors':
            rows = g.neighbors(a.id, depth=a.depth, cites=cites)
            if a.json:
                print(json.dumps([dict(depth=d, id=v, type=t, dir=dr, label=label(t, dr), src=src, via=via, title=title.get(v, ''))
                                  for d, v, t, dr, src, via in rows], ensure_ascii=False, indent=1))
                return
            if en:
                print(f"{a.id} ({title.get(a.id, '')[:60]}) graph depth {a.depth}: {len(rows)} paper(s)")
            else:
                print(f"{a.id}（{title.get(a.id, '')[:60]}）關係網 {a.depth} 跳：{len(rows)} 篇")
            for d, v, t, dr, src, via in rows:
                via_txt = (f'(via {via}) ' if via else '') if en else (f'（經 {via}）' if via else '')
                pre = '  ' * d + via_txt
                lbl = label(t, dr, 'en' if en else 'zh-TW')
                yr = g.year.get(v, '')
                yr_txt = f' ({yr}) ' if en else f'（{yr}）'
                print(f"{pre}{lbl} {v}{yr_txt}{title.get(v, '')[:60]}" + (f" [{src[:60]}]" if src else ''))
            return
        r = g.path(a.a, a.b, cites=cites)
        if a.json:
            print(json.dumps(None if r is None else [dict(id=v, type=t, dir=dr, label=label(t, dr) if t else '', src=src, title=title.get(v, ''))
                                                     for v, t, dr, src in r], ensure_ascii=False, indent=1))
            return
        if r is None:
            print(f'No path between {a.a} and {a.b}' if en else f'{a.a} 與 {a.b} 之間沒有路徑')
            return
        print(f'{a.a} -> {a.b}: {len(r) - 1} step(s)' if en else f'{a.a} → {a.b}：{len(r) - 1} 步')
        for v, t, dr, src in r:
            lbl = '' if t is None else label(t, dr, 'en' if en else 'zh-TW') + ' '
            yr = g.year.get(v, '')
            yr_txt = f' ({yr}) ' if en else f'（{yr}）'
            print(f"  {lbl}{v}{yr_txt}{title.get(v, '')[:60]}" + (f" [{src[:60]}]" if src else ''))
        return

    if a.cmd == 'vocab':
        c = collections.Counter(x for p in papers for x in p['symptoms'])
        rows = sorted(((w, c.get(w, 0)) for w in vocab if w != 'none'), key=lambda x: -x[1])
        if a.json:
            print(json.dumps(dict(rows), ensure_ascii=False))
            return
        for w, k in rows:
            print(f'{k:4d}  {w}')
        return

    if a.cmd == 'show':
        p = next((p for p in papers if p['id'].lower() == a.id.lower()), None) or next((p for p in papers if p['id'].lower().startswith(a.id.lower())), None)
        if not p:
            sys.exit(f'Paper not found: {a.id}' if en else f'找不到 {a.id}')
        if a.json:
            print(json.dumps(p, ensure_ascii=False, indent=1))
            return
        pt = problem_titles()
        if en:
            print(f"{p['id']} ({p['year']}, {p['tier']}, core_a={p['core_a']}) {p['title']}")
            print(f"  Path: {p['path']}")
            print(f"  Blocks: {';'.join(p['blocks']) or '-'}  Vocab: {';'.join(p['symptoms']) or '-'}")
            for x in p['problems']:
                print(f"  Problem {x}: {pt.get(x, '')[:80]}")
            print(f"  Reason: {p['core_a_reason'] or p['reason']}")
            for k in p['key_numbers']:
                print(f"  Metric: {short_num(k, 200)}")
            if p['relations'] and p['relations'] != '-':
                print(f"  Relations: {p['relations']}")
            ln = links_line(graph(), p['id'])
            if ln:
                print(f"  Evolution: {ln} (multi-hop: plk neighbors {p['id']} --depth 2)")
        else:
            print(f"{p['id']}（{p['year']}，{p['tier']}，核心度 {p['core_a']}）{p['title']}")
            print(f"  路徑：{p['path']}")
            print(f"  子題：{';'.join(p['blocks']) or '-'}　詞彙：{';'.join(p['symptoms']) or '-'}")
            for x in p['problems']:
                print(f"  問題 {x}：{pt.get(x, '')[:80]}")
            print(f"  理由：{p['core_a_reason'] or p['reason']}")
            for k in p['key_numbers']:
                print(f"  數字：{short_num(k, 200)}")
            if p['relations'] and p['relations'] != '-':
                print(f"  關係：{p['relations']}")
            ln = links_line(graph(), p['id'])
            if ln:
                print(f"  演進：{ln}（多跳：find_paper.py neighbors {p['id']} --depth 2）")
        return

    if a.fulltext:
        ft = fulltext_search(papers, a.terms, a.n)
        if a.json:
            print(json.dumps(ft, ensure_ascii=False, indent=1))
            return
        if en:
            print(f"Fulltext search: {' '.join(a.terms)} -> {len(ft)} hit(s)")
        else:
            print(f"全文檢索：{' '.join(a.terms)} → {len(ft)} 篇命中")
        for i, p in enumerate(ft, 1):
            sc = p.get('bm25_score', 0)
            if en:
                print(f"{i}. [BM25 {sc:.2f} · {p['ft_hits']} hit(s)] {p['id']} ({p['year']}) {p['title'][:70]}")
            else:
                print(f"{i}. [BM25 {sc:.2f} · 命中 {p['ft_hits']} 次] {p['id']}（{p['year']}）{p['title'][:70]}")
            for pg, lno, snip in p['snippets']:
                print(f"   p.{pg} L{lno}: {snip}")
        return

    exclude = ()
    if a.text:
        a.terms = a.terms + terms_from_text(a.text, vocab)
        toks = {t for t in re.findall(r'[A-Za-z][\w-]*\d\w*', a.text) if len(t) >= 3}
        exclude = {p['id'] for p in papers if any(p['id'] == t or p['id'].startswith(t + '_') for t in toks)}
    if not a.terms and not a.block:
        if a.json:
            print(json.dumps({'query': {}, 'results': [], 'total': 0}))
            return
        sys.exit('Provide at least one search term or --block' if en else 'search 要給至少一個詞或 --block')
    r = search(papers, vocab, a.terms, a.block, a.n, exclude)
    g = graph()
    for p in r['results']:
        p['links'] = links(g, p['id'])
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    q = r['query']
    if en:
        print(f"Query: problems={q['problems'] or '-'} | vocab={q['symptoms'] or '-'} | keywords={q['keywords'] or '-'}"
              + (f" | block={q['block']}" if q['block'] else '') + f" -> {r['total']} hit(s), top {len(r['results'])}")
        for i, p in enumerate(r['results'], 1):
            print(f"{i}. [{p['score']:g}] {p['id']} ({p['year']}, core_a={p['core_a']}) {p['title'][:70]}")
            print(f"   Matched: {', '.join(p['hit'])}; {(p['core_a_reason'] or p['reason'])[:60]}")
            if p['best_number']:
                print(f"   Metric: {short_num(p['best_number'])}")
            ln = links_line(g, p['id'])
            if ln:
                print(f"   Evolution: {ln}")
    else:
        print(f"查詢：問題 {q['problems'] or '-'}｜詞彙 {q['symptoms'] or '-'}｜關鍵字 {q['keywords'] or '-'}"
              + (f"｜子題 {q['block']}" if q['block'] else '') + f"　→ {r['total']} 篇命中，列前 {len(r['results'])}")
        for i, p in enumerate(r['results'], 1):
            print(f"{i}. [{p['score']:g}] {p['id']}（{p['year']}，核心度 {p['core_a']}）{p['title'][:70]}")
            print(f"   命中 {', '.join(p['hit'])}；{(p['core_a_reason'] or p['reason'])[:60]}")
            if p['best_number']:
                print(f"   數字：{short_num(p['best_number'])}")
            ln = links_line(g, p['id'])
            if ln:
                print(f"   演進：{ln}")


if __name__ == '__main__':
    main()
