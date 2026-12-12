# GB-STAMP pipeline

The code behind the results in the [methodology](https://worldhistoricalgazetteer.github.io/gb-stamp/): finding
words on the Ordnance Survey six-inch maps, joining them into labels, reading their lettering, comparing them
with GB1900, and typing them.

It is research code. It was developed and run on a university GPU cluster, and copied here from
[`WorldHistoricalGazetteer/indexing`](https://github.com/WorldHistoricalGazetteer/indexing/tree/15e886ead8552beaa8c9be938cf26a4aa6feb8a5/developer/gb1900-font-probe)
at commit `15e886e` (with one module taken from the cluster's newer copy). The history, the labelling tools and
the abandoned experiments remain there. In copying, site-specific paths were moved into `paths.py`, shared
functions were lifted into `crops.py` and `slant_deg.py`, and two crashes were fixed.

## What has been checked in this copy

| check | result |
|---|---|
| `python reference_loo.py` | reproduces **0.655** |
| `python measure_balance.py` | reproduces the balanced **0.514** (before slant) |
| word joining with hand-set rules, one real region | output identical to the original code |
| train join → assemble → annotate, nine real regions | runs end to end |
| word typing, a three-record example | runs |

The GPU stages (spotting and descriptors) have **not** been run from this copy.

## Setting up

```bash
cd pipeline
pip install -r requirements.txt            # everything that does not need a GPU
pip install -r requirements-mapreader.lock # spotting and descriptors (Python 3.11)
```

Run scripts from this directory. Locations are set in [`paths.py`](paths.py) and can be changed with
`GBSTAMP_DATA` (default `../data`), `GBSTAMP_WORK`, `GBSTAMP_MAPTEXT` and `TILE_STORE`.

### Inputs you need to obtain

| input | put it at | used by |
|---|---|---|
| GB1900 complete gazetteer (CSV) | `$GBSTAMP_DATA/gb1900_gazetteer_complete.csv` | `build_pin_index.py` |
| GB1900 raw dump, July 2018 (zip) | anywhere (`--zip`) | `text_types.py` |
| OS six-inch sheet index (GeoJSON, NLS layer `nls:OS_6inch_all_find`, edition 2, EPSG:4326) | `$GBSTAMP_DATA/sheets/os_6inch_2nd_GB_4326.geojson` | `bench_sheets.py` |
| MapTextPipeline, with the `ViTAEv2_S/rumsey` config and `rumsey-finetune.pth` weights | `$GBSTAMP_MAPTEXT` | spotting, descriptors |
| Map tiles (National Library of Scotland six-inch, zoom 17) | `$TILE_STORE` | `build_tile_corpus.py` fetches them |

The full tile set is about 8 million tiles and 330 GB. **Check the National Library of Scotland's terms of use
before fetching in bulk**, and keep the request rate low. No map imagery is included here.

## Running it

### 1. Find the words

```bash
python build_pin_index.py
python build_tile_corpus.py --shard 0 --of 1
python spot_sheet.py --lon -1.78 --lat 51.18 --tag amesbury   # one area
python spot_sheet.py --centres centres_all.txt --shard 0 --of 16   # the whole series
```

`centres_all.txt` lists the 35,514 regions covering the series. Output is one `boxes_<region>.jsonl` per region
in `$GBSTAMP_DATA/edition/spot2`. The full run was 16,766,274 detections and is of the order of 600 GPU-hours.

### 2. Join words into labels

```bash
B="$GBSTAMP_DATA/edition/spot2/boxes_gb_*.jsonl"   # set GBSTAMP_DATA first
python join_train.py --boxes "$B" --max-files 4000 --sample-per-region 200 --out join_rf.joblib
python assemble_labels.py --boxes "$B" --validate --blocks-from join_rf.test_blocks.json \
    --model join_rf.joblib --model-thr 0.5 --max-lines 3 --centre-tol 0.25
python assemble_corpus.py --model join_rf.joblib --shard 0 --of 32
python assemble_corpus.py --merge
python emit_annotations.py
```

`assemble_labels.py --validate` without `--model` scores the hand-set rules. The published 0.578 was measured
over the regions in `join_eval_regions_national.txt`, holding out the blocks in `join_rf7.test_blocks.json`.
Point `--boxes` at just those regions: assembling much more at once runs out of memory. The trained model
(341 MB) and the detections are not included, so this figure means repeating steps 1 and 2.

### 3. Compare with GB1900

```bash
python bench_sheets.py --sheets 300 --max-per-county 4
```

This gives the miss rates at matching radii of 24, 48 and 96 px. `bench_spotter.py` scores any other spotter's
detections against GB1900.

### 4. Read the lettering

This stage is **unfinished**: no face has yet been attached to the whole series.

| script | what it does | published figure |
|---|---|---|
| `reference_loo.py` | face accuracy from stored mosaic descriptors (no GPU) | 0.655 |
| `measure_balance.py` | accuracy with rare and common faces weighted equally (no GPU) | 0.514 |
| `slant_word.py` | whole-word slant, and its effect when added to the descriptor | 0.577, see below |
| `face_level_test.py` | face accuracy with one crop per word | 0.674 |
| `roi_reference.py` | builds the mosaic-pooled reference set | 0.655 |
| `harvest_word_descriptors.py`, `roi_harvest_ref.py` | extend the reference from unambiguous words (reliable for blackletter only) | |
| `face_pass_corpus.py` | face and slant for every word, mosaic route (unreliable for blackletter) | |

Two published figures **cannot be reproduced from this copy**. The 0.577 with slant was measured against an
earlier spotting pass that has since been deleted, and we have not identified a script for the 0.886 agreement
with human judgement.

### 5. Type the labels from their words

```bash
mkdir -p "$GBSTAMP_DATA/edition"
python text_types.py --zip GB1900_final_raw_dump_july_2018.zip --out "$GBSTAMP_DATA/edition/national_typed.jsonl"
python fuse_edition.py
```

`fuse_edition.py` produces the published typing. In the run that typed 871,359 labels, 679,197 came from the
word lexicon, 192,067 from whole-label rules (chiefly OS abbreviations such as *W* for *well*), and under 100
depended on a font reading.

## Data included

| file | contents |
|---|---|
| `labels/pool_labels_faced.json` | 951 human-verified words with their face |
| `labels/pool_labels*.json`, `*_decisions_merged.json` | earlier labelling rounds and review decisions |
| `labels/font_testset_decisions_1.json` | 225 human italic / upright / blackletter judgements |
| `labels/face_inventory.json`, `font_taxonomy.json` | the face inventory and the Characteristic Sheet categories |
| `labels/roi_reference*.npz`, `labels/anchor_desc_hisam.npz` | descriptor reference sets |
| `gb1900_os_abbrev.json`, `font_hint_rules.json`, `gb_stamp_aat_crosswalk.json` | typing vocabulary and rules |

Code is MIT and data CC-BY 4.0, as for [the repository as a whole](../LICENSE). Text and coordinates derive from
GB1900; Getty AAT terms are under the ODC Attribution License.

## Comments in the code

Docstrings and comments are the working notes made at the time. They record why things are as they are,
including approaches that failed, and some mention files or numbers from earlier stages. Where they disagree
with the methodology pages, the pages are current.
