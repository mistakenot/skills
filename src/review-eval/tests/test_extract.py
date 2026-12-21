import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from extract import load_session, parse_threads, reconstruct, strip_threads  # noqa: E402

DOC = "docs/tasks/001-x/plan.html"
LINES = ["<p id=a>one</p>", "<p id=b>two</p>", "<p id=c>three</p>"]
THREAD = (
    '<pd-thread anchor="b" status="unresolved" priority="p1" title="Two is wrong">'
    '<pd-comment by="review">It says two.</pd-comment></pd-thread>'
)


def ok(stdout: str) -> str:
    return f"Chunk ID: x\nProcess exited with code 0\nOutput:\n{stdout}"


def session(tmp: Path, events: list[dict]) -> Path:
    meta = {"type": "session_meta", "payload": {"id": "s1", "cwd": "/r", "timestamp": "t"}}
    p = tmp / "s.jsonl"
    p.write_text("\n".join(json.dumps(e) for e in [meta, *events]) + "\n")
    return p


def shell(i: int, cmd: str, out: str) -> list[dict]:
    args = json.dumps({"cmd": cmd, "workdir": "/r"})
    return [
        {"payload": {"type": "function_call", "call_id": f"c{i}", "arguments": args}},
        {"payload": {"type": "function_call_output", "call_id": f"c{i}", "output": out}},
    ]


def patch(text: str) -> dict:
    body = f"*** Begin Patch\n*** Update File: {DOC}\n@@\n {LINES[1]}\n+{text}\n*** End Patch"
    return {"payload": {"type": "custom_tool_call", "name": "apply_patch", "input": body}}


def test_reconstructs_chunked_read_and_collects_added_threads(tmp_path):
    p = session(tmp_path, [
        *shell(1, f"wc -l {DOC}", ok(f"3 {DOC}\n")),
        *shell(2, f"sed -n '1,2p' {DOC}", ok("\n".join(LINES[:2]) + "\n")),
        *shell(3, f"sed -n '3,9p' {DOC}", ok(LINES[2] + "\n")),
        patch(THREAD),
        *shell(4, f"sed -n '1,9p' {DOC}", ok("post-review junk\n")),  # ignored: frozen
    ])
    meta, events = load_session(p)
    docs, partial, added = reconstruct(meta, events, ["/r"])
    assert docs[DOC] == "\n".join(LINES) + "\n"
    assert partial == []
    [t] = [t for t in parse_threads("plan.html", added[DOC]) if t["status"] == "unresolved"]
    assert (t["title"], t["priority"], t["anchor"], t["review"]) == (
        "Two is wrong", "p1", "b", "It says two.")


def test_gap_in_reads_marks_doc_partial(tmp_path):
    p = session(tmp_path, [
        *shell(1, f"wc -l {DOC}", ok(f"3 {DOC}\n")),
        *shell(2, f"sed -n '1,1p' {DOC}", ok(LINES[0] + "\n")),
        patch(THREAD),
    ])
    meta, events = load_session(p)
    docs, partial, _ = reconstruct(meta, events, ["/r"])
    assert DOC not in docs and partial == [DOC]


def test_truncated_or_failed_output_is_not_trusted(tmp_path):
    p = session(tmp_path, [
        *shell(1, f"wc -l {DOC}", ok(f"3 {DOC}\n")),
        *shell(2, f"sed -n '1,3p' {DOC}", ok("one\n…120 tokens truncated…\nthree\n")),
        patch(THREAD),
    ])
    meta, events = load_session(p)
    docs, partial, _ = reconstruct(meta, events, ["/r"])
    assert partial == [DOC]


def test_strip_threads_md_and_html():
    md = "intro\n\n<!-- RESOLVED(P2): T\nREVIEW: r\nAUTHOR: a\n-->\n\nnext\n"
    assert strip_threads("x.md", md) == "intro\n\nnext\n"
    assert strip_threads("x.html", f"<p>a</p>\n  {THREAD}\n<p>b</p>\n") == "<p>a</p>\n<p>b</p>\n"


def test_md_thread_parse():
    md = "<!-- UNRESOLVED(P1): Missing AC\nREVIEW: No AC for the error path.\n-->"
    [t] = parse_threads("requirements.md", md)
    assert (t["title"], t["priority"], t["status"], t["review"]) == (
        "Missing AC", "p1", "unresolved", "No AC for the error path.")
