"""Disposable, scope-limited map. All edges and search hits are static leads."""

import ast
from collections import defaultdict
import json
from pathlib import Path
import re
import tokenize
from urllib.parse import urlsplit
from urllib.request import url2pathname

from guidance import scope_chain
from workspace import PACKAGES, PROJECTS, ordinary, redirected

SKIP = {"node_modules", "__pycache__", "venv", "dist", "build", "target"}
TEXT = {".py", ".pyi", ".md", ".js", ".ts", ".jsx", ".tsx", ".html", ".rs",
        ".java", ".go", ".cs", ".cpp", ".c", ".h", ".css"}


def sources(scope):
    pending = [scope]
    while pending:
        folder = pending.pop()
        for path in sorted(folder.iterdir()):
            if path.name.lower() == ".git":
                raise ValueError(f"nested repository: {folder}")
            if path.name.startswith(".") or path.name.lower() in SKIP or redirected(path.lstat()):
                continue
            if path.is_dir():
                pending.append(path)
            elif path.suffix.lower() in TEXT and path.is_file():
                yield path


def workspace_symbols(export: Path, candidates):
    """Accept a saved LSP workspace/symbol result. Never open paths from the export."""
    if not ordinary(export) or export.stat().st_size > 8_000_000:
        raise ValueError("expected a local LSP JSON file up to 8 MB")
    response = json.loads(export.read_text(encoding="utf-8-sig"))
    rows = response.get("result") if isinstance(response, dict) else response
    if not isinstance(rows, list):
        raise ValueError("expected workspace/symbol results")
    for row in rows:
        try:
            name, location = row["name"], row["location"]
            uri = urlsplit(location["uri"])
            if uri.scheme != "file" or uri.netloc not in ("", "localhost"):
                continue
            path = Path(url2pathname(uri.path))
            if path not in candidates:
                continue
            line = location.get("range", {}).get("start", {}).get("line")
            if (not isinstance(name, str) or not name.isprintable()
                    or (line is not None and (type(line) != int or line < 0))):
                raise ValueError("invalid LSP name or line")
            yield path, name, line + 1 if line is not None else "?"
        except (TypeError, KeyError, AttributeError) as error:
            raise ValueError("malformed LSP workspace symbol") from error


def python_facts(path: Path, source: str, module: str):
    tree = ast.parse(source, filename=str(path))
    package = module.split(".")
    if path.stem != "__init__":
        package.pop()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield "definition", node.name, node.lineno
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield "imports", alias.name, node.lineno
        elif isinstance(node, ast.ImportFrom):
            prefix = package[:len(package) - node.level + 1] if node.level else []
            base = ".".join(prefix + ([node.module] if node.module else []))
            for alias in node.names:
                yield "imports", ".".join(filter(None, (base, alias.name))), node.lineno


def render(root: Path, requested: Path, query: str, limit: int, lsp: Path | None):
    scope = scope_chain(root, requested)[-1]
    if scope in (root, root / PROJECTS, root / PACKAGES) or not 1 <= limit <= 100:
        raise ValueError("select one subdirectory and a limit between 1 and 100")
    paths = []
    size = 0
    for path in sources(scope):
        size += path.stat().st_size
        if len(paths) >= 1000 or size > 16_000_000:
            raise ValueError("narrow the map scope (1000 files or 16 MB maximum)")
        paths.append(path)
    candidates = set(paths)
    symbols = defaultdict(list)
    if lsp:
        for path, name, line in workspace_symbols(lsp, candidates):
            symbols[path].append(("lsp", name, line))

    modules = {}
    for path in paths:
        if path.suffix in (".py", ".pyi"):
            parts = path.relative_to(scope).with_suffix("").parts
            modules[path] = ".".join(parts[:-1] if path.stem == "__init__" else parts)
    module_paths = {module: path for path, module in modules.items()}
    terms = set(query.casefold().split())
    scores = defaultdict(int)
    edges = set()
    warnings = []
    for path in paths:
        try:
            if path in modules:
                with tokenize.open(path) as stream:
                    content = stream.read()
                symbols[path].extend(python_facts(path, content, modules[path]))
            else:
                content = path.read_text(encoding="utf-8-sig")
        except (SyntaxError, UnicodeError, RecursionError) as error:
            warnings.append(f"skipped {path.relative_to(root)} ({type(error).__name__})")
            continue
        relative = path.relative_to(scope).as_posix().casefold()
        scores[path] = 2 * sum(term in relative for term in terms)
        if terms:
            lower = content.casefold()
            scores[path] += sum(term in lower for term in terms)
        for kind, name, _ in symbols[path]:
            if kind == "imports":
                parent = name.rpartition(".")[0]
                target = module_paths.get(name) or (module_paths.get(parent) if parent else None)
                if target and target != path:
                    edges.add((path, target))
            else:
                scores[path] += sum(8 if term == name.casefold() else 3 if term in name.casefold() else 0
                                    for term in terms)
    if terms:
        hits = {path for path, points in scores.items() if points}
        for a, b in edges:
            if a in hits:
                scores[b] += 1
            if b in hits:
                scores[a] += 1
    ordered = sorted((p for p in scores if scores[p] or not terms), key=lambda p: (-scores[p], p))
    rows = [f"Static candidates only. {len(ordered)} matches in {len(paths)} files. Verify dispatch at runtime."]
    for path in ordered[:limit]:
        defs = [(name, f"{kind} {name[:80]}:{line}") for kind, name, line in symbols[path]
                if kind != "imports"]
        defs.sort(key=lambda item: not any(term in item[0].casefold() for term in terms))
        imports = sorted(b.relative_to(root).as_posix() for a, b in edges if a == path)
        label = ", ".join(label for _, label in defs[:6])
        if imports:
            label += " -> " + ", ".join(imports[:6])
        rows.append(f"{path.relative_to(root).as_posix()}  {label}".rstrip())
    if warnings:
        rows.append(f"{len(warnings)} incomplete files. " + ", ".join(warnings[:3]))
    return "\n".join(rows)
