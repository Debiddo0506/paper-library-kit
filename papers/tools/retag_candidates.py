#!/usr/bin/env python3
"""新症狀詞的候選篇：掃 core 論文本文（不含參考文獻）關鍵字次數，列出候選給人／AI 確認。

用法：python papers/tools/retag_candidates.py scalability latency-overhead [--min 3] [--out papers/triage/retag_candidates.tsv]
關鍵字正則表在 config/paper_config.yaml 的 retag_keywords 段設定。
"""
import argparse, collections, csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402
from check_core_tags import body_text  # noqa: E402

ROOT = str(cfg.ROOT)
KW = cfg.retag_keywords()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('words', nargs='+')
    ap.add_argument('--min', type=int, default=3)
    ap.add_argument('--out', default='papers/triage/retag_candidates.tsv')
    a = ap.parse_args()
    missing = [w for w in a.words if w not in KW]
    if missing:
        sys.exit(f'retag_keywords 裡找不到：{", ".join(missing)}（請在 config/paper_config.yaml 補上正則）')
    tri = list(csv.DictReader(open(os.path.join(ROOT, 'papers/triage/triage.tsv'), encoding='utf-8'), delimiter='\t'))
    tags = {r['id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'papers/triage/core_tags.tsv'), encoding='utf-8'), delimiter='\t')}
    rows = []
    for r in tri:
        if r['id'] not in tags or r.get('dup_of'):
            continue
        d = os.path.join(ROOT, r['path'].strip('`'))
        if not os.path.isdir(d):
            continue
        t = body_text(d).lower()
        for w in a.words:
            n = len(re.findall(KW[w], t))
            if n >= a.min and w not in tags[r['id']]['symptoms'].split(';'):
                rows.append((r['id'], w, n, r['path'].strip('`'), r['title_short']))
    rows.sort(key=lambda x: (x[1], -x[2]))
    with open(os.path.join(ROOT, a.out), 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, delimiter='\t')
        wr.writerow(['id', 'word', 'hits', 'path', 'title'])
        wr.writerows(rows)
    print('候選', len(rows), dict(collections.Counter(x[1] for x in rows)), '→', a.out)


if __name__ == '__main__':
    main()
