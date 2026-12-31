#!/usr/bin/env python3
"""The rules for one contribution pull request. Python standard library only.

Two ways to run it, with the same rules:
  check_pr.py --git BASE_SHA HEAD_SHA   in GitHub Actions (PR_AUTHOR, PR_BODY and LESSONS_FILE in the environment)
  check_pr.py --stdin                   on the Telusko Community Hub (everything as JSON on standard input)

It only READS the contribution. It never imports or runs a learner's code.
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile

MAX_FILES = 30
MAX_TOTAL = 1024 * 1024
MAX_IMAGE = 300 * 1024
MAX_OUTPUTS = 200 * 1024
IMAGES = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
BAD_FOLDERS = {"venv", ".venv", "__pycache__", "node_modules", ".git", ".idea", ".vscode"}
ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template"}
HEADINGS = [("What I built", r"what\s+i\s+built"), ("How to run", r"how\s+to\s+run"), ("Result", r"results?")]

# kind, pattern. Lengths are the shortest real keys, so short examples in a text do not count.
SECRETS = [
    ("Telusko AI Token Factory key", r"sk-tf-[A-Za-z0-9_-]{20,}"),
    ("Anthropic API key", r"sk-ant-[A-Za-z0-9_-]{20,}"),
    ("OpenAI API key", r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}"),
    ("OpenRouter API key", r"sk-or-(?:v1-)?[A-Za-z0-9_-]{20,}"),
    ("API key (sk-)", r"sk-(?!tf-|ant-|proj-|svcacct-|admin-|or-)[A-Za-z0-9_-]{20,}"),
    ("Google API key", r"AIza[A-Za-z0-9_-]{30,}"),
    ("GitHub token", r"gh[pousr]_[A-Za-z0-9]{30,}"),
    ("GitHub token", r"github_pat_[A-Za-z0-9_]{30,}"),
    ("Hugging Face token", r"hf_[A-Za-z0-9]{30,}"),
    ("AWS access key", r"(?:AKIA|ASIA)[A-Z0-9]{16}"),
    ("Private key", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
]
SECRETS = [(kind, re.compile(r"(?<![A-Za-z0-9_-])" + pattern)) for kind, pattern in SECRETS]
PLACEHOLDER = re.compile(r"your|example|placeholder|x{4,}|\*{3,}|key[-_]?here|change[-_]?me|dummy|hidden|\.{3}", re.I)


def shown(path):
    """A file name that is safe to put inside a comment."""
    return "`" + re.sub(r"[`\r\n\x00-\x1f]", "", path)[:160] + "`"


def looks_binary(data):
    if b"\x00" in data[:8192]:
        return True
    try:
        data.decode("utf-8")
        return False
    except UnicodeDecodeError:
        # old Windows text files are fine; anything with many control bytes is not text
        sample = data[:8192]
        return sum(b < 9 or 13 < b < 32 for b in sample) > len(sample) * 0.02


def find_secrets(path, text):
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in SECRETS:
            for match in pattern.finditer(line):
                value = match.group(0)
                if kind != "Private key" and PLACEHOLDER.search(value):
                    continue
                found.append({"file": path, "line": number, "kind": kind, "masked": mask(value)})
    return found


def mask(value):
    if value.startswith("-----"):
        return "-----BEGIN PRIVATE KEY (hidden)"
    return value[:7] + "...(hidden)"


def gitleaks(path, data):
    """gitleaks with its default rules, when it is installed (GITLEAKS_BIN)."""
    tool = os.environ.get("GITLEAKS_BIN")
    if not tool:
        return []
    with tempfile.TemporaryDirectory() as folder:
        report = os.path.join(folder, "report.json")
        run = subprocess.run([tool, "stdin", "--no-banner", "--redact=100", "--ignore-gitleaks-allow", "--log-level", "error",
                              "--report-format", "json", "--report-path", report],
                             input=data, capture_output=True, timeout=30, cwd=folder)
        if run.returncode not in (0, 1):
            raise RuntimeError("gitleaks failed: " + run.stderr.decode("utf-8", "replace")[:300])
        try:
            with open(report, encoding="utf-8") as file:
                rows = json.load(file) or []
        except (OSError, ValueError):
            if run.returncode == 1:
                raise RuntimeError("gitleaks found something but wrote no report")
            rows = []
    return [{"file": path, "line": row.get("StartLine", 0), "kind": "Secret (" + str(row.get("RuleID", "")) + ")",
             "masked": "(hidden)"} for row in rows]


def compile_error(data):
    """Reads a Python file the way Python does, without running it. Returns what is wrong, or None."""
    code = "import sys; compile(sys.stdin.buffer.read(), 'file', 'exec', dont_inherit=True)"
    try:
        run = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", code], input=data, capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        return "it took too long to read"
    if run.returncode == 0:
        return None
    text = run.stderr.decode("utf-8", "replace")
    line = re.search(r'File "file", line (\d+)', text)
    last = (text.strip().splitlines() or ["it could not be read"])[-1][:160]
    return re.sub(r"[`<>@]", "", last) + (f" (line {line.group(1)})" if line else "")


def check(pr):
    """pr: author, body, lessons [{code, folder}], changed [{path, status}], files [{path, mode, size, b64}]."""
    problems, secrets = [], []

    def problem(code, message, file=None):
        if not any(p["code"] == code and p.get("file") == file for p in problems):
            problems.append({"code": code, "message": message, "file": file})

    author = pr["author"].lower()
    lessons = {lesson["folder"]: lesson["code"] for lesson in pr["lessons"]}
    folders, lesson, folder = set(), None, None

    if not pr["changed"]:
        problem("empty", "This pull request does not change any files yet.")
    for item in pr["changed"]:
        path = item["path"]
        parts = path.split("/")
        if len(parts) < 4 or parts[0] != "contributions":
            problem("outside", f"{shown(path)} is outside your folder. Keep all your files inside "
                               f"`contributions/<lesson>/{pr['author']}/`.", path)
            continue
        if parts[1] not in lessons:
            problem("lesson", f"{shown(parts[1])} is not a lesson that takes contributions. "
                              "Please copy the folder name from the list in CONTRIBUTING.md.", parts[1])
        if parts[2].lower() != author:
            problem("other", f"{shown(path)} is not in your own folder. The folder name must be your GitHub "
                             f"username, `{pr['author']}`.", path)
        folders.add("/".join(parts[:3]))
        if parts[1] in lessons and parts[2].lower() == author:
            lesson, folder = lessons[parts[1]], "/".join(parts[:3])
    if len({f.split("/")[1] for f in folders}) > 1:
        problem("many", "This pull request changes more than one lesson. Please open one pull request for each lesson.")
        lesson = folder = None

    mine = [f for f in pr["files"] if folder and f["path"].startswith(folder + "/")]
    if folder and not mine:
        problem("empty", "Your folder has no files left in this pull request.")
    if len(mine) > MAX_FILES:
        problem("files", f"Your folder has {len(mine)} files. The limit is {MAX_FILES}.")
    total = sum(f["size"] for f in mine)
    if total > MAX_TOTAL:
        problem("size", f"Your folder is {total / 1024 / 1024:.1f} MB. The limit is 1 MB.")

    readme = None
    for file in pr["files"]:
        path, name = file["path"], file["path"].split("/")[-1]
        inside = file in mine
        extension = os.path.splitext(name)[1].lower()
        if file["mode"] not in ("100644", "100755"):
            problem("link", f"{shown(path)} is a link or a submodule. Please add the file itself.", path)
            continue
        if inside:
            bad = next((p for p in path.split("/")[3:-1] if p.lower() in BAD_FOLDERS), None)
            if bad:
                problem("junk", f"Please remove the {shown(bad)} folder. It is made on each computer and should not be shared.", bad)
            if name.lower() == ".env" or (name.lower().startswith(".env.") and name.lower() not in ENV_EXAMPLES):
                problem("env", f"Please remove {shown(path)}. A `.env` file must never be shared, even when the key in it is not real.", path)
            if name == ".DS_Store":
                problem("junk", f"Please remove {shown(path)}. It is a Mac system file.", path)
        if file.get("b64") is None:
            continue
        data = base64.b64decode(file["b64"])
        if extension in IMAGES:
            if inside and not data.startswith(IMAGES[extension]):
                problem("image", f"{shown(path)} is not a real {extension[1:]} image.", path)
            if inside and file["size"] > MAX_IMAGE:
                problem("image", f"{shown(path)} is {file['size'] // 1024} KB. Images can be up to 300 KB.", path)
            continue
        if looks_binary(data):
            if inside:
                problem("binary", f"{shown(path)} is not a text file. Only code, text and png or jpg images are allowed.", path)
            # still searched for keys below: a key inside a database or a zip is just as public
        text = data.decode("utf-8", "replace")
        own = find_secrets(path, text)
        secrets += own or gitleaks(path, data)
        if not inside:
            continue
        if path == folder + "/README.md":
            readme = text
        if extension == ".py":
            error = compile_error(data)
            if error:
                problem("python", f"Python cannot read {shown(path)}: {error}", path)
        if extension == ".ipynb":
            try:
                cells = json.loads(text).get("cells", [])
                size = sum(len(json.dumps(cell.get("outputs", []))) for cell in cells)
                if size > MAX_OUTPUTS:
                    problem("outputs", f"The outputs saved in {shown(path)} are {size // 1024} KB. Please clear the outputs (the limit is 200 KB).", path)
            except (ValueError, AttributeError, TypeError):
                problem("notebook", f"{shown(path)} is not a notebook that can be opened.", path)

    if mine:
        if readme is None:
            problem("readme", f"Please add a `README.md` in `{folder}/` with the headings What I built, How to run, and Result.")
        else:
            plain = re.sub(r"```[\s\S]*?```", "", readme)
            gone = [name for name, pattern in HEADINGS
                    if not re.search(r"^\s{0,3}#{1,6}\s*\**\s*" + pattern + r"\b", plain, re.I | re.M)]
            if gone:
                problem("headings", "Please add these headings to your README.md: " + ", ".join(gone) + ".")

    body = pr.get("body") or ""
    if not re.search(r"^\s*[-*]\s*\[x\]\s*I wrote this myself", body, re.I | re.M):
        problem("box", "Please tick the box \"I wrote this myself and I share it under the MIT license\" in the description. "
                       "If the box is not there, add this line: `- [x] I wrote this myself and I share it under the MIT license.`")
    for path_text in (("the pull request title", pr.get("title") or ""), ("the pull request description", body)):
        secrets += find_secrets(*path_text)

    return {"ok": not problems and not secrets, "lesson": lesson, "folder": folder, "problems": problems, "secrets": secrets}


def from_git(base, head):
    """The same facts, read from a git checkout."""
    def git(*args):
        return subprocess.run(["git", *args], check=True, capture_output=True).stdout

    fork_point = git("merge-base", base, head).decode().strip()
    parts = git("diff", "--name-status", "--no-renames", "-z", fork_point, head).decode("utf-8", "replace").split("\0")
    changed = [{"status": s, "path": p} for s, p in zip(parts[0::2], parts[1::2])]
    folders = {"/".join(c["path"].split("/")[:3]) + "/" for c in changed if c["path"].startswith("contributions/")}
    paths = {c["path"] for c in changed}
    files, loaded = [], 0
    for row in git("ls-tree", "-r", "-l", "-z", head).decode("utf-8", "replace").split("\0"):
        if not row:
            continue
        info, path = row.split("\t", 1)
        mode, kind, sha, size = info.split()
        if path not in paths and not any(path.startswith(f) for f in folders):
            continue
        size = int(size) if size != "-" else 0
        content = None
        if kind == "blob" and loaded + size <= 5 * MAX_TOTAL:
            loaded += size
            content = base64.b64encode(git("cat-file", "blob", sha)).decode()
        files.append({"path": path, "mode": mode, "size": size, "b64": content})
    with open(os.environ["LESSONS_FILE"], encoding="utf-8") as file:
        lessons = json.load(file)["lessons"]
    return {"author": os.environ["PR_AUTHOR"], "title": os.environ.get("PR_TITLE", ""), "body": os.environ.get("PR_BODY", ""),
            "lessons": lessons, "changed": changed, "files": files}


def main():
    if sys.argv[1:] == ["--stdin"]:
        print(json.dumps(check(json.load(sys.stdin))))
        return 0
    if len(sys.argv) != 4 or sys.argv[1] != "--git":
        print(__doc__)
        return 2
    result = check(from_git(sys.argv[2], sys.argv[3]))
    for item in result["secrets"]:
        print(f"KEY FOUND: {item['kind']} in {item['file']}, line {item['line']}: {item['masked']}")
        print("  This key is public now. Delete it where you made it, make a new one, and remove it from your files.")
    for item in result["problems"]:
        print("- " + item["message"])
    print("All checks passed." if result["ok"] else "Please fix the points above and push again.")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
