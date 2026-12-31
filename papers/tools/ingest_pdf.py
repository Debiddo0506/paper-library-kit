#!/usr/bin/env python3
"""
papers/tools/ingest_pdf.py — 新下載的論文 PDF 入庫轉檔（在本機跑；原始 PDF 不進 Git repo）

做的事（每篇）：
  1. 依對照表（--map，欄位：id, folder, batch, doi, first_author, year, venue, title）
     用「DOI 出現在前 2 頁文字或檔名」→「標題字詞重疊」把 PDF 對回 ID。
  2. 轉 AI 易讀版 <folder>/<folder>.md：YAML 檔頭、每頁 `=== p.N ===`、去常見浮水印；
     有 pymupdf4llm 用它（雙欄排版較準），漏字或失敗時退回 PyMuPDF 依欄位排序的文字區塊。
  3. 圖表：找 "Fig. N"／"TABLE N" 圖說，切出同欄區域存 images/figNN.png、tableNN.png（150 DPI）；
     切不出來就存整頁。md 內在該頁末尾加連結。`--pages` 另存 pages/（gitignore，不進 repo）。
  4. 寫 meta.yaml（含 pdf_sha256、pdf_location）；summary.md 已存在就不動。
  5. PDF 搬到 <封存根>/<topic>/pdf/，並在 papers/PDF_MANIFEST.csv 追加一列。

用法：
  python papers/tools/ingest_pdf.py --map papers/triage/ingest_b1.tsv --dry-run
  python papers/tools/ingest_pdf.py --map papers/triage/ingest_b1.tsv --src wanted_batch1
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib_config as cfg  # noqa: E402

REPO = cfg.ROOT
DPI = 150

WATERMARKS = [
    r'Authorized licensed use limited to:.*?Restrictions apply\.',
    r'©\s*\d{4}\s*IEEE\.?\s*Personal use is permitted.*?information\.',
    r'\d{4}-\d{3}[\dX]\s*©\s*\d{4}\s*IEEE\.?',
    r'978-[\d-]+/\d+/\$\d+\.\d+\s*©\s*\d{4}\s*IEEE',
    r'Downloaded on [A-Z][a-z]+ \d{1,2},\s*\d{4} at [\d:]+ UTC from IEEE Xplore\.?',
]


def clean(text: str) -> str:
    for p in WATERMARKS:
        text = re.sub(p, '', text, flags=re.IGNORECASE | re.DOTALL)
    return re.sub(r'===\s*p\.?\s*(\d+)\s*===', r'= p.\1 =', text)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def tokens(s: str) -> set:
    return {w for w in re.findall(r'[a-z0-9]+', s.lower()) if len(w) >= 4}


def doi_key(doi: str) -> str:
    return re.sub(r'[^a-z0-9]', '', doi.lower())


def load_map(path: Path) -> list:
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def match_pdf(pdf: Path, rows: list):
    try:
        doc = fitz.open(pdf)
        head = ' '.join(doc[i].get_text() for i in range(min(2, len(doc))))
        head += ' ' + (doc.metadata.get('title') or '') + ' ' + (doc.metadata.get('subject') or '')
        doc.close()
    except Exception as e:
        return None, f'打不開：{e}', 0
    head_k = re.sub(r'[^a-z0-9]', '', head.lower())
    name_k = re.sub(r'[^a-z0-9]', '', pdf.stem.lower())
    for r in rows:
        k = doi_key(r['doi'])
        parts_doi = r['doi'].split('/', 1)
        suffix = doi_key(parts_doi[1]) if len(parts_doi) > 1 else k
        last = doi_key(r['doi'].rstrip('/').rsplit('/', 1)[-1])
        if (len(k) >= 6 and k in head_k) or (len(suffix) >= 8 and suffix in name_k) or ('/' in r['doi'] and len(last) >= 6 and last in name_k):
            return r, 'DOI', 1.0
    ht = tokens(head) | tokens(pdf.stem.replace('_', ' '))
    best, best_rank = None, (0.0, 0)
    for r in rows:
        tt = tokens(r['title'])
        common = len(tt & ht)
        s = common / max(1, len(tt))
        rank = (s, common)
        if rank > best_rank:
            best_rank, best = rank, r
    score = best_rank[0]
    if score >= 0.7:
        return best, '標題', score
    return None, f'對不上（最接近 {best["id"] if best else "-"}，標題重疊 {score:.2f}）', score


def block_text(page) -> str:
    w = page.rect.width
    blocks = [b for b in page.get_text('blocks') if b[6] == 0 and b[4].strip()]

    def key(b):
        col = 0 if (b[2] - b[0]) > 0.6 * w else (1 if b[0] < w / 2 else 2)
        return (col, b[1])
    blocks.sort(key=key)
    return '\n\n'.join(b[4].strip() for b in blocks)


def page_texts(doc, pdf: Path) -> list:
    out = [block_text(page) for page in doc]
    try:
        import pymupdf4llm
        chunks = pymupdf4llm.to_markdown(str(pdf), page_chunks=True, show_progress=False)
        texts = [c['text'] if isinstance(c, dict) else str(c) for c in chunks]
        if len(texts) == len(doc):
            n_fb = 0
            for i, t in enumerate(texts):
                if len(t.split()) < 0.5 * len(out[i].split()):
                    n_fb += 1
                else:
                    out[i] = t
            if n_fb:
                print(f'    （{n_fb}/{len(doc)} 頁 pymupdf4llm 漏字，改用區塊排序）')
            return out
    except Exception as e:
        print(f'    （pymupdf4llm 不可用或失敗：{type(e).__name__}，改用區塊排序）')
    return out


ROMAN = {'i': 1, 'v': 5, 'x': 10, 'l': 50}


def roman(s: str):
    s = s.lower()
    if not s or any(c not in ROMAN for c in s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = ROMAN[c]
        total += -v if i + 1 < len(s) and ROMAN[s[i + 1]] > v else v
    return total


CAP_FIG = re.compile(r'^\s*(?:Fig\.?|Figure)\s*(\d+)\s*(?:[.:]|\s+|$)', re.IGNORECASE)
CAP_TAB = re.compile(r'^\s*TABLE\s+([IVXL]+|\d+)\b', re.IGNORECASE)


def body_block(b) -> bool:
    txt = b[4].strip()
    return len(txt) > 180 or txt.count('\n') >= 3


def _compute_figure_bounds(
    kind: str,
    caption_box,
    blocks: list,
    page_width: float,
    page_height: float,
    margin: float = 36.0,
    panel_gap: float = 28.0,
) -> tuple[float, float, float, float]:
    """Compute column-aware, multi-panel-friendly crop bounds for a figure or table."""
    b0, b1, b2, b3 = caption_box[0], caption_box[1], caption_box[2], caption_box[3]
    mid_x = page_width / 2.0
    cap_width = b2 - b0
    crosses_mid = (b0 < mid_x - 8.0) and (b2 > mid_x + 8.0)
    wide = (cap_width > 0.55 * page_width) or crosses_mid

    if wide:
        x0, x1 = margin, page_width - margin
    elif b0 < mid_x:
        x0, x1 = margin, mid_x
    else:
        x0, x1 = mid_x, page_width - margin

    candidates = [
        o for o in blocks
        if o is not caption_box and body_block(o)
    ]

    if not wide:
        near_caption = [
            o for o in candidates
            if (kind == "fig" and (b1 - 240.0) <= o[3] <= b1 + 8.0)
            or (kind == "table" and b3 - 8.0 <= o[1] <= (b3 + 240.0))
        ]
        if any((o[0] < mid_x - 12.0) and (o[2] > mid_x + 12.0) for o in near_caption):
            x0, x1 = margin, page_width - margin
            wide = True

    same_col = [
        o for o in candidates
        if wide or (o[0] < x1 and o[2] > x0)
    ]

    if kind == "fig":
        above = sorted(
            (o for o in same_col if o[3] <= b1 + 1.0),
            key=lambda o: o[3],
            reverse=True,
        )
        if not above:
            return x0, margin, x1, b3

        y1 = b3
        y0 = above[0][1]
        prev_top = above[0][1]
        for o in above[1:]:
            if (prev_top - o[3]) <= panel_gap:
                y0 = min(y0, o[1])
                prev_top = o[1]
            else:
                break
        return x0, max(margin, y0), x1, y1

    below = sorted(
        (o for o in same_col if o[1] >= b3 - 1.0),
        key=lambda o: o[1],
    )
    if not below:
        return x0, b1, x1, page_height - margin

    y0 = b1
    y1 = below[0][3]
    prev_bottom = below[0][3]
    for o in below[1:]:
        if (o[1] - prev_bottom) <= panel_gap:
            y1 = max(y1, o[3])
            prev_bottom = o[3]
        else:
            break
    return x0, y0, x1, min(page_height - margin, y1)


def crop_figures(doc, images: Path, dry: bool) -> dict:
    done, links = set(), {}
    for pi, page in enumerate(doc):
        W, H = page.rect.width, page.rect.height
        blocks = [b for b in page.get_text('blocks') if b[6] == 0 and b[4].strip()]
        for b in blocks:
            txt = b[4].strip()
            mf = mt = None
            for ln in txt.split('\n'):
                mf, mt = CAP_FIG.match(ln), CAP_TAB.match(ln)
                if mf or mt:
                    txt = txt[txt.index(ln):]
                    break
            if not (mf or mt):
                continue
            if mf:
                n, kind = int(mf.group(1)), 'fig'
            else:
                g = mt.group(1)
                n, kind = (int(g) if g.isdigit() else roman(g)), 'table'
            if not n or (kind, n) in done:
                continue
            x0, y0, x1, y1 = _compute_figure_bounds(kind, b, blocks, W, H)
            clip = fitz.Rect(x0, y0, x1, y1)
            if clip.height < 40 or clip.width < 80:
                clip = page.rect
            name = f'{kind}{n:02d}.png'
            if not dry:
                page.get_pixmap(dpi=DPI, clip=clip).save(images / name)
            done.add((kind, n))
            links.setdefault(pi, []).append((name, txt.split('\n')[0][:120]))
    return links

GENERIC = re.compile(r'^(preview-|1-s2\.0-|s\d{5}-|\d+$|document|download|fulltext)', re.IGNORECASE)


def ingest(pdf: Path, r: dict, root: Path, args) -> dict:
    folder = REPO / r['folder']
    name = folder.name
    md = folder / f'{name}.md'
    if md.exists() and not args.force:
        print(f'  {r["id"]}：{md.name} 已存在，跳過（--force 覆寫）')
        return {}
    doc = fitz.open(pdf)
    npages = len(doc)
    dest_name = (name.split('_', 1)[1] + '.pdf') if GENERIC.match(pdf.stem) else pdf.name
    topic = Path(r['folder']).parts[1]
    dest = root / topic / 'pdf' / dest_name
    images = folder / 'images'
    if not args.dry_run:
        images.mkdir(parents=True, exist_ok=True)
    texts = page_texts(doc, pdf)
    links = crop_figures(doc, images, args.dry_run)
    title = r['title'].replace('"', "'")
    authors = f'{r["first_author"]} et al.'
    parts = [
        '---',
        f'title: "{title}"',
        f'reference_id: "{r["id"]}"',
        f'authors: "{authors}"',
        f'venue: "{r["venue"]}"',
        f'year: "{r["year"]}"',
        f'doi: "{r["doi"]}"',
        f'batch: "{r["batch"]}"',
        '---',
        '',
        f'# [{r["id"]}] {r["title"]}',
        '',
        f'> {authors} ({r["year"]}). *{r["venue"]}*. DOI: `{r["doi"]}`；原 PDF：`{topic}/pdf/{dest_name}`（{npages} 頁）。'
        ' 由 `papers/tools/ingest_pdf.py` 自動轉出，圖表為自動切圖（切不準時為整頁）。',
        '',
    ]
    for i, t in enumerate(texts):
        parts.append(f'=== p.{i + 1} ===')
        parts.append('')
        parts.append(clean(t).strip())
        for nm, cap in links.get(i, []):
            parts.append('')
            parts.append(f'![{cap}](images/{nm})')
        parts.append('')
    nfig = sum(len(v) for v in links.values())
    if args.dry_run:
        print(f'  {r["id"]}：{npages} 頁、切出 {nfig} 張圖表 → {name}/（dry-run 不寫檔）')
        doc.close()
        return {}
    md.write_text('\n'.join(parts), encoding='utf-8')
    if args.pages:
        (folder / 'pages').mkdir(exist_ok=True)
        for i, page in enumerate(doc):
            page.get_pixmap(dpi=DPI).save(folder / 'pages' / f'page_{i + 1:03d}.png')
    doc.close()
    digest = sha256(pdf)
    yv = int(r['year']) if r['year'].isdigit() else '"%s"' % r['year']
    (folder / 'meta.yaml').write_text(
        f'title: "{title}"\nauthors: "{authors}"\nvenue: "{r["venue"]}"\nyear: {yv}\n'
        f'doi: "{r["doi"]}"\npages: {npages}\npdf_file: "{dest_name}"\npdf_sha256: "{digest}"\n'
        f'pdf_location: "{topic}/pdf/{dest_name}"\n', encoding='utf-8')
    size = pdf.stat().st_size
    dest.parent.mkdir(parents=True, exist_ok=True)
    if pdf.resolve() != dest.resolve():
        if dest.exists():
            print(f'    ⚠ {dest} 已存在，不覆蓋，保留來源檔')
        elif args.copy:
            shutil.copy2(pdf, dest)
        else:
            shutil.move(str(pdf), dest)
    print(f'  {r["id"]}：{npages} 頁、{nfig} 張圖表 → {name}/；PDF → {topic}/pdf/{dest_name}')
    return {'rel_path': f'{topic}/pdf/{dest_name}', 'size_bytes': size, 'sha256': digest,
            'status': f'{r["batch"]}→{r["id"]}'}


_ARXIV_ID_RE = re.compile(r'(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)', re.I)


def normalize_arxiv_id(raw: str) -> str:
    s = raw.strip()
    if s.lower().startswith('arxiv:'):
        s = s.split(':', 1)[1].strip()
    s = re.sub(r'\.pdf$', '', s, flags=re.I)
    m = _ARXIV_ID_RE.search(s)
    if not m:
        raise ValueError(f'Unrecognized arXiv ID or URL: {raw}')
    return m.group(1)


def parse_arxiv_atom(xml_text: str) -> list[dict]:
    ns = {'atom': 'http://www.w3.org/2005/Atom'}
    root = ET.fromstring(xml_text)
    out = []
    for entry in root.findall('atom:entry', ns):
        id_url = (entry.findtext('atom:id', '', ns) or '').strip()
        arxiv_id = normalize_arxiv_id(id_url) if id_url else ''
        title = re.sub(r'\s+', ' ', (entry.findtext('atom:title', '', ns) or '').strip())
        if not title or title == 'Error':
            continue
        authors = [re.sub(r'\s+', ' ', (a.findtext('atom:name', '', ns) or '').strip()) for a in entry.findall('atom:author', ns)]
        first_author = authors[0].split()[-1] if authors and authors[0].split() else 'Unknown'
        published = (entry.findtext('atom:published', '', ns) or '')[:4]
        base_id = re.sub(r'v\d+$', '', arxiv_id)
        out.append({
            'arxiv_id': arxiv_id,
            'doi': f'10.48550/arxiv.{base_id}'.lower(),
            'title': title,
            'authors': '; '.join(authors) or 'Unknown',
            'first_author': first_author,
            'year': published,
            'venue': 'arXiv',
            'pdf_url': f'https://arxiv.org/pdf/{arxiv_id}.pdf',
        })
    return out


def _slug_words(title: str, n: int = 3) -> str:
    ws = [w for w in re.findall(r'[A-Za-z0-9]+', title) if len(w) >= 2]
    return ''.join(w.capitalize() for w in ws[:n]) or 'Paper'


def fetch_arxiv(items: list[str], topic: str, prefix: str, root: Path, map_path: Path | None, dry_run: bool) -> list[tuple[Path, dict]]:
    ids = [normalize_arxiv_id(x) for x in items]
    url = 'https://export.arxiv.org/api/query?id_list=' + urllib.parse.quote(','.join(ids))
    req = urllib.request.Request(url, headers={'User-Agent': 'paper-library-kit/0.2'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        metas = parse_arxiv_atom(resp.read().decode('utf-8'))
    if not metas:
        raise RuntimeError(f'No arXiv metadata found for: {", ".join(ids)}')

    dest_tsv = map_path or (REPO / 'papers/triage/ingest_arxiv.tsv')
    existing_rows = load_map(dest_tsv) if dest_tsv.is_file() else []
    used_ids = {r['id'] for r in existing_rows}
    triage_p = REPO / 'papers/triage/triage.tsv'
    if triage_p.is_file():
        used_ids |= {r['id'] for r in load_map(triage_p)}

    inbox = root / 'inbox'
    if not dry_run:
        inbox.mkdir(parents=True, exist_ok=True)
    idx, plan, added_rows = 1, [], []
    for k, m in enumerate(metas, 1):
        while f'{prefix}{idx:02d}' in used_ids:
            idx += 1
        pid = f'{prefix}{idx:02d}'
        used_ids.add(pid)
        au_tok = re.sub(r'[^A-Za-z0-9]+', '', m['first_author']) or 'Author'
        folder_name = f"{pid}_{au_tok}_arXiv{m['year']}_{_slug_words(m['title'])}"
        rel_folder = f'papers/{topic}/ai_readable/{folder_name}'
        row = {
            'id': pid,
            'folder': rel_folder,
            'batch': f'arxiv#{k:02d}',
            'doi': m['doi'],
            'first_author': m['first_author'],
            'year': m['year'],
            'venue': 'arXiv',
            'title': m['title'],
        }
        added_rows.append(row)
        pdf_path = inbox / f"{m['arxiv_id'].replace('/', '_')}.pdf"
        if dry_run:
            print(f"  [dry-run] {pid} <- {m['pdf_url']} -> {rel_folder}")
            continue
        if not pdf_path.exists():
            preq = urllib.request.Request(m['pdf_url'], headers={'User-Agent': 'paper-library-kit/0.2'})
            with urllib.request.urlopen(preq, timeout=60) as presp:
                pdf_path.write_bytes(presp.read())
        fdir = REPO / rel_folder
        (fdir / 'images').mkdir(parents=True, exist_ok=True)
        yv = int(m['year']) if m['year'].isdigit() else json.dumps(m['year'])
        (fdir / 'meta.yaml').write_text(
            f"title: {json.dumps(m['title'], ensure_ascii=False)}\n"
            f"authors: {json.dumps(m['authors'], ensure_ascii=False)}\n"
            f"venue: \"arXiv\"\nyear: {yv}\ndoi: {json.dumps(m['doi'])}\n",
            encoding='utf-8',
        )
        plan.append((pdf_path, row))

    if added_rows and not dry_run:
        dest_tsv.parent.mkdir(parents=True, exist_ok=True)
        hdr = ['id', 'folder', 'batch', 'doi', 'first_author', 'year', 'venue', 'title']
        with open(dest_tsv, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=hdr, delimiter='\t')
            w.writeheader()
            w.writerows(existing_rows + added_rows)
    return plan


def main():
    topics = cfg.topics()
    default_topic = topics[0] if topics else 'general'
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('root', nargs='?', default=str(cfg.pdf_archive_dir()), help='Local PDF archive root (default from paper_config.yaml)')
    ap.add_argument('--src', nargs='*', default=['inbox', 'wanted_batch1'], help='Source subfolders under archive root')
    ap.add_argument('--map', default=None, help='Ingest mapping TSV (e.g. papers/triage/ingest_b1.tsv)')
    ap.add_argument('--arxiv', nargs='+', default=None, help='Fetch arXiv paper(s) by ID or URL directly')
    ap.add_argument('--topic', default=default_topic, help=f'Target topic for --arxiv imports (default: {default_topic})')
    ap.add_argument('--prefix', default='A', help='ID prefix for --arxiv imports (default: A)')
    ap.add_argument('--dry-run', action='store_true', help='Preview plan without writing files or moving PDFs')
    ap.add_argument('--force', action='store_true', help='Overwrite existing Markdown')
    ap.add_argument('--copy', action='store_true', help='Copy PDF instead of moving')
    ap.add_argument('--pages', action='store_true', help='Render 150 DPI full pages to pages/ (gitignored)')
    ap.add_argument('--only', nargs='*', help='Process only these paper IDs')
    args = ap.parse_args()

    if not args.map and not args.arxiv:
        ap.error('Provide --map <ingest.tsv> or --arxiv <ID_or_URL...>')

    root = Path(args.root)
    if args.arxiv:
        plan = fetch_arxiv(args.arxiv, args.topic, args.prefix, root, Path(args.map) if args.map else None, args.dry_run)
        if args.dry_run:
            return
        if fitz is None:
            print('Downloaded arXiv PDF(s) and wrote ingest_arxiv.tsv. Install `pip install "paper-library-kit[pdf]"` to extract Markdown/figures.')
            return
    else:
        if fitz is None:
            sys.exit('PDF conversion requires pymupdf: run `pip install "paper-library-kit[pdf]"`')
        rows = load_map(Path(args.map))
        if args.only:
            rows = [r for r in rows if r['id'] in args.only]
        pdfs = []
        for s in args.src:
            d = root / s
            if not d.is_dir():
                print(f'⚠ 找不到來源資料夾 {d}')
                continue
            pdfs += sorted(d.glob('*.pdf'))
        print(f'來源 PDF {len(pdfs)} 個（來自 {root}）；對照表 {len(rows)} 篇')

        plan, used, bad = [], {}, []
        for p in pdfs:
            r, how, sc = match_pdf(p, rows)
            if r is None:
                bad.append(f'{p.name}：{how}')
            elif r['id'] in used:
                bad.append(f'{p.name}：和 {used[r["id"]]} 都對到 {r["id"]}')
            else:
                used[r['id']] = p.name
                plan.append((p, r))
                print(f'  {r["id"]:4s} ← {p.name}（{how}{"" if how == "DOI" else f" {sc:.2f}"}）')
        missing = [r['id'] for r in rows if r['id'] not in used]
        if bad:
            print('⚠ 對不上的 PDF：\n  ' + '\n  '.join(bad))
        if missing:
            print(f'⚠ 對照表裡沒找到 PDF 的 ID：{" ".join(missing)}')
        if bad and not args.dry_run and not args.only:
            print('有對不上的 PDF：先處理再跑；只處理對上的用 --only <ID…>')
            sys.exit(1)

    print('\n開始轉檔' + ('（dry-run）' if args.dry_run else ''))
    new_rows = [x for x in (ingest(p, r, root, args) for p, r in plan) if x]

    if new_rows:
        man = REPO / 'papers/PDF_MANIFEST.csv'
        have = {line.split(',', 1)[0] for line in man.read_text(encoding='utf-8').splitlines()} if man.exists() else set()
        new_file = not man.exists()
        with open(man, 'a', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['rel_path', 'size_bytes', 'sha256', 'status'])
            if new_file:
                w.writeheader()
            for x in new_rows:
                if x['rel_path'] not in have:
                    w.writerow(x)
        print(f'\nPDF_MANIFEST.csv 追加 {len(new_rows)} 列。下一步：')
        print('  python papers/tools/check_ai_readable.py')


if __name__ == '__main__':
    main()
