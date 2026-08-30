"""commitlens core: turn a unified diff into a conventional-commit suggestion.

Pure functions over diff text — no git subprocess calls, fully testable.
"""

import re
from dataclasses import dataclass, field

# file-extension → commit type
EXT_TYPES = {
    "md": "docs", "rst": "docs", "txt": "docs",
    "test.py": "test", "spec.ts": "test", "test.js": "test", "test.ts": "test",
    "json": "chore", "yml": "chore", "yaml": "chore", "toml": "chore",
    "lock": "chore", "cfg": "chore", "ini": "chore", "xml": "chore",
}

TEST_PATTERNS = ("test_", "_test.", "test.", "_test.py", ".test.", ".spec.", "tests/")
DOC_PATTERNS = ("docs/", "doc/", "readme", "changelog")

FIX_HINTS = re.compile(
    r"\b(fix|bug|crash|error|exception|regress|broken|incorrect|race|leak|"
    r"null|undefined|typo|wrong|deadlock|overflow)\b",
    re.I,
)
FEAT_HINTS = re.compile(
    r"\b(add|new|support|introduce|implement|feature|allow|enable|create)\b",
    re.I,
)
PERF_HINTS = re.compile(r"\b(fast|perf|cache|optimi[sz]|speed|lazy|batch)\b", re.I)
REFACTOR_HINTS = re.compile(r"\b(refactor|rename|move|extract|inline|simplify|clean)\b", re.I)

DEFINITIONS = re.compile(r"^\+\s*(?:def|fn|func|class|struct|impl|interface|type)\s+([A-Za-z0-9_]+)", re.M)
ADDED_CALLS = re.compile(r"^\+\s*[A-Za-z_][A-Za-z0-9_]*\s*\(", re.M)


@dataclass
class FileDiff:
    path: str
    added: int = 0
    removed: int = 0
    added_text: str = ""
    removed_text: str = ""
    is_new: bool = False
    is_deleted: bool = False
    is_rename: bool = False


@dataclass
class Analysis:
    files: list = field(default_factory=list)
    type: str = "chore"
    scope: str = ""
    subject: str = ""
    body: list = field(default_factory=list)
    stats_added: int = 0
    stats_removed: int = 0

    @property
    def message(self) -> str:
        head = self.type
        if self.scope:
            head += f"({self.scope})"
        head += f": {self.subject}"
        msg = head
        if self.body:
            msg += "\n\n" + "\n".join(f"- {b}" for b in self.body)
        return msg


def parse_diff(text: str) -> list:
    """Parse unified diff output into FileDiff records."""
    files = []
    current = None

    def ensure():
        nonlocal current
        if current is None:
            current = FileDiff(path="")
        return current

    def close():
        nonlocal current
        if current is not None and current.path:
            files.append(current)
        current = None

    for line in text.splitlines():
        if line.startswith("diff --git"):
            close()
            current = FileDiff(path="")
        elif line.startswith("new file mode"):
            ensure().is_new = True
        elif line.startswith("deleted file mode"):
            ensure().is_deleted = True
        elif line.startswith("rename from "):
            ensure().path = line[len("rename from "):]
            ensure().is_rename = True
        elif line.startswith("--- /dev/null"):
            ensure().is_new = True
        elif line.startswith("+++ /dev/null"):
            ensure().is_deleted = True
        elif line.startswith("+++ b/"):
            ensure().path = line[len("+++ b/"):]
        elif line.startswith("@@"):
            ensure()
        elif line.startswith("--- "):
            pass  # old-path header, redundant with +++ b/
        elif line.startswith("+"):
            f = ensure()
            f.added += 1
            f.added_text += line[1:] + "\n"
        elif line.startswith("-"):
            f = ensure()
            f.removed += 1
            f.removed_text += line[1:] + "\n"
    close()
    return files


def classify(files: list) -> str:
    """Pick the commit type from the changed file set."""
    if not files:
        return "chore"
    paths = [f.path.lower() for f in files]

    if all(any(p in path for p in TEST_PATTERNS) for path in paths):
        return "test"
    if all(any(pat in path for pat in DOC_PATTERNS) or path.endswith((".md", ".rst")) for path in paths):
        return "docs"

    # config-only change
    exts = [path.rsplit(".", 1)[-1] for path in paths if "." in path]
    if exts and all(e in {"json", "yml", "yaml", "toml", "lock", "cfg", "ini", "xml"} for e in exts):
        return "chore"

    # removed more than added, fix hints in removed lines → fix
    added = sum(f.added for f in files)
    removed = sum(f.removed for f in files)
    removed_text = "\n".join(f.removed_text for f in files)
    added_text = "\n".join(f.added_text for f in files)
    if FIX_HINTS.search(removed_text) or (FIX_HINTS.search(added_text) and removed >= added):
        return "fix"
    if PERF_HINTS.search(added_text) and added < removed * 2:
        return "perf"
    if REFACTOR_HINTS.search(added_text) and not FEAT_HINTS.search(added_text):
        return "refactor"
    if any(f.is_new for f in files) or FEAT_HINTS.search(added_text) or ADDED_CALLS.search(added_text):
        return "feat"
    return "chore"


def guess_scope(files: list) -> str:
    """Scope = deepest shared top-level directory (or '' if too varied)."""
    tops = set()
    for f in files:
        parts = f.path.split("/")
        if len(parts) > 1:
            tops.add(parts[0])
        else:
            return ""
    return tops.pop() if len(tops) == 1 else ""


def subject(files: list, ctype: str) -> str:
    """Build a human subject line from the strongest signal available."""
    if len(files) == 1:
        f = files[0]
        base = f.path.rsplit("/", 1)[-1]
        if f.is_new:
            return f"add {base}"
        if f.is_deleted:
            return f"remove {base}"
        if ctype == "fix":
            return f"fix issue in {base}"
        if ctype == "refactor":
            return f"refactor {base}"
        m = DEFINITIONS.search(f.added_text)
        if m:
            return f"add {m.group(1)}"
        return f"update {base}"

    m = DEFINITIONS.search("\n".join(f.added_text for f in files))
    if m and ctype == "feat":
        return f"add {m.group(1)}"
    if ctype == "fix":
        return f"fix {len(files)} files"
    if ctype == "docs":
        return "update documentation"
    if ctype == "test":
        return "update tests"
    return f"update {len(files)} files"


def body(files: list, max_items: int = 6) -> list:
    """Short bullets summarizing the change set."""
    bullets = []
    for f in sorted(files, key=lambda f: -(f.added + f.removed))[:max_items]:
        base = f.path.rsplit("/", 1)[-1]
        note = []
        if f.is_new:
            note.append("new")
        if f.is_deleted:
            note.append("deleted")
        if f.is_rename:
            note.append("renamed")
        tag = f" ({','.join(note)})" if note else ""
        bullets.append(f"{f.path}{tag}: +{f.added} -{f.removed}")
    if len(files) > max_items:
        bullets.append(f"... and {len(files) - max_items} more files")
    return bullets


def analyze(diff_text: str) -> Analysis:
    files = parse_diff(diff_text)
    ctype = classify(files)
    return Analysis(
        files=files,
        type=ctype,
        scope=guess_scope(files),
        subject=subject(files, ctype),
        body=body(files),
        stats_added=sum(f.added for f in files),
        stats_removed=sum(f.removed for f in files),
    )
