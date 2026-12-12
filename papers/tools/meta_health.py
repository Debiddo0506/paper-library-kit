#!/usr/bin/env python3
"""全庫 meta.yaml 書目健檢（OpenAlex 實查比對、補 DOI、修正年份與佔位作者）。

用法：python papers/tools/meta_health.py [--only id1,id2] [--no-search] [--apply]
"""
import argparse, csv, glob, os, sys, time, unicodedata, urllib.parse
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402
from lit_search import OA, OA_SEL, get, oa_brief, sim, norm  # noqa: E402

ROOT = str(cfg.ROOT / 'papers')
OUT = os.path.join(ROOT, 'triage', 'meta_health.tsv')
PLACEHOLDER = {'research authors', 'unknown', 'et al.', 'et al', 'n/a', 'anonymous', ''}


def load():
    dup = set()
    try:
        for r in csv.DictReader(open(os.path.join(ROOT, 'triage', 'triage.tsv'), encoding='utf-8'), delimiter='\t'):
            if (r.get('dup_of') or '').strip():
                dup.add(r['id'])
    except OSError:
        pass
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, '*', 'ai_readable', '*', 'meta.yaml'))):
        pid = os.path.basename(os.path.dirname(p))
        if pid in dup:
            continue
        try:
            out[pid] = (os.path.relpath(p, str(cfg.ROOT)), yaml.safe_load(open(p, encoding='utf-8')) or {})
        except yaml.YAMLError as e:
            out[pid] = (p, {'_err': str(e)})
    return out


def fold(t):
    return norm(unicodedata.normalize('NFKD', str(t or '')).encode('ascii', 'ignore').decode())


def first_surname(a):
    a = str(a or '').replace(' et al.', '').replace(' et al', '').split(',')[0].split(';')[0].split(' and ')[0].strip()
    return a.split(' ')[-1].lower() if a else ''


def classify(pid, m, w, rows, how):
    t_sim = sim(m.get('title', ''), w['title'])
    y = m.get('year')
    yw, ym = cfg.year_int(w['year']), cfg.year_int(y)
    dy = abs(yw - ym) if (yw is not None and ym is not None) else 0  # skip when meta says n.d.
    fa, wa = fold(first_surname(m.get('authors'))), fold(w['first_author'])
    placeholder = str(m.get('authors', '')).strip().lower() in PLACEHOLDER
    a_bad = bool(wa and fa and not placeholder and fa not in wa and wa not in fa)
    if how == 'title-search':
        ok = dy <= 1 and not a_bad
        rows.append((pid, 'doi', 'null', w['doi'], f'{t_sim:.2f}',
                     f'可補 DOI（年 {w["year"]}、第一作者 {w["first_author"]}）' if ok else
                     f'標題像但年 {y}→{w["year"]}、作者 {m.get("authors", "")}→{w["first_author"]}：要看 PDF 首頁，不自動補'))
        if ok and placeholder:
            rows.append((pid, 'authors', m.get('authors', ''), w['first_author'] + ' et al.', '', '佔位字，可依 OpenAlex 補'))
        return
    if t_sim < 0.80:
        rows.append((pid, 'title', m.get('title', ''), w['title'], f'{t_sim:.2f}',
                     'doi；< 0.5 多半是 DOI 錯' if t_sim < 0.5 else 'doi；要人看'))
        if t_sim < 0.5:
            return
    if dy:
        rows.append((pid, 'year', y, w['year'], '', 'doi；差 1 年可能是線上版／卷期' if dy == 1 else 'doi；差 ≥ 2 年，多半 meta 錯'))
    if placeholder:
        rows.append((pid, 'authors', m.get('authors', ''), w['first_author'] + ' et al.', '', '佔位字，可依 OpenAlex 補'))
    elif a_bad:
        rows.append((pid, 'authors', m.get('authors', ''), w['first_author'], '', 'doi；第一作者姓氏不同'))


SAFE = ('結尾多句點', '可補 DOI', '佔位字，可依 OpenAlex 補', 'doi；差 ≥ 2 年')


def apply(lib, rows):
    import re
    n = 0
    for pid, field, _old, new, _s, note in rows:
        if not note.startswith(SAFE):
            continue
        path = os.path.join(str(cfg.ROOT), lib[pid][0])
        txt = open(path, encoding='utf-8').read()
        val = new if field == 'year' else '"' + str(new).replace('"', "'") + '"'
        txt2, k = re.subn(rf'^{field}:.*$', lambda _m: f'{field}: {val}', txt, count=1, flags=re.M)
        if k and txt2 != txt:
            open(path, 'w', encoding='utf-8').write(txt2)
            n += 1
    print(f'--apply：改了 {n} 處')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    ap.add_argument('--no-search', action='store_true', help='不對 doi: null 的篇搜標題')
    ap.add_argument('--apply', action='store_true', help='只套有把握的修正')
    a = ap.parse_args()
    lib = load()
    if a.only:
        lib = {k: v for k, v in lib.items() if k in a.only.split(',')}
    rows, cnt = [], {'checked': 0, 'doi': 0, 'null': 0, 'nonstd': 0, 'oa_404': 0, 'search_miss': 0}
    for pid, (path, m) in lib.items():
        if '_err' in m:
            rows.append((pid, 'yaml', path, '', '', 'YAML 解析錯：' + m['_err'][:80]))
        elif str(m.get('authors', '')).strip().lower() in PLACEHOLDER and not str(m.get('doi') or '').startswith('10.'):
            rows.append((pid, 'authors', m.get('authors', ''), '', '', '佔位字（沒 DOI，要看原文）'))
    withdoi = {pid: m for pid, (_, m) in lib.items() if str(m.get('doi') or '').startswith('10.')}
    for pid, m in withdoi.items():
        if str(m['doi']).rstrip() != str(m['doi']).rstrip().rstrip('.'):
            rows.append((pid, 'doi', m['doi'], str(m['doi']).rstrip().rstrip('.'), '', '結尾多句點'))
        m['doi'] = str(m['doi']).strip().rstrip('.')
    cnt['doi'] = len(withdoi)
    ids = list(withdoi)
    for k in range(0, len(ids), 40):
        chunk = ids[k:k + 40]
        q = '|'.join('https://doi.org/' + str(withdoi[i]['doi']).strip().lower() for i in chunk)
        res = (get(OA + '?' + urllib.parse.urlencode({'filter': 'doi:' + q, 'per_page': 50, 'select': OA_SEL})) or {}).get('results', [])
        by = {b['doi']: b for b in map(oa_brief, res)}
        for i in chunk:
            w = by.get(str(withdoi[i]['doi']).strip().lower())
            cnt['checked'] += 1
            if not w:
                cnt['oa_404'] += 1
                rows.append((i, 'doi', withdoi[i]['doi'], '', '', 'OpenAlex 查不到這個 DOI'))
            else:
                classify(i, withdoi[i], w, rows, 'doi')
        time.sleep(0.2)
    for pid, (_, m) in lib.items():
        d = m.get('doi')
        if d and not str(d).startswith('10.'):
            cnt['nonstd'] += 1
        if d is not None or a.no_search or not m.get('title'):
            continue
        cnt['null'] += 1
        res = (get(OA + '?' + urllib.parse.urlencode({'search': m['title'], 'per_page': 1, 'select': OA_SEL})) or {}).get('results', [])
        w = oa_brief(res[0]) if res else None
        if w and w['doi'] and sim(m['title'], w['title']) >= 0.90:
            classify(pid, m, w, rows, 'title-search')
        else:
            cnt['search_miss'] += 1
        time.sleep(0.1)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, delimiter='\t', lineterminator='\n')
        wr.writerow(['id', 'field', 'meta', 'openalex', 'sim', 'note'])
        wr.writerows(rows)
    if a.apply:
        apply(lib, rows)
    by = {}
    for r in rows:
        by[r[1]] = by.get(r[1], 0) + 1
    print(f"共 {len(lib)} 篇；有 DOI {cnt['doi']}（查不到 {cnt['oa_404']}）；doi null 搜標題 {cnt['null']}（沒把握 {cnt['search_miss']}）")
    print('問題列：' + ('、'.join(f'{k} {v}' for k, v in sorted(by.items())) or '無') + f' → {os.path.relpath(OUT)}')


if __name__ == '__main__':
    main()
