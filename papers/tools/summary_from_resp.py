#!/usr/bin/env python3
"""papers/tools/summary_from_resp.py — 由輔助 AI 核對回覆產生各篇 summary.md。

輸入：
  resp   輔助 AI 回覆（每篇一段 `#### <ID>（…）：…`，含【原文】【推論】分級）
  --map  入庫對照表（papers/triage/ingest_*.tsv）
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib_config as cfg  # noqa: E402

REPO = cfg.ROOT


def sections(resp: str) -> dict:
    out, cur, buf = {}, None, []
    for line in resp.splitlines():
        m = re.match(r'^#### ([A-Za-z0-9_-]+)[（(]', line)
        if m or (cur and re.match(r'^#{2,3} ', line)):
            if cur:
                out[cur] = '\n'.join(buf).strip()
            cur, buf = (m.group(1) if m else None), []
            continue
        if cur:
            buf.append(line)
    if cur:
        out[cur] = '\n'.join(buf).strip()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('resp')
    ap.add_argument('--map', required=True)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--fix-core', action='store_true', help='把 core_tags.tsv 這些 ID 的 evidence 改成 summary.md 行號')
    a = ap.parse_args()
    resp_path = Path(a.resp)
    secs = sections(resp_path.read_text(encoding='utf-8'))
    rows = list(csv.DictReader(open(a.map, encoding='utf-8'), delimiter='\t'))
    tri = {r['id']: r for r in csv.DictReader(open(REPO / 'papers/triage/triage.tsv', encoding='utf-8'), delimiter='\t')}
    ev = {}
    proj = cfg.project_name()
    for r in rows:
        i, folder = r['id'], REPO / r['folder']
        name = folder.name
        t = tri.get(i, {})
        body = secs.get(i, '（回覆裡沒有這篇的核對段）')
        lines = [
            '# 文獻速覽卡片 (AI Quick Reference)',
            '',
            '## 基本資訊',
            f'- **編號 (ID)**：{i}',
            f'- **標題**：{r["title"]}',
            f'- **作者**：{r["first_author"]} et al.',
            f'- **發表場合 / 出處**：{r["venue"]} ({r["year"]})，DOI `{r["doi"]}`',
            f'- **分級**：tier={t.get("tier", "?")}，blocks={t.get("blocks", "?")}，條件={t.get("process_v", "?")}',
            f'- **來源**：批次 {r["batch"]}',
            f'- **原始文獻 (易讀版全文)**：[`{name}.md`](./{name}.md)',
            '',
            f'## 與 {proj} 研究關聯與對應',
            t.get('reason', ''),
            '',
            f'## 原文核對（`{resp_path.name}`；引句待 `check_core_tags.py` 對本文驗）',
        ]
        start = len(lines) + 1
        lines += body.splitlines()
        end = len(lines)
        lines += [
            '',
            '## AI 易讀檔案清單',
            f'- `{name}.md`：全文，每頁 `=== p.N ===`',
            '- `images/`：figNN.png／tableNN.png 自動切圖',
            '- `meta.yaml`：書目、頁數、PDF sha256 與封存位置',
            '',
        ]
        ev[i] = f'summary.md:{start}-{end}'
        f = folder / 'summary.md'
        if f.exists() and not a.force:
            print(f'{i}: summary.md 已存在，跳過')
            continue
        folder.mkdir(parents=True, exist_ok=True)
        f.write_text('\n'.join(lines), encoding='utf-8')
        print(f'{i}: {f.relative_to(REPO)}（核對段 {ev[i]}）')
    if a.fix_core:
        p = REPO / 'papers/triage/core_tags.tsv'
        out = []
        for line in p.read_text(encoding='utf-8').splitlines():
            c = line.split('\t')
            if c[0] in ev and len(c) > 7:
                c[7] = ev[c[0]]
            out.append('\t'.join(c))
        p.write_text('\n'.join(out) + '\n', encoding='utf-8')
        print(f'core_tags.tsv evidence 已改寫 {len(ev)} 個 ID')


if __name__ == '__main__':
    main()
