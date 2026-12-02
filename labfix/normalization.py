"""Normalize the constructs used by the pinned corpus without rendering includes."""
import re
from pathlib import PurePosixPath

NORMALIZATION_VERSION = 1
RST_DIRECTIVE = re.compile(r'^(\s*)\.\.\s+([\w-]+)::\s*(.*)$')
RST_ROLE = re.compile(r':[\w:-]+:`([^`]+)`')
RST_SKIP = {'include', 'toctree', 'contents', 'index', 'highlight', 'image', 'figure', 'literalinclude', 'audit-event'}


def normalize(text, path):
    lines = text.splitlines()
    suffix = PurePosixPath(path).suffix
    if suffix == '.md':
        lines = _markdown(lines)
    elif suffix == '.rst':
        lines = _rst(lines)
    elif suffix == '.adoc':
        lines = _asciidoc(lines)
    return '\n'.join(lines).strip()


def _markdown(lines):
    if lines and lines[0] == '---':
        end = next((i for i, line in enumerate(lines[1:], 1) if line == '---'), None)
        if end is not None:
            lines = lines[end + 1:]
    fenced = None
    in_comment = False
    for line in lines:
        fence = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
        if fence:
            marker = fence[1]
            if fenced is None:
                fenced = marker
            elif marker.startswith(fenced) and not fence[2].strip():
                fenced = None
            yield line
        elif fenced or line.startswith(('    ', '\t')):
            yield line
        else:
            if in_comment:
                _, end, line = line.partition('-->')
                if not end:
                    continue
                in_comment = False
            if '<!--' in line:
                before, _, after = line.partition('<!--')
                _, end, tail = after.partition('-->')
                in_comment = not bool(end)
                line = before + tail
            if re.match(r'^\s*(\{\{[<%]|:::\{|\[TOC\])', line) or line.strip() == ':::':
                continue
            line = re.sub(r'!?\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)', r'\1', line)
            yield re.sub(r'!?\[([^\]]+)\]\[[^\]]*\]', r'\1', line)


def _rst(lines):
    skip_indent = code_indent = None
    for line in lines:
        indent = len(line) - len(line.lstrip())
        if skip_indent is not None:
            if not line.strip() or indent > skip_indent:
                continue
            skip_indent = None
        if code_indent is not None:
            if not line.strip() or indent > code_indent:
                if not re.match(r'^\s*:(?:linenos|emphasize-lines|caption|name):', line):
                    yield line
                continue
            code_indent = None
        directive = RST_DIRECTIVE.match(line)
        if directive:
            kind, argument = directive[2], directive[3]
            if kind in RST_SKIP:
                skip_indent = indent
            elif kind in {'code-block', 'code', 'sourcecode', 'parsed-literal'}:
                code_indent = indent
                yield ''
            elif kind in {'option', 'envvar', 'describe', 'function', 'class', 'method', 'data'}:
                yield f'{directive[1]}{argument}'
            elif kind.startswith(('version', 'deprecated')):
                yield f'{directive[1]}{kind}: {argument}'
            elif argument:
                yield f'{directive[1]}{_rst_inline(argument)}'
            elif kind in {'warning', 'note', 'important'}:
                yield f'{directive[1]}{kind.capitalize()}:'
            continue
        if line.lstrip().startswith('.. '):
            skip_indent = indent
            continue
        if line.rstrip().endswith('::'):
            code_indent = indent
        yield _rst_inline(line)


def _rst_inline(line):
    line = RST_ROLE.sub(r'`\1`', line)
    return re.sub(r'`([^`]+?)\s+<[^<>]+>`_?', r'\1', line)


def _asciidoc(lines):
    block = ''
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped in {'----', '....', '````'}:
            previous = lines[index - 1].strip() if index else ''
            if block or not previous or previous.startswith('[') or stripped != '----':
                block = '' if block == stripped else (block or stripped)
            yield line
        elif block or line.startswith(('\t', '    ')):
            yield line
        elif stripped.startswith(('include::', '//', 'ifdef::', 'ifndef::', 'endif::', 'image::')):
            continue
        elif stripped in {'+', '|==='} or re.fullmatch(r'\[[\w#.,="/ -]+\]', stripped) or re.match(r'^:[\w-]+:', stripped):
            continue
        else:
            yield re.sub(r'linkgit:([\w-]+)\[(\d+)\]', r'\1(\2)', line)
