#!/usr/bin/env python3
"""論文庫缺口掃描（階段 1 Survey 起點）：比對研究問題清單、子題方塊與詞彙覆蓋率。

三張表：
  1. problems：config/paper_config.yaml 所指 problems_file 裡標「未解／處理中」的條目（--all 看全部）
  2. blocks：每個主題／方塊有幾篇 core、幾篇 core_a >= 2
  3. vocab：詞彙表使用次數 <= 2 的（詞彙表有、庫裡幾乎沒人標）

用法：
  python papers/tools/gap_scan.py
  python papers/tools/gap_scan.py --all
  python papers/tools/gap_scan.py --json
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import find_paper as fp  # noqa: E402
import lib_config as cfg  # noqa: E402

OPEN = re.compile(r'未解|處理中|open|todo', re.I)


def entries(all_=False):
    dp = cfg.problems_path()
    if not dp.exists():
        return []
    out, cur = [], None
    for ln in dp.read_text(encoding='utf-8').splitlines(keepends=True):
        m = re.match(r'^###\s+([A-Z]{2,6}-P?\d+)\s*(.*)', ln)
        if m:
            if cur:
                out.append(cur)
            cur = {'id': m.group(1), 'title': m.group(2).strip(), 'body': ''}
        elif ln.startswith('## ') and cur:
            out.append(cur)
            cur = None
        elif cur:
            cur['body'] += ln
    if cur:
        out.append(cur)
    if not all_:
        out = [e for e in out if OPEN.search(e['title'] + '\n' + '\n'.join(e['body'].splitlines()[:11]))]
    return out


def scan_problems(papers, vocab, all_=False):
    rows = []
    for e in entries(all_):
        text = e['id'] + ' ' + e['title'] + '\n' + e['body'][:1500]
        terms = fp.terms_from_text(text, vocab)
        res = fp.search(papers, vocab, terms, n=3) if terms else {'results': [], 'total': 0}
        direct = [p for p in papers if e['id'] in p['problems']]
        top = res['results']
        best = max([p['core_a'] for p in top], default=0)
        if not top:
            lvl = '無'
        elif direct:
            lvl = '有'
        elif best >= 2:
            lvl = '間接'
        else:
            lvl = '弱'
        rows.append({
            'id': e['id'],
            'title': e['title'][:70],
            'terms': [t for t in terms if t != e['id']],
            'direct': [p['id'] for p in direct],
            'total': res['total'],
            'top': [f"{p['id']}({p['score']:g},a{p['core_a']})" for p in top],
            'gap': lvl,
        })
    return rows


def scan_blocks(papers):
    cdir = cfg.cards_dir()
    names = []
    if cdir and cdir.is_dir():
        names = sorted(f[:-3] for f in os.listdir(cdir) if f.endswith('.md') and f not in ('README.md', 'TEMPLATE.md'))
    cfg_blocks = {b for _, _, blks in cfg.themes() for b in blks}
    blks = sorted({b for p in papers for b in p['blocks']} | cfg_blocks | set(names))
    rows = []
    for b in blks:
        ps = [p for p in papers if b in p['blocks']]
        core = [p for p in ps if p['tier'] == 'core']
        rows.append({
            'block': b,
            'all': len(ps),
            'core': len(core),
            'core_a2': sum(p['core_a'] >= 2 for p in core),
        })
    rows.sort(key=lambda r: (r['core_a2'], r['core'], r['block']))
    return rows


def scan_vocab(papers, vocab, lim=2):
    cnt = {v: 0 for v in vocab if v != 'none'}
    for p in papers:
        for s in p['symptoms']:
            if s in cnt:
                cnt[s] += 1
    return sorted([{'symptom': k, 'n': v} for k, v in cnt.items() if v <= lim], key=lambda r: (r['n'], r['symptom']))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--all', action='store_true', help='Include solved entries in problems table')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--lang', choices=['en', 'zh-TW'], default=None, help='Output language (en / zh-TW)')
    a = ap.parse_args()
    en = cfg.get_lang(a.lang) == 'en'
    papers, vocab = fp.load()
    P, B, V = scan_problems(papers, vocab, a.all), scan_blocks(papers), scan_vocab(papers, vocab)
    if a.json:
        print(json.dumps({'problems': P, 'blocks': B, 'vocab': V}, ensure_ascii=False, indent=1))
        return
    gap_en = {'無': 'none', '弱': 'weak', '間接': 'indirect', '有': 'covered'}
    order = {'無': 0, '弱': 1, '間接': 2, '有': 3}
    if en:
        print(f'## 1. Problems x Library ({len(P)} entries; gap: none / weak / indirect / covered)\n')
        print('| Problem | Gap | Direct | Extracted Terms | Top 3 (score, core_a) |\n|---|---|---|---|---|')
    else:
        print(f'## 1. 問題 × 論文庫（{len(P)} 條；缺口：無／弱／間接／有）\n')
        print('| 問題 | 缺口 | 直接掛 | 抽到的詞 | 前 3 篇（分數,core_a） |\n|---|---|---|---|---|')
    for r in sorted(P, key=lambda r: (order[r['gap']], r['id'])):
        g_lbl = gap_en.get(r['gap'], r['gap']) if en else r['gap']
        print(f"| {r['id']} {r['title'][:40]} | {g_lbl} | {','.join(r['direct']) or '—'} | {','.join(r['terms'][:5]) or '—'} | {' '.join(r['top']) or '—'} |")
    if en:
        print('\n## 2. Blocks x Papers (lowest core_a >= 2 first)\n')
        print('| Block (triage) | All | Core | core_a>=2 |\n|---|---|---|---|\n', end='')
    else:
        print('\n## 2. 主題／方塊 × 論文數（core_a >= 2 少的在前）\n')
        print('| 方塊（triage） | 全部 | core | core_a>=2 |\n|---|---|---|---|\n', end='')
    for r in B:
        print(f"| {r['block']} | {r['all']} | {r['core']} | {r['core_a2']} |")
    print('\n## 3. Low-Frequency Vocab (<= 2 papers)\n' if en else '\n## 3. 幾乎沒人標的詞彙（<= 2 篇）\n')
    print(' '.join(f"{r['symptom']}({r['n']})" for r in V))


if __name__ == '__main__':
    main()
