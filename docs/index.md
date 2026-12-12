---
title: GB-STAMP
description: Recovering feature types for the GB1900 gazetteer from Ordnance Survey map typography
---

<img src="assets/logo.svg" alt="GB-STAMP" align="right" width="132" style="margin:0 0 8px 16px">

# GB-STAMP

**GB-STAMP — *Semantic Typing of Antiquarian Map Placenames*** — gives the [GB1900](https://www.visionofbritain.org.uk/gb1900) gazetteer a sense of **what** each place is, not just its name and location, by reading the Ordnance Survey's own map **typography**. (The name is also a small pun: the Ordnance Survey *stamped* a distinct lettering style onto every kind of feature when it engraved its plates; GB-STAMP reads that stamp back.)

*A methodology note, reporting work in progress (last updated December 2026). Finding and joining the words has been run and measured across the whole map series. Reading the typeface has been tested on samples but not yet applied to the whole series.*

---

## 1. The source, in plain terms

Between roughly 2016 and 2018, a large volunteer effort called **[GB1900](https://www.visionofbritain.org.uk/gb1900)** transcribed **every piece of text printed on the Ordnance Survey's "six-inch to one mile" County Series maps of Great Britain** — the detailed edition surveyed in the decades around 1900. Thousands of volunteers read the maps sheet by sheet and typed out what each label said, pinning it to the exact spot on the map where it appeared.

The result is extraordinary: a gazetteer of roughly **2.67 million labels**, each one a **point on the map plus the text that was written there** — farm names, streams, churches, wells, footpaths, ancient monuments, quarries, milestones, and much more. It is one of the richest historical snapshots of the British landscape ever assembled, and it was released for reuse under an open licence (CC-BY-SA).

GB1900 grew out of the **Great Britain Historical GIS** and **[A Vision of Britain through Time](https://www.visionofbritain.org.uk)**, the long-running project led by **Humphrey Southall** at the University of Portsmouth, and was delivered as a partnership with the National Library of Scotland, Aberystwyth University, People's Collection Wales, and its many volunteers.

---

## 2. What plain GB1900 does *not* tell you

GB1900 records **what a label says and where it is** — but not **what kind of thing it refers to**. To the dataset, `Tumulus`, `Smithy`, `Ford`, `St Mary's Church`, and `Manor Farm` are all just strings of text at points. There is no field that says "this is an *antiquity*", "this is a *water feature*", "this is a *place of worship*".

That missing layer — **feature type** — is exactly what turns a list of names into something you can *search*, *filter*, *map thematically*, and *link* to other gazetteers and authorities. Without it you cannot ask questions like *"show me every ancient monument in Wales"* or *"map all the watermills in the Pennines"*, even though the data to answer them is sitting right there in the labels.

Two further wrinkles are worth knowing:

- **The Abridged gazetteer.** GB1900 is distributed both as a **Complete** gazetteer and as a smaller **Abridged** one. The Abridged version strips out the huge number of repetitive, generic labels — the endless `F.P.` (foot path), `Well`, `P` (post), `Spr` (spring), spot heights, and boundary marks — to leave a cleaner set of *distinctive* names. That makes it more manageable, but it **discards real evidence**: those repeated labels are genuine features on the ground, and the abridgement also removes many duplicate instances of the same name. For landscape-scale analysis the Complete gazetteer is richer but noisier; the Abridged one is tidier but partial.
- **It is points, not shapes, and transcriptions, not truth.** Every entry is a single point (not the extent of a wood or the line of a river), and every entry is a human transcription of century-old print — so there are reading errors, abbreviations, and inconsistencies to contend with.

---

## 3. Our idea: let the map's *typography* tell us the type

The Ordnance Survey did not choose fonts at random. Across its maps it used a **deliberate, documented system of typography** in which *the style of the lettering encodes the kind of feature*:

- **Water and natural features** (rivers, brooks, springs) are set in a **sloping *italic*** serif.
- **Antiquities** (tumuli, cairns, camps, the sites of former buildings) are set in an ornate **blackletter / Gothic** hand — and, in fact, in *four* distinct antiquity styles depending on period.
- **Settlements, civil features, and buildings** (churches, schools, woods) are set in an **upright roman**.
- **Administrative units are distinguished by different ALL-CAPITALS and fancy faces** — counties, divisions, hundreds, ancient and civil parishes, liberties, boroughs and wards each have their *own* capital or decorated letterform, so the lettering alone tells you *which rung of the administrative hierarchy* a name belongs to.
- **Heights, bench-marks, and boundary marks** have their own numeral and symbol conventions.

These conventions are laid out in the Ordnance Survey's own reference documents, the **Characteristic Sheets** — the map-maker's key to its own visual language. In other words, the OS already *classified* every feature when it drew the map; it simply encoded that classification in **how the words look** rather than in a separate label. Crucially, the convention **changed in 1879**, so the style→type mapping is edition-dependent, and we key each label to the publication date of its sheet.

**[→ See our full extraction of the Characteristic Sheets](characteristic-sheets.md)** — every writing category, an exemplar clipped from the sheet, the letterform, the date regime, and its Getty AAT mapping.

GB1900 volunteers transcribed the *words* but, understandably, not the *style* they were printed in. **GB-STAMP recovers that lost styling from the original scanned maps and turns it back into feature types.**

### How it works, step by step

1. **Find the words on the map.** We locate and read the text on the scanned map images with the
   MapTextPipeline spotter (ViTAEv2-S, `rumsey-finetune` weights), run through
   **[MapReader](https://github.com/maps-as-data/MapReader)**.
2. **Join the words into labels.** A spotter finds *words*; a gazetteer needs *labels*, and many OS labels
   run to several words or several lines. A classifier trained on GB1900 itself decides which words belong
   together, using each word's direction, cap height and character pitch.
   **[→ How the join works, and what it achieves](label-assembly.md)**
3. **Describe the lettering of each word.** The spotter's own network, frozen, doubles as a typeface
   descriptor. A word is cropped, straightened, padded to a greyscale square, and passed through the
   network's backbone; its last three stages are averaged into a vector of 896 numbers.
4. **Compare it with verified examples.** The vector is matched against words whose face a person has
   confirmed, and the nearest matches vote, weighted so that common faces do not simply outvote rare ones.
   The comparison is of **whole words**. We first tried matching letter against like letter, so that what a
   label *says* could not leak into the judgement of its face, but it performed worse. That leakage is
   therefore a risk we have to test for, not one the method rules out.
5. **Measure slant separately.** Averaging across the word tends to lose its lean, which is what separates
   italic from upright, so slant is measured directly from the strokes.
6. **Best three guesses, then arbitrate against the corpus** *(planned)*. Some OS faces are genuinely alike,
   and a few categories were engraved in an *identical* face, so each label is to get a ranked **top-three**
   reading with confidences, alongside its measured **cap height**: on this series the typeface encodes
   feature *type* while the size encodes *importance*. Those readings will be re-weighted by which **words**
   habitually occur in which face, and which **classes of name** (parishes, districts, settlements, hills,
   railways, counties) occur in which face *at which size*.
7. **Map to a shared vocabulary.** The recovered types are aligned to the Getty **Art & Architecture
   Thesaurus**, so the enriched gazetteer can be searched, filtered and linked to other datasets.

### What is honest to say at this stage

This is a research method, and we report it while it is incomplete so the approach can be scrutinised.
The letterform signal is strongest for visually distinctive faces and weakest between the plain upright and
italic serif faces used for ordinary names, which even a careful eye finds marginal at this map scale. Where
two OS categories were engraved in the *same* face they are inseparable by design; rather than pretend to
split them, we merge them under human review.

The letter-spaced administrative capitals (county, district and parish names set wide across the map) are
**out of scope**. No method we tried found them reliably, and the units they name are already held as dated
boundary polygons in other gazetteers.

The method is **specific to this map series**, by choice. We lean on what the Ordnance Survey's own
conventions guarantee, because accuracy on these maps matters more to the resulting gazetteer than
generality across others.

---

## 4. Results so far

*Research in progress. The figures below are measured; where something is not yet measured, it is said so.*

### The whole series has been read for words

All 35,514 map regions have been processed, giving **16,766,274 word detections**, which join into
**8,828,743 labels**. These carry cap height (in pixels and in metres on the ground) and line count, but not
yet typeface or slant. About a quarter of detections are numbers, which GB1900 never transcribed. This
full-series output is not yet part of the downloadable release or the map.

### Joining words into labels

Scored on 62,745 GB1900 labels in map regions the method was never trained on, counting a success only when
the assembled label reproduces the volunteer's transcription **exactly**:

| method | exact reproduction |
|---|---|
| nearest single word alone | 0.286 |
| hand-set geometric rules | 0.483 |
| learned join + sequence constraint | **0.578** |

**[→ Full account, including what did not work](label-assembly.md)** ·
**[→ How the records are shaped](data-model.md)**

### What GB-STAMP and GB1900 each miss

Compared over 299 sheets sampled across the range of label density, leaving out numbers. A detection and a
GB1900 pin are matched if they fall within a given radius. Figures are medians per sheet.

| matching radius | GB1900 labels GB-STAMP did not detect | detected words GB1900 has no pin for |
|---|---|---|
| 24 px | 0.616 | 0.500 |
| 48 px | **0.281** | **0.349** |
| 96 px | 0.053 | 0.210 |

Pooled over all sheets at 48 px, the two rates are 0.287 (of 52,303 pinned labels) and 0.357 (of 149,574
detections). **The radius does much of the work**, because a GB1900 pin sits at the start of a label and
often just off the ink, so no single figure should be quoted without it. Neither column is an error rate,
since neither source is ground truth. What the comparison shows is that each finds a substantial amount the
other does not, so **the combination of the two is the useful product**.

### Reading the lettering: tested on samples

The Characteristic Sheets describe **44 writing categories**, but many are engraved in the *same* face.
Collapsing identical ones under human review gives an inventory of **15 faces**. Verified real-map examples
exist for 9 of them (951 in total, very unevenly spread: 493 are one italic serif, and 20 are blackletter).
We currently treat only 6 faces as reachable by this method.

| test | result |
|---|---|
| face of a word, leave-one-out over 307 labelled words in 7 classes | 0.674 |
| balanced across faces (rare faces weighted equally), without and with slant | 0.514 → 0.577 |
| agreement with human judgement on a held-out sample of 300, with slant | 0.886 |

These come from different test sets and should not be compared with each other. The overall agreement is
high largely because the common faces are the easier ones; the balanced figure shows how much weaker the
rare ones are.

**Slant is a real and independent signal**, and how it is measured matters: searching for the shear that
best squares up a word separates upright from italic well, whereas the lean of the ink itself scores barely
above chance. **Adding more examples of faces already well covered buys almost nothing**: a further 274 moved
balanced accuracy by 0.010, where slant moved it by 0.063.

**What is holding back the full series is cost.** One forward pass per word works, including for
blackletter, but is estimated at about 1,100 GPU-hours even at label level. Reading many words from one pass
over a large map mosaic costs about 39 GPU-hours, but the result then reflects the surrounding terrain as
much as the letters: it separates italic from upright, and is unusable for blackletter. The likely
compromise, not yet tested, is the cheap pass everywhere and the per-word pass only where an antiquity is
suspected.

### Text-based typing: national in scope

Independently of the typographic reading, the current edition assigns a feature type to **871,359 of the
2,666,341 labels (32.7%)**, across **15 Getty-AAT-aligned classes**, derived from the OS-grounded lexicon and
the OS single-letter abbreviation conventions (a standalone italic *W* = *well*, ~191k labels). The remaining
~67% are as yet untyped and are shown in grey on the map.

**Where the font signal earns its place** is in disambiguating text that the words alone cannot settle.
"Camp", "Castle", "Cross" and "Stone" mean an *antiquity* in the antiquity hand but a modern feature in roman
or italic, so typing is to be **font-conditioned** for exactly the cases a lexicon gets wrong.

### Not yet measured

- How often a disagreement between GB-STAMP and GB1900 is the volunteer's error, the spotter's, or an
  artefact of matching. This needs people to adjudicate a sample.
- Whether typeface, once attached, improves the feature types.

## Getting the code

The pipeline, its human-verified labels and reference sets are in
**[`pipeline/`](https://github.com/WorldHistoricalGazetteer/gb-stamp/tree/main/pipeline)**, with instructions
and a note of which figures on this page it can and cannot reproduce. MIT for code, CC-BY 4.0 for data.

## Getting the data

The enriched gazetteer is published as a **[GitHub Release](https://github.com/WorldHistoricalGazetteer/gb-stamp/releases)** — the simplest "download directly from GitHub" route. The current preview, **[v0.1.0-alpha](https://github.com/WorldHistoricalGazetteer/gb-stamp/releases/tag/v0.1.0-alpha)**, contains the full **2,666,341-record** edition (gzipped JSONL, ~60 MB). Each record carries the raw text + coordinates (CC0 raw dump), a clean feature type + Getty AAT mapping where assigned, and the recovered lettering style where the sheet has been read.

**[→ Browse the interactive map](map/)** · **[web-map feasibility / scale-up note](webmap.md)**

*Alpha preview: feature type is drawn from the OS-grounded lexicon and abbreviation conventions; the full typographic reading is being built and its coverage will grow.*

---

## 5. Why it matters

If it works, GB-STAMP adds the one thing GB1900 lacks: a **feature-type layer** over 2.67 million historical labels, derived not from guesswork but from the Ordnance Survey's *own* classification as expressed in its typography. That makes the whole corpus **thematically searchable and mappable**, and connectable to the wider ecosystem of historical gazetteers — including the [World Historical Gazetteer](https://whgazetteer.org).

---

## Acknowledgements

- **GB1900** was created by thousands of volunteers and by the **Great Britain Historical GIS / A Vision of Britain through Time** (**Humphrey Southall**, University of Portsmouth), the **National Library of Scotland**, **Aberystwyth University**, and **People's Collection Wales**. GB-STAMP builds directly on their work.
- Words are located and read with MapTextPipeline through **[MapReader](https://github.com/maps-as-data/MapReader)** — Wood, R., Hosseini, K., Westerling, K., Smith, A., Beelen, K., Wilson, D.C.S., & McDonough, K. (2024). *MapReader: Open software for the visual analysis of maps.* Journal of Open Source Software, 9(101), 6434. [doi:10.21105/joss.06434](https://doi.org/10.21105/joss.06434). Maintained by [maps-as-data](https://github.com/maps-as-data); developed at Living with Machines / The Alan Turing Institute.
- The **Ordnance Survey Characteristic Sheets** are reproduced from scans by the **[National Library of Scotland](https://maps.nls.uk/view/128076792)** (CC-BY).
- Feature types use the Getty **Art & Architecture Thesaurus (AAT)**, made available under the [ODC Attribution License](https://www.getty.edu/research/tools/vocabularies/license.html).
- Computation ran on the **HTC, H2P, and GPU clusters at the University of Pittsburgh Center for Research Computing and Data** (RRID:SCR_022735), supported by NIH award S10OD028483 and NSF award OAC-2117681.
- GB-STAMP is developed by **Stephen Gadd** within the **[World Historical Gazetteer](https://whgazetteer.org)** indexing infrastructure.

## Licence

See **[Licensing](licensing.md)**. In brief: the **code** is MIT; the **data and documentation** are **CC-BY 4.0** (the most open licence compatible with the sources — the GB1900 raw dump is CC0, so no share-alike applies). **Any re-use must credit Stephen Gadd and the World Historical Gazetteer**, alongside GB1900 and the other upstream sources.
