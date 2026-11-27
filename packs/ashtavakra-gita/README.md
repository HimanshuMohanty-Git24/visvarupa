# Aṣṭāvakra Gītā

> **Thesis:** A single dialogue in which the sage Aṣṭāvakra teaches King Janaka that the Self is the one witness,
> already free, and Janaka answers from that freedom: Advaita stated verse by verse, without ritual or argument.

Tradition Pack `ashta` (folder `packs/ashtavakra-gita/`, corpus `ag`, loci `ag:<prakaraṇa>.<śloka>`).

## Scope

- **Text:** all twenty prakaraṇas, Sanskrit Wikisource (oldid 302658), CC BY-SA 4.0 transcription of a
  public-domain text; Devanāgarī and IAST by deterministic transliteration. Passages ship (`redistribute: true`).
- **Speakers:** Janaka and Aṣṭāvakra, from the text's own speaker lines, on every verse.
- **Graph:** the doctrine of each verse (TEACHES / DEFINES_CONCEPT) and between ideas (IDENTIFIED_WITH, LEADS_TO,
  MEANS_TO, OBSTACLE_TO, REMOVES, CONTRASTS_WITH, ASPECT_OF); the teacher–pupil relation; the dialogue as one story.
- **Bridges:** Janaka (Mahābhārata, Rāmāyaṇa, Bṛhadāraṇyaka Upaniṣad), Aṣṭāvakra (Āraṇyakaparvan's Aṣṭāvakrīya,
  Rāmāyaṇa), and the shared ideas (Ātman, Brahman, Mokṣa, Māyā, Samādhi, Kaivalya, Avidyā, Vairāgya …).

## Known gaps

- **No public-domain translation.** No translation by an Indian translator that is clearly public domain worldwide
  was found (Swami Nityaswarupananda 1940; Hari Prasad Shastri 1949). Every verse carries a study rendering instead:
  study renderings written from the committed Sanskrit through the gloss workqueue (`visvarupa gloss`), labelled “Study rendering · Viśvarūpa” (CC BY 4.0) and in `review`. They are never presented as a translator's work.
- Review queue: low-confidence doctrinal readings (`validate packs/ashtavakra-gita --human`).

## How it was built

```powershell
uv run visvarupa new-text ashtavakra-gita --refresh      # replays packs/ashtavakra-gita/ingest.json (sources in data/raw/ashtavakra-gita/)
uv run visvarupa queue build ashtavakra-gita             # one batch per chapter → in-agent extraction (EXTRACTION_SPEC text-v1)
uv run visvarupa promote ashtavakra-gita                 # gated outputs → nodes/edges extracted-*, speakers, rejected tags
uv run visvarupa stats packs/ashtavakra-gita             # live counts (never typed into docs)
```

Layers: the verse spine and committed Sanskrit (`corpus/`), speaker turns from the text's own *uvāca* lines
(`segments.jsonl`), hub-lexicon tags verified by the extraction agents (`nodes/hub-linked.jsonl`,
`edges/mentions.jsonl`, `rejected_tags.json`), and the agents' extracted figures, ideas and relations
(`extracted-*`), every one citing a verse with a verbatim quote (gate G6 checks each against the passage).
Edges below 0.75 confidence are `review`. Ontology gaps the agents met are in `proposals.jsonl`.
