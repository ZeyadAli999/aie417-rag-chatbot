"""Compare saved web retrieval with pure cosine on the same pinned CPU index."""

import argparse
from pathlib import Path
from statistics import mean
from time import perf_counter

from labfix.evaluation import BENCHMARK_FILES, retrieval_metrics
from labfix.pipeline import Index
from labfix.storage import write_json
from task018_evaluate import read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    index = Index('cpu')
    release = Path('evaluation/experiments/task018-offline')
    report = {'index': index.stats, 'comparison': {}}
    for set_name, filename in [('original', 'results.json'), ('challenge', 'challenge-results.json')]:
        historical = read(release / filename)
        questions = read(Path('evaluation') / BENCHMARK_FILES[set_name])
        rows = []
        for question, row in zip(questions, historical['results'], strict=True):
            assert row['question'] == question
            started = perf_counter()
            cosine = index.retrieve(question['question'], 5)
            seconds = perf_counter() - started
            trace = row['rag']['trace']['metadata']
            web = trace.get('evaluation_before_budget', [])
            ids = lambda sources: [chunk['metadata']['id'] for chunk in sources]
            relevant = question['relevant_source_ids']
            rows.append(dict(id=question['id'], answerable=question['answerable'],
                             web_query=trace.get('query'), web_ids=ids(web),
                             cosine_ids=ids(cosine), cosine_chunks=[c['id'] for c in cosine],
                             cosine_scores=[c['similarity'] for c in cosine], cosine_seconds=seconds,
                             web=retrieval_metrics(ids(web), relevant), cosine=retrieval_metrics(ids(cosine), relevant)))
        report['comparison'][set_name] = {
            'mean': {method: {metric: mean(row[method][metric] for row in rows if row[method][metric] is not None)
                              for metric in ('hit', 'recall')} for method in ('web', 'cosine')},
            'results': rows,
        }
    write_json(args.output, report)


if __name__ == '__main__':
    main()
