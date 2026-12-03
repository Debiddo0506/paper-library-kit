#!/usr/bin/env python3
"""由 YAML 卡片產生 summary.md、triage.tsv／core_tags.tsv 列與主題索引（寫檔前強制逐字核對引句）。

用法：
  python papers/tools/cards_from_yaml.py papers/triage/cards_b1.yaml --ingest papers/triage/ingest_b1.tsv --source wanted_batch1
"""
import argparse, csv, os, re, sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib_config as cfg  # noqa: E402

ROOT = str(cfg.ROOT)
MARK = '<!-- cards_from_yaml -->'


def need_rel(c):
    v = str(c.get('relations', '')).strip()
    if not v or v == '-':
        sys.exit(f"{c.get('id')}: 卡片缺 relations（寫 builds_on:<id>[§…]，庫內無相關篇寫 none[理由]）")
    return v


def norm(t):
    t = re.sub(r'\\text|<br>', ' ', t)
    t = re.sub(r'</?su[pb]>', '', t)
    t = re.sub(r'[*_`$\\{}]', '', t)
    t = t.replace('μ', 'µ').replace('−', '-').replace('–', '-').replace('℃', '°C')
    return re.sub(r'\s+', '', t)


def locate(lines, q):
    nq = norm(q)
    page, pages = 0, []
    for l in lines:
        m = re.match(r'=== p\.(\d+) ===', l)
        page = int(m.group(1)) if m else page
        pages.append(page)
    for span in (1, 2, 3):
        for i in range(len(lines) - span + 1):
            if nq in norm(' '.join(lines[i:i + span])):
                return i + 1, i + span, pages[i]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('yaml')
    ap.add_argument('--ingest', required=True, help='對應的 ingest_*.tsv')
    ap.add_argument('--thesis-head', default=cfg.default_thesis_head(), help='summary.md「對應研究」小標括號內文字')
    ap.add_argument('--id-folder', action='store_true', help='寫進表的 id 用資料夾名（預設用 YAML 裡的 id）')
    ap.add_argument('--source', default='wanted_batch1')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--lang', choices=['en', 'zh-TW'], default=None)
    a = ap.parse_args()
    en = cfg.get_lang(a.lang) == 'en'
    cards = yaml.safe_load(open(a.yaml, encoding='utf-8')) or []
    ing = {r['id']: r for r in csv.DictReader(open(os.path.join(ROOT, a.ingest), encoding='utf-8'), delimiter='\t')}
    tri_rows, ct_rows, idx_rows, errs = {}, {}, [], []
    for c in cards:
        i = c['id']
        folder = ing[i]['folder']
        oid = os.path.basename(folder) if a.id_folder else i
        d = os.path.join(ROOT, folder)
        mdn = [f for f in os.listdir(d) if f.endswith('.md') and f != 'summary.md'][0]
        lines = open(os.path.join(d, mdn), encoding='utf-8', errors='ignore').read().split('\n')
        meta = yaml.safe_load(open(os.path.join(d, 'meta.yaml'), encoding='utf-8'))
        kns = []
        for k in c.get('kn') or []:
            loc = locate(lines, k['q'])
            if not loc:
                msg = f'{i}: Quote not found «{k["q"][:70]}»' if en else f'{i}: 引句找不到 «{k["q"][:70]}»'
                errs.append(msg)
                continue
            s, e, p = loc
            src = k.get('src') or f'p.{p}'
            kns.append((f'{k["v"]} [{src}] «{k["q"]}»', s, e, p, k))
        if errs and errs[-1].startswith(i):
            continue
        topic = folder.split('/')[1]
        S = [
            '# 文獻速覽卡片 (AI Quick Reference)',
            '',
            '## 基本資訊',
            f'- **編號 (ID)**：{oid}',
            f'- **標題**：{meta["title"]}',
            f'- **作者**：{meta["authors"]}',
            f'- **發表場合 / 出處**：{meta["venue"]} ({meta["year"]})，DOI `{meta.get("doi", "")}`',
            f'- **分級**：tier={c["tier"]}，blocks={c["blocks"]}，條件／平台={c["process_v"]}',
            f'- **來源**：{a.source} #{i}（`{a.ingest}` 批次 {ing[i]["batch"]}）',
            f'- **原始文獻 (易讀版全文)**：[`{mdn}`](./{mdn})（原 PDF 封存於 `{meta.get("pdf_location", "")}`，{meta.get("pages", "?")} 頁）',
            '',
            f'## 對應研究（{a.thesis_head}）',
        ]
        use_line = len(S) + 1
        S += [c['use'].strip(), '', '## 原文核對（對易讀版本文逐字核對；行號＝易讀版 md 行號）']
        ks = len(S) + 1
        for txt, s, e, p, k in kns:
            S.append(f'- p.{p}（L{s}{"-" + str(e) if e != s else ""}）：{k["v"]} — «{k["q"]}»')
        ke = len(S)
        if c.get('note_scan'):
            S.append(f'- ⚠ {c["note_scan"]}')
        S += [
            f'- **【推論】**：{c["infer"].strip()}',
            f'- **分級**：`tier={c["tier"]}`，`core_a={c["core_a"]}`，`blocks={c["blocks"]}`，`symptoms={c["symptoms"]}`。',
            '',
            '## AI 易讀檔案清單',
            f'- `{mdn}`：全文，每頁 `=== p.N ===`（`papers/tools/ingest_pdf.py` 產生）',
            '- `images/`：figNN.png／tableNN.png 自動切圖（切不準時為整頁）',
            '- `meta.yaml`：書目、頁數、PDF sha256 與封存位置',
            '',
            MARK,
            '',
        ]
        sp = os.path.join(d, 'summary.md')
        if os.path.exists(sp) and MARK not in open(sp, encoding='utf-8').read() and not a.force:
            errs.append(f'{i}: summary.md 已存在且非本工具產生（--force 覆寫）')
        else:
            open(sp, 'w', encoding='utf-8').write('\n'.join(S))
        ev = []
        if kns:
            ev.append(f'{mdn}:{min(x[1] for x in kns)}-{max(x[2] for x in kns)}')
            ev.append(f'summary.md:{ks}-{ke}')
        else:
            ev.append(f'summary.md:{use_line}')
        tri_rows[oid] = {
            'id': oid, 'path': folder, 'year': str(meta['year']), 'title_short': c['title_short'],
            'tier': c['tier'], 'blocks': c['blocks'], 'process_v': c['process_v'], 'reason': c['reason'],
            'evidence': f'summary.md:L{use_line}', 'dup_of': c.get('dup_of', ''), 'note': c.get('note', ''),
        }
        ct_rows[oid] = {
            'id': oid, 'symptoms': c['symptoms'], 'problems': c.get('problems', '-'),
            'key_numbers': '; '.join(x[0] for x in kns) or '-', 'relations': need_rel(c),
            'core_a': str(c['core_a']), 'core_a_reason': c['core_a_reason'], 'evidence': ';'.join(ev),
            'batch': ing[i]['batch'],
        }
        idx_rows.append((topic, f'| {oid} | {meta["authors"].replace(" et al.", "")} {meta["year"]} | {c["cat"]} | {c["highlight"]} | '
                                f'[`{mdn}`](./{folder.split("/")[-1]}/{mdn}) | [`images/`](./{folder.split("/")[-1]}/images/) |'))
    for e in errs:
        print('  ✗', e)
    for fn, rows in (('papers/triage/triage.tsv', tri_rows), ('papers/triage/core_tags.tsv', ct_rows)):
        p = os.path.join(ROOT, fn)
        L = open(p, encoding='utf-8').read().rstrip('\n').split('\n')
        hdr = L[0].split('\t')
        mk = lambda v: '\t'.join(str(v.get(h, '')).replace('\t', ' ').replace('\n', ' ') for h in hdr)
        seen, out = set(), [L[0]]
        for l in L[1:]:
            k = l.split('\t')[0]
            if k in rows and (fn.endswith('core_tags.tsv') or l.split('\t')[1] == rows[k]['path']):
                out.append(mk(rows[k]))
                seen.add(k)
            else:
                out.append(l)
        out += [mk(v) for k, v in rows.items() if k not in seen]
        open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')

    by = {}
    for t, row in idx_rows:
        by.setdefault(t, []).append(row)
    for t, rows in by.items():
        p = os.path.join(ROOT, 'papers', t, 'ai_readable', '00_CATALOG_INDEX.md')
        if not os.path.exists(p):
            print(f'  ・{t} 沒有 00_CATALOG_INDEX.md，索引列略過')
            continue
        txt = open(p, encoding='utf-8').read().split('\n')
        h = next(k for k, l in enumerate(txt) if l.startswith('|---'))
        e = next((k for k in range(h + 1, len(txt)) if not txt[k].startswith('| ')), len(txt))
        key = lambda l: l.split('|')[1].strip().strip('*')
        body = list(txt[h + 1:e])
        pos = {key(l): k for k, l in enumerate(body)}
        for r in rows:
            if key(r) in pos:
                body[pos[key(r)]] = r
            else:
                pos[key(r)] = len(body)
                body.append(r)
        head = [re.sub(r'(\*\*文獻總數\*\*：\D*?)\d+(\s*篇)', lambda m: f'{m.group(1)}{len(body)}{m.group(2)}', l, count=1) for l in txt[:h + 1]]
        tail = txt[e:]
        open(p, 'w', encoding='utf-8').write('\n'.join(head + body + tail))
    print(f'Wrote {len(tri_rows)} paper(s); errors: {len(errs)}' if en else f'寫入 {len(tri_rows)} 篇；錯誤 {len(errs)}')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
