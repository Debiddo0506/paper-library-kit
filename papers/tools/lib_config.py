#!/usr/bin/env python3
"""共用設定載入器：讀取專案根目錄下的 config/paper_config.yaml。"""
import os
import re
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "paper_config.yaml"


def year_int(y):
    """Parse a year field to int; return None for "n.d.", blanks or anything not starting with digits."""
    m = re.match(r"\s*(\d+)", str(y or ""))
    return int(m.group(1)) if m else None


def year_desc(y):
    """Sort key: newest year first, unparseable years (e.g. "n.d.") last."""
    v = year_int(y)
    return (0, -v) if v is not None else (1, 0)


def _strip_val(v: str):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [_strip_val(x) for x in v[1:-1].split(",") if x.strip()]
    if v.isdigit():
        return int(v)
    return v


def parse_simple_kv(text: str) -> dict:
    """極簡單層 YAML key: value 解析器（無 pyyaml 時給 meta.yaml 使用）。"""
    out = {}
    for ln in text.splitlines():
        s = ln.split("#", 1)[0].strip()
        if not s or ":" not in s:
            continue
        k, v = s.split(":", 1)
        out[k.strip()] = _strip_val(v)
    return out


def _parse_config_fallback(text: str) -> dict:
    """無 pyyaml 時的 paper_config.yaml 基本解析器（支援標量、list、dict、themes）。"""
    out, sec, cur_theme = {}, None, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        s = line.strip()
        if indent == 0 and ":" in s:
            k, v = s.split(":", 1)
            k, v = k.strip(), v.strip()
            cur_theme = None
            if v:
                out[k] = _strip_val(v)
                sec = None
            else:
                out[k] = [] if k in ("topics", "themes", "vocab") else {}
                sec = k
        elif sec == "themes":
            if s.startswith("- "):
                cur_theme = {}
                out["themes"].append(cur_theme)
                s = s[2:].strip()
            if cur_theme is not None and ":" in s:
                k, v = s.split(":", 1)
                cur_theme[k.strip()] = _strip_val(v)
        elif sec in ("topics", "vocab") and s.startswith("- "):
            out[sec].append(_strip_val(s[2:]))
        elif sec in ("folder_theme", "aliases", "retag_keywords") and ":" in s:
            k, v = s.split(":", 1)
            out[sec][k.strip()] = _strip_val(v)
    return out


def load_config() -> dict:
    if CONFIG_PATH.exists():
        txt = CONFIG_PATH.read_text(encoding="utf-8")
        if yaml:
            data = yaml.safe_load(txt) or {}
            if isinstance(data, dict):
                return data
        return _parse_config_fallback(txt)
    return {}


def project_name() -> str:
    return str(load_config().get("project_name") or ROOT.name)


def problems_path() -> Path:
    rel = load_config().get("problems_file") or "docs/research_problems.md"
    return ROOT / rel


def cards_dir() -> Path | None:
    rel = (load_config().get("cards_dir") or "").strip()
    return (ROOT / rel) if rel else None


def pdf_archive_dir() -> Path:
    cfg = load_config()
    if os.name == "nt":
        raw = cfg.get("pdf_archive_dir_win") or "~/Desktop/my_papers_pdf"
    else:
        raw = cfg.get("pdf_archive_dir_unix") or "~/Desktop/my_papers_pdf"
    return Path(os.path.expanduser(str(raw)))


def topics() -> list[str]:
    t = load_config().get("topics")
    if isinstance(t, list) and t:
        return [str(x) for x in t]
    p_dir = ROOT / "papers"
    if p_dir.exists():
        found = sorted(
            d.name for d in p_dir.iterdir()
            if d.is_dir() and d.name not in ("tools", "triage")
        )
        if found:
            return found
    return ["general"]


def default_thesis_head() -> str:
    return str(load_config().get("default_thesis_head") or "`docs/research_problems.md` 研究問題與方法比較")


def themes() -> list[tuple[str, str, set[str]]]:
    raw = load_config().get("themes")
    if isinstance(raw, list) and raw:
        out = []
        for item in raw:
            key = str(item.get("key") or "other")
            name = str(item.get("name") or key)
            blks = {str(b) for b in (item.get("blocks") or [])}
            out.append((key, name, blks))
        return out
    return [
        ("theory", "理論與架構", {"architecture", "theory", "survey", "benchmark"}),
        ("method", "核心方法／演算法", {"algorithm", "modeling", "optimization", "control"}),
        ("impl", "實作與系統驗證", {"implementation", "hardware", "deployment", "measurement"}),
    ]


def folder_theme() -> dict[str, str]:
    raw = load_config().get("folder_theme")
    return {str(k): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}


def vocab_set() -> set[str]:
    raw = load_config().get("vocab")
    base = {str(x).strip() for x in raw if str(x).strip()} if isinstance(raw, list) else set()
    return base | {"none"}


def alias_map() -> dict[str, str]:
    raw = load_config().get("aliases")
    return {str(k).lower(): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}


def retag_keywords() -> dict[str, str]:
    raw = load_config().get("retag_keywords")
    return {str(k): str(v) for k, v in raw.items()} if isinstance(raw, dict) else {}


def get_lang(explicit: str | None = None) -> str:
    raw = (explicit or os.environ.get("PLK_LANG") or str(load_config().get("lang") or "")).strip().lower()
    if raw in ("en", "en-us", "en-gb", "english"):
        return "en"
    return "zh-TW"

