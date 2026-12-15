"""Reapply source attribution, source audits and reader metadata after refresh."""

import hashlib
import json
import urllib.parse
from pathlib import Path

from visvarupa.translit import dev_to_iast
from visvarupa.util import read_jsonl, write_jsonl

pack = Path('packs/brahmanda-purana')
raw = Path('data/raw/brahmanda-purana')
read = lambda path: json.loads(path.read_text(encoding='utf-8'))
write = lambda path, value: path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
receipt = read(raw / 'FETCH.json')
preparation = read(raw / 'PREPARATION.json')
audit_path = raw/'EXTRACTION_AUDIT.json'
extraction = read(audit_path) if audit_path.exists() else {}
complete = extraction.get('complete', False)
extraction_description = (
    f"Exhaustive graph extraction covers every available verse; the literal-quote audit verifies {extraction.get('explicitly_covered_verses', 0)} distinct verses."
    if complete else
    "Exhaustive graph extraction is in progress through the local text-v1 workqueue; completion is tracked by `coverage.json` after promotion. No claim of finished graph coverage is made until every available verse is covered."
)
gretil = read(raw / 'GRETIL_FETCH.json')
archive_path = raw / 'khemraj-1914-metadata.json'
archive = read(archive_path) if archive_path.exists() else read(pack/'SOURCES.json')['archive_metadata']
item = archive['metadata']['identifier']
ocr_name = next(f['name'] for f in archive['files'] if f['name'].endswith('_djvu.txt'))
references = [
    {'file': f"gretil-part-{source['part']}.html", 'url': source['url'], 'sha256': source['sha256'],
     'part': source['part'], 'licence': gretil['licence'], 'redistribute': False}
    for source in gretil['files']
]
references.append({'file': 'khemraj-1914-ocr.txt',
    'url': 'https://archive.org/download/' + item + '/' + urllib.parse.quote(ocr_name),
    'sha256': hashlib.sha256((raw/'khemraj-1914-ocr.txt').read_bytes()).hexdigest(),
    'licence': 'CC0 1.0 Universal', 'redistribute': True})
ledger = {'contract': 'visvarupa.source-inventory/1', 'retrieved': receipt['retrieved'],
          'archive_metadata': {'metadata': archive['metadata'],
                               'files': [{'name': ocr_name}]},
          'wikisource': receipt, 'references': references,
          'primary_pages': [{'title': p['title'], 'revision': p['revision'], 'file': p['file'],
                             'sha256': p['sha256'], 'bhaga': p['bhaga'], 'chapter': p['chapter']}
                            for p in preparation['pages']],
          'adjustments': 'SOURCE_ADJUSTMENTS.json', 'chapter5_audit': 'SOURCE_CHAPTER5_AUDIT.json',
          'madhya10_audit': 'SOURCE_MADHYA10_GAP_AUDIT.json'}
ledger['speaker_audit'] = 'SOURCE_SPEAKER_CH16_AUDIT.json'
write(pack/'SOURCES.json', ledger)
m = read(pack/'manifest.json')
m['corpora'][0]['levels'] = read(pack/'ingest.json')['levels']
m['thesis'] = "A verse-grounded graph connects the Purāṇa's cosmology, genealogies, ritual teachings and divine narratives with the shared Sanskrit canon."
m['title']['sa'] = 'ब्रह्माण्डपुराणम्'
m['title']['iast'] = dev_to_iast(m['title']['sa'])
m['licence']['text'] = receipt['licence']
m['tradition'] = 'purana'
m['coverage'] = {'layers': ['Available Sanskrit Wikisource spine, Devanagari and deterministic IAST',
                          extraction_description],
                 'pending': ('Source numbering/readings and unaligned Indian public-domain English are documented in TODO_REPAIR.json.'
                             if complete else 'Extraction in progress; source numbering/readings and unaligned Indian public-domain English are documented in TODO_REPAIR.json.')}
m['sources'][0].update({'licence': receipt['licence'], 'retrieved': receipt['retrieved'],
    'sha256': preparation['prepared_sha256'],
    'notes': 'ingested by visvarupa new-text from brahmanda-numbered.txt. All primary pages, pinned revisions and original SHA256 hashes are recorded in SOURCES.json. Attribution: Sanskrit Wikisource contributors, https://creativecommons.org/licenses/by-sa/4.0/. Adaptations: markup and audited editorial-note removal, deterministic Devanagari/IAST transliteration, scan-evidenced marker corrections and explicit editorial numbering-run addresses. Passage wording is from Wikisource, not the reference witnesses. Sanskrit passages retain CC BY-SA 4.0 separately from CC BY 4.0 graph data. No English translation is shipped.'})
m['sources'] = [m['sources'][0]]
for source in gretil['files']:
    m['sources'].append({'id': f"src:brahmanda-gretil-{source['part']}", 'role': 'reference', 'lang': 'sa',
        'title': f"Brahmanda-Purana part {source['part']}, SANSKNET/GRETIL; Venkatesvara Steam Press Indian edition or reprint",
        'author': 'SANSKNET project; GRETIL conversion', 'url': source['url'],
        'licence': gretil['licence'], 'redistribute': False, 'sha256': source['sha256'],
        'retrieved': receipt['retrieved'],
        'notes': 'Local comparison and segmentation reference only. Shared numbering defects mean this is not an independent correction witness. No passage wording from this file is redistributed.'})
m['sources'].append({'id': 'src:brahmanda-khemraj-1914', 'role': 'reference', 'lang': 'sa',
    'title': archive['metadata']['title'], 'author': 'Khemraj; Mumukshu Bhawan Collection / eGangotri digitization',
    'url': 'https://archive.org/details/' + item, 'licence': 'CC0 1.0 Universal', 'redistribute': True,
    'sha256': references[-1]['sha256'], 'retrieved': receipt['retrieved'],
    'notes': 'Indian 1914 Sanskrit print (year as stated in archive item title), CC0 as stated by archive publisher. Downloaded OCR is a historical reference, not a source of shipped passage wording. Targeted print images were visually checked for numbering/segmentation; leaf indices, URLs and image hashes are in SOURCE_ADJUSTMENTS.json. The large scan PDF is not committed.'})
m['ui'] = {'accent': '#BB8B48', 'accent_light': '#8A5E2B', 'short': 'Brahmanda',
           'order': 12, 'default_view': 'focus'}
write(pack/'manifest.json', m)
spine_path = pack/'corpus/brahmandap.structure.json'
spine = read(spine_path)
spine['books'] = {'1': 'Pūrvabhāga', '2': 'Madhyabhāga', '3': 'Uttarabhāga'}
for unit in spine['units']:
    bhaga, run, chapter = map(int, unit['path'].split('.'))
    unit['name'] = f'Chapter {chapter}' + (f' · printed numbering run {run}' if (bhaga,chapter)==(3,44) else '')
write(spine_path, spine)
for corpus_file in (pack/'corpus/brahmandap').glob('*.jsonl'):
    passages = list(read_jsonl(corpus_file))
    for passage in passages:
        if passage['locus'] == 'brahmandap:3.1.1.185':
            passage.setdefault('props', {})['source_fragments'] = [[0, 94], [95, 138]]
            passage['props']['quote_policy'] = 'within-one-source-fragment'
            passage.setdefault('quality', {})['source'] = 'review: repeated printed185 composite'
        elif passage['locus'] == 'brahmandap:2.1.10.77':
            passage.setdefault('quality', {})['source'] = 'review: missing opening pada'
    write_jsonl(corpus_file, passages)
items = []
for issue in preparation['issues']:
    if issue['kind'] == 'source-number-gaps':
        items.append({'id': 'brahmandap:source/' + issue['chapter'], 'kind': 'source-number-gap',
                      'note': 'Source chapter ' + issue['chapter'] + ' omits numeric labels ' + ', '.join(map(str,issue['numbers'])) + '. No verse or address is invented to fill them.'})
items += [
    {'id': 'brahmandap:source/mixed-speaker-1.16.3', 'kind': 'speaker-review',
     'note': 'Verse brahmandap:1.1.16.3 combines the sages question and a reported narrator transition, so no single full-verse speaker is assigned. The attested reply begins at4; repair_speakers.py applies the audited metadata scope without altering Sanskrit.'},
    {'id': 'brahmandap:source/incomplete-2.10.77', 'kind': 'textual-review',
     'note': 'Madhyabhaga10 verse77 lacks its opening pada in the electronic sources. Only surviving words are shipped at brahmandap:2.1.10.77; interpretations remain review. Scan-attested75 was separated without changing words;76 remains absent. See SOURCE_MADHYA10_GAP_AUDIT.json.'},
    {'id': 'brahmandap:source/composite-185', 'kind': 'source-numbering-review',
     'note': 'Printed Uttarabhaga1 repeats185 on adjacent fragments. Retain their words at brahmandap:3.1.1.185 as a documented composite. Quotes must stay within one original fragment; interpretations there remain review. See SOURCE_ADJUSTMENTS.json.'},
    {'id': 'brahmandap:source/uttara44-numbering', 'kind': 'source-numbering-review',
     'note': 'Printed Uttarabhaga44 restarts shortened numbers. Loci are bhaga.numbering_run.adhyaya.shloka; run is an explicit editorial disambiguator, while the final verse label remains printed. No unprinted hundreds are inferred.'},
    {'id': 'brahmandap:source/readings', 'kind': 'textual-review',
     'note': 'The transcription contains damaged readings. Agent uncertainty remains status review; no spelling repair or later-story completion is silently inserted.'},
    {'id': 'brahmandap:gloss/indian-pd', 'kind': 'gloss-gap',
     'note': 'No verse-aligned Indian public-domain English translation has been verified. Sanskrit/IAST are shipped, with no Western translation or study rendering.'},
]
write(pack/'TODO_REPAIR.json', {'count': len(items), 'items': items})
text = f'''# Brahmanda Purana

The graph connects the Purāṇa's cosmology, genealogies, ritual teachings and divine narratives through verse-grounded evidence and shared cross-text hubs.

## Scope and addresses

The available pinned Sanskrit Wikisource transcription supplies {preparation['verses']} source addresses in {preparation['chapters']} chapters across three bhāgas. Devanagari and IAST come from fetched Sanskrit through deterministic transliteration. {extraction_description}

Loci have four fields: `brahmandap:<bhaga>.<numbering_run>.<adhyaya>.<printed_verse>`. The numbering-run axis is explicitly editorial: it increments when a chapter's printed counter decreases, distinguishing repeated labels in Uttara44 without inventing missing hundreds. Ordinary chapters have run1. Examples: `brahmandap:1.1.5.61` and `brahmandap:3.2.44.11`. The final numeric field is always the attested printed verse label, subject only to the scan-supported corrections recorded in `SOURCE_ADJUSTMENTS.json`.

Adjacent printed185 fragments in Uttara1 are kept together at `brahmandap:3.1.1.185`, with fragment-contained quotation and review required. The electronic duplicates and editorial suffix around Pūrva5.61–62 were resolved by the documented source audits. Source gaps and uncertain readings remain explicit in `TODO_REPAIR.json`.

## Sources and licensing

- [Sanskrit Wikisource](https://sa.wikisource.org/wiki/ब्रह्माण्डपुराणम्), attributed to its contributors: **CC BY-SA4.0**, underlying classical Sanskrit public domain. `SOURCES.json` records every page revision and SHA256. Passages retain that licence independently of the graph's CC BY4.0 licence. Adaptations are limited to documented markup/note removal, transliteration, source-evidenced segmentation and numbering metadata.
- [Khemraj1914 Indian Sanskrit edition, Mumukshu Bhawan Collection](https://archive.org/details/{item}): **CC0 1.0 Universal**, as declared by the archive publisher. Its fetched OCR is a reference; targeted scan leaves establish the audited printed markers. No unverified OCR passage wording is substituted for the transcription.
- SANSKNET/GRETIL Sanskrit parts1–3, based on a Venkatesvara Steam Press Indian edition/reprint: the publisher states **“THIS GRETIL TEXT FILE IS FOR REFERENCE PURPOSES ONLY! COPYRIGHT AND TERMS OF USAGE AS FOR SOURCE FILE.”** Accordingly `redistribute:false`; no wording from these reference files is shipped. They share some defects with Wikisource and are not treated as independent corrected editions.

No Western translation, unverified English translation or generated study rendering is included.

## Reproduction

From the repository root:

```sh
uv run python packs/brahmanda-purana/fetch_sources.py
uv run python packs/brahmanda-purana/prepare_sources.py
uv run visvarupa new-text brahmanda-purana --refresh
uv run python packs/brahmanda-purana/update_metadata.py
uv run python packs/brahmanda-purana/repair_speakers.py
uv run python packs/brahmanda-purana/merge_mentions.py
uv run visvarupa build-bridges
uv run visvarupa validate packs
uv run visvarupa validate bridges
uv run visvarupa compile
cd web
pnpm build
pnpm preview
```

Raw sources and queue files stay gitignored. The source inventory and audit metadata are committed; scripture is never retyped. Extraction follows `skills/add-sacred-text/SKILL.md` and `workqueue/EXTRACTION_SPEC.md`, with one subagent per batch, literal quote gates and explicit rejection of false tags. Refresh preserves extraction outputs; widening the frozen hub lexicon requires re-verification. After promotion, run `merge_mentions.py` to merge any exact duplicate deterministic/extracted mention triples while retaining extracted review decisions and both sources of provenance. `collect_proposals.py` preserves accepted ontology proposals separately from graph edges. `audit_extraction.py --require-complete` checks explicit verse coverage and literal quotes, including proposal examples.

Open `/explore/brahmanda-purana`, `/cosmos/brahmanda-purana`, or the Reader at `/explore/brahmanda-purana/read/1.1.1` after compilation.

## Continue the extraction

Use **Contribute → Deepen a chapter → Brahmanda** on the website, alongside Mahābhārata and Rāmāyaṇa. The same coverage data supplies its bhāga progress tables, open-batch count and copyable prompts. This is rewardless community work.

Run `uv run visvarupa queue build brahmanda-purana` to build local batches from the committed Sanskrit. No epic fetch/stage pipeline is needed. Check `EXTRACTION_CHECKPOINT.json`, select batch IDs absent from its completed list, and claim them with `uv run visvarupa queue claim brahmanda-purana --ids <open-batch-ids> --agent <you>`. Local claims are not a shared global lock, so coordinate scopes with other contributors.

Read one assigned batch per extractor context, follow `workqueue/EXTRACTION_SPEC.md`, and gate each output with `uv run visvarupa queue complete brahmanda-purana <id>`. Cover every available verse; copy literal quotes programmatically, verify every automatic hub tag and preserve uncertainties as review. Keep the four-part addresses and source audit policies intact.

**Preserve published work before promotion.** The queue outputs are gitignored. A fresh contributor's queue lacks the earlier accepted outputs, and the current text-pack promoter rebuilds extracted files from local completions. Do not replace the published graph with only your new batches. Promote with the complete workqueue, or merge only your replayed runs into the committed graph while retaining all other provenance, speaker resolutions, rejected tags and proposals. Compare against the published checkpoint to demonstrate that earlier work survives. Never fabricate missing outputs or mark old batches done without gating them.

After safely promoting, run `repair_speakers.py`, `merge_mentions.py`, `build-bridges`, pack/bridge validation, tests, compile and the web build. `expand-itihasa` is for the two epics and must not be run for this pack. Preserve existing proposal history when collecting local proposals. `write_checkpoint.py` updates the completed-run ledger and the existing bounty board from the maintainer's complete queue; its guard refuses a partial checkout that would drop published runs.
'''
(pack/'README.md').write_text(text, encoding='utf-8')
print({'inventory_pages': len(receipt['pages']), 'primary_chapters': len(preparation['pages']),
       'sources': len(m['sources']), 'repair_items': len(items)})
