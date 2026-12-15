"""Record accepted extraction scopes without committing workqueue outputs.

Run only from the maintainer's complete workqueue; a contributor with partial
local state must preserve the published checkpoint instead of replacing it.
"""

import hashlib
from pathlib import Path

from visvarupa.util import read_json, write_json


def main():
    pack = Path(__file__).parent
    state = read_json('workqueue/brahmanda-purana/state.json')
    audit = read_json('data/raw/brahmanda-purana/EXTRACTION_AUDIT.json')
    completed = {bid: {'from': row['from'], 'to': row['to'], 'verses': row['verses'],
                       'output_sha256': hashlib.sha256(Path(row['out']).read_bytes()).hexdigest()}
                 for bid, row in state['batches'].items() if row['status'] == 'done'}
    path = pack/'EXTRACTION_CHECKPOINT.json'
    if path.exists():
        previous = read_json(path)['completed_batches']
        assert previous.keys() <= completed.keys(), 'Partial checkout: preserve the published checkpoint'
    write_json(path, {
        'contract': 'visvarupa.extraction-checkpoint/1', 'pack': 'brahmanda-purana',
        'prompt_version': state['prompt_version'], 'completed_batches': completed,
        'explicitly_covered_verses': audit['explicitly_covered_verses'],
        'source_verses': audit['source_verses'], 'quote_errors': audit['quote_errors'],
        'note': 'Metadata only, not a workqueue backup. Never mark a fresh local batch done without a gated output.'})
    print({'completed_batches': len(completed), 'checkpoint': str(path)})
    coverage = read_json(pack/'coverage.json')
    rows = ['| # | Bhāga | Batches | Done | Open | Progress |',
            '|---|---|---|---|---|---|']
    for book in coverage['books']:
        rows.append(f"| {book['n']} | {book['name']} | {book['batches']} | {book['done']} | "
                    f"{book['batches'] - book['done']} | {book['pct']}% |")
    section = ('### Brahmanda Purana (verse-by-verse continuation)\n\n'
               'Available alongside the epics in **Contribute → Deepen a chapter**: bhāga progress, open batches, '
               'and copyable claim/extract/gate prompts. This is rewardless community work.\n\n'
               + '\n'.join(rows) + '\n\n'
               'Build from committed Sanskrit with `uv run visvarupa queue build brahmanda-purana`. '
               'Choose IDs absent from `packs/brahmanda-purana/EXTRACTION_CHECKPOINT.json`, then claim with '
               '`uv run visvarupa queue claim brahmanda-purana --ids <open-batch-ids> --agent <you>`. '
               'Use one batch per extractor context, cover every available verse, verify all hub tags, and gate '
               'each result with `queue complete brahmanda-purana <id>`.\n\n'
               'Follow the [pack continuation workflow](../packs/brahmanda-purana/README.md#continue-the-extraction) '
               'to preserve earlier published extraction when promoting from a fresh checkout. '
               'The epic-only `expand-itihasa` step does not apply.\n')
    board = Path('docs/BOUNTY_BOARD.md')
    content = board.read_text(encoding='utf-8')
    start, end = '<!-- brahmanda-extraction:start -->', '<!-- brahmanda-extraction:end -->'
    block = start + '\n' + section + end
    if start in content:
        lo, hi = content.index(start), content.index(end) + len(end)
        content = content[:lo] + block + content[hi:]
    else:
        content = content.replace('## 2 · New Sacred Texts', block + '\n\n## 2 · New Sacred Texts')
    board.write_text(content, encoding='utf-8')


if __name__ == '__main__':
    main()
