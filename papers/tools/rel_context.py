#!/usr/bin/env python3
"""papers/tools/rel_context.py — 補 relations 用：列出「本篇正文在哪裡引用了庫內某篇」的句子。

用法：
  python papers/tools/rel_context.py --pair A02 A01 [--ref 4]
  python papers/tools/rel_context.py --tsv papers/triage/backfill/rel_algorithms_01.tsv [--ids A02 ...]
"""
import argparse, csv, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_relations import folder_of, surname  # noqa: E402

REF_HEAD = re.compile(r'^\s*(#+\s*)?(\*\*)?\s*(References|REFERENCES|Bibliography|參考文獻)\b', re.M)


def body_refs(pid):
    d = folder_of(pid)
    if not d:
        return '', ''
    mds = sorted(p for p in d.rglob('*.md') if p.name.lower() not in ('summary.md', 'readme.md'))
    text = '\n'.join(p.read_text(encoding='utf-8', errors='ignore') for p in mds)
    ms = list(REF_HEAD.finditer(text))
    cut = ms[-1].start() if ms else int(len(text) * 0.75)
    return text[:cut], text[cut:]


def cites_n(token, n):
    for part in re.split(r'[,;]\s*', token):
        m = re.match(r'^\s*(\d+)\s*(?:[-–—]\s*(\d+))?\s*$', part)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if a <= n <= b:
            return True
    return False


def find_ref_no(refs, sname):
    if not sname:
        return None
    for m in re.finditer(r'(?:^|\n)\s*\[?(\d{1,3})[\].]\s*([^\n]{0,300})', refs):
        if sname.lower() in m.group(2).lower():
            return int(m.group(1))
    return None


def contexts(body, n, width):
    out = []
    flat = re.sub(r'\s+', ' ', body)
    for m in re.finditer(r'\[([\d,;\s–—-]+)\]', flat):
        if cites_n(m.group(1), n):
            s = max(0, flat.rfind('. ', 0, m.start()) + 2)
            e = flat.find('. ', m.end())
            e = len(flat) if e < 0 else e + 1
            seg = flat[s:e]
            if len(seg) > width:
                k = m.start() - s
                seg = '…' + seg[max(0, k - width // 2): k + width // 2] + '…'
            out.append(seg)
    return out


def show(src, tgt, n, width):
    body, refs = body_refs(src)
    if not body:
        print(f'  {src}→{tgt}: 找不到易讀版')
        return
    if n is None:
        n = find_ref_no(refs, surname(tgt))
    if n is None:
        print(f'  {src}→{tgt}: 參考文獻找不到 {surname(tgt)} 的編號')
        return
    cs = contexts(body, n, width)
    print(f'  {src}→{tgt} [ref{n}] 正文引用 {len(cs)} 處')
    for c in cs[:4]:
        print(f'      · {c}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tsv')
    ap.add_argument('--ids', nargs='*')
    ap.add_argument('--pair', nargs=2)
    ap.add_argument('--ref', type=int)
    ap.add_argument('--width', type=int, default=260)
    a = ap.parse_args()
    if a.pair:
        show(*a.pair, a.ref, a.width)
        return
    for r in csv.DictReader(open(a.tsv, encoding='utf-8'), delimiter='\t'):
        if a.ids and r['id'] not in a.ids:
            continue
        cand = r.get('cites_in_lib') or r.get('cites_in_lib(cite_audit)') or '-'
        if cand in ('', '-'):
            continue
        print(f'== {r["id"]}（{r["batch"]}）')
        for c in cand.split(';'):
            m = re.match(r'([^()]+)\(([^,]+),([^)]*)\)', c)
            if not m:
                continue
            ref = re.match(r'ref(\d+)', m.group(3))
            show(r['id'], m.group(1), int(ref.group(1)) if ref else None, a.width)


if __name__ == '__main__':
    main()
