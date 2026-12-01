"""Conversation retrieval with cosine candidates and lexical reranking."""

from collections import Counter
import math
import re

import numpy as np

from .retrieval import cosine_scores
from .web_docs import required_passages


WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_]*|--[a-z][a-z-]+|(?<!\w)-[A-Za-z](?!\w)')
STOP = set('a about all am an and are as at be been but by can could did do does even for from had has have how i if in into is it its just me my of on or so than that the their them then there these they this those to up use using was were what when where which who why will with would you your'.split())


def terms(text):
    return {match if match.startswith('-') else match.casefold()
            for match in WORD.findall(text) if match.casefold() not in STOP and len(match) > 1}


class ConversationSearch:
    def __init__(self, index):
        self.index = index
        self.words = [terms(row['text'] + ' ' + row['metadata']['id'] + ' ' + row['metadata']['title'])
                      for row in index.chunks]
        frequency = Counter(word for row in self.words for word in row)
        self.weights = {word: math.log1p(len(self.words) / count) for word, count in frequency.items()}

    def bounded(self, text):
        embed = self.index.embed
        tokens = embed.tokenizer.encode(text, add_special_tokens=False, verbose=False)
        if len(tokens) > embed.max_length - 2:
            return embed.tokenizer.decode(tokens[:embed.max_length - 2], skip_special_tokens=True)
        return text

    def coverage(self, query):
        wanted = terms(query) & self.weights.keys()
        denominator = sum(self.weights[word] for word in wanted) or 1
        return np.array([sum(self.weights[word] for word in wanted & candidate) / denominator
                         for candidate in self.words])

    def search(self, query, user_angle):
        queries = [self.bounded(query)]
        if user_angle.strip() and terms(user_angle) != terms(query):
            queries.append(self.bounded(user_angle))
        vectors = self.index.embed.encode(queries)
        cosine = np.stack([cosine_scores(vector, self.index.vectors) for vector in vectors])
        dense = cosine.max(axis=0)
        lexical = .55 * self.coverage(queries[0]) + .45 * self.coverage(queries[-1])
        score = .75 * dense + .25 * lexical
        original = np.argsort(-cosine[0], kind='stable')[:5]
        pool = {int(i) for ranked in cosine for i in np.argsort(-ranked, kind='stable')[:20]}
        pool.update(int(i) for i in np.argsort(-lexical, kind='stable')[:10])
        ranked = sorted(pool, key=lambda i: (-score[i], i))
        selected = []
        for doc, pattern in required_passages(query):
            matching = [i for i, chunk in enumerate(self.index.chunks)
                        if chunk['metadata']['id'] == doc and re.search(pattern, chunk['text'], re.I)]
            if matching:
                best = max(matching, key=lambda i: (score[i], -i))
                if best not in selected:
                    selected.append(best)
        # Keep the strongest dense passage and a complementary top-two
        # runner-up when space permits. Lexical overlap is a tie-breaker
        # for coverage, not a reason to discard all dense leaders.
        priority = [*original[:2], *ranked]
        flags = {word for word in terms(' '.join(queries)) if word.startswith('-')}
        if flags:
            definitions = [i for i in ranked if any(re.search(
                r'(?m)^\s*[`*" ]*' + re.escape(flag) + r'(?![\w-])', self.index.chunks[i]['text'])
                for flag in flags)]
            priority = [*definitions[:1], *priority]
        for index in priority:
            if index in selected:
                continue
            if all(self.novel(index, other) for other in selected):
                selected.append(index)
            if len(selected) == 5:
                break
        selected = sorted(list(dict.fromkeys([*selected, *ranked]))[:5], key=lambda i: (-score[i], i))

        def row(index, rank):
            return {**self.index.chunks[index], 'rank': rank, 'similarity': float(dense[index]),
                    'rerank_score': float(score[index])}

        return [row(index, rank) for rank, index in enumerate(selected, 1)], {
            'queries': queries,
            'dense_primary_top5': [
                {'id': self.index.chunks[index]['id'], 'similarity': float(cosine[0][index])} for index in original
            ],
            'candidate_count': len(pool),
        }

    def novel(self, index, other):
        first, second = self.index.chunks[index], self.index.chunks[other]
        if first['metadata']['id'] != second['metadata']['id']:
            return True
        a, b = self.words[index], self.words[other]
        return len(a & b) / max(1, min(len(a), len(b))) < .72
