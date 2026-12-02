"""Conversation-local state derived from saved turns, with a stable technical anchor."""

from dataclasses import dataclass, replace
import re


TOOL = re.compile(r'\b(?:git|python|pip|venv|docker|containers?|pytorch|torch|cuda|sys\.path|autograd)\b', re.I)
MEMORY = re.compile(r'\b(?:ram|memory|[kmg]i?b|vram|cache)\b', re.I)
GPU = re.compile(r'\b(?:gpu|vram|cuda|pytorch|torch)\b', re.I)
HOST = re.compile(r'\b(?:ram|host|system memory|docker|container)\b', re.I)
COMMAND_ONLY = re.compile(r'\b(?:only|just)\b.{0,40}\b(?:command|line|type|paste)\b|\bcommand only\b', re.I)
CONSULT = re.compile(r"\b(?:that|this|those|same|still|instead|it|those steps|already)\b|^\s*(?:and|even|nah|ok)\b", re.I)
VERIFY = re.compile(r'^\s*(?:are\s+(?:you|u)\s+)?(?:you\s+|u\s+)?sure\b|^\s*(?:will|would|does|do|can|is)\s+(?:that|this|it|those)\b', re.I)
FAILURE = re.compile(r"\b(?:failed|failure|blew up|didn['’]?t work|doesn['’]?t work|hasn['’]?t restarted|still broken|error)\b", re.I)
SHELL = re.compile(r'\b(powershell|pwsh|cmd\.exe|command prompt|bash|zsh)\b', re.I)
SYSTEM = re.compile(r'\b(windows|macos|linux|ubuntu)\b', re.I)
PREFERENCE = re.compile(r'\b(beginner|new to this|one step at a time|step by step|short answers?|short repl(?:y|ies)|brief answers?)\b', re.I)
OBJECT = re.compile(r'\b(?:stag(?:e|ed|ing)|branch(?:es)?|file|folder|directory|environment|port|image|policy|script)\b', re.I)
NAME_QUESTION = re.compile(
    r"\b(?:what(?:'s| is) your (?:preferred )?(?:name|nickname)|what (?:should|can) I call you|"
    r"may I (?:know|ask) your name|what would you like (?:me to call you|to call yourself))\b|"
    r"(?:اسمك إيه|ما اسمك|أناديك بإيه)", re.I,
)
NAME_INTRO = re.compile(r"^\s*(?:my name is|you can call me|call me|اسمي|ناديني|ممكن تناديني)\s+([^.!؟\r\n]+)", re.I)
NAME_WORDS = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*(?: [^\W\d_]+(?:['’\-][^\W\d_]+)*){0,2}", re.UNICODE)
NON_NAMES = frozenset('yes no why sure thanks okay ok nope actually please that this it one lol تمام أيوه لا شكرا ليه'.split())
NAME_RECALL = re.compile(r"\b(?:what(?:'s| is) my (?:name|nickname)|do you (?:know|remember) my (?:name|nickname)|"
                         r"what (?:should|do|did) (?:you|I say you should) call me)\b|اسمي إيه", re.I)


def shell_from(text):
    if match := SHELL.search(text):
        name = match[0].lower()
        return 'ps' if name in {'pwsh', 'powershell'} else 'cmd' if name in {'cmd.exe', 'command prompt'} else 'sh'
    return 'any'


def same_domain(a, b):
    def domains(text):
        groups = ('python|pip|venv|sys.path', 'git', 'docker|container|containers', 'pytorch|torch|cuda|autograd')
        return {group for group in groups if re.search(r'\b(?:' + group.replace('.', r'\.') + r')\b', text, re.I)}
    first, second = domains(a), domains(b)
    return bool(first & second) or not first or not second


@dataclass(frozen=True)
class ContextState:
    topic: str = ''
    goal: str = ''
    answer_number: int | None = None
    pending: str = ''
    shell: str = 'any'
    folder: str = ''
    operating_system: str = ''
    preference: str = ''
    failure: str = ''
    command: str = ''
    staging_operation: str = ''
    staging_target: str = ''
    preferred_name: str = ''

    def caption(self):
        fields = (
            ('Documentation topic', self.topic), ('User goal', self.goal),
            ('Shell', '' if self.shell == 'any' else self.shell), ('Folder', self.folder),
            ('Operating system', self.operating_system), ('User preference', self.preference),
            ('Reported result', self.failure), ('Open question', self.pending),
            ('Previously suggested command', self.command), ('Preferred name', self.preferred_name),
        )
        return '\n'.join(f'{name}: {value}' for name, value in fields if value)


def offered_name(text, pending=''):
    introduction = NAME_INTRO.match(text)
    if introduction:
        value = introduction[1].strip()
    elif NAME_QUESTION.search(pending):
        value = text.strip().rstrip('.!')
    else:
        return ''
    if len(value) <= 40 and NAME_WORDS.fullmatch(value) and not (
        set(value.casefold().split()) & NON_NAMES or TOOL.search(value) or SHELL.search(value)
    ):
        return value
    return ''


def user_constraints(state, text):
    shell = shell_from(text)
    system = SYSTEM.search(text)
    preference = PREFERENCE.search(text)
    return replace(state, shell=shell if shell != 'any' else state.shell,
                   operating_system=system[0] if system else state.operating_system,
                   preference=preference[0] if preference else state.preference,
                   failure=text if FAILURE.search(text) and not re.search(r'\b(?:if|what does)\b', text, re.I) else state.failure)


def prior_state(history):
    """Read only this chat's persisted state, or reconstruct it for older saved chats."""
    state = ContextState()
    for row in reversed(history):
        saved = row.get('metadata', {}).get('conversation_state')
        if isinstance(saved, dict):
            state = ContextState(**{key: value for key, value in saved.items() if key in ContextState.__dataclass_fields__})
            state = replace(state, command='')
            if row['metadata'].get('advance_anchor'):
                state = replace(state, answer_number=row.get('number'))
            break
    if not state.topic:
        for index in range(len(history) - 1, -1, -1):
            row = history[index]
            data = row.get('metadata', {})
            if row['role'] == 'assistant' and data.get('query') and (data.get('citations') or {}).get('valid'):
                preceding = next((item['content'] for item in reversed(history[:index]) if item['role'] == 'user'), '')
                state = replace(state, topic=data['query'], goal=preceding, answer_number=row.get('number'))
                break
    for row in history[-8:]:
        if row['role'] == 'user':
            state = user_constraints(state, row['content'])
    return state


def context_rows(history, state):
    """Keep the technical anchor and nearby turns. Never promote a clarification reply."""
    latest = list(history[-5:])
    anchor = next((index for index, row in enumerate(history) if state.answer_number is not None
                   and row.get('number') == state.answer_number), None)
    if anchor is not None:
        older = history[max(0, anchor - 1):anchor + 1]
        latest = [*(row for row in older if row not in latest), *latest]
    return latest


def continuation(text, state):
    return bool(state.topic and same_domain(text, state.topic) and (
        COMMAND_ONLY.search(text) or VERIFY.search(text) or CONSULT.search(text)
        or re.fullmatch(r'\s*(?:why|how so|which one|what happened)\s*[?.!]*', text, re.I)
        or shell_from(text) != 'any' or (OBJECT.search(text) and OBJECT.search(state.topic + ' ' + state.goal))
        or (MEMORY.search(text) and MEMORY.search(state.topic))
    ))


def ambiguous_memory(text, state):
    return bool(MEMORY.search(text) and not (GPU.search(text) or HOST.search(text) or GPU.search(state.topic) or HOST.search(state.topic)))
