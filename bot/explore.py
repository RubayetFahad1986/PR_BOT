"""Explore subagent (Step 4).

Reads a unified diff and produces a small, focused context summary for the
review subagents — instead of dumping whole files into the main session.
This is the context-management boundary: downstream agents only ever see
this summary, never the raw repository.
"""

from dataclasses import dataclass, field

MAX_SNIPPET_LINES = 40  # context budget per file (Step 6)


@dataclass
class FileContext:
    path: str
    added_lines: list[tuple[int, str]] = field(default_factory=list)
    removed_lines: list[str] = field(default_factory=list)

    @property
    def is_test_file(self) -> bool:
        name = self.path.replace("\\", "/").split("/")[-1]
        return name.startswith("test_") or name.endswith("_test.py")


@dataclass
class PRContext:
    files: list[FileContext]

    @property
    def touches_source(self) -> bool:
        return any(f.added_lines and not f.is_test_file for f in self.files)

    @property
    def touches_tests(self) -> bool:
        return any(f.is_test_file for f in self.files)

    def summary(self) -> str:
        lines = [f"PR touches {len(self.files)} file(s):"]
        for f in self.files:
            lines.append(
                f"- {f.path}: +{len(f.added_lines)}/-{len(f.removed_lines)} "
                f"({'test' if f.is_test_file else 'source'})"
            )
        return "\n".join(lines)


def explore_diff(diff_text: str) -> PRContext:
    """Parse a unified diff into per-file added/removed lines (budgeted)."""
    files: list[FileContext] = []
    current: FileContext | None = None
    new_lineno = 0

    for raw in diff_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            if path.startswith("b/"):
                path = path[2:]
            current = FileContext(path=path)
            files.append(current)
        elif raw.startswith("@@") and current is not None:
            # @@ -a,b +c,d @@ -> new file starts at line c
            try:
                new_lineno = int(raw.split("+")[1].split(",")[0].split(" ")[0])
            except (IndexError, ValueError):
                new_lineno = 0
        elif current is not None and raw.startswith("+") and not raw.startswith("+++"):
            if len(current.added_lines) < MAX_SNIPPET_LINES:
                current.added_lines.append((new_lineno, raw[1:]))
            new_lineno += 1
        elif current is not None and raw.startswith("-") and not raw.startswith("---"):
            if len(current.removed_lines) < MAX_SNIPPET_LINES:
                current.removed_lines.append(raw[1:])
        elif current is not None and not raw.startswith(("---", "diff ", "index ")):
            new_lineno += 1

    return PRContext(files=[f for f in files if f.path != "/dev/null"])
