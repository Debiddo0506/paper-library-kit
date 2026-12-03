#!/usr/bin/env python3
"""技術演進圖產生器：從論文庫資料自動產生互動網頁 papers/triage/evo_graph.html。

用法：
  python papers/tools/evo_graph.py build
  python papers/tools/evo_graph.py check
"""
import argparse, csv, glob, json, os, re, sys
try:
    import yaml
except ImportError:
    yaml = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402

ROOT = str(cfg.ROOT)
TRI = os.path.join(ROOT, 'papers', 'triage', 'triage.tsv')
TAGS = os.path.join(ROOT, 'papers', 'triage', 'core_tags.tsv')
TPL = os.path.join(HERE, 'evo_graph_template.html')
OUT = os.path.join(ROOT, 'papers', 'triage', 'evo_graph.html')

THEMES = cfg.themes()
FOLDER_THEME = cfg.folder_theme()
YEAR_OK = set()
KN_RE = re.compile(r'\s*(.*?)\s*\[([^\]]*)\]\s*«(.*?)»\s*(?:;|$)', re.S)
REL_RE = re.compile(r'^(builds_on|improves|tradeoff):([^\[]+)(?:\[(.*)\])?$')


def theme_of(blocks, path):
    for b in blocks:
        for key, _, members in THEMES:
            if b in members:
                return key
    folder = path.split('/')[1] if path.count('/') >= 1 else ''
    return FOLDER_THEME.get(folder, THEMES[0][0])


def first_author(authors):
    if not authors:
        return ''
    a = re.split(r',|;| and ', str(authors))[0].strip()
    a = re.sub(r'\s+et al\.?$', '', a)
    return a.split()[-1] if a.split() else a


def load():
    tri = list(csv.DictReader(open(TRI, encoding='utf-8'), delimiter='\t'))
    tags = {r['id']: r for r in csv.DictReader(open(TAGS, encoding='utf-8'), delimiter='\t')}
    nodes, edges = [], []
    for r in tri:
        if r['tier'] == 'noise' or r['dup_of']:
            continue
        meta = {}
        mp = os.path.join(ROOT, r['path'], 'meta.yaml')
        if os.path.exists(mp):
            raw = open(mp, encoding='utf-8').read()
            meta = (yaml.safe_load(raw) if yaml else cfg.parse_simple_kv(raw)) or {}
        blocks = [b for b in r['blocks'].split(';') if b]
        t = tags.get(r['id'], {})
        kn = []
        for m in KN_RE.finditer(t.get('key_numbers', '') or ''):
            if m.group(1):
                kn.append({'v': m.group(1), 'loc': m.group(2), 'q': m.group(3)})
        y = str(r['year'])
        nodes.append({
            'id': r['id'], 'year': int(y) if y.isdigit() else None, 'title': meta.get('title') or r['title_short'],
            'short': r['title_short'], 'author': first_author(meta.get('authors')), 'venue': meta.get('venue') or '',
            'doi': str(meta.get('doi') or '').rstrip('.'), 'tier': r['tier'], 'theme': theme_of(blocks, r['path']), 'blocks': blocks,
            'proc': r['process_v'] if r['process_v'] != '?' else '', 'reason': r['reason'],
            'symptoms': [s for s in (t.get('symptoms') or '').split(';') if s and s != '-'],
            'problems': [s for s in (t.get('problems') or '').split(';') if s and s != '-'],
            'score': int(t['core_a']) if (t.get('core_a') or '').isdigit() else 0,
            'use': t.get('core_a_reason', '') if t.get('core_a_reason', '-') != '-' else '',
            'kn': kn, 'path': r['path'],
        })
        for x in (t.get('relations') or '').split(';'):
            x = x.strip()
            if not x or x == '-' or x.startswith('none['):
                continue
            m = REL_RE.match(x)
            if m:
                edges.append({'s': r['id'], 't': m.group(2).strip(), 'type': m.group(1), 'ev': (m.group(3) or '').strip()})
    return nodes, edges


def _norm(x):
    return re.sub(r'[^a-z0-9]+', ' ', x.lower()).strip()


def ref_texts(nodes):
    refs = {}
    for n in nodes:
        fs = [f for f in glob.glob(os.path.join(ROOT, n['path'], '*.md')) if not f.endswith('summary.md')]
        t = ' '.join(open(f, encoding='utf-8', errors='ignore').read() for f in fs)
        m = [x.start() for x in re.finditer(r'(?i)\breferences\b|\bbibliography\b', t)]
        refs[n['id']] = t[m[-1]:] if m and len(t) - m[-1] > 500 else t
    return refs


def auto_cites(nodes, edges):
    have = {(e['s'], e['t']) for e in edges}
    refs = ref_texts(nodes)
    keys = {}
    for b in nodes:
        w = _norm(b['title']).split()
        if len(w) >= 5:
            keys[b['id']] = r'[^a-zA-Z0-9]+'.join(map(re.escape, w[:9]))
    out = []
    for a in nodes:
        t = refs[a['id']]
        for b in nodes:
            if a is b or b['id'] not in keys or (a['id'], b['id']) in have:
                continue
            if a['year'] and b['year'] and b['year'] > a['year'] + 1:
                continue
            m = re.search('(?i)' + keys[b['id']], t)
            if not m:
                continue
            pre = t[max(0, m.start() - 260):m.start()]
            num = re.findall(r'\[(\d{1,3})\]|(?:^|\n)\s*-?\s*(\d{1,3})\.\s', pre)
            ev = 'ref' + (num[-1][0] or num[-1][1]) if num else '全文'
            out.append({'s': a['id'], 't': b['id'], 'type': 'cites', 'ev': ev})
    return out


AUDIT = os.path.join(ROOT, 'papers', 'triage', 'cite_audit.tsv')
VERIFIED = os.path.join(ROOT, 'papers', 'triage', 'cite_verified.tsv')
AUTO_OK = {'ok', 't_nooa'}


def audited_cites(nodes, edges):
    if not os.path.exists(AUDIT):
        return auto_cites(nodes, edges)
    ids = {n['id'] for n in nodes}
    V = {(r['s'], r['t']): r for r in csv.DictReader(open(VERIFIED, encoding='utf-8'), delimiter='\t')} if os.path.exists(VERIFIED) else {}
    A = {(r['s'], r['t']): r for r in csv.DictReader(open(AUDIT, encoding='utf-8'), delimiter='\t')}

    def ok(k):
        v = V.get(k)
        return (v['answer'] == '是') if v else (k in A and A[k]['class'] in AUTO_OK)

    have = set()
    for e in edges:
        k = (e['s'], e['t'])
        have.add(k)
        e['cited'] = 'y' if ok(k) else ('n' if (V.get(k) or {}).get('answer') == '否' or (k in A and A[k]['class'] == 'h_only') else '')
    out = []
    for k, r in A.items():
        if k in have or not ok(k) or k[0] not in ids or k[1] not in ids:
            continue
        v = V.get(k)
        ev = ('ref' + v['ref_no']) if v and v['ref_no'] else (r['ev'] or '全文')
        out.append({'s': k[0], 't': k[1], 'type': 'cites', 'ev': ev + ('（人核）' if v else '')})
    return out


def check(nodes, edges):
    ids = {n['id']: n for n in nodes}
    bad, inv = [], []
    for e in edges:
        if e['t'] not in ids:
            bad.append(e)
        else:
            ys, yt = ids[e['s']]['year'], ids[e['t']]['year']
            if e['type'] != 'tradeoff' and ys and yt and yt > ys and (e['s'], e['t']) not in YEAR_OK:
                inv.append((e, ys, yt))
    return bad, inv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'check'])
    ap.add_argument('--json')
    a = ap.parse_args()
    nodes, edges = load()
    bad, inv = check(nodes, edges)
    print(f'篇數 {len(nodes)}（core {sum(n["tier"] == "core" for n in nodes)}、background '
          f'{sum(n["tier"] == "background" for n in nodes)}）；關係 {len(edges)} 條')
    for e in bad:
        print(f'  ⚠ 指向庫外或已排除的篇：{e["s"]} → {e["t"]}（{e["type"]}）')
    for e, ys, yt in inv:
        print(f'  ⚠ 年份倒置：{e["s"]}（{ys}）{e["type"]} {e["t"]}（{yt}）')
    if a.cmd == 'check':
        sys.exit(1 if bad or inv else 0)
    good = [e for e in edges if e not in bad]
    cites = audited_cites(nodes, good)
    good += cites
    from find_paper import problem_titles
    pt = problem_titles()
    used = sorted({x for n in nodes for x in n['problems']})
    data = {
        'project': cfg.project_name(),
        'themes': [{'key': k, 'name': n} for k, n, _ in THEMES],
        'nodes': nodes,
        'edges': good,
        'problems': {x: pt.get(x, '') for x in used},
    }
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    if a.json:
        json.dump(data, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tpl = open(TPL, encoding='utf-8').read()
    assert '/*__EVO_DATA__*/' in tpl, '模板缺 /*__EVO_DATA__*/'
    open(OUT, 'w', encoding='utf-8').write(tpl.replace('/*__EVO_DATA__*/', js))
    print(f'寫出 {os.path.relpath(OUT, ROOT)}（{os.path.getsize(OUT) // 1024} KB）')


if __name__ == '__main__':
    main()
