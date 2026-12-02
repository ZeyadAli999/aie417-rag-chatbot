"""Deterministic checks for a narrow set of grounding risks."""
import re

VERSION = 'capability-and-options-v1'
CAPABILITY = 'LabFix cannot inspect your machine, accounts, credentials, or live sensor readings.'
LIVE_ANSWER = (
    'Insufficient evidence. ' + CAPABILITY + ' Static documentation and sample output cannot establish '
    'your current state. Use a trusted local tool or the official account portal, and share only non-sensitive output.'
)
LIVE_SIGNAL = re.compile(
    r'\b(?:temperature|thermals?|fan speed|sensor|power draw|voltage|memory usage|disk space|utilization|'
    r'cpu usage|gpu usage|password|credentials?|access token|account status|account balance)\b', re.I,
)
PERSONAL_NOW = re.compile(r'\b(?:my|mine|our|this machine|this computer|on this pc|right now|live|currently)\b', re.I)
CHECK_METHOD = re.compile(
    r'\b(?:how (?:do|can|should|would|to)|show me how|what (?:tool|command)|which (?:tool|command)|'
    r'where (?:can|do) i|ways? to|steps? to)\b', re.I,
)
REQUEST_VALUE = re.compile(r'\b(?:what|which|tell|give|read|report|show|is|does|how (?:hot|much)|get)\b', re.I)
INLINE = re.compile(r'(?<!`)`([^`\n]+)`(?!`)')
FENCE = re.compile(r'(?ms)^`{3,}[^\n]*\n(.*?)^`{3,}[ \t]*$')
OPTION = re.compile(r'(?<![\w-])--[\w][\w-]*(?![\w-])')
COMMAND = re.compile(r'^\$?\s*([a-z][\w.-]*)(?:\s+([a-z][\w-]*))?(?=\s|$)', re.I)
NAMESPACED = {'git', 'docker', 'pip', 'pip3', 'kubectl', 'conda'}


def live_lookup(question):
    return bool(LIVE_SIGNAL.search(question) and PERSONAL_NOW.search(question)
                and REQUEST_VALUE.search(question) and not CHECK_METHOD.search(question))


def code_options(answer):
    """Extract long options from inline code and fenced command lines."""
    blocks = FENCE.findall(answer)
    prose = FENCE.sub('', answer)
    fragments = [line for block in blocks for line in block.splitlines()]
    for span in INLINE.finditer(prose):
        before = prose[max(0, span.start() - 35):span.start()]
        after = prose[span.end():span.end() + 45]
        if re.search(r"(?:do not use|don't use|avoid using)\s*$", before, re.I) or re.match(
            r'\s+(?:is|are)\s+(?:not (?:a valid|supported|available|an option)|invalid|unsupported)\b', after, re.I
        ):
            continue
        fragments.append(span[1])
    for fragment in fragments:
        fragment = fragment.strip()
        if fragment.startswith(('#', '//')):
            continue
        command = COMMAND.match(fragment)
        name = command[1].lower() if command else None
        subcommand = command[2].lower() if command and command[2] else None
        owner = f'{name} {subcommand}' if name in NAMESPACED and subcommand else None
        for option in OPTION.findall(fragment):
            yield owner, option


def supporting_chunks(owner, option, evidence):
    matches = []
    for chunk in evidence:
        source = chunk['metadata']
        text = chunk['text']
        option_pattern = re.compile(rf'(?<![\w-]){re.escape(option)}(?![\w-])')
        if owner and source['id'].lower().replace('-', ' ') != owner:
            literal = re.escape(owner).replace(r'\ ', r'\s+')
            # Require the option on the invocation line when the document is not the command manual.
            if not re.search(rf'(?<![\w-]){literal}\s+[^\n]{{0,100}}?{option_pattern.pattern}', text, re.I):
                continue
        if option_pattern.search(text):
            matches.append(chunk['id'])
    return matches


def verify_answer(question, answer, evidence, rag):
    checks = {'version': VERSION, 'method': 'deterministic', 'action': 'unchanged',
              'reason': None, 'options': []}
    if live_lookup(question):
        checks.update(action='withheld', reason='live_or_account_lookup')
        return LIVE_ANSWER, checks
    if rag:
        for owner, option in dict.fromkeys(code_options(answer)):
            matches = supporting_chunks(owner, option, evidence)
            checks['options'].append({'command': owner, 'option': option, 'supporting_chunks': matches})
        unmatched = [item for item in checks['options'] if not item['supporting_chunks']]
        if unmatched:
            checks.update(action='withheld', reason='unmatched_command_option')
            return ('Insufficient evidence to verify all command options in this response. '
                    'I withheld the suggested instructions. Open the retrieved documentation to check the command.'), checks
    return answer, checks
