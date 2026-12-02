"""Select compact prompt excerpts while retaining the original source payload."""

import re

from .web_retrieval import terms


QUOTE = re.compile(r'^Evidence:\s*(?:\[source:([\w-]+)\])\s*(.+?)\s*$', re.M | re.I)
PLAIN_POLARITY = re.compile(r'^\s*(?:\*\*)?(?:yes|no)(?:\*\*)?[.!,:](?:\*\*)?\s+', re.I)


def normalized(text):
    return ' '.join(text.casefold().split())


def focused_passages(evidence, intent):
    """Keep complete source paragraphs with the best query coverage and their lead-in."""
    wanted = terms(intent)
    result = []
    for chunk in evidence:
        blocks = re.split(r'\n[ \t]*\n', chunk['text'])
        if len(blocks) < 4 or not wanted:
            result.append(chunk)
            continue
        scores = [len(terms(block) & wanted) + 2 * len({w for w in terms(block) & wanted if w.startswith('-')})
                  for block in blocks]
        best = sorted(range(len(blocks)), key=lambda i: (-scores[i], i))[:2]
        if not scores[best[0]]:
            result.append(chunk)
            continue
        # Include neighboring lead-ins and continuations when a list, block,
        # or exception is split at a blank line. Keep the original ordering.
        selected = set(best)
        for index in best:
            if index:
                selected.add(index - 1)
            if index + 1 < len(blocks) and (blocks[index].rstrip().endswith((':', '::'))
                                            or blocks[index + 1].startswith((' ', '\t'))):
                selected.add(index + 1)
        result.append({**chunk, 'text': '\n\n'.join(blocks[i] for i in sorted(selected))})
    return result


def remove_evidence_line(raw, evidence):
    """Check literal excerpt selection without treating it as factual entailment."""
    selections = []
    for match in QUOTE.finditer(raw):
        source, quote = match.groups()
        quote = quote.strip('“”"‘’')
        excerpt = normalized(quote)
        chunks = [chunk['id'] for chunk in evidence if chunk['metadata']['id'] == source
                  and len(excerpt) >= 12 and excerpt in normalized(chunk['text'])]
        selections.append({'source': source, 'quote': quote, 'matching_chunks': chunks})
    return QUOTE.sub('', raw).strip(), selections


def scoped_conclusion(answer):
    """Use the explanation in place of a detached, potentially reversed yes/no."""
    match = PLAIN_POLARITY.match(answer)
    if not match:
        return answer
    remainder = answer[match.end():]
    if len(terms(remainder.split('[source:', 1)[0])) < 4:
        return answer
    return remainder[:1].upper() + remainder[1:]
