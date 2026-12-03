#!/usr/bin/env python3
"""產生「關係網／標籤補填」分批派工表（每份 <= N 篇，依主題資料夾分組），並支援 merge 寫回。

用法：
  python papers/tools/backfill_seed.py rel [--size 25]
  python papers/tools/backfill_seed.py tag [--size 25]
  python papers/tools/backfill_seed.py merge <填好的 tsv ...> [--dry]
"""
import argparse, collections, csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TR = os.path.join(ROOT, 'papers/triage')


def rows(fn):
    p = os.path.join(TR, fn)
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t')) if os.path.exists(p) else []


def raw_lines(fn):
    return open(os.path.join(TR, fn), encoding='utf-8').read().rstrip('\n').split('\n')


def topic(path):
    p = path.split('/')
    return p[1] if len(p) > 1 else 'general'


def chunks(ids, size):
    n = max(1, -(-len(ids) // size))
    k = -(-len(ids) // n)
    return [ids[i:i + k] for i in range(0, len(ids), k)]


def write(path, hdr, recs):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(hdr) + '\n')
        for r in recs:
            f.write('\t'.join(str(r.get(h, '')) for h in hdr) + '\n')


def seed(kind, size, out):
    tri = {r['id']: r for r in rows('triage.tsv')}
    tags = {r['id']: r for r in rows('core_tags.tsv')}
    os.makedirs(out, exist_ok=True)
    if kind == 'rel':
        ids = [i for i, r in tags.items() if r['relations'].strip() in ('-', '')]
        cites, citedby = collections.defaultdict(list), collections.defaultdict(list)
        for a in rows('cite_audit.tsv'):
            cites[a['s']].append(f"{a['t']}({a['class']},{a['ev']})")
            citedby[a['t']].append(f"{a['s']}({a['class']},{a['ev']})")
        hdr = ['id', 'batch', 'path', 'cites_in_lib', 'cited_by_in_lib', 'proposed_relations', 'note']
        mk = lambda i: {
            'id': i, 'batch': tags[i]['batch'], 'path': tri.get(i, {}).get('path', '?'),
            'cites_in_lib': ';'.join(cites[i]) or '-', 'cited_by_in_lib': ';'.join(citedby[i]) or '-',
        }
    else:
        ids = [i for i, r in tri.items() if i not in tags and r['tier'] != 'noise']
        hdr = raw_lines('core_tags.tsv')[0].split('\t') + ['path', 'tier', 'reason']
        mk = lambda i: {'id': i, 'path': tri[i]['path'], 'tier': tri[i]['tier'], 'reason': tri[i]['reason']}
    by = collections.defaultdict(list)
    for i in sorted(ids):
        by[topic(tri.get(i, {}).get('path', 'papers/?'))].append(i)
    made = []
    for t, L in sorted(by.items()):
        for n, c in enumerate(chunks(L, size), 1):
            p = os.path.join(out, f'{kind}_{t}_{n:02d}.tsv')
            write(p, hdr, [mk(i) for i in c])
            made.append((os.path.relpath(p, ROOT), len(c)))
    for p, n in made:
        print(f'{n:3d}  {p}')
    print(f'合計 {len(ids)} 篇、{len(made)} 份')


def merge(files, dry):
    p = os.path.join(TR, 'core_tags.tsv')
    L = raw_lines('core_tags.tsv')
    hdr = L[0].split('\t')
    ri, have = hdr.index('relations'), {l.split('\t')[0]: k for k, l in enumerate(L)}
    nrel = nadd = 0
    for f in files:
        R = list(csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'))
        if os.path.basename(f).startswith(('rel_', 'relations_backfill')) or 'proposed_relations' in (R[0] if R else {}):
            for r in R:
                v = (r.get('proposed_relations') or '').strip()
                k = have.get(r['id'])
                if not v or k is None:
                    continue
                c = L[k].split('\t')
                if c[ri].strip() in ('-', ''):
                    c[ri] = v
                    L[k] = '\t'.join(c)
                    nrel += 1
        else:
            for r in R:
                if r['id'] in have or not (r.get('symptoms') or '').strip():
                    continue
                L.append('\t'.join((r.get(h) or '-').replace('\t', ' ') for h in hdr))
                have[r['id']] = len(L) - 1
                nadd += 1
    print(f'relations 寫回 {nrel} 篇、新增標籤列 {nadd} 篇' + ('（--dry 未寫檔）' if dry else ''))
    if not dry:
        open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('kind', choices=['rel', 'tag', 'merge'])
    ap.add_argument('files', nargs='*')
    ap.add_argument('--size', type=int, default=25)
    ap.add_argument('--out', default=os.path.join(TR, 'backfill'))
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.kind == 'merge':
        merge(a.files, a.dry)
    else:
        seed(a.kind, a.size, a.out)
