"""Read-only and index-changing Git operations have distinct scopes."""

import re


STAGING = re.compile(r'\b(?:staged|unstaged|unstage|staging(?: area)?|(?:git )?index)\b', re.I)
INSPECT = re.compile(r'\b(?:inspect|show|see|view|list|check|review|compare|look at|status|diff)\b', re.I)
DIFF = re.compile(r'\b(?:diff|patch)\b', re.I)
MUTATION = re.compile(r'\b(?:unstage|unstages|unstaging|undo staging|restore --staged|'
                      r'(?:undo|remove|take)\b[^.\n]{0,70}\b(?:staged|staging|index))\b', re.I)
UNDO_RECENT = re.compile(r'\bstaged\b[\s\S]{0,140}\b(?:undo|reverse)\s+(?:that|it)\b', re.I)
GIT_CONTEXT = re.compile(r'\b(?:git|commit|staged|unstaged|unstage|staging area)\b', re.I)
MUTATING_COMMAND = re.compile(r'\bgit\s+(?:add|restore|reset|rm|commit|stash|apply|update-index|'
                              r'read-tree|checkout|switch)\b', re.I)
BARE_RESTORE = re.compile(r'\bgit\s+restore\s+--staged\b', re.I)
RESTORE_PATH = re.compile(r'[ \t]+(?:--[ \t]+)?(?:[a-zA-Z0-9_.]|["<][a-zA-Z0-9_.])')
TARGET_REFERENCE = re.compile(r'\b(?:that|this|same|it|the file)\b', re.I)
CHANGED_TARGET = re.compile(r'\b(?:another|different|other|all|every|both)\b', re.I)
FILE_TOKEN = re.compile(r'(?:[A-Za-z0-9_.][A-Za-z0-9_./ -]{0,119})\Z')
FILE_NAME = re.compile(r'(?<![\w./-])(?:[A-Za-z0-9_][\w./-]*[./][A-Za-z0-9_][\w./-]*)(?![\w./-])')

QUERIES = {
    'status': 'git status show staged index and unstaged working tree changes',
    'staged_diff': 'git diff --cached inspect staged patch index changes',
    'unstaged_diff': 'git diff inspect unstaged working tree changes',
    'unstage': 'git restore --staged unstage file index keep working tree edits',
}
RENDERERS = {
    'status': ('git-status', 'git status'),
    'staged_diff': ('git-status', 'git diff --cached'),
    'unstaged_diff': ('git-status', 'git diff'),
    'unstage': ('git-commit', 'git restore --staged'),
}


def operation(text, topic=''):
    if not STAGING.search(text) or not GIT_CONTEXT.search(text + ' ' + topic):
        return ''
    # A description of unstaged changes says nothing about removing them from the index.
    if INSPECT.search(text) and (
        not MUTATION.search(text) or re.search(r'\b(?:and|versus|vs\.?)\s+unstaged\b', text, re.I)
    ):
        if DIFF.search(text) and not re.search(r'\bstaged\s+(?:and|versus|vs\.?)\s+unstaged\b', text, re.I):
            return 'unstaged_diff' if re.search(r'\bunstaged\b', text, re.I) else 'staged_diff'
        return 'status'
    return 'unstage' if MUTATION.search(text) or UNDO_RECENT.search(text) else ''


def requested_path(text):
    """Use a safely representable relative name explicitly supplied by the user."""
    def safe(name):
        return bool(FILE_TOKEN.fullmatch(name) and not name.startswith(('/', '-'))
                    and all(piece not in {'', '..'} for piece in name.split('/')))

    quoted = re.findall(r'`([^`\r\n]+)`|["“]([^"”\r\n]+)["”]|\'([^\'\r\n]+)\'', text)
    names = {name for choices in quoted for name in choices if name and safe(name)}
    if not names:
        names = {name for match in FILE_NAME.finditer(text) if safe(name := match[0].rstrip('.'))}
    return next(iter(names)) if len(names) == 1 else ''


def passage_for(op):
    source, command = RENDERERS[op]
    return source, re.escape(command) + r'(?![\w-])' + (r'(?!\s+--cached)' if op == 'unstaged_diff' else '')


def staging_example(op, target, command_only, evidence, *, explain_only=False):
    source, pattern = passage_for(op)
    if not any(chunk['metadata']['id'] == source and re.search(pattern, chunk['text'])
               for chunk in evidence):
        return None
    command = RENDERERS[op][1]
    if op == 'unstage':
        path = target or 'path/to/file'
        command += ' "' + path + '"' if ' ' in path else ' ' + path
    citation = f'[source:{source}]'
    if command_only:
        return f'```\n{command}\n```\n\n{citation}'
    explanations = {
        'status': 'This shows the state of the index and working tree.',
        'staged_diff': 'This shows the patch staged for the next commit.',
        'unstaged_diff': 'This shows unstaged changes to tracked files.',
        'unstage': ('This removes the change from staging and keeps your working copy edits.'
                    if target else 'Replace `path/to/file` with your file’s path. This keeps your working copy edits.'),
    }
    if explain_only and op == 'unstage':
        return f'`{command}` removes the change from staging and leaves the working-tree file intact. {citation}'
    return f'Run `{command}`. {explanations[op]} {citation}'


def safe_staging_answer(op, answer):
    if op and op != 'unstage':
        return not MUTATING_COMMAND.search(answer)
    if op == 'unstage':
        return all(RESTORE_PATH.match(answer, match.end()) for match in BARE_RESTORE.finditer(answer))
    return True
