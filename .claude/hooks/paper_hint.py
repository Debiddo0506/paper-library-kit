#!/usr/bin/env python3
"""Claude Code PostToolUse hook：在固定時點自動印「最相關的前 3 篇論文」（只提醒、不阻擋）。

觸發時點：
1. 編輯研究問題清單（config/paper_config.yaml 的 problems_file，預設 docs/research_problems.md）
2. 在研究日誌（docs/log/*.md）寫入含失敗關鍵詞的段落，且同一機制累計出現第 2 次
關掉：設環境變數 PAPER_HINT=0。
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TOOLS = os.path.join(ROOT, "papers", "tools")
FIND = os.path.join(TOOLS, "find_paper.py")
FAIL = re.compile(r"排除|不成立|不夠|仍崩|仍失敗|仍然失敗|沒改善|未改善|無效|沒用|又失敗|FAIL")
LOGDOC = re.compile(r"docs/log/[^\s'\"]*\.md")


def problems_rel():
    sys.path.insert(0, TOOLS)
    try:
        import lib_config as cfg
        return os.path.relpath(os.path.realpath(cfg.problems_path()), os.path.realpath(ROOT)).replace("\\", "/")
    except Exception:
        return "docs/research_problems.md"


def note_text(name, inp):
    text = ""
    if name in ("Edit", "MultiEdit", "Write") and LOGDOC.search(str(inp.get("file_path", ""))):
        text = (inp.get("new_string") or inp.get("content")
                or " ".join(e.get("new_string", "") for e in inp.get("edits") or []))
    elif name == "Bash":
        cmd = inp.get("command", "")
        if re.search(r">>\s*\S*docs/log/", cmd):
            text = cmd
    return text if text and FAIL.search(text) else None


def query(text, n=3):
    r = subprocess.run([sys.executable, FIND, "search", "--json", "-n", str(n), "--text", text],
                       capture_output=True, text=True, timeout=20)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def fail_trigger(sid, text):
    res = query(text, n=1)
    terms = ((res or {}).get("query") or {})
    terms = (terms.get("problems") or []) + (terms.get("symptoms") or [])
    if not terms:
        return None
    st = os.path.join(tempfile.gettempdir(), f"paper_fail_{sid}.json")
    try:
        cnt = json.load(open(st, encoding="utf-8"))
    except (OSError, ValueError):
        cnt = {}
    for t in terms:
        cnt[t] = cnt.get(t, 0) + 1
    with open(st, "w", encoding="utf-8") as f:
        json.dump(cnt, f, ensure_ascii=False)
    hit = [t for t in terms if cnt[t] >= 2]
    return (f"同機制失敗 2 次（{', '.join(hit)}）", text) if hit else None


def trigger(name, inp, sid="x"):
    note = note_text(name, inp)
    if note:
        return fail_trigger(sid, note)
    prob_file = problems_rel()
    fp = str(inp.get("file_path", "")).replace("\\", "/")
    if name in ("Edit", "MultiEdit", "Write") and fp.endswith(prob_file):
        text = inp.get("new_string") or inp.get("content") or " ".join(e.get("new_string", "") for e in inp.get("edits") or [])
        if re.search(r"^###\s+[A-Z]{2,6}-P?\d+", text, re.M) or len(text) >= 150:
            return f"寫 {prob_file}", text
    return None


def render(when, res):
    q = res["query"]
    terms = ", ".join((q.get("problems") or []) + (q.get("symptoms") or []))
    lines = [f"〔paper_hint〕{when}：論文庫最相關的前 {len(res['results'])} 篇（依 {terms}；共 {res['total']} 篇命中）"]
    for p in res["results"]:
        num = re.sub(r"\s*«.*", "", p.get("best_number") or "")[:90]
        lines.append(f"- {p['id']}（{p['year']}，核心度 {p['core_a']}）{p['title'][:60]}——{(p['core_a_reason'] or p['reason'])[:50]}"
                     + (f"；{num}" if num else ""))
        ev = {}
        for x in (p.get("links") or [])[:4]:
            ev.setdefault(x["label"], []).append(x["id"])
        if ev:
            lines.append("  演進：" + "；".join(f"{k} {'、'.join(v)}" for k, v in ev.items()))
    lines.append("有用的寫進該條「文獻對照」（細節：`python papers/tools/find_paper.py show <id>`）；無關就忽略。")
    return "\n".join(lines)


def log_hint(d, when, res):
    log_path = os.environ.get("PAPER_HINT_LOG") or os.path.join(ROOT, "papers", "triage", "hint_log.tsv")
    try:
        from datetime import datetime, timezone
        new = not os.path.exists(log_path)
        with open(log_path, "a", encoding="utf-8") as f:
            if new:
                f.write("utc\tsession\twhen\tids\n")
            f.write(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M}\t{str(d.get('session_id', 'x'))[-6:]}\t"
                    f"{when.replace(chr(9), ' ')}\t{';'.join(p['id'] for p in res['results'])}\n")
    except Exception:
        pass


def main():
    if os.environ.get("PAPER_HINT", "1") == "0":
        return 0
    d = json.load(sys.stdin)
    if d.get("agent_id"):
        return 0
    t = trigger(d.get("tool_name", ""), d.get("tool_input") or {}, d.get("session_id", "x"))
    if not t:
        return 0
    res = query(t[1])
    if not res or not res.get("results"):
        return 0
    key = hashlib.md5(",".join(p["id"] for p in res["results"]).encode()).hexdigest()[:10]
    st = os.path.join(tempfile.gettempdir(), f"paper_hint_{d.get('session_id', 'x')}.txt")
    try:
        seen = open(st, encoding="utf-8").read().split()
    except OSError:
        seen = []
    if key in seen:
        return 0
    with open(st, "a", encoding="utf-8") as f:
        f.write(key + "\n")
    log_hint(d, t[0], res)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": render(t[0], res)}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
