# Nārada Bhakti Sūtras

> **Thesis:** Eighty-four sūtras that define bhakti as supreme love for the Lord, set its marks, means and obstacles
> beside knowledge and works, and name its teachers, from Vyāsa and Śāṇḍilya to Hanumān and the gopīs, so that the
> path of love can be traced across the epics and Upaniṣads.

Tradition Pack `naradab` (folder `packs/narada-bhakti-sutras/`, corpus `nbs`, loci `nbs:1.<sūtra>`).

## Scope

- **Text:** *Nāradabhaktisūtram*, Sanskrit Wikisource (oldid 408477), CC BY-SA 4.0 transcription of a public-domain
  text; all 84 sūtras. Passages ship (`redistribute: true`). The edition numbers the sūtras 1–84 without adhyāya
  headings, so the spine is a single unit (`grantha` 1); the traditional five adhyāyas are not imposed.
- **English:** none yet. See *Known gaps*.
- **Graph:** the definitions of bhakti (parama-prema, amṛta, nirodha) and its marks; the four ācāryas' definitions
  (Pārāśarya, Garga, Śāṇḍilya, Nārada); bhakti against karma, jñāna and yoga; its means (MEANS_TO), obstacles
  (OBSTACLE_TO), what bad company leads to (LEADS_TO) and what crosses māyā (REMOVES); gauṇī bhakti and the eleven
  forms of attachment (ASPECT_OF); and the ācāryas of bhakti in sūtra 83 (MEMBER_OF, TEACHES).
- **Bridges:** Bhakti, Jñāna, Karma, Yoga, Māyā, Īśvara, Kāma, Krodha, Moha, Śānti … and the figures Nārada, Vyāsa,
  Śuka, Uddhava, Hanumān, Vibhīṣaṇa and Viṣṇu with the Mahābhārata, Rāmāyaṇa, Upaniṣads, Vedas and Gītā. Garga,
  Āruṇi and Śāṇḍilya join their hubs as `review` homonyms (`HUB_HOMONYMS` in `pipeline/visvarupa/bridges.py`).

## Known gaps

- **No public-domain Indian English aligned yet.** Nandalal Sinha's translation (*Sacred Books of the Hindus*,
  Allahabad, 1911/1917) is the candidate, but the available OCR cannot be aligned sūtra by sūtra (`TODO_REPAIR.json`).
  E.T. Sturdy (1896) is a Western translation and is excluded.
- Identities the text does not settle are `review`: Pārāśarya (1.16) is its own figure, IDENTIFIED_WITH Vyāsa as
  review; in the ācārya list (83) Viṣṇu (the deity or a teacher of that name; its link to the Viṣṇu hub is review),
  Ceṣa (possibly Śeṣa), Kauṇḍilya, Āruṇi and Kumāra. Views the text reports rather than holds are review where they
  stand apart from its own teaching (1.27–1.29); the other teachers' definitions (1.16–1.19, 1.28–1.30) are stored as
  TEACHES until the HOLDS_VIEW proposal is settled.
- Ontology proposals (EXEMPLIFIES, HOLDS_VIEW) are in `proposals.jsonl`.

## How it was built

```powershell
uv run visvarupa new-text narada-bhakti-sutras --refresh   # replays packs/narada-bhakti-sutras/ingest.json (source in data/raw/narada-bhakti-sutras/)
uv run visvarupa queue build narada-bhakti-sutras          # one batch (nbs-001) → in-agent extraction (EXTRACTION_SPEC text-v1)
uv run visvarupa promote narada-bhakti-sutras              # gated outputs → nodes/edges extracted-*
uv run visvarupa stats packs/narada-bhakti-sutras          # live counts (never typed into docs)
```

Every edge cites a sūtra with a verbatim quote (gate G6 checks each against the passage). Edges below 0.75
confidence are `review`.
