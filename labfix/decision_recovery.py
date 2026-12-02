"""Repair a selected action without trusting rejected assistant output as evidence."""

from dataclasses import replace
import re

from .conversation_context import (
    COMMAND_ONLY, FAILURE, OBJECT, TOOL, VERIFY, ambiguous_memory, continuation, same_domain, shell_from,
)
from .decision import Decision
from .staging import QUERIES, operation


FAILURE_WITH_DETAILS = re.compile(r'[:\n]\s*\S|`[^`]+`|\b(?:traceback|exit code \d+|error [a-z0-9_-]+\d)\b', re.I)
SIMPLE = re.compile(r'\b(?:simpl\w*|beginner|plain english|in two sentences|shorter)\b', re.I)
SELF_CONTAINED = re.compile(r'\b(?:how|why|which|where|what|undo|list|restore|remove|keep|create|change)\b', re.I)
CONCEPTUAL = re.compile(r'^\s*(?:why (?:can|does|do)|can (?:a|an|the)|how does|what does)\b', re.I)
INDEPENDENT = re.compile(r'\b(?:how|what|why|where|when|which|should)\b', re.I)
FEATURE = re.compile(
    r'\b(?:git|python|docker|pytorch|torch|virtual environment|pip|venv|'
    r'push|pull|rebase|commit|branches?|containers?|images?|autocast|gradscaler|amp|gradients?|cuda)\b', re.I,
)
PURE_FORMAT = re.compile(
    r"\s*(?:(?:ok(?:ay)?|please|sorry|sry)[,\s]+)*(?:(?:just|only)\s+(?:the\s+)?(?:command|line)"
    r"(?:\s+(?:I (?:should|can)|to)\s+(?:paste|type|run|copy))?|command only|"
    r"(?:just |only )?(?:tell|show|give)\s+me\s+(?:just |only )?(?:the (?:command|line)"
    r"(?:\s+(?:I (?:should|can)|to)\s+(?:paste|type|run|copy))?|what to (?:type|paste|run)))"
    r"(?:\s*,?\s*please)?\s*[.!?]*\s*", re.I,
)


def anchor_ref(state, window):
    if state.answer_number is None:
        return 0
    return next((index for index, row in enumerate(window, 1) if row.get('number') == state.answer_number), 0)


def standalone_request(question, query):
    """A named task can use its validated query without a conversation pointer."""
    return bool(INDEPENDENT.search(question) and FEATURE.search(question)
                and FEATURE.search(query) and same_domain(question, query)
                and not VERIFY.search(question))


def resolve_action(decision, error, question, state, window):
    reference = anchor_ref(state, window)
    focus = continuation(question, state)
    command_only = bool(COMMAND_ONLY.search(question))
    tool = TOOL.search(question)
    if ambiguous_memory(question, state):
        return Decision('clarify', 'Do you mean system RAM, GPU memory (VRAM), or a Docker container limit?'), 'ambiguous_memory'
    if state.topic and same_domain(question, state.topic) and FAILURE.search(question):
        if not FAILURE_WITH_DETAILS.search(question) and not re.search(r'\b(?:if|would|what does)\b', question, re.I):
            return Decision('clarify', 'What exact error or result did you get when you tried it?'), 'reported_failure'
    if (op := operation(question, state.topic)) and '--short' not in question:
        fmt = 'command' if command_only else (decision.format if decision and decision.action == 'search' else 'normal')
        return Decision('search', QUERIES[op], 'new', format=fmt), 'staging_operation'
    if PURE_FORMAT.fullmatch(question) and state.topic:
        if state.pending and window and window[-1].get('metadata', {}).get('route') == 'clarify':
            return Decision('clarify', state.pending), 'command_needs_clarification'
        current_shell = shell_from(question)
        # Formatting follows the latest task, including a task whose answer was withheld.
        latest = next((row for row in reversed(window) if row.get('metadata', {}).get('query')), None)
        query = latest['metadata']['query'] if latest else state.topic
        return Decision('search', query, 'transform', 0,
                        state.shell if current_shell == 'any' else current_shell, 'command', state.folder), 'command_format'
    if decision and decision.action == 'search':
        if tool and not same_domain(question, decision.text):
            return Decision('search', question, 'new', shell=shell_from(question)), 'query_domain_recovered'
        kind = decision.kind
        if kind == 'check' and CONCEPTUAL.search(question):
            kind = 'follow' if focus else 'new'
            decision = replace(decision, kind=kind, reference=decision.reference if focus else 0)
        relevant = bool(decision.reference and same_domain(window[decision.reference - 1]['metadata'].get('query', ''), decision.text)) if (
            0 < decision.reference <= len(window) and 'metadata' in window[decision.reference - 1]) else False
        if kind in {'follow', 'verify', 'transform'} and not relevant and not focus:
            if tool or (not VERIFY.search(question) and OBJECT.search(question) and SELF_CONTAINED.search(question)
                        and TOOL.search(decision.text)) or standalone_request(question, decision.text):
                return replace(decision, kind='new', reference=0), 'standalone_with_false_reference'
            if state.topic and same_domain(decision.text, state.topic):
                focus = True
            else:
                return Decision('clarify', 'Which earlier step or command are you referring to?'), 'missing_reference'
        if focus and (kind != 'new' or not tool):
            shell = shell_from(question)
            purpose = 'verify' if VERIFY.search(question) and not SIMPLE.search(question) else kind
            if purpose in {'new', 'check'}:
                purpose = 'follow'
            return replace(decision, kind=purpose, reference=reference or decision.reference,
                           shell=shell if shell != 'any' else decision.shell if decision.shell != 'any' else state.shell,
                           folder=decision.folder or state.folder,
                           format='simple' if SIMPLE.search(question) else decision.format), 'reference_recovered' if reference and not relevant else None
        return decision, None
    if focus and (error or VERIFY.search(question) or OBJECT.search(question) or SIMPLE.search(question)
                  or shell_from(question) != 'any' or re.fullmatch(r'\s*(?:why|how so)\s*[?.!]*', question, re.I)):
        purpose = 'verify' if VERIFY.search(question) else 'follow'
        return Decision('search', state.topic, purpose, reference, state.shell,
                        'simple' if SIMPLE.search(question) else 'normal', state.folder), 'recover_context'
    if error == 'technical_content_in_direct_reply' and tool:
        return Decision('search', question, 'new', shell=shell_from(question)), 'recover_current_query'
    if decision is not None:
        return decision, None
    if focus or tool:
        return None, 'repair_model'
    return Decision('clarify', 'Which tool or task are you working on?'), 'missing_context'
