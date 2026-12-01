"""Web-only document query and narrow, source-checked command rendering."""

import re


VENV = re.compile(r'\b(?:venv|virtual environment)\b', re.I)
ACTIVATION = re.compile(r'\b(?:activat\w*|activation|Activate\.ps1|activate\.bat)\b', re.I)
CHECK_DOCKER = re.compile(r'\bdocker\b', re.I)
DOCKER_STATE = re.compile(r'\b(?:install\w*|running|daemon|version|cli)\b', re.I)
MEMORY = re.compile(r'\b(?:ram|memory)\b', re.I)
MEMORY_OPTION = r'`--memory=?`'
GIT_UNSTAGE = re.compile(r'\b(?:unstag\w*|git restore --staged|(?:undo|remove)\b[^.\n]{0,42}\bstag\w*)\b', re.I)


def search_query(decision):
    query = decision.text
    if decision.kind == 'check' and CHECK_DOCKER.search(query) and DOCKER_STATE.search(query) and not MEMORY.search(query):
        return 'Docker CLI docker info check installation client daemon version running'
    if re.search(r'\bgit\b', query, re.I) and GIT_UNSTAGE.search(query):
        return 'git restore --staged unstage file index keep working tree edits'
    if CHECK_DOCKER.search(query) and MEMORY.search(query):
        return 'Docker container memory RAM resource constraints hard limit --memory --memory-reservation'
    if VENV.search(query) and decision.shell in {'cmd', 'ps'}:
        return 'Python venv Windows PowerShell Activate.ps1 Scripts cmd.exe activate.bat create python -m venv'
    return query


def required_passages(query):
    """Literal evidence needed by the narrow renderers, ranked within each subset."""
    if 'docker info check installation' in query:
        return (('docker-resources', r'\bdocker info\b'),)
    if 'git restore --staged unstage' in query:
        return (('git-commit', r'\bgit restore --staged\b'),)
    if 'memory RAM resource constraints' in query:
        return (('docker-resources', r'container has no resource constraints'),
                ('docker-resources', MEMORY_OPTION))
    if VENV.search(query) and 'Activate.ps1 Scripts cmd.exe activate.bat' in query:
        return (
            ('python-venv', r'\bPowerShell\b[^\n]*\bActivate\.ps1\b'),
            ('python-venv', r'\bcmd\.exe\b[^\n]*\bactivate\.bat\b'),
            ('python-venv', r'\b(?:python|py) -m venv\b'),
        )
    return ()


def appear_in_history(folder, question, history):
    if not folder:
        return False
    texts = [question, *(item['content'] for item in history if item['role'] == 'user')]
    exact = re.compile(r'(?<![\w.-])' + re.escape(folder) + r'(?![\w.-])', re.I)
    return any(exact.search(item) for item in texts)


def venv_example(decision, question, history, evidence):
    """Assemble Windows venv commands only from the retrieved Python manual."""
    if (decision.shell not in {'cmd', 'ps'} or decision.kind in {'verify', 'check'}
            or not VENV.search(decision.text) or not ACTIVATION.search(decision.text)):
        return None
    excerpts = '\n'.join(chunk['text'] for chunk in evidence if chunk['metadata']['id'] == 'python-venv')
    if not excerpts:
        return None
    script, shell_name = ('Activate.ps1', 'PowerShell') if decision.shell == 'ps' else ('activate.bat', 'Command Prompt')
    if not any(shell_name.replace('Command Prompt', 'cmd.exe').casefold() in line.casefold()
               and script.casefold() in line.casefold() for line in excerpts.splitlines()):
        return None
    folder = decision.folder if appear_in_history(decision.folder, question, history) else '.venv'
    prefix = '.\\' if decision.shell == 'ps' else ''
    activate = f'{prefix}{folder}\\Scripts\\{script}'
    citation = '[source:python-venv]'
    if decision.format == 'command':
        return f'```text\n{activate}\n```\n\n{citation}'
    if decision.kind == 'follow' and re.search(r'(?i)\b(?:already|instead|switch)\b', question):
        return f'For an existing environment, activate it from your project directory in {shell_name}.\n\n```text\n{activate}\n```\n\n{citation}'
    if not re.search(r'\b(?:python|py) -m venv\b', excerpts, re.I):
        return None
    return (f'In {shell_name}, create and activate the same environment from your project directory.\n\n'
            f'```text\npython -m venv {folder}\n{activate}\n```\n\n{citation}')


def docker_installation_check(decision, evidence):
    if search_query(decision) != 'Docker CLI docker info check installation client daemon version running':
        return None
    source = next((item for item in evidence if re.search(r'\bdocker info\b', item['text'], re.I)), None)
    if not source:
        return None
    identifier = source['metadata']['id']
    return (f'I can’t inspect your laptop. Run `docker info` locally to check whether the Docker CLI can '
            f'contact its daemon. [source:{identifier}]\n\n'
            'If the shell cannot find the command, it may be missing or unavailable on your PATH. '
            'If the command runs but reports a connection error, check whether Docker is running.')


def git_unstage_example(decision, evidence):
    if decision.kind not in {'new', 'follow', 'check', 'verify'} or not GIT_UNSTAGE.search(decision.text) or 'git' not in decision.text.casefold():
        return None
    source = next((item for item in evidence if item['metadata']['id'] == 'git-commit'
                   and 'git restore --staged' in item['text']), None)
    if source is None:
        return None
    return ('Run `git restore --staged path/to/file`, replacing `path/to/file` with your file’s path. '
            'It removes the change from staging and keeps your working copy edits. [source:git-commit]')


def container_memory_answer(decision, question, evidence):
    if (decision.kind not in {'new', 'follow', 'check'} or not CHECK_DOCKER.search(decision.text)
            or not MEMORY.search(decision.text) or not re.search(r'\b(?:can|prevent|limit|keep|all|too much)\b', question, re.I)):
        return None
    excerpts = '\n'.join(item['text'] for item in evidence if item['metadata']['id'] == 'docker-resources')
    if 'container has no resource constraints' not in excerpts or not re.search(MEMORY_OPTION, excerpts):
        return None
    return ('By default, a Docker container can use as much memory as the host’s kernel allows. '
            'You can set a hard memory limit with `--memory`. [source:docker-resources]')
