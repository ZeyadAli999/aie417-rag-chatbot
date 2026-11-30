import argparse
import json
from pathlib import Path
from .config import ROOT

def retrieval_metrics(retrieved, relevant):
    relevant = set(relevant)
    if not relevant:
        return {'hit': None, 'recall': None}
    found = set(retrieved) & relevant
    return {'hit': float(bool(found)), 'recall': len(found) / len(relevant)}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--revision')
    parser.add_argument('--k', type=int, default=5)
    parser.add_argument('--output', default='evaluation/results.json')
    args = parser.parse_args()
    from .pipeline import Pipeline
    questions = json.loads((ROOT / 'evaluation/questions.json').read_text(encoding='utf-8'))
    pipe = Pipeline(args.device, args.revision)
    rows = []
    for q in questions:
        rag = pipe.answer(q['question'], True, args.k)
        baseline = pipe.answer(q['question'], False, args.k)
        metrics = retrieval_metrics([c['metadata']['id'] for c in rag['evidence']], q['relevant_source_ids']) if q['answerable'] else {'hit': None, 'recall': None}
        rows.append({'question': q, 'rag': rag, 'baseline': baseline, 'retrieval_metrics': metrics, 'human_review': None})
    result = {'settings': {'model': pipe.generator.model.config._name_or_path, 'generation_revision': getattr(pipe.generator.model.config, '_commit_hash', None), 'embedding_revision': pipe.embed.revision, 'embedding_dimensions': pipe.embed.dimensions, 'k': args.k, 'max_new_tokens': 256, 'do_sample': False}, 'results': rows}
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
