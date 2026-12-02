"""Measure capacity and compare compact grounding designs on a development set."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from labfix.llamacpp import LlamaGenerator
from labfix.runtime_measure import MemorySampling


CASES = [
    ('git-column', 'For an ordinary tracked file, what do the two Git short-status columns mean?',
     'For paths with merge conflicts these fields have different meanings. Otherwise X shows the status of the index, and Y shows the status of the working tree.'),
    ('python-isolated', 'Does python -I load packages from my user site directory?',
     'Run Python in isolated mode. This also implies -E, -P and -s. In isolated mode sys.path contains neither the script’s directory nor the user’s site-packages directory.'),
    ('torch-grad', 'Does model.eval() stop autograd from computing gradients?',
     'Evaluation mode is not a mechanism to locally disable gradient computation. It is completely orthogonal to no-grad mode and inference mode.'),
]
REFERENCE = ('Answer from the documentation only. Cite the exact source label [source:dev]. '
             'Preserve definitions, contrasts, negation, and the order of columns or steps. '
             'Use the smallest relevant clause as the basis for each claim.')
COMPACT = ('Answer directly from [source:dev]. Preserve negation, conditions and order. '
           'State the conclusion and cite [source:dev] in the same paragraph. Then put '
           'the shortest exact supporting words on a new Evidence: line.')
PRESETS = [
    ('reference', REFERENCE, 256, {}),
    ('compact', COMPACT, 192, {}),
    ('compact-low-temperature', COMPACT, 192, {'temperature': .3, 'presence_penalty': 0.0}),
]


def generate(model, system, question, source, budget, sampling=None):
    started = perf_counter()
    messages = [{'role': 'system', 'content': system},
                {'role': 'user', 'content': f'[source:dev]\n{source}\n\nQuestion: {question}'}]
    result = model.generate_result(messages, budget, sampling=sampling)
    result.pop('output_token_ids')
    return {**result, 'wall_seconds': perf_counter() - started}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('.cache/task018-capacity.json'))
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    noise = 'The package index lists artifacts by platform. Release notes can contain compatibility reminders. '
    for size in (2048, 3072, 4096):
        row = {'context': size}
        model = None
        try:
            with MemorySampling() as memory:
                started = perf_counter()
                model = LlamaGenerator(context=size)
                row.update(runtime=model.runtime, readiness_seconds=perf_counter() - started,
                           server_load_seconds=model.load_seconds)
                name, question, source = CASES[0]
                row['short'] = generate(model, REFERENCE, question, source, 192)
                fixed = 'Use beginner-friendly, one-sentence answers. '
                q_long = 'The question is about normal tracked files. ' + question
                for label, repeats in [('shared_context', 74), ('long_context', (size - 440) // 18)]:
                    long_source = source + '\n' + noise * repeats
                    row[label] = generate(model, REFERENCE, fixed + q_long, long_source, 192)
                if size == 2048:
                    row['development'] = [
                        {'preset': label, 'case': name, 'question': question, 'source': source,
                         'output_budget': budget, 'configured_sampling_overrides': sampling,
                         **generate(model, system, question, source, budget, sampling)}
                        for label, system, budget, sampling in PRESETS for name, question, source in CASES
                    ]
                server_log = model.log()
            row['memory'] = memory.stats(server_log)
        except (OSError, RuntimeError, ValueError) as error:
            row['error'] = str(error)
        finally:
            if model:
                model.close()
        rows.append(row)
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(size, row.get('readiness_seconds'), row.get('error'), flush=True)


if __name__ == '__main__':
    main()
