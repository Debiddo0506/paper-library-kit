#!/usr/bin/env python3
"""學術 API 查論文（階段 1 Survey）：搜尋、驗 DOI（防 AI 編造假 DOI）、列參考文獻、列被誰引用。

來源：Crossref（不用 key）；OpenAlex（選用：設環境變數 OPENALEX_API_KEY）。
用法：
  python papers/tools/lit_search.py search "your topic keywords" --since 2018 -n 10
  python papers/tools/lit_search.py search "your topic keywords" --src oa -n 10
  python papers/tools/lit_search.py verify <檔案.md>        # 抽檔內所有 DOI → Crossref 實查，比對標題相似度
  python papers/tools/lit_search.py refs <doi> [--src oa]    # 參考文獻
  python papers/tools/lit_search.py cites <doi> -n 20        # 正向引用（誰引了這篇）
  任一子指令加 --json。

庫內查重：search／verify 會比對 papers/triage/triage.tsv 的 title_short（相似度 >= 0.85 標「庫內已有？」）。
判定：verify 的 sim >= 0.80 -> OK；0.5-0.8 -> 「標題不太合」；< 0.5 或 404 -> 「DOI 錯」。
"""
import argparse, csv, difflib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402

TRI = str(cfg.ROOT / 'papers' / 'triage' / 'triage.tsv')
CR = 'https://api.crossref.org/works'
OA = 'https://api.openalex.org/works'
OA_SEL = 'id,doi,title,publication_year,authorships,primary_location,type,cited_by_count,referenced_works_count'
UA = 'paper-library-lit-search/1.0 (research repo tool)'
DOI_RE = re.compile(r'10\.\d{4,9}/[^\s`|)\]»,;（）、，。：；]+')
TYPES = {'journal-article', 'proceedings-article', 'book-chapter', 'book', 'monograph'}


def get(url, tries=3):
    key = os.environ.get('OPENALEX_API_KEY')
    if key and url.startswith(OA) and 'api_key=' not in url:
        url += ('&' if '?' in url else '?') + 'api_key=' + urllib.parse.quote(key)
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429 and k < tries - 1:
                time.sleep(2 ** (k + 1))
                continue
            raise
        except urllib.error.URLError:
            if k < tries - 1:
                time.sleep(2 ** (k + 1))
                continue
            raise


def norm(t):
    t = re.sub(r'<[^>]+>|\$[^$]*\$', ' ', html.unescape(t or '')).lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def library():
    try:
        return [(r['id'], r['title_short']) for r in csv.DictReader(open(TRI, encoding='utf-8'), delimiter='\t')]
    except OSError:
        return []


def lib_sim(title, short):
    a, b = norm(title), norm(short)
    if len(b) < 15:
        return 0
    return max(difflib.SequenceMatcher(None, a, b).ratio(), difflib.SequenceMatcher(None, a[:len(b)], b).ratio())


def in_lib(title, lib):
    best = max(((lib_sim(title, t), i) for i, t in lib), default=(0, ''))
    return best[1] if best[0] >= 0.85 else ''


def brief(it):
    yr = (it.get('issued', {}).get('date-parts') or [[None]])[0][0]
    au = it.get('author') or []
    first = (au[0].get('family') or au[0].get('name') or '') if au else ''
    return {
        'doi': it.get('DOI', '').lower(),
        'title': (it.get('title') or [''])[0],
        'year': yr,
        'first_author': first,
        'venue': (it.get('container-title') or [''])[0],
        'type': it.get('type', ''),
        'cited': it.get('is-referenced-by-count', 0),
        'n_refs': it.get('references-count', 0),
    }


def oa_brief(w):
    au = w.get('authorships') or []
    first = (au[0].get('author') or {}).get('display_name', '').split(' ')[-1] if au else ''
    src = ((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
    return {
        'doi': (w.get('doi') or '').replace('https://doi.org/', '').lower(),
        'title': w.get('title') or '',
        'year': w.get('publication_year'),
        'first_author': first,
        'venue': src,
        'type': w.get('type', ''),
        'cited': w.get('cited_by_count', 0),
        'n_refs': w.get('referenced_works_count', 0),
        'oa_id': (w.get('id') or '').rsplit('/', 1)[-1],
    }


def oa_list(params):
    params = dict(params, select=OA_SEL)
    return [oa_brief(w) for w in (get(OA + '?' + urllib.parse.urlencode(params)) or {}).get('results', [])]


def oa_id(doi):
    w = get(f'{OA}/https://doi.org/{urllib.parse.quote(doi)}?select=id,title')
    if w is None:
        sys.exit('OpenAlex 查不到這個 DOI')
    return w['id'].rsplit('/', 1)[-1], w.get('title') or ''


def show(out, a, head=''):
    en = cfg.get_lang(getattr(a, 'lang', None)) == 'en'
    lib = library()
    for b in out:
        b['in_lib'] = in_lib(b['title'], lib)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    if head:
        print(head)
    if en:
        print('| Year | First Author | Title | Venue | Cited | DOI | In Lib |\n|---|---|---|---|---|---|---|')
    else:
        print('| 年 | 第一作者 | 標題 | 刊物 | 被引 | DOI | 庫內 |\n|---|---|---|---|---|---|---|')
    for b in out:
        print(f"| {b['year']} | {b['first_author']} | {b['title'][:80]} | {b['venue'][:40]} | {b['cited']} | {b['doi'] or b.get('oa_id', '')} | {b['in_lib'] or '—'} |")


def cmd_search(a):
    en = cfg.get_lang(getattr(a, 'lang', None)) == 'en'
    if a.src == 'oa':
        f = 'type:article|book-chapter|book'
        if a.since:
            f += ',from_publication_date:' + (a.since if '-' in a.since else a.since + '-01-01')
        return show(oa_list({'search': ' '.join(a.query), 'filter': f, 'per_page': a.n}), a)
    q = {
        'query.bibliographic': ' '.join(a.query),
        'rows': str(a.n * 3),
        'select': 'DOI,title,issued,author,container-title,type,is-referenced-by-count,references-count',
    }
    if a.since:
        q['filter'] = f'from-pub-date:{a.since}'
    d = get(CR + '?' + urllib.parse.urlencode(q))
    lib = library()
    out = []
    for it in d['message']['items']:
        b = brief(it)
        if b['type'] not in TYPES:
            continue
        b['in_lib'] = in_lib(b['title'], lib)
        out.append(b)
        if len(out) >= a.n:
            break
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    if en:
        print('| Year | First Author | Title | Venue | Cited | DOI | In Lib |\n|---|---|---|---|---|---|---|')
    else:
        print('| 年 | 第一作者 | 標題 | 刊物 | 被引 | DOI | 庫內 |\n|---|---|---|---|---|---|---|')
    for b in out:
        print(f"| {b['year']} | {b['first_author']} | {b['title'][:80]} | {b['venue'][:40]} | {b['cited']} | {b['doi']} | {b['in_lib'] or '—'} |")


def cmd_verify(a):
    en = cfg.get_lang(getattr(a, 'lang', None)) == 'en'
    text = open(a.file, encoding='utf-8').read()
    rows, lib, seen = [], library(), set()
    for ln in text.splitlines():
        for m in DOI_RE.finditer(ln):
            doi = m.group(0).rstrip('.`').lower()
            if doi in seen:
                continue
            seen.add(doi)
            cells = [c.strip(' *`') for c in ln.split('|')]
            if '|' not in ln:
                cells = [re.split(r'（', ln[m.end():])[0].strip(' *`-—')]
            claim = max((c for c in cells if re.search(r'[A-Za-z]{4}', c) and doi not in c.lower()), key=len, default='')
            it = get(f'{CR}/{urllib.parse.quote(doi)}')
            if it is None:
                v_err = 'DOI not found (404)' if en else 'DOI 錯（404）'
                rows.append({'doi': doi, 'verdict': v_err, 'sim': 0, 'claim': claim[:80], 'real': ''})
                continue
            b = brief(it['message'])
            s = max(sim(claim, b['title']), max((sim(c, b['title']) for c in cells), default=0))
            if en:
                v = 'OK' if s >= 0.8 else ('Title mismatch' if s >= 0.5 else 'DOI mismatch (wrong ref)')
            else:
                v = 'OK' if s >= 0.8 else ('標題不太合' if s >= 0.5 else 'DOI 錯（指到別篇）')
            rows.append(dict(b, verdict=v, sim=round(s, 2), claim=claim[:80], real=b['title'][:80], in_lib=in_lib(b['title'], lib)))
            time.sleep(0.2)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    if en:
        print('| Verdict | Sim | DOI | Crossref Actual Title (Year, Venue) | In Lib |\n|---|---|---|---|---|')
    else:
        print('| 判定 | 相似 | DOI | Crossref 實際標題（年，刊物） | 庫內 |\n|---|---|---|---|---|')
    for r in rows:
        print(f"| {r['verdict']} | {r['sim']} | {r['doi']} | {r['real'] or r['claim']} ({r.get('year','')}, {r.get('venue','')[:30]}) | {r.get('in_lib') or '—'} |")
    bad = [r for r in rows if r['verdict'] != 'OK']
    if en:
        print(f"\nChecked {len(rows)} DOI(s): OK={len(rows) - len(bad)}, Issues={len(bad)}")
    else:
        print(f"\n共 {len(rows)} 個 DOI：OK {len(rows) - len(bad)}、有問題 {len(bad)}")


def cmd_cites(a):
    wid, t = oa_id(a.doi)
    out = oa_list({'filter': f'cites:{wid}', 'sort': 'cited_by_count:desc', 'per_page': a.n})
    en = cfg.get_lang(getattr(a, 'lang', None)) == 'en'
    head = f'{t}: Cited by (OpenAlex top {a.n})' if en else f'{t}：被引用（OpenAlex，依被引數取前 {a.n}）'
    show(out, a, head)


def cmd_refs(a):
    en = cfg.get_lang(getattr(a, 'lang', None)) == 'en'
    if a.src == 'oa':
        w = get(f'{OA}/https://doi.org/{urllib.parse.quote(a.doi)}?select=title,referenced_works')
        if w is None:
            sys.exit('DOI not found in OpenAlex' if en else 'OpenAlex 查不到這個 DOI')
        ids = [u.rsplit('/', 1)[-1] for u in w.get('referenced_works') or []]
        out = []
        for k in range(0, len(ids), 50):
            out += oa_list({'filter': 'ids.openalex:' + '|'.join(ids[k:k + 50]), 'per_page': 50})
        out.sort(key=lambda b: -(b['cited'] or 0))
        head = f"{w.get('title')}: {len(out)} references (OpenAlex)" if en else f"{w.get('title')}：參考文獻 {len(out)} 筆（OpenAlex，依被引數排）"
        return show(out, a, head)
    it = get(f'{CR}/{urllib.parse.quote(a.doi)}')
    if it is None:
        sys.exit('DOI not found' if en else 'DOI 查不到')
    refs = it['message'].get('reference') or []
    lib = library()
    out = []
    for r in refs:
        t = r.get('article-title') or r.get('unstructured') or r.get('volume-title') or ''
        out.append({'doi': (r.get('DOI') or '').lower(), 'year': r.get('year', ''), 'title': t[:120], 'in_lib': in_lib(t, lib) if t else ''})
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    if en:
        print(f"{brief(it['message'])['title']}: {len(out)} references (publisher metadata)")
    else:
        print(f"{brief(it['message'])['title']}：參考文獻 {len(out)} 筆（出版社有存的）")
    for r in out:
        print(f"  {r['year']} | {r['doi'] or '—'} | {r['title'][:100]} | {r['in_lib'] or ''}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search')
    s.add_argument('query', nargs='+')
    s.add_argument('-n', type=int, default=10)
    s.add_argument('--since', help='YYYY or YYYY-MM-DD')
    s.add_argument('--json', action='store_true')
    s.add_argument('--src', choices=['cr', 'oa'], default='cr', help='cr=Crossref (default), oa=OpenAlex')
    s.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    v = sub.add_parser('verify')
    v.add_argument('file')
    v.add_argument('--json', action='store_true')
    v.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    r = sub.add_parser('refs')
    r.add_argument('doi')
    r.add_argument('--json', action='store_true')
    r.add_argument('--src', choices=['cr', 'oa'], default='cr')
    r.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    c = sub.add_parser('cites')
    c.add_argument('doi')
    c.add_argument('-n', type=int, default=20)
    c.add_argument('--json', action='store_true')
    c.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    a = ap.parse_args()
    {'search': cmd_search, 'verify': cmd_verify, 'refs': cmd_refs, 'cites': cmd_cites}[a.cmd](a)


if __name__ == '__main__':
    main()
