"""Preserve accepted batches' ontology proposals, including local handle context."""

from pathlib import Path

from visvarupa.util import read_json, write_jsonl


def main():
    queue = Path('workqueue/brahmanda-purana')
    rows = []
    for batch, entry in sorted(read_json(queue/'state.json')['batches'].items()):
        if entry['status'] != 'done':
            continue
        output = read_json(entry['out'])
        proposals = output.get('proposals', [])
        if not proposals:
            continue
        snapshot = read_json(queue/'out'/f'{batch}.handles.json')
        rows.append({'id': f'{batch}:proposals', 'batch': batch,
                     'status': 'review', 'proposals': proposals,
                     'handle_snapshot': snapshot,
                     'new_entities': output.get('new_entities', [])})
    write_jsonl(Path(__file__).with_name('proposals.jsonl'), rows, sort_key='id')
    print({'proposals': sum(len(r['proposals']) for r in rows), 'source_batches': len(rows)})


if __name__ == '__main__':
    main()
