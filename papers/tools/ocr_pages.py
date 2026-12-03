#!/usr/bin/env python3
"""掃描頁補 OCR：把 ai_readable md 裡沒有文字層的頁（`=== p.N ===` 後幾乎空白）換成 tesseract OCR 文字。

用法：python papers/tools/ocr_pages.py <PDF> <ai_readable md> [--min-chars 300] [--dpi 300] [--dry-run]
  - 逐頁量 pdftotext 字數，少於 --min-chars 的頁才 OCR（有文字層的頁不動）。
  - 需要系統安裝 pdftoppm（poppler-utils）與 tesseract（tesseract-ocr）。
"""
import argparse, re, subprocess, sys, tempfile


def page_chars(pdf, p):
    return len(subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), pdf, '-'],
                              capture_output=True, text=True).stdout.strip())


def keep(line):
    s = line.strip()
    if len(s) < 4:
        return False
    alpha = sum(ch.isalpha() for ch in s)
    return alpha >= 3 and alpha / len(s) >= 0.5


def ocr(pdf, p, dpi, tmp):
    base = f'{tmp}/p{p}'
    subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-png', '-f', str(p), '-l', str(p), '-singlefile', pdf, base], check=True)
    subprocess.run(['tesseract', base + '.png', base, '-l', 'eng', '--psm', '1'], check=True, capture_output=True)
    raw = open(base + '.txt', encoding='utf-8').read().split('\n')
    out, blank = [], False
    for l in raw:
        if not l.strip():
            if not blank and out:
                out.append('')
            blank = True
        elif keep(l):
            out.append(l.rstrip())
            blank = False
    return '\n'.join(out).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('md')
    ap.add_argument('--min-chars', type=int, default=300)
    ap.add_argument('--dpi', type=int, default=300)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    txt = open(a.md, encoding='utf-8').read()
    parts = re.split(r'(?m)^(=== p\.(\d+) ===)\n', txt)
    head, out, done = parts[0], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(1, len(parts), 3):
            mk, n, body = parts[i], int(parts[i + 1]), parts[i + 2]
            if page_chars(a.pdf, n) < a.min_chars and '（OCR' not in body:
                t = ocr(a.pdf, n, a.dpi, tmp)
                body = f'（OCR：tesseract {a.dpi} dpi；原頁無文字層，圖內標註已濾除，式子與數字引用前對照 images/）\n\n{t}\n\n'
                done.append((n, len(t)))
            out.append(f'{mk}\n{body}')
    print('OCR 頁：', ', '.join(f'p.{n}（{c} 字）' for n, c in done) or '無')
    if not a.dry_run and done:
        open(a.md, 'w', encoding='utf-8').write(head + ''.join(out))


if __name__ == '__main__':
    sys.exit(main())
