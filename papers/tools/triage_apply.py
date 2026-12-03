#!/usr/bin/env python3
"""套用論文分級的刪除／合併決定。

用法（在 repo 根目錄）：
  python papers/tools/triage_apply.py --delete <id> ... --merge <dup_id> ... [--dry-run]
"""
import argparse, csv, datetime, glob, os, re, shutil, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TSV = os.path.join(ROOT, 'papers/triage/triage.tsv')
REDIR = os.path.join(ROOT, 'papers/triage/REDIRECTS.md')


def load():
    rows = list(csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t'))
    by = {}
    for r in rows:
        r['path'] = r['path'].strip('`')
        by.setdefault(r['id'], r)
    return rows, by


def full_md(p):
    fs = [f for f in glob.glob(os.path.join(ROOT, p, '*.md')) if not f.endswith('summary.md')]
    return max(fs, key=lambda f: sum(1 for _ in open(f, encoding='utf-8', errors='ignore'))) if fs else None


def lines(f):
    return sum(1 for _ in open(f, encoding='utf-8', errors='ignore')) if f else 0


def remove_folder(rel_path, dry=False):
    full = os.path.join(ROOT, rel_path)
    if (os.path.isdir(os.path.join(ROOT, '.git'))):
        print('  git rm -r -q', rel_path)
        if not dry:
            subprocess.run(['git', 'rm', '-r', '-q', rel_path], cwd=ROOT, check=True, capture_output=True)
    else:
        print('  rm -rf', rel_path)
        if not dry and os.path.isdir(full):
            shutil.rmtree(full)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--delete', nargs='*', default=[])
    ap.add_argument('--merge', nargs='*', default=[])
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    rows, by = load()
    today = datetime.date.today().isoformat()
    redir, removed = [], []
    for i in a.delete:
        r = by[i]
        print(f'刪除 {i}: {r["path"]}')
        remove_folder(r['path'], dry=a.dry_run)
        redir.append((i, r['path'], '刪除（分級 noise）'))
        removed.append(os.path.basename(r['path']))
    for i in a.merge:
        r = by[i]
        k = by[r['dup_of']]
        fd, fk = full_md(r['path']), full_md(k['path'])
        ld, lk = lines(fd), lines(fk)
        note = f'合併進 {k["id"]}（`{k["path"]}`）'
        if fd and ld > 1.2 * lk:
            kname = os.path.basename(k['path'])
            dst = os.path.join(ROOT, k['path'], f'{kname}_FullText_alt.md')
            txt = open(fd, encoding='utf-8', errors='ignore').read()
            txt = re.sub(r'\]\((\./)?images/', '](images_alt/', txt)
            txt = re.sub(r'src="(\./)?images/', 'src="images_alt/', txt)
            print(f'合併 {i} → {k["id"]}：全文 {ld} 行 > {lk} 行，搬入 {os.path.relpath(dst, ROOT)}')
            if not a.dry_run:
                open(dst, 'w', encoding='utf-8').write(txt)
                src_img = os.path.join(ROOT, r['path'], 'images')
                if os.path.isdir(src_img):
                    shutil.copytree(src_img, os.path.join(ROOT, k['path'], 'images_alt'), dirs_exist_ok=True)
                sm = os.path.join(ROOT, k['path'], 'summary.md')
                if os.path.exists(sm):
                    with open(sm, 'a', encoding='utf-8') as f:
                        f.write(f'\n- **較完整全文（{today} 合併自重複收錄 `{i}`，{ld} 行；圖在 `images_alt/`）**：'
                                f'[`{os.path.basename(dst)}`](./{os.path.basename(dst)})\n')
            note += f'；全文 {ld} 行搬入 `{os.path.basename(dst)}`'
        else:
            print(f'合併 {i} → {k["id"]}：保留方全文較完整，直接刪')
        remove_folder(r['path'], dry=a.dry_run)
        redir.append((i, r['path'], note))
        removed.append(os.path.basename(r['path']))
    if not a.dry_run and redir:
        with open(REDIR, 'a', encoding='utf-8') as f:
            for i, p, n in redir:
                f.write(f'| `{i}` | `{p}` | {n} | {today} |\n')


if __name__ == '__main__':
    main()
