"""Bounded, deterministic routing. Prior assistant text is never retrieval evidence."""
from dataclasses import dataclass
import re

from .grounding import live_lookup

GREETING = re.compile(r'(?:hi|hello|hey|good (?:morning|afternoon|evening))(?: there| labfix)?[!. ]*', re.I)
ACK = re.compile(r'(?:thanks(?: a lot)?|thank you|got it|okay|ok|that helped|great|cool)[!. ]*', re.I)
VERIFY = re.compile(r'^(?:are you sure|can you (?:verify|check|confirm)|why should i trust|is that (?:right|correct))\b', re.I)
CLARIFY = re.compile(
    r'^(?:explain (?:it|that)|simplify|what does (?:this|it|that) mean|say (?:it|that)|make (?:it|that))\b', re.I,
)
FOLLOW = re.compile(
    r'^(?:and (?:on|in|for|if)|what about|how about|what if|on (?:windows|mac|linux)|'
    r'can i (?:use|run|copy) (?:it|that|the same)|can you show (?:me )?(?:the|that)|'
    r'(?:show|give)(?: me)? (?:the|that) (?:code|command|previous))\b', re.I,
)
REFERENCE = re.compile(r'\b(?:that (?:command|code|flag|option|example)|previous (?:answer|command|code)|same (?:thing|command))\b', re.I)
PLATFORM = re.compile(r'\b(?:windows|powershell|linux|macos|ubuntu|bash|fish|zsh|cmd\.exe)\b', re.I)
EXTERNAL_LOOKUP = re.compile(
    r'^(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:'
    r'(?:browse|search|look up on) (?:the )?(?:web|internet)\b|'
    r'(?:open|read|scan|inspect|access) (?:my |this |the )?(?:local )?(?:files?|folders?|directories)\b)',
    re.I,
)


@dataclass(frozen=True)
class Route:
    kind: str
    query: str = ''
    anchor: str = ''
    response: str = ''
    method: str = 'fast'
    score: float | None = None
    response_format: str = ''
    platform: str = ''
    previous: dict | None = None
    context: tuple | None = None
    translate: bool = False


def route_request(text, history):
    text = text.strip()
    if EXTERNAL_LOOKUP.search(text):
        return Route('unsupported', response=(
            'I can’t browse the internet or open files on your machine. I can help using the indexed '
            'documentation and any relevant, non-sensitive details you share here.'
        ))
    if live_lookup(text):
        return Route('unsupported')
    if GREETING.fullmatch(text):
        return Route('casual', response="Hi, I’m LabFix. What are we debugging today?")
    if ACK.fullmatch(text):
        return Route('casual', response="You’re welcome. If you hit another snag, tell me what happened.")
    kind = 'verify' if VERIFY.search(text) else 'clarify' if CLARIFY.search(text) else (
        'follow-up' if FOLLOW.search(text) or REFERENCE.search(text) else 'technical'
    )
    if kind == 'technical':
        return Route(kind, query=text[:740])
    anchor_index = next((
        index for index, message in reversed(list(enumerate(history)))
        if message['role'] == 'user' and len(message['content']) >= 12
        and not (GREETING.fullmatch(message['content']) or ACK.fullmatch(message['content'])
                 or VERIFY.search(message['content']) or CLARIFY.search(message['content'])
                 or FOLLOW.search(message['content']) or REFERENCE.search(message['content'])
                 or live_lookup(message['content']) or EXTERNAL_LOOKUP.search(message['content']))
    ), None)
    if anchor_index is None:
        return Route('clarification-needed', response='Which command or issue should I look at? Give me a little context.')
    anchor = ' '.join(history[anchor_index]['content'].split())[:420]
    if kind in {'verify', 'clarify'} or REFERENCE.search(text):
        # Carry the most recent user-supplied platform into a meta request.
        platform = PLATFORM.search(text) or next((
            match for row in reversed(history[anchor_index + 1:]) if row['role'] == 'user'
            and (match := PLATFORM.search(row['content']))
        ), None)
        query = f'{anchor} — {platform[0]}' if platform else anchor
    else:
        query = f'{anchor} — {text[:170]}'
    return Route(kind, query=query, anchor=anchor)
