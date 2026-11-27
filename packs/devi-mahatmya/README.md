# Devī Māhātmya

> **Thesis:** The Goddess, born of the gods' pooled radiance, slays the asuras who overturned the order of the
> worlds, and is praised as the Śakti and Māyā on which all existence rests.

Tradition Pack `devi` (folder `packs/devi-mahatmya/`, corpus `dm`, loci `dm:<adhyāya>.<śloka>`).

## Scope

- **Text:** Mārkaṇḍeya Purāṇa 81–93 as printed on Sanskrit Wikisource (oldids 410281, 363171, 363170), CC BY-SA 4.0
  transcription of a public-domain text, renumbered 1–13 (`new-text --renumber-top`; each chapter keeps its
  Purāṇa number in its name). Verse numbers are the Purāṇa's: the Saptaśatī's "700" counts the speaker lines and
  half-verses as mantras, so the totals differ by design. Passages ship (`redistribute: true`).
- **Speakers:** every verse – Mārkaṇḍeya, the sage Medhas, King Suratha, the merchant Samādhi, the Devī, the gods,
  Śumbha's messenger – from the speaker lines, resolved by the extraction agents chapter by chapter.
- **Graph:** the three caritas (Madhu–Kaiṭabha, Mahiṣāsura, Śumbha–Niśumbha) as stories and events; the Devī's
  emergence from the gods' tejas, the weapons they give her, her forms (Kālī/Cāmuṇḍā, Kauśikī, the Mātṛkās as
  śaktis of their gods); the hymns verse by verse (PRAISES, IDENTIFIED_WITH); the boons and the foretold descents.
- **Bridges:** Śakti and Māyā with Kashmir Śaivism and the Upaniṣads; Viṣṇu, Śiva, Indra, Agni, Brahmā …

## Known gaps

- **No public-domain translation.** No translation by an Indian translator that is clearly public domain worldwide
  was found. Every verse carries a study rendering instead: study renderings written from the committed Sanskrit through the gloss workqueue (`visvarupa gloss`), labelled “Study rendering · Viśvarūpa” (CC BY 4.0) and in `review`.
- The edition carries no dhyāna verses or the Saptaśatī's aṅgas (Kavaca, Argalā, Kīlaka, Rahasyas).
- Source notes from the extraction agents: dm:9.10 repeats 9.9 in this edition.

## How it was built

```powershell
uv run visvarupa new-text devi-mahatmya --refresh      # replays packs/devi-mahatmya/ingest.json (sources in data/raw/devi-mahatmya/)
uv run visvarupa queue build devi-mahatmya             # one batch per chapter → in-agent extraction (EXTRACTION_SPEC text-v1)
uv run visvarupa promote devi-mahatmya                 # gated outputs → nodes/edges extracted-*, speakers, rejected tags
uv run visvarupa stats packs/devi-mahatmya             # live counts (never typed into docs)
```

Layers: the verse spine and committed Sanskrit (`corpus/`), speaker turns from the text's own *uvāca* lines
(`segments.jsonl`), hub-lexicon tags verified by the extraction agents (`nodes/hub-linked.jsonl`,
`edges/mentions.jsonl`, `rejected_tags.json`), and the agents' extracted figures, ideas and relations
(`extracted-*`), every one citing a verse with a verbatim quote (gate G6 checks each against the passage).
Edges below 0.75 confidence are `review`. Ontology gaps the agents met are in `proposals.jsonl`.
