from pathlib import Path
from dataclasses import dataclass

from custom_claude.config import config
from custom_claude.observability.logger import get_logger

from tree_sitter_language_pack import get_parser

logger = get_logger(__name__)

chunk_config = config.get("chunk") or {}
CHUNK_SIZE = int(chunk_config.get("size", 50))
CHUNK_OVERLAP = int(chunk_config.get("overlap", 10))

# Maps file extension → tree-sitter language name.
# tree-sitter-languages bundles all these grammars, no extra installs needed


EXTENSION_TO_LANGUAGE = {
  ".py": "python",
  ".js": "javascript",
  ".jsx": "javascript",
  ".ts": "typescript",
  ".tsx": "tsx",
  ".java": "java",
  ".go": "go",
  ".rs": "rust",
  ".cpp": "cpp",
  ".c": "c",
  ".cs": "c_sharp",
  ".rb": "ruby",
  ".php": "php",
  ".swift": "swift",
  ".kt": "kotlin",
  ".sh": "bash",
}


# Text/config files have no meaningful AST — we chunk them by line count instead.
TEXT_EXTENSIONS = {".md", ".txt", ".yaml", ".yml", ".json", ".toml"}
ALL_EXTENSIONS = set(EXTENSION_TO_LANGUAGE.keys()) | TEXT_EXTENSIONS

# Tree-sitter node type names that correspond to a named, indexable block
# These are consistent across languages - tree-sitter uses same names where possible
BLOCK_NODE_TYPES = {
  "function_definition", "function_declaration", "method_definition",
  "arrow_function", "class_definition", "class_declaration",
  "method_declaration", "constructor_declaration", "interface_declaration",
  "function_item",    # Rust uses this instead of function_definition
  "func_declaration", # Go
}


def _ts_value(node, name: str):
    value = getattr(node, name, None)
    if callable(value):
        return value()
    return value


def _node_kind(node) -> str:
    kind = _ts_value(node, "kind")
    if kind is None:
        kind = _ts_value(node, "type")
    return kind or "unknown"


def _node_children(node):
    children = _ts_value(node, "children")
    if children is not None:
        return children

    child_count = _ts_value(node, "child_count") or 0
    child = getattr(node, "child", None)
    if callable(child):
        return [child(i) for i in range(child_count)]

    return []


def _node_point(node, name: str):
    point = _ts_value(node, name)
    if point is None:
        alt_name = "start_point" if name == "start_position" else "end_point"
        point = _ts_value(node, alt_name)

    if point is None:
        return 0, 0

    if isinstance(point, tuple) and len(point) >= 2:
        return point[0], point[1]

    row = getattr(point, "row", None)
    column = getattr(point, "column", None)
    if row is not None and column is not None:
        return row, column

    return 0, 0


def _node_byte_range(node):
    start_byte = _ts_value(node, "start_byte") or 0
    end_byte = _ts_value(node, "end_byte") or 0
    return int(start_byte), int(end_byte)

@dataclass
class ParsedChunk:
    name: str
    type: str # "function"|"class"|"block"
    content: str
    source: str
    start_line:int
    end_line: int



def __extract_name(node, source:str)->str:
    """ Find the identifier child of a block and return its text as chunk name """
    for child in _node_children(node):
        if _node_kind(child) in ("identifier","name","property_identifier"):
            start_byte, end_byte = _node_byte_range(child)
            return source[start_byte:end_byte]
    return _node_kind(node) #fallback to node type if no name found



def __walk(node, source: str, filepath:str, chunks:list, depth: int):
    """
        Recursively walk with AST. When a named block node is found, record it and stop descending
        - this keeps chunks at top level and avoids duplicating nested functions
    """

    node_kind = _node_kind(node)

    if node_kind in BLOCK_NODE_TYPES:
        name = __extract_name(node,source)
        start_byte, end_byte = _node_byte_range(node)
        content = source[start_byte:end_byte]
        chunk_type = "class" if "class" in node_kind else "function"
        start_row, _ = _node_point(node, "start_position")
        end_row, _ = _node_point(node, "end_position")
        chunks.append(ParsedChunk(
            name = name,
            type=chunk_type,
            content=content,
            source=filepath,
            start_line=start_row + 1,
            end_line=end_row + 1
        ))
        logger.debug(f"  Found {chunk_type} '{name}' (lines {start_row + 1}-{end_row + 1})")
        return #stop here - dont index nested function/classes as separate chunks

    for child in _node_children(node):
        __walk(child, source, filepath, chunks, depth+1)


def __sliding_window(lines: list[str], filepath: str) -> list[ParsedChunk]:
    """
        Split lines into overlapping fixed chunks
        Used for text files and as a fallback when AST parsing finds nothing
    """

    if not lines:
        raise ValueError(f"Empty file: {filepath}")
    
    chunks=[]
    step = CHUNK_SIZE - CHUNK_OVERLAP
    if step <= 0:
        raise ValueError("Invalid chunk config: 'size' must be greater than 'overlap'")
    for i, start in enumerate(range(0,len(lines),step)):
        end = min(start + CHUNK_SIZE, len(lines))
        text = "\n".join(lines[start:end]).strip()
        if text:
            chunks.append(ParsedChunk(
                name = f"chunk_{i}", type="block", content=text,
                source=filepath, start_line=start+1, end_line=end
            ))
        if end == len(lines):
            break
    logger.info(f"Parsed {len(chunks)} chunks from {filepath}")
    return chunks


def _parse_with_treesitter(source: str, filepath: str, language_name:str)->list[ParsedChunk]:
    """ Parse source code with appropriate tree-sitter grammar and extract named blocks """
    logger.info(f"Parsing {language_name} file: {filepath}")
    parser = get_parser(language_name)
    tree = parser.parse(source)
    lines = source.splitlines()

    root = tree.root_node() if callable(getattr(tree, "root_node", None)) else tree.root_node
    chunks = []
    __walk(root, source, filepath, chunks, depth=0)

    #If the AST yielded nothing (e.g., a file with only imports), fall back to line chunks
    if not chunks:
        logger.warning(f"No AST blocks found in {filepath}, falling back to sliding window")
        return __sliding_window(lines, filepath)
    
    logger.info(f"Parsed {len(chunks)} chunks from {filepath}")
    return chunks

def parse_file(filepath: str) -> list[ParsedChunk]:
    """ Entry point - routes to AST parsing or sliding window based on file type """
    ext = Path(filepath).suffix.lower()

    try:
        if ext in TEXT_EXTENSIONS:
            lines = Path(filepath).read_text(encoding="utf-8", errors="ignore").splitlines()
            return __sliding_window(lines, filepath)
        
        language_name = EXTENSION_TO_LANGUAGE.get(ext)
        if not language_name:
            raise ValueError(f"Unsupported File Type: {ext}")
        
        source = Path(filepath).read_text(encoding="utf-8", errors="ignore")
        return _parse_with_treesitter(source, filepath, language_name)
    except PermissionError as e:
        logger.warning(f"Permission denied reading {filepath}: {e}")
        return []


def get_source_files(repo_path: str, skip_dirs: list[str]=None) -> list[str]:
    """ Recursively find all indexable source files under repo_path, skipping build/dev dirs. """
    skip = set(skip_dirs or [".venv", "venv", "__pycache__", ".git", "node_modules", "dist", "build"])
    files=[
        str(path) for path in Path(repo_path).rglob("*")
        if path.suffix.lower() in ALL_EXTENSIONS and not any(part in skip for part in path.parts)
    ]
    logger.info(f"Found {len(files)} source files in {repo_path}")
    return files




