"""Find Python code blocks in Markdown files and check them with pyflakes."""

import ast
import difflib
import re
import warnings
from dataclasses import dataclass
from pathlib import Path

from pyflakes import checker, messages

# A fenced block that starts with ```py or ```python (optionally with extra text after it)
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*(py|python|python3)\b.*$")

# The kinds of pyflakes messages we report. Others (like "imported but unused")
# are normal in docs examples, so we ignore them.
REPORTED = (messages.UndefinedName, messages.UndefinedLocal)


@dataclass
class CodeBlock:
    path: Path
    start_line: int  # line number in the .md file where the code starts
    code: str


@dataclass
class Problem:
    path: Path
    line: int
    message: str


def extract_blocks(path: Path) -> list[CodeBlock]:
    """Return every Python code block in a Markdown file, in order."""
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        match = FENCE_RE.match(lines[i])
        if not match:
            i += 1
            continue
        indent, fence = match.group(1), match.group(2)
        start = i + 1
        body = []
        i += 1
        while i < len(lines) and not lines[i].strip().startswith(fence):
            # Remove the fence's indentation (blocks inside lists are indented)
            line = lines[i]
            body.append(line[len(indent):] if line.startswith(indent) else line.lstrip())
            i += 1
        blocks.append(CodeBlock(path, start + 1, "\n".join(body)))
        i += 1
    return blocks


def defined_names(code: str) -> set[str]:
    """Names a block defines at the top level (variables, imports, functions, classes)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
    return names


def is_complete_example(tree: ast.Module) -> bool:
    """A block that imports something is meant to run on its own.

    Blocks without imports are usually excerpts from a bigger script
    (they use names like `args` defined elsewhere), so we don't check them.
    """
    return any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body)


def check_file(path: Path, ignore: set[str] = frozenset()) -> tuple[list[Problem], int, int]:
    """Check one Markdown file. Returns (problems, blocks checked, blocks skipped).

    Names in `ignore` (e.g. placeholders like `output_dir`) are never reported.
    """
    problems = []
    checked = skipped = 0
    # Docs often split one example across several blocks, so names defined in
    # earlier blocks on the same page count as defined in later ones.
    known: set[str] = set(ignore)
    for block in extract_blocks(path):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)  # e.g. "\." in docs strings
                tree = ast.parse(block.code)
        except SyntaxError:
            skipped += 1  # not valid Python: pseudo-code, shell output, etc.
            continue
        here = defined_names(block.code)
        if is_complete_example(tree):
            checked += 1
            result = checker.Checker(tree, builtins=known)
            seen = set()
            for msg in result.messages:
                if not isinstance(msg, REPORTED):
                    continue
                name = msg.message_args[0]
                if name in seen:  # report each missing name once per block
                    continue
                seen.add(name)
                line = block.start_line + msg.lineno - 1
                if name in here:
                    # Defined later in the same block: used before assignment
                    problems.append(Problem(path, line, f"'{name}' is used before it is defined"))
                    continue
                text = msg.message % msg.message_args
                # Suggest a defined name that looks similar (e.g. pipe -> pipeline)
                candidates = (here | known) - {name}
                close = difflib.get_close_matches(name, candidates, n=1, cutoff=0.8)
                close = close or sorted(n for n in candidates if n.startswith(name) and len(name) >= 3)
                if close:
                    text += f" (did you mean '{close[0]}'?)"
                problems.append(Problem(path, line, text))
        else:
            skipped += 1
        known |= here
    return problems, checked, skipped


def check_paths(paths: list[Path], ignore: set[str] = frozenset()) -> tuple[list[Problem], int, int]:
    """Check every .md file under the given files or folders."""
    files = []
    for p in paths:
        # is_file() skips broken symlinks, which would otherwise crash
        files.extend(sorted(f for f in p.rglob("*.md") if f.is_file()) if p.is_dir() else [p])
    all_problems, total_checked, total_skipped = [], 0, 0
    for f in files:
        problems, checked, skipped = check_file(f, ignore)
        all_problems += problems
        total_checked += checked
        total_skipped += skipped
    return all_problems, total_checked, total_skipped