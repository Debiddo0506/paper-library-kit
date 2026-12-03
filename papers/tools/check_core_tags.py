#!/usr/bin/env python3
"""防幻覺稽核（階段 3）：驗證 core_tags.tsv 的詞彙、問題編號、關係網與原文逐字引句。

用法：python papers/tools/check_core_tags.py papers/triage/core_tags.tsv [--sample 6] [--seed 1]
"""
import argparse, collections, csv, os, random, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402

ROOT = str(cfg.ROOT)
VOCAB = cfg.vocab_set()
SRC = re.compile(r'\[(§|Fig|Table|Eq|p\.|claim|col|Abstract|Chapter|Sec)', re.I)


def body_text(d):
    t = ''
    for f in os.listdir(d):
        if f.endswith('.md') and f != 'summary.md':
            t += open(os.path.join(d, f), encoding='utf-8', errors='ignore').read()
    t = re.split(r'\n#+\s*\**\s*(REFERENCES|References|參考文獻)\b', t)[0]
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)|<img[^>]*>', '', t)
    return re.sub(r'\s+', ' ', t)


QUOTES = str.maketrans({'‘': "'", '’': "'", '‚': "'", '′': "'",
                        '“': '"', '”': '"', '„': '"', '″': '"',
                        '‐': '-', '‑': '-', '‒': '-', '—': '-'})


def norm(t):
    """正規化 PDF 抽字常見差異，讓逐字比對不因排版誤判（仍是嚴格比對，非模糊比對）。

    - NFKC：連字 ﬁ/ﬂ/ﬀ → fi/fl/ff、全形英數 → 半形
    - 去軟連字號 U+00AD 與零寬字元
    - 行尾斷字 "exam- ple" → "example"（僅限兩側皆為小寫字母）
    - 彎引號 / 各式破折號 → ASCII
    """
    t = unicodedata.normalize('NFKC', t)
    t = re.sub('[\u00ad\u200b\u200c\u200d\ufeff]', '', t)
    t = t.translate(QUOTES)
    t = re.sub(r'(?<=[a-z])-\s+(?=[a-z])', '', t)
    t = re.sub(r'\\text|<br>', ' ', t)
    t = re.sub(r'</?su[pb]>', '', t)
    t = re.sub(r'[*_`$\\{}]', '', t)
    t = t.replace('μ', 'µ').replace('−', '-').replace('–', '-').replace('℃', '°C')
    return re.sub(r'\s+', ' ', t).strip()


def num_found(kn, text):
    m = re.match(r'\s*([-−]?\d+(?:\.\d+)?)', kn)
    if not m:
        return True
    v = m.group(1).replace('−', '-')
    return re.search(r'(?<![\d.])' + re.escape(v) + r'(?![\d])', text) is not None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tsv', nargs='?', default=os.path.join(ROOT, 'papers/triage/core_tags.tsv'))
    ap.add_argument('--sample', type=int, default=6)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--extra-vocab', default='', help='Comma-separated temporary vocab terms')
    ap.add_argument('--allow-empty-rel', action='store_true', help='Allow blank relations "-"')
    ap.add_argument('--lang', choices=['en', 'zh-TW'], default=None, help='Output language (en / zh-TW)')
    a = ap.parse_args()
    en = cfg.get_lang(a.lang) == 'en'
    vocab = VOCAB | set(filter(None, a.extra_vocab.split(',')))
    tri = list(csv.DictReader(open(os.path.join(ROOT, 'papers/triage/triage.tsv'), encoding='utf-8'), delimiter='\t'))
    ids = collections.defaultdict(list)
    for r in tri:
        p = r['path'].strip('`')
        if os.path.isdir(os.path.join(ROOT, p)):
            ids[r['id']].append(p)
    dp_path = cfg.problems_path()
    dp = dp_path.read_text(encoding='utf-8') if dp_path.exists() else ''
    ptitle = {m.group(1): m.group(2).strip() for m in re.finditer(r'^###\s+([A-Z]+-P?\d+)\s*(.*)$', dp, re.M)}
    rows = list(csv.DictReader(open(a.tsv, encoding='utf-8'), delimiter='\t'))
    err = collections.Counter()

    def klabel(k):
        return {
            '重複': 'duplicate',
            '詞彙': 'vocab',
            '問題編號': 'problem-id',
            '關係未填': 'missing-relations',
            'relations 格式': 'relations-format',
            'relations id': 'relations-id',
            'relations 出處': 'relations-source',
            '數字出處': 'missing-number-source',
            '數字查無': 'number-not-found',
            '無引句': 'missing-quote',
            '引句含圖檔文字或 LaTeX 殘留': 'artifact-in-quote',
            '引句不在本文': 'quote-not-in-body',
            '引句無此數值': 'value-not-in-quote',
            '引句無此單位': 'unit-not-in-quote',
            '數值與單位不相鄰': 'number-unit-not-adjacent',
            'evidence 格式': 'evidence-format',
            'evidence 檔案': 'evidence-file',
            'evidence 行號': 'evidence-line',
        }.get(k, k) if en else k

    def bad(kind, msg):
        key = klabel(kind)
        err[key] += 1
        if err[key] <= 40:
            print(f'  ✗ [{key}] {msg}')

    seen = collections.Counter(r['id'] for r in rows)
    for k, v in seen.items():
        if v > 1:
            bad('重複', k)
    byprob = collections.defaultdict(list)
    for r in rows:
        i = r['id']
        if i not in ids:
            bad('id', f'{i} not in triage.tsv or folder missing' if en else f'{i} 不在 triage.tsv 或資料夾不存在')
        for s in filter(None, r['symptoms'].split(';')):
            if s.strip() not in vocab:
                bad('詞彙', f'{i}: {s}')
        for p in filter(lambda x: x and x != '-', r['problems'].split(';')):
            p = p.strip()
            if p not in ptitle:
                bad('問題編號', f'{i}: {p} missing in {dp_path.name}' if en else f'{i}: {p} 不存在於 {dp_path.name}')
            else:
                byprob[p].append(i)
        relv = r['relations'].strip()
        if relv in ('', '-') and not a.allow_empty_rel:
            bad('關係未填', f'{i}: relations cannot be empty or "-" (use none[reason])' if en else f'{i}：relations 不可留空或「-」，庫內無相關篇請寫 none[理由]')
        for rel in filter(lambda x: x and x != '-' and not x.strip().startswith('none['), r['relations'].split(';')):
            m = re.match(r'\s*(builds_on|improves|tradeoff):([^\[\s]+)', rel)
            if not m:
                bad('relations 格式', f'{i}: {rel}')
                continue
            if m.group(2) not in ids:
                bad('relations id', f'{i}: {m.group(2)}')
            if not SRC.search(rel):
                bad('relations 出處', f'{i}: {rel}')
        if len(ids.get(i, [])) > 1:
            ev0 = [e.split(':')[0].strip() for e in r['evidence'].split(';') if 'summary' not in e]
            hit = [q for q in ids[i] if any(os.path.exists(os.path.join(ROOT, q, f)) for f in ev0)]
            if hit:
                ids[i] = hit[:1] + [q for q in ids[i] if q != hit[0]]
        text = body_text(os.path.join(ROOT, ids[i][0])) if ids.get(i) else ''
        for kn in filter(lambda x: x and x not in ('-', '?'), r['key_numbers'].split(';')):
            if not SRC.search(kn):
                bad('數字出處', f'{i}: {kn[:60]}')
            if text and not num_found(kn, text):
                bad('數字查無', f'{i}: {kn[:70]}')
            q = re.search(r'«([^»]+)»', kn)
            if not q:
                bad('無引句', f'{i}: {kn[:60]}')
                continue
            if re.search(r'<!--|picture text|\btext [A-Zµ]', q.group(1)):
                bad('引句含圖檔文字或 LaTeX 殘留', f'{i}: «{q.group(1)[:60]}»')
            qn = norm(q.group(1))
            if text and qn.replace(' ', '') not in norm(text).replace(' ', ''):
                bad('引句不在本文', f'{i}: «{q.group(1)[:60]}»')
            m = re.match(r'\s*([-−]?\d+(?:\.\d+)?)\s*([^\s@\[]*)', kn)
            if m:
                v, u = m.group(1).replace('−', '-'), norm(m.group(2))
                if not re.search(r'(?<![\d.])' + re.escape(v) + r'(?!\d)', qn):
                    bad('引句無此數值', f'{i}: {v} «{q.group(1)[:50]}»')
                elif u and u not in ('-',) and u not in qn.replace(' ', ''):
                    bad('引句無此單位', f'{i}: {v} {u} «{q.group(1)[:50]}»')
                elif u and u not in ('-',) and not re.search(
                    r'(?<![A-Za-z\d.])[±-]?\s*' + re.escape(v) +
                    r'(?:\s*(?:-|~|to|and|,|→)\s*\d+(?:\.\d+)?)?\s*-?\s*' +
                    ({'deg': '(?:°|deg(?:rees?)?)'}.get(u) or r'\s*'.join(map(re.escape, u))) +
                    r'(?![A-Za-z²³\d]|\s*/\s*[A-Za-z])',
                    qn,
                ):
                    bad('數值與單位不相鄰', f'{i}: {v} {u} «{q.group(1)[:60]}»')
        for ev in filter(None, r['evidence'].split(';')):
            m = re.match(r'\s*([^:]+):(\d+)(?:-(\d+))?', ev)
            if not m:
                bad('evidence 格式', f'{i}: {ev}')
                continue
            fp = os.path.join(ROOT, ids[i][0], m.group(1).strip()) if ids.get(i) else ''
            if not os.path.exists(fp):
                bad('evidence 檔案', f'{i}: {m.group(1)}')
                continue
            n = sum(1 for _ in open(fp, encoding='utf-8', errors='ignore'))
            if int(m.group(3) or m.group(2)) > n:
                bad('evidence 行號', f'{i}: {ev} ({n} lines)' if en else f'{i}: {ev}（檔案 {n} 行）')
    if en:
        print(f'\nChecked {len(rows)} row(s); errors: {dict(err) or "none"}')
    else:
        print(f'\n共 {len(rows)} 列；錯誤統計：{dict(err) or "無"}')
    if byprob:
        print('\n── Problems Coverage ──' if en else '\n── problems 對照 ──')
        for p, l in sorted(byprob.items()):
            print(f'{p}　{ptitle[p][:50]}\n    ← {", ".join(l)}')
    print('\n── core_a distribution ──' if en else '\n── core_a 分佈 ──', collections.Counter(r['core_a'] for r in rows))
    if rows:
        random.seed(a.seed)
        if en:
            print(f'\n── Sample {min(a.sample, len(rows))} paper(s): key_numbers & first 6 lines of evidence ──')
        else:
            print(f'\n── 抽 {min(a.sample, len(rows))} 篇：key_numbers 與 evidence 第一段前 6 行 ──')
        for r in random.sample(rows, min(a.sample, len(rows))):
            print(f'\n[{r["id"]}] {r["key_numbers"][:300]}')
            ev = [e for e in r['evidence'].split(';') if 'summary' not in e][:1] or r['evidence'].split(';')[:1]
            m = re.match(r'\s*([^:]+):(\d+)', ev[0]) if ev else None
            if m and ids.get(r['id']):
                fp = os.path.join(ROOT, ids[r['id']][0], m.group(1).strip())
                if os.path.exists(fp):
                    L = open(fp, encoding='utf-8', errors='ignore').read().split('\n')
                    s = int(m.group(2)) - 1
                    for l in L[s:s + 6]:
                        print('   |', l[:160])
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
