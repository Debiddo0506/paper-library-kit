#!/usr/bin/env python3
"""papers/tools/check_relations.py — 抽驗 core_tags.tsv 的 relations：被指向篇的第一作者姓氏有沒有出現在來源篇的參考文獻段。

用法：python papers/tools/check_relations.py [--batch B1] [--ids A02 ...]
"""
import argparse, csv, re, sys, unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def norm(s):
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def folder_of(pid):
    for pat in (f'papers/*/ai_readable/{pid}', f'papers/*/ai_readable/{pid}_*'):
        hits = sorted(h for h in REPO.glob(pat) if h.is_dir())
        if hits:
            return hits[0]
    tri = REPO / 'papers/triage/triage.tsv'
    if tri.exists():
        for r in csv.DictReader(open(tri, encoding='utf-8'), delimiter='\t'):
            if r.get('id') == pid and r.get('path') and (REPO / r['path']).is_dir():
                return REPO / r['path']
    return None


def surname(pid):
    d = folder_of(pid)
    if not d:
        return None
    meta = d / 'meta.yaml'
    if meta.exists():
        txt = meta.read_text(encoding='utf-8', errors='ignore')
        m = re.search(r'^first_author:\s*"?([^"\n]+)', txt, re.M) or re.search(r'^authors:\s*\[?\s*"?([^",\]\n]+)', txt, re.M)
        if m:
            name = re.sub(r'\s*(et al\.?|and others)\s*$', '', m.group(1).strip(), flags=re.I)
            return name.split()[-1] if ',' not in name else name.split(',')[0]
    parts = d.name.split('_')
    return parts[1] if len(parts) > 1 else None


def refs_text(pid):
    d = folder_of(pid)
    if not d:
        return None
    mds = [p for p in d.glob('*.md') if p.name != 'summary.md']
    if not mds:
        return None
    t = mds[0].read_text(encoding='utf-8', errors='ignore')
    ms = list(re.finditer(r'(?im)^\W*(references|reference|參考文獻|bibliography)\W*$', t))
    return t[ms[-1].start():] if ms else t[int(len(t) * 0.75):]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tsv', default=str(REPO / 'papers/triage/core_tags.tsv'))
    ap.add_argument('--batch', help='只看 batch 欄以此開頭的列')
    ap.add_argument('--ids', nargs='*')
    a = ap.parse_args()
    bad = 0
    for r in csv.DictReader(open(a.tsv, encoding='utf-8'), delimiter='\t'):
        if a.ids and r['id'] not in a.ids:
            continue
        if a.batch and not (r.get('batch') or '').startswith(a.batch):
            continue
        rel = (r.get('relations') or '').strip()
        if rel in ('', '-'):
            continue
        refs = refs_text(r['id'])
        for item in rel.split(';'):
            m = re.match(r'\s*\w+:([A-Za-z0-9_-]+)(?:\[([^\]]*)\])?', item)
            if not m or item.strip().startswith('none['):
                continue
            tgt, note = m.group(1), m.group(2) or ''
            sn = surname(tgt)
            if refs is None or not sn:
                print(f'?    {r["id"]} → {tgt}：缺易讀版或姓氏')
                bad += 1
                continue
            R, S = norm(refs), norm(sn)
            status = 'OK' if S in R else 'MISS'
            rn = re.search(r'ref\s*(\d+)', note)
            if status == 'OK' and rn:
                k = rn.group(1)
                mm = re.search(r'\[\s*%s\s*\]' % k, refs) or re.search(r'(?m)^\W*%s[\.\)]\s' % k, refs)
                if mm and S not in norm(refs[mm.start():mm.start() + 400]):
                    status = 'REF?'
            if status != 'OK':
                bad += 1
            print(f'{status:5}{r["id"]} → {tgt}（{sn}，{note}）')
    print(f'需人工看：{bad}')


if __name__ == '__main__':
    sys.exit(main())
