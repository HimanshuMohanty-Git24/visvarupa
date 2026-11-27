# Patañjali's Yoga Sūtras

> **Thesis:** Patañjali defines yoga as the stilling of the mind's movements and sets out the eight limbs by which
> the seer comes to rest in its own nature: kaivalya, the Self alone.

Tradition Pack `yoga` (folder `packs/yoga-sutras/`, corpus `ys`, loci `ys:<pāda>.<sūtra>`).

## Scope

- **Text:** the four pādas, Sanskrit Wikisource (oldids 75719, 31155, 31156, 31157), CC BY-SA 4.0 transcription of a
  public-domain text. (The Digital Corpus of Sanskrit's Yogasūtra, CC BY 4.0, lacks several sūtras, so the complete
  Wikisource text is the primary source.) Passages ship (`redistribute: true`).
- **English:** Swami Vivekananda, *Rāja Yoga* (1896), public domain – each aphorism aligned to the sūtra whose
  Sanskrit it reprints (`new-text --gloss`), not by his numbering. His edition has no 4.16; that sūtra carries a study rendering
  (“Study rendering · Viśvarūpa”, CC BY 4.0, review), never presented as Vivekananda's.
- **Graph:** every sūtra's definitions and teachings, and the system between them: the vṛttis and kleśas as kinds
  (ASPECT_OF), the eight limbs, the means (MEANS_TO), what each attainment yields (LEADS_TO) and what hinders or
  removes what (OBSTACLE_TO, REMOVES).
- **Bridges:** Yoga, Puruṣa, Prakṛti, Īśvara, Prāṇa, Tapas, Dhyāna, Samādhi, Abhyāsa, Vairāgya, Kaivalya … with the
  Gītā, the Upaniṣads, Kashmir Śaivism and the Aṣṭāvakra Gītā.

## Known gaps

- The Vyāsa Bhāṣya is not included (a separate commentary pack would carry it, with COMMENTS_ON links).
- Vivekananda's commentary paragraphs are not shipped – only his aphorism renderings.

## How it was built

```powershell
uv run visvarupa new-text yoga-sutras --refresh      # replays packs/yoga-sutras/ingest.json (sources in data/raw/yoga-sutras/)
uv run visvarupa queue build yoga-sutras             # one batch per chapter → in-agent extraction (EXTRACTION_SPEC text-v1)
uv run visvarupa promote yoga-sutras                 # gated outputs → nodes/edges extracted-*, speakers, rejected tags
uv run visvarupa stats packs/yoga-sutras             # live counts (never typed into docs)
```

Layers: the verse spine and committed Sanskrit (`corpus/`), speaker turns from the text's own *uvāca* lines
(`segments.jsonl`), hub-lexicon tags verified by the extraction agents (`nodes/hub-linked.jsonl`,
`edges/mentions.jsonl`, `rejected_tags.json`), and the agents' extracted figures, ideas and relations
(`extracted-*`), every one citing a verse with a verbatim quote (gate G6 checks each against the passage).
Edges below 0.75 confidence are `review`. Ontology gaps the agents met are in `proposals.jsonl`.
