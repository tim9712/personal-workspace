"""Optional no-inference startup smoke test with isolated homes and a rejecting loopback server."""

import argparse
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread

HERE = Path(__file__).resolve().parent


def environment(home):
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "SYSTEMROOT", "PATH", "PATHEXT", "COMSPEC", "WINDIR", "SYSTEMDRIVE", "PROCESSOR_ARCHITECTURE",
    }}
    for key in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA",
                "CODEX_HOME", "CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[key] = str(home)
    env.update(HTTP_PROXY="http://127.0.0.1:1", HTTPS_PROXY="http://127.0.0.1:1",
               NO_PROXY="127.0.0.1,localhost", DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1",
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_ERROR_REPORTING="1",
               ANTHROPIC_API_KEY="local-probe-only")
    return env


def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, (list, dict)):
        for item in (obj.values() if isinstance(obj, dict) else obj):
            yield from texts(item)


def claude_request(exe, cwd, env):
    payloads = []

    class Reject(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            if self.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            if self.path.split("?")[0].endswith("/messages") and b"workspace-test-marker" in raw:
                payloads.append(json.loads(raw))
            self.send_error(400, "Offline capture only")

    with ThreadingHTTPServer(("127.0.0.1", 0), Reject) as server:
        env["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            result = subprocess.run(
                [exe, "-p", "workspace-test-marker", "--setting-sources", "project",
                 "--no-session-persistence", "--strict-mcp-config", "--verbose",
                 "--output-format", "stream-json"], env=env, cwd=cwd,
                stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        finally:
            server.shutdown()
            thread.join()
    if result.returncode == 0 or not payloads:
        raise ValueError("unverified Claude startup: expected a rejected local request")
    return payloads[0]


def observations(root, payload, member):
    text = "\n".join(texts(payload)).replace("\r\n", "\n")
    failures = []
    for name, expected in [(".", True), ("projects/retail", member), ("projects/freight", False)]:
        entry = (root / name / "AGENTS.md").read_text(encoding="utf-8").strip()
        if text.count(entry) != int(expected) or text.count(entry.splitlines()[0]) != int(expected):
            failures.append(f"{name} missing, truncated, repeated or unrelated")
        text = text.replace(entry, "")
    for path in sorted((root / ".agents/skills").glob("*/SKILL.md")):
        if path.parent.name not in text:
            failures.append(f"missing name {path.parent.name}")
        marker = path.read_text(encoding="utf-8").split("---", 2)[-1].strip().splitlines()[0]
        if marker in text:
            failures.append(f"preloaded {path.parent.name}")
    for path in (root / ".agents/references").glob("*.md"):
        if path.read_text(encoding="utf-8").splitlines()[0] in text:
            failures.append(f"preloaded {path.name}")
    return failures


def prepare_skills(root, requested):
    """Use the staged set by default. Only add names for larger stress runs."""
    actual = len(list((root / ".agents/skills").glob("*/SKILL.md")))
    if requested is None:
        return actual
    if requested < actual:
        raise ValueError(f"requested {requested} skills but the framework already has {actual}")
    for i in range(actual, requested):
        name = f"sample-task-{i:02}"
        for client in (".agents", ".claude"):
            folder = root / client / "skills" / name
            folder.mkdir()
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Identify input {i} in local trials.\n---\n"
                f"Private example for {name} only.\n", encoding="utf-8")
    return requested


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", action="append", default=[], type=Path, help="trusted native CLI executable")
    parser.add_argument("--claude", type=Path, help="trusted CLI with loopback support")
    parser.add_argument("--skills", type=int, choices=range(1, 51), metavar="N",
                        help="total including staged skills (up to 50). Omit for the real set")
    args = parser.parse_args()
    clients = [("codex", path.resolve()) for path in args.codex]
    if args.claude:
        clients.append(("claude", args.claude.resolve()))
    if not clients or any(not path.is_file() for kind, path in clients):
        parser.error("supply installed executable paths, no shell wrappers")
    failed = False
    with tempfile.TemporaryDirectory(prefix="agent-probe-") as temp:
        root = Path(temp).resolve() / "trial"
        subprocess.run([sys.executable, "-B", HERE / "stage.py", "23", root],
                       check=True, stdout=subprocess.DEVNULL)
        count = prepare_skills(root, args.skills)
        subprocess.run(["git", "init", "-q", "-b", "main", root],
                       env=environment(root.parent / "git-home"), check=True)
        for index, (kind, exe) in enumerate(clients):
            for n, launch in enumerate((".", "projects/retail", "projects/retail/src")):
                env = environment(root.parent / f"profile-{index}-{n}")
                version = subprocess.run([exe, "--version"], cwd=root, env=env, timeout=15,
                                         capture_output=True, check=True).stdout.decode().strip()
                if kind == "claude":
                    payload = claude_request(exe, root / launch, env)
                else:
                    result = subprocess.run([exe, "debug", "prompt-input", "workspace-test-marker"],
                                            env=env, cwd=root / launch, capture_output=True, timeout=45, check=True)
                    payload = json.loads(result.stdout)
                failures = observations(root, payload, n > 0)
                print(version, launch, "skills", count, "; ".join(failures) if failures else "OK")
                failed |= bool(failures)
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"unverified: {error}")
