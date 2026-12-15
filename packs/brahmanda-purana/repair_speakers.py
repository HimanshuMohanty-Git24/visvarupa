"""Apply the audited chapter16 speaker scope without altering passage wording."""

from pathlib import Path

from visvarupa.util import read_json, read_jsonl, write_jsonl

PACK = Path(__file__).parent


def main():
    audit = read_json(PACK/'SOURCE_SPEAKER_CH16_AUDIT.json')
    corpus_file = PACK/'corpus/brahmandap/1.jsonl'
    passages = list(read_jsonl(corpus_file))
    source = {r['locus']: r['sa'] for r in passages}
    supports = [audit['narrator']['support']] + [r['support'] for r in audit['observed_boundaries']]
    for support in supports:
        assert support['quote'] in source[support['locus']], 'Speaker evidence must be literal'
    who = 'brahmandap:person/lomaharshana'
    nodes = {n['id'] for path in (PACK/'nodes').glob('*.jsonl') for n in read_jsonl(path)}
    assert who in nodes, 'Promote the accepted narrator entity before repairing scope'
    question, mixed = 'brahmandap:1.1.16.2', 'brahmandap:1.1.16.3'
    answer = {f'brahmandap:1.1.16.{n}' for n in range(4, 70)}
    affected = answer | {question, mixed}
    for passage in passages:
        locus = passage['locus']
        if locus not in affected:
            continue
        passage.get('props', {}).pop('speaker_raw', None)
        if locus in answer:
            passage['speaker'] = who
        else:
            passage.pop('speaker', None)
        if locus == mixed:
            passage.setdefault('quality', {})['speaker'] = 'review: question and reported reply share this verse'
    write_jsonl(corpus_file, passages)
    segments = list(read_jsonl(PACK/'segments.jsonl'))
    reply_id = 'seg:brahmandap:1.1.16.4'
    segments = [s for s in segments if s['id'] != reply_id]
    for segment in segments:
        if segment['id'] == 'seg:brahmandap:1.1.16.2':
            segment['to'] = question
            segment.pop('speaker', None)
    segments.append({'id': reply_id, 'corpus': 'brahmandap', 'from': 'brahmandap:1.1.16.4',
                     'to': 'brahmandap:1.1.16.69', 'speaker': who})
    write_jsonl(PACK/'segments.jsonl', segments, sort_key='id')
    structural = PACK/'edges/speakers.jsonl'
    by_file = {}
    for path in (PACK/'edges').glob('*.jsonl'):
        by_file[path] = [e for e in read_jsonl(path) if not (e['p'] == 'SPOKE' and e['t'] in affected)]
    support = audit['narrator']['support']
    for locus in sorted(answer):
        by_file.setdefault(structural, []).append({
            's': who, 'p': 'SPOKE', 't': locus, 'basis': 'text', 'conf': 0.9, 'status': 'auto',
            'props': {'layer': 'structural', 'method': 'audited-speaker-scope'},
            'prov': [{'locus': locus, 'by': 'brahmanda:speaker-scope-audit'},
                     {**support, 'by': 'brahmanda:speaker-scope-audit'}]})
    for path, rows in by_file.items():
        rows.sort(key=lambda e: (e['s'], e['p'], e['t']))
        write_jsonl(path, rows)
    print({'speaker_passages_corrected': len(answer), 'mixed_verses_left_unresolved': 1})


if __name__ == '__main__':
    main()
