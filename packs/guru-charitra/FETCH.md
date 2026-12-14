# Fetch the Guru Charitra sources

`data/` is gitignored, so nothing here is in the repository. Run these on a machine with network access and
check the sha256 before running the importers.

```sh
mkdir -p data/raw/guru-charitra/wikibooks-raw
```

## 1. The committed text — Marathi Wikibooks (CC BY-SA 4.0, work PD-India)

The API returns wikitext. Two calls cover all 52 chapters: the bulk call, then the tail, because the API
batches revisions by size and drops the last two chapters from the first response.

```sh
# bulk: chapters 1–50
curl -sS -A "Visvarupa/1.0" \
  "https://mr.wikibooks.org/w/api.php?action=query&generator=allpages&gapnamespace=0&gapprefix=%E0%A4%97%E0%A5%81%E0%A4%B0%E0%A5%82%E0%A4%9A%E0%A4%B0%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%2F&gaplimit=100&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2" \
  -o data/raw/guru-charitra/wikibooks-raw/pages-1-50.json

# tail: chapters 43–52, with revids and timestamps
curl -sS -A "Visvarupa/1.0" \
  "https://mr.wikibooks.org/w/api.php?action=query&pageids=5143%7C5144%7C5145%7C5146%7C5147%7C5148%7C5149%7C5150%7C5151%7C5152&prop=revisions&rvprop=content%7Ctimestamp%7Cids&rvslots=main&format=json&formatversion=2" \
  -o data/raw/guru-charitra/wikibooks-raw/pages-43-52.json

# the index page, for the licence template
curl -sS -A "Visvarupa/1.0" \
  "https://mr.wikibooks.org/w/api.php?action=parse&pageid=5100&prop=wikitext&format=json&formatversion=2" \
  -o data/raw/guru-charitra/wikibooks-raw/index.json
```

If the prefix is mangled by a shell or proxy, derive it instead of typing it:

```sh
python3 -c 'import urllib.parse;print(urllib.parse.quote("गुरूचरित्र/"))'
```

The prefix encoded correctly is `%E0%A4%97%E0%A5%81%E0%A4%B0%E0%A5%82%E0%A4%9A%E0%A4%B0%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%2F`.

## 2. Reference sources (not redistributed)

```sh
# structural witness: cleanest complete text, CC BY-ND
curl -L -A "Mozilla/5.0" \
  "https://archive.org/download/144.gurucharitramarathi/144.%20GuruCharitra-Marathi_djvu.txt" \
  -o data/raw/guru-charitra/144_suvratsut_ccbynd_djvu.txt
# sha256 57201bb020edcb2587b546899275ff73b6fbecf33774047178328b9ea323cc0f  (1,906,948 bytes)

# cleanest text, incomplete, no licence
curl -L -A "Mozilla/5.0" \
  "https://archive.org/download/ramchandra_20190516/%E0%A4%97%E0%A5%81%E0%A4%B0%E0%A5%81%E0%A4%9A%E0%A4%B0%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%20%E0%A4%B8%E0%A4%82%E0%A4%AA%E0%A5%82%E0%A4%B0%E0%A5%8D%E0%A4%A3_djvu.txt" \
  -o data/raw/guru-charitra/ramchandra_20190516_djvu.txt
# sha256 b56a3a061045affd2429673327f2ed8be6a2c4cd26f68111ba903b0bb0789b8c  (1,814,067 bytes)

# CC0 fallbacks
curl -L -A "Mozilla/5.0" \
  "https://archive.org/download/ncgl_shri-guru-charitra-compiled-by-ram-chandra-kamat-mumbai-jyothi-dhananjay-dabade/Shri%20Guru%20Charitra%20Compiled%20By%20Ram%20Chandra%20Kamat%20Mumbai%20-%20Jyothi%20Dhananjay%20Dabade_djvu.txt" \
  -o data/raw/guru-charitra/kamat_cc0_djvu.txt
# sha256 4042fe658ec1eb9a87aec3d6ff559b1001a54741839ab686d944e233ed67692c  (2,871,983 bytes)

curl -L -A "Mozilla/5.0" \
  "https://archive.org/download/GWvA_guru-charitra-with-tika-of-prahalad-appaji-rishi-shastri-by-shankar-narahar-joshi-chitrashala-p/Guru%20Charitra%20with%20Tika%20of%20Prahalad%20Appaji%20Rishi%20Shastri%20by%20Shankar%20Narahar%20Joshi%20-%20Chitrashala%20Press_djvu.txt" \
  -o data/raw/guru-charitra/chitrashala_cc0_djvu.txt
# sha256 b987f0e9ef84ec3cb14adc2af14428e3a20774f9dbf4eb8db150c2b3b1840b5f  (2,149,747 bytes)
```

## Pipeline

```sh
python3 packs/guru-charitra/tools/import_wikibooks.py    # wikitext -> data/raw/.../wikibooks/<n>.txt
python3 packs/guru-charitra/tools/verify_wikibooks.py    # per-chapter check vs the SUVRATSUT witness
python3 packs/guru-charitra/tools/build_pack.py          # -> packs/guru-charitra/corpus/gc/**
```

Audit tools for any other scan:

```sh
python3 packs/guru-charitra/tools/build_spine.py
python3 packs/guru-charitra/tools/order_chapters.py
python3 packs/guru-charitra/tools/coverage.py --all
python3 packs/guru-charitra/tools/clean_scan.py data/raw/guru-charitra/kamat_cc0_djvu.txt
```
