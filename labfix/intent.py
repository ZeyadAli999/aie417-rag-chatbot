"""Lexical fast paths and bounded MiniLM intent comparisons for the web app."""

import re
from dataclasses import replace

import numpy as np

from .routing import EXTERNAL_LOOKUP, PLATFORM, Route, live_lookup, route_request


EXAMPLES = {
    'casual': (
        'how are you doing today', 'hello nice to meet you', 'hey what is up',
        'good evening hope you are well', 'how is it going',
    ),
    'ack': (
        'okay gotcha thanks', 'cool that helped', 'alright I understand',
        'great sounds good', 'thank you for helping me',
    ),
    'verify': (
        'are you sure about that', 'please double check what you said',
        'is that correct', 'will the previous command actually work',
        'can you confirm the last step', 'is that the right way to do it',
    ),
    'failure': (
        'it did not work', 'I tried your suggestion but it still fails',
        'the last command failed', 'I still get an error after doing that',
    ),
    'clarify': (
        'why', 'how come', 'what causes that', 'what does that mean',
        'help me understand why this happens', 'what is the reason',
    ),
    'command': (
        'give me only the command', 'just show the previous line of code',
        'only the command I should run', 'show just what to type',
    ),
    'simple': (
        'make that simpler', 'put it in plain English', 'say it in fewer words',
        'can you make it shorter', 'explain it for a beginner',
        'summarize your last answer briefly', 'explain it more simply',
    ),
    'follow-up': (
        'what about a different platform', 'and on windows', 'how would that work on my computer',
        'what if I need a different shell', 'can I do the same in a terminal',
    ),
    'technical': (
        'how do I install a python package', 'what does git status do', 'explain docker networking',
        'how can I create a virtual environment', 'the python interpreter returns module not found',
        'list commands for docker images', 'how do I find out why my script fails',
        'how do I set up git branches', 'what does this executable argument mean',
    ),
}

ARABIC = re.compile(r'[\u0600-\u06ff]')
DOMAIN = re.compile(
    r'\b(?:python|venv|pip3?|git|docker|pytorch|cuda|virtual environments?|container|traceback|branches)\b',
    re.I,
)
REFERENCE = re.compile(r'\b(?:that|those|it|previous|earlier|last|your|same|this|still|again)\b', re.I)
QUESTION = re.compile(r'\b(?:how|what|which|where|why|could|can|explain|help|list|show)\b', re.I)
FAILURE = re.compile(r"\b(?:fail(?:ed|s|ing)?|error|broke|broken|(?:didn't|doesn't|won't|not) work)\b", re.I)
VALIDITY = re.compile(r'\b(?:right|correct|valid|actually|work)\b', re.I)
REPLY = {
    'casual': ('I’m here and ready to help. What are you working on?', 'أهلاً! أنا معاك. بتشتغل على إيه؟'),
    'ack': ('Glad to help.', 'تمام، تحت أمرك.'),
    'failure': (
        'Thanks for trying it. What exact error or unexpected output did you see?',
        'خلّينا نحدد المشكلة. إيه الأمر اللي شغّلته وإيه رسالة الخطأ اللي ظهرت؟',
    ),
    'clarification-needed': (
        'Which command or step should I look at?',
        'تقصد أنهي أمر أو خطوة؟',
    ),
}


def normalized(text):
    text = text.casefold().replace('’', "'")
    text = re.sub(r'\b(u|ya|tho|thx|btw|gotcha)\b', lambda match: {
        'u': 'you', 'ya': 'you', 'tho': 'though', 'thx': 'thanks',
        'btw': 'by the way', 'gotcha': 'got it',
    }[match[0]], text)
    return ' '.join(re.findall(r"[\w]+(?:'[a-z]+)?", text))


def localized(kind, text):
    return REPLY[kind][bool(ARABIC.search(text))]


def explicit_kind(text, plain, history):
    if EXTERNAL_LOOKUP.search(text) or live_lookup(text):
        return 'unsupported'
    if ARABIC.search(text):
        # High-precision conversational cues. Technical Arabic goes through
        # the same local model for an English query for this English corpus.
        if re.fullmatch(r'(?:(?:أهلا|اهلا|مرحبا|السلام عليكم)(?: وسهلا)? ?|عامل (?:إيه|ايه)|إزيك|ازيك)+', plain):
            return 'casual'
        if re.fullmatch(r'(?:تمام|شكرا|شكرًا|تسلم|ماشي)(?: (?:تمام|شكرا|تسلم))?', plain):
            return 'ack'
        if re.fullmatch(r'(?:متأكد|متاكد|أنت متأكد|انت متأكد|هل أنت متأكد)', plain):
            return 'verify'
        return 'arabic-technical'
    if re.fullmatch(r'(?:hi|hello|hey)(?: there| labfix)?', plain):
        return 'casual'
    if re.fullmatch(r'(?:ok|okay|thanks|thank you|got it|nice|cool|great)(?: (?:thanks|got it))?', plain):
        return 'ack'
    if re.match(r'^(?:switching gears|new question|unrelated)\b', plain):
        return 'technical'
    if history and re.match(r'^(?:is|does|will|should|was|would)\b', plain) and VALIDITY.search(plain):
        if REFERENCE.search(plain) or PLATFORM.search(text):
            return 'verify'
    if history and FAILURE.search(plain) and not re.match(r'^(?:how|what|why|can|does|will|could|should)\b', plain):
        if not DOMAIN.search(text) and len(plain.split()) <= 15:
            return 'failure'
    if history and re.match(r'^(?:do|does|can|could|would) (?:those|that|it|the same)\b', plain):
        return 'follow-up'
    if DOMAIN.search(text) and QUESTION.search(text) and not REFERENCE.search(text):
        return 'technical'
    if history and PLATFORM.search(text) and not DOMAIN.search(text) and len(plain.split()) <= 9:
        if not QUESTION.search(text) and not re.search(r'\b(?:work|right|correct)\b', plain):
            return 'follow-up'
    return None


def current_topic(history, guess, reference=None):
    """Look at a bounded tail. Only user text or a stored user angle can anchor retrieval."""
    entries = list(history[-24:])
    candidates = []
    for index in range(len(entries) - 1, -1, -1):
        row = entries[index]
        if row['role'] != 'user':
            continue
        answer = entries[index + 1] if index + 1 < len(entries) and entries[index + 1]['role'] == 'assistant' else {}
        data = answer.get('metadata', {})
        kind = data.get('route')
        if not kind or kind == 'technical' and not data.get('route_method') and not DOMAIN.search(row['content']):
            kind = guess(row['content'], entries[:index])[0]
        if kind in {'technical', 'arabic-technical'}:
            candidates.append((index, row['content'][:440], data.get('query', '')))
            if not reference:
                break
    if not candidates:
        return '', '', []
    position = next((i for i, (_, topic, _) in enumerate(candidates)
                     if reference and reference.casefold() in topic.casefold()), 0)
    index, topic, query = candidates[position]
    end = candidates[position - 1][0] if position > 0 else len(entries)
    return topic, query, entries[index:end]


def retrieval_query(text, platform=''):
    """Add corpus vocabulary for common names and platform-specific documentation."""
    query = ' '.join(text.split())[:610]
    if re.search(r'\bpip\b', text, re.I) and re.search(r'\b(?:missing|bootstrap|restore|get it back|no module)\b', text, re.I):
        if 'ensurepip' not in query.casefold():
            query += ' bootstrap pip ensurepip'
    if platform.casefold() in {'windows', 'powershell'} and re.search(r'\b(?:venv|virtual environment)\b', text, re.I):
        # MiniLM ranks the venv activation table higher with the documentation's shell vocabulary.
        return 'Python venv Windows PowerShell activation command Scripts Activate.ps1'
    if not platform and re.search(r'\b(?:venv|virtual environment)\b', text, re.I) and re.search(r'\bactivat', text, re.I):
        return 'Python venv create virtual environment activation shell commands bin activate Scripts'
    return (query + ' ' + platform).strip() if platform and platform.casefold() not in query.casefold() else query


class ConversationalRouter:
    def __init__(self, embed):
        self.embed = embed
        self.labels = tuple(label for label, examples in EXAMPLES.items() for _ in examples)
        vectors = embed.encode([text for examples in EXAMPLES.values() for text in examples])
        self.prototypes = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-8)

    def intent(self, text, history):
        plain = normalized(text[:740])
        if kind := explicit_kind(text, plain, history):
            return kind, 'fast', None
        vector = self.embed.encode([plain])[0]
        scores = self.prototypes @ (vector / max(float(np.linalg.norm(vector)), 1e-8))
        maxima = {key: max(float(score) for label, score in zip(self.labels, scores) if label == key) for key in EXAMPLES}
        kind = max(maxima, key=maxima.get)
        score = maxima[kind]
        # A topical request needs a stronger semantic signal to be treated as
        # small talk; uncertain requests keep the established grounded path.
        if score >= (.51 if kind in {'casual', 'ack'} else .39):
            return kind, 'semantic', round(score, 3)
        previous = route_request(text, history)
        return previous.kind, 'fallback', round(score, 3)

    def resolve(self, text, history):
        kind, method, score = self.intent(text, history)
        if kind == 'failure' and re.search(r'[:\n]\s*\S', text):
            kind = 'follow-up'
        if kind in {'casual', 'ack', 'failure', 'clarification-needed'}:
            return Route(kind, response=localized(kind, text), method=method, score=score)
        if kind == 'unsupported':
            return replace(route_request(text, history), method=method, score=score)
        if kind == 'clarify' and history and history[-1].get('metadata', {}).get('route') == 'failure':
            return Route('clarify', response=(
                'I can explain the documented behavior. To tell why your attempt failed, I need the exact error or output.'
            ), method=method, score=score)
        if kind in {'technical', 'arabic-technical'}:
            return Route('technical', query=retrieval_query(text), method=method, score=score, translate=kind == 'arabic-technical')
        focus = DOMAIN.search(text) if REFERENCE.search(text) else None
        anchor, normalized_anchor, thread = current_topic(history, self.intent, focus[0] if focus else None)
        if not anchor:
            return Route('clarification-needed', response=localized('clarification-needed', text), method=method, score=score)
        platform = PLATFORM.search(text) or next((
            match for row in reversed(thread)
            if row['role'] == 'user' and (match := PLATFORM.search(row['content']))
        ), None)
        query = retrieval_query(normalized_anchor or anchor, platform[0] if platform else '')
        response_format = kind if kind in {'command', 'simple'} else ''
        kind = 'transform' if response_format else kind
        if kind == 'follow-up' and (not platform or re.search(r'[:\n]\s*\S', text)):
            query += ' ' + text[:150]
        previous = next(
            (row for row in reversed(thread) if row['role'] == 'assistant'
             and (row.get('metadata', {}).get('citations') or {}).get('valid', False)),
            None,
        )
        return Route(kind, query=query[:740], anchor=anchor, method=method, score=score,
                     response_format=response_format, platform=platform[0] if platform else '',
                     previous=previous, context=tuple(thread[-6:]))
