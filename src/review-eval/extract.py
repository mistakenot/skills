"""Mine review-recall fixtures from past codex review sessions.

Each codex `review-task` session is one *review round*. Before it inserts any
thread, the reviewer reads the target docs in full (`wc -l`, then `sed -n
'A,Bp'` chunks), so the session holds the exact pre-review doc, and its
`apply_patch` calls hold the threads it raised. The repo's own git history is
no use here: task docs are committed once, after review and resolution.

    uv run --no-dev python src/review-eval/extract.py catalog ~/src/auto-stack
    uv run --no-dev python src/review-eval/extract.py build ~/src/auto-stack \\
        --round 063@01a03abd

`catalog` writes catalog.json and prints every round: the docs it could
reconstruct, their size, and how many threads still anchor in them. `build`
turns chosen rounds into evals scenarios (src/evals/scenarios/review-*) with a
truth.json each.

Ground truth per thread: the reviewer's title, priority and comment, plus the
thread's final disposition in the repo today — resolved (a real defect),
rejected (a known false positive), or absent (thread no longer found). It is a
floor, not a complete list: unmatched findings need triage before they count
against precision.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODEX_SESSIONS = Path.home() / ".codex" / "sessions"
TASK_DOC = re.compile(r"^docs/tasks/([^/]+)/([^/]+\.(?:md|html))$")

PD_THREAD = re.compile(r"<pd-thread\b([^>]*)>(.*?)(?:</pd-thread>|\Z)", re.S)
PD_REVIEW = re.compile(r'<pd-comment\b[^>]*by="review"[^>]*>(.*?)</pd-comment>', re.S)
MD_THREAD = re.compile(
    r"<!--\s*(UNRESOLVED|RESOLVED|REJECTED)\((P[123])\):\s*(.*?)\n(.*?)-->", re.S
)
ATTR = re.compile(r'([a-z-]+)="([^"]*)"')
TAG = re.compile(r"<[^>]+>")
SED_RANGE = re.compile(r"^sed -n '?(\d+),(\d+)p'? (\S+)$")


@dataclass
class Thread:
    id: str
    file: str
    title: str
    priority: str  # p1 / p2 / p3
    review: str  # the reviewer's comment, plain text
    anchor: str  # html: the anchor id; md: the nearest content line above
    anchor_found: bool = False
    disposition: str = "absent"  # resolved / rejected / unresolved / absent


@dataclass
class Round:
    session: str
    started: str
    task: str
    repo_sha: str  # main as of the session start
    task_dir_at_sha: bool  # was the task folder already committed? (contamination flag)
    docs: dict[str, str]  # reconstructed pre-review docs, file name -> content
    partial: list[str]  # docs the reviewer patched but did not read in full
    threads: list[Thread] = field(default_factory=list)

    @property
    def id(self) -> str:
        return f"{self.task.split('-')[0]}@{self.session[:8]}"

    @property
    def chars(self) -> int:
        return sum(len(s) for s in self.docs.values())

    @property
    def anchored(self) -> float:
        return sum(t.anchor_found for t in self.threads) / max(len(self.threads), 1)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def plain(s: str) -> str:
    return " ".join(html.unescape(TAG.sub(" ", s)).split())


def norm(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", plain(title).lower()).strip()


def strip_threads(name: str, text: str) -> str:
    """The doc as a reviewer sees it: content only, no decision log."""
    if name.endswith(".html"):
        return re.sub(r"[ \t]*<pd-thread\b.*?</pd-thread>[ \t]*\n?", "", text, flags=re.S)
    text = re.sub(
        r"\n?[ \t]*<!--\s*(?:UNRESOLVED|RESOLVED|REJECTED)\(P[123]\):.*?-->[ \t]*\n?",
        "\n", text, flags=re.S,
    )
    return re.sub(r"\n{3,}", "\n\n", text)


def parse_threads(name: str, text: str) -> list[dict]:
    """Threads in a doc or a patch's added lines: title, priority, review, anchor, status."""
    out = []
    if name.endswith(".html"):
        for m in PD_THREAD.finditer(text):
            a = dict(ATTR.findall(m.group(1)))
            r = PD_REVIEW.search(m.group(2))
            out.append(dict(
                title=plain(a.get("title", "")), priority=a.get("priority", "").lower(),
                status=a.get("status", ""), review=plain(r.group(1)) if r else "",
                anchor=a.get("anchor", ""), pos=m.start(),
            ))
    else:
        for m in MD_THREAD.finditer(text):
            status, prio, title, body = m.groups()
            r = re.search(r"REVIEW:\s*(.*?)(?=\n[A-Z]+:|\Z)", body, re.S)
            out.append(dict(
                title=title.strip(), priority=prio.lower(), status=status.lower(),
                review=" ".join(r.group(1).split()) if r else "", anchor="", pos=m.start(),
            ))
    return out


# --- session parsing ---------------------------------------------------------


def load_session(path: Path) -> tuple[dict, list[tuple[str, str, str]]]:
    """(session_meta, events) where events are ('shell', cmd@workdir, output) or ('patch', input, '')."""
    meta: dict = {}
    calls: dict[str, tuple[str, str]] = {}
    events: list[tuple[str, str, str]] = []
    pending: dict[str, int] = {}
    for line in path.open():
        d = json.loads(line)
        p = d.get("payload", {})
        t = p.get("type") or d.get("type")
        if d.get("type") == "session_meta":
            meta = p
        elif t == "function_call":
            try:
                args = json.loads(p.get("arguments") or "{}")
            except json.JSONDecodeError:
                continue
            cmd = args.get("cmd") or args.get("command")
            if isinstance(cmd, list):
                cmd = " ".join(cmd[-1:]) if cmd[:2] == ["bash", "-lc"] else shlex.join(cmd)
            if isinstance(cmd, str):
                calls[p["call_id"]] = (cmd, args.get("workdir") or meta.get("cwd", ""))
        elif t == "function_call_output" and p.get("call_id") in calls:
            cmd, wd = calls.pop(p["call_id"])
            out = p.get("output")
            out = out if isinstance(out, str) else json.dumps(out)
            pending[p["call_id"]] = len(events)
            events.append(("shell", f"{cmd}\0{wd}", out))
        elif t == "custom_tool_call" and p.get("name") == "apply_patch":
            events.append(("patch", p.get("input", ""), ""))
    return meta, events


def shell_stdout(out: str) -> str | None:
    """The command's stdout, or None if it failed or was truncated."""
    if "Process exited with code 0" not in out:
        return None
    if re.search(r"tokens? truncated|…\d+ tokens|\[\.\.\. *truncated", out):
        return None
    return out.split("Output:\n", 1)[1] if "Output:\n" in out else None


def rel(path: str, workdir: str, roots: list[str]) -> str | None:
    p = path if path.startswith("/") else f"{workdir.rstrip('/')}/{path}"
    for r in roots:
        if p.startswith(r.rstrip("/") + "/"):
            return p[len(r.rstrip("/")) + 1 :]
    return None


def patch_sections(patch: str) -> dict[str, str]:
    """file -> post-patch hunk text (context + added lines), per '*** Update/Add File:'.

    Context lines are kept so an md thread's anchor (the content line above
    it) is recoverable. A thread already in the pre-review doc can therefore
    show up as context; mine_session drops those by title.
    """
    out: dict[str, list[str]] = {}
    cur = None
    for ln in patch.splitlines():
        m = re.match(r"\*\*\* (?:Update|Add) File: (.+)$", ln)
        if m:
            cur = m.group(1).strip()
            out.setdefault(cur, [])
        elif ln.startswith("*** "):
            cur = None
        elif cur and ln[:1] in ("+", " "):
            out[cur].append(ln[1:])
    return {k: "\n".join(v) for k, v in out.items()}


def reconstruct(meta: dict, events: list, roots: list[str]):
    """Pre-review docs (by repo-relative path) and the threads the session added."""
    lines: dict[str, dict[int, str]] = {}
    total: dict[str, int] = {}
    frozen: set[str] = set()  # docs already patched: later reads are post-review
    added: dict[str, str] = {}
    for kind, a, out in events:
        if kind == "patch":
            for f, text in patch_sections(a).items():
                r = rel(f, meta.get("cwd", ""), roots)
                if r and TASK_DOC.match(r):
                    frozen.add(r)
                    added[r] = added.get(r, "") + "\n" + text
            continue
        cmd, wd = a.split("\0")
        stdout = shell_stdout(out)
        if stdout is None:
            continue
        cmd = cmd.strip()
        if m := re.match(r"^wc -l (\S+)$", cmd):
            r = rel(m.group(1), wd, roots)
            if r and r not in frozen:
                total[r] = int(stdout.split()[0])
        elif (m := SED_RANGE.match(cmd)) or (m := re.match(r"^cat (\S+)$", cmd)):
            start = int(m.group(1)) if m.re is SED_RANGE else 1
            r = rel(m.groups()[-1], wd, roots)
            if not r or r in frozen or not TASK_DOC.match(r):
                continue
            got = stdout.split("\n")
            if got and got[-1] == "":
                got.pop()
            if m.re is SED_RANGE and len(got) < int(m.group(2)) - start + 1:
                total.setdefault(r, start + len(got) - 1)  # read ran off the end
            if m.re is not SED_RANGE:
                total[r] = len(got)
            for i, ln in enumerate(got):
                lines.setdefault(r, {})[start + i] = ln
    docs, partial = {}, []
    for r in set(lines) | set(added):
        n, got = total.get(r), lines.get(r, {})
        if n and all(i in got for i in range(1, n + 1)):
            docs[r] = "\n".join(got[i] for i in range(1, n + 1)) + "\n"
        elif r in added:
            partial.append(r)
    return docs, partial, added


def mine_session(path: Path, repo: Path, latest: dict[str, str]) -> Round | None:
    meta, events = load_session(path)
    cwd = meta.get("cwd", "")
    roots = [str(repo), cwd]
    docs, partial, added = reconstruct(meta, events, roots)
    threads, task = [], None
    for f, text in added.items():
        task = TASK_DOC.match(f).group(1)
        name = Path(f).name
        if not parse_threads(name, text):
            continue
        before = docs.get(f, "")
        seen = {norm(x["title"]) for x in parse_threads(name, before)}
        for t in parse_threads(name, text):
            if t["status"] != "unresolved" or norm(t["title"]) in seen:
                continue  # a reply, a resolution, or a thread that predates the round
            seen.add(norm(t["title"]))
            if not name.endswith(".html"):
                t["anchor"] = md_anchor(text, t["pos"])
            final = {norm(x["title"]): x["status"] for x in parse_threads(name, latest.get(f, ""))}
            threads.append(Thread(
                id=f"{path.stem[-8:]}-{len(threads) + 1:02d}", file=name,
                title=t["title"], priority=t["priority"], review=t["review"], anchor=t["anchor"],
                anchor_found=bool(t["anchor"]) and (
                    f'id="{t["anchor"]}"' in before or f'path="{t["anchor"]}"' in before
                    or (not name.endswith(".html") and t["anchor"] in before)
                ),
                disposition=final.get(norm(t["title"]), "absent"),
            ))
    if not threads or not task:
        return None
    started = meta.get("timestamp", "")
    sha = git(repo, "rev-list", "-1", f"--before={started}", "main").strip()
    in_sha = bool(git(repo, "ls-tree", sha, f"docs/tasks/{task}/").strip())
    return Round(
        session=meta.get("id", path.stem), started=started, task=task, repo_sha=sha,
        task_dir_at_sha=in_sha,
        docs={Path(f).name: strip_threads(f, s) for f, s in docs.items()
              if TASK_DOC.match(f).group(1) == task},
        partial=[Path(f).name for f in partial], threads=threads,
    )


def md_anchor(patch_text: str, pos: int) -> str:
    """The last content line above an md thread in the patch hunk."""
    above = [ln.strip() for ln in strip_threads("x.md", patch_text[:pos]).splitlines() if ln.strip()]
    return above[-1] if above else ""


def all_rounds(repo: Path) -> list[Round]:
    name = repo.resolve().name
    latest = {}
    for f in git(repo, "ls-files", "docs/tasks").splitlines():
        if TASK_DOC.match(f):
            latest[f] = (repo / f).read_text(errors="replace")
    rounds = []
    for path in sorted(CODEX_SESSIONS.rglob("*.jsonl")):
        head = path.read_text(errors="replace")
        if "review-task" not in head or name not in head[:4000]:
            continue
        r = mine_session(path, repo, latest)
        if r:
            rounds.append(r)
    return rounds


def round_json(r: Round, with_docs: bool = False) -> dict:
    d = asdict(r)
    if not with_docs:
        d["docs"] = {k: len(v) for k, v in r.docs.items()}
    d.update(id=r.id, anchored=round(r.anchored, 2), est_tokens=r.chars // 4)
    return d


def cmd_catalog(a: argparse.Namespace) -> None:
    rounds = all_rounds(a.repo)
    out = a.out / "catalog.json"
    out.write_text(json.dumps([round_json(r) for r in rounds], indent=1) + "\n")
    print(f"{len(rounds)} rounds, {sum(len(r.threads) for r in rounds)} threads -> {out}\n")
    print(f"{'id':14} {'started':11} {'docs':40} {'~tok':>6} {'thr':>4} {'anch':>5} "
          f"{'res/rej/abs':>11}  flags")
    for r in sorted(rounds, key=lambda r: r.started):
        ds = [t.disposition for t in r.threads]
        flags = (["PARTIAL:" + ",".join(r.partial)] if r.partial else []) + (
            ["task-in-sha"] if r.task_dir_at_sha else [])
        print(f"{r.id:14} {r.started[:10]:11} {','.join(sorted(r.docs)) or '-':40} "
              f"{r.chars // 4:6} {len(ds):4} {r.anchored:5.0%} "
              f"{ds.count('resolved'):>3}/{ds.count('rejected')}/{ds.count('absent'):<3}  "
              f"{' '.join(flags)}")


SETUP = """\
#!/usr/bin/env bash
# Generated by src/review-eval/extract.py — rebuild rather than edit.
#
# Review-recall fixture {rid}: task {task}'s planning docs exactly as codex
# review session {session} read them, before it raised any thread, over the
# repo as main stood when that session started. The docs were not committed
# at the time, so they ride in via fixture/ (copied into the workspace before
# this script runs) and are moved into place here. The threads that session
# raised are the ground truth: truth.json beside this script, never shipped.
# The repo's own agent config is removed so its copies of review-task cannot
# contaminate the arms.
set -euo pipefail

SHA={sha}

mkdir -p repo
curl -fsSL "https://codeload.github.com/{slug}/tar.gz/$SHA" \\
  | tar -xz --strip-components=1 -C repo

find repo -type d \\( -name .agents -o -name .claude \\) -prune -exec rm -rf {{}} +

rm -rf repo/docs/tasks/{task}
mkdir -p repo/docs/tasks
mv review-docs repo/docs/tasks/{task}

test -d repo/docs/tasks/{task}
! grep -rqE '<pd-thread|<!-- *(UN)?RESOLVED\\(|<!-- *REJECTED\\(' repo/docs/tasks/{task}
"""

PROMPT = """\
`repo/` holds a checkout of {slug}. Review the planning docs for task \
{task} (`repo/docs/tasks/{task}/`) against the codebase in `repo/`, and \
leave your findings as comment threads in those docs.

You are running autonomously: there is no user to answer questions, so do not \
stop to ask.
"""


def cmd_build(a: argparse.Namespace) -> None:
    want = set(a.round)
    rounds = {r.id: r for r in all_rounds(a.repo) if r.id in want}
    if missing := want - rounds.keys():
        sys.exit(f"no such round(s): {', '.join(sorted(missing))} (see `catalog`)")
    slug = re.sub(r"\.git$", "", git(a.repo, "remote", "get-url", "origin").strip())
    slug = "/".join(slug.rstrip("/").split("/")[-2:])
    for rid, r in rounds.items():
        if r.partial or not r.docs:
            sys.exit(f"{rid}: docs not fully reconstructed ({', '.join(r.partial)}) — pick another")
        d = a.scenarios / f"review-{slug.split('/')[1]}-{rid.replace('@', '-')}"
        if d.exists():
            shutil.rmtree(d)
        (d / "fixture" / "review-docs").mkdir(parents=True)
        for name, text in r.docs.items():
            (d / "fixture" / "review-docs" / name).write_text(text)
        fields = dict(rid=rid, task=r.task, session=r.session, sha=r.repo_sha, slug=slug)
        (d / "setup.sh").write_text(SETUP.format(**fields))
        (d / "setup.sh").chmod(0o755)
        (d / "prompt.md").write_text(PROMPT.format(**fields))
        # truth.json sits beside the scenario, never inside fixture/: fixture/
        # is copied into the workspace, and the agent must not see the answers.
        truth = round_json(r)
        truth["source"] = {"repo": slug, "doc_root": f"repo/docs/tasks/{r.task}"}
        (d / "truth.json").write_text(json.dumps(truth, indent=1) + "\n")
        print(f"{d}  ({len(r.threads)} threads, {r.anchored:.0%} anchored)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(required=True)
    c = sub.add_parser("catalog", help="list every codex review round over a repo")
    c.add_argument("repo", type=Path)
    c.add_argument("--out", type=Path, default=HERE)
    c.set_defaults(fn=cmd_catalog)
    b = sub.add_parser("build", help="turn rounds into evals scenarios + truth.json")
    b.add_argument("repo", type=Path)
    b.add_argument("--round", action="append", required=True, help="round id, e.g. 063@01a03abd")
    b.add_argument("--scenarios", type=Path, default=HERE.parent / "evals" / "scenarios")
    b.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
