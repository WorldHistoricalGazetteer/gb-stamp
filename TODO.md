# TODO

## After the dataset is final

- [ ] **Take the annotation profile to the Maps as Data and Pelagios communities.**
      Not a new schema — a **profile of W3C Web Annotation on IIIF canvases**. Text on a map *is* an
      annotation, and a parallel vocabulary would duplicate a mature standard for no gain while stranding us
      outside every IIIF viewer and annotation tool that exists. The
      [MapText Data Model](https://github.com/maps-as-data/maptext_data_model) README names the requirement
      itself — *"to save as IIIF annotations in particular"* — and nobody has acted on it. It has been
      dormant since January 2025.
      We are well placed to lead it, holding the two things the sketch most needs evidence for:
      - a working implementation of ordered word→label linking (`oa:List`), which nothing else in the
        ecosystem produces — neither MapReader nor MapTextPipeline links words, though ICDAR MapText scores
        linking as a task;
      - a corpus large enough that the `creator`/`generator` provenance distinction actually bites, between
        a volunteer transcription, an unaided detection, and a detection prompted by a pin.
      Write-up at [`docs/data-model.md`](docs/data-model.md), with four open questions stated rather than
      assumed away. **Deliberately deferred until the dataset is final**, so the proposal arrives with a
      working implementation and a corpus behind it rather than as an opinion.

- [ ] **Converge with the Pelagios correction tooling.** Extracted text lands as W3C annotations on IIIF
      canvases; a corrector fixes them in Annotorious or Recogito Studio; corrected annotations flow onward
      carrying provenance. That is the human-in-the-loop interface a spotter pipeline needs and which we
      would otherwise have to build. Recogito Studio's geotagging plugin already ships a WHG connector, so
      there is a live downstream consumer to harden rather than a relationship to start.

- [ ] Quantify the ceiling on transcription agreement. Some GB1900 transcriptions are wrong, so exact
      reproduction can never reach 1.0. Needs human adjudication of a disagreement sample — which doubles as
      a set of crowd-transcription corrections, i.e. it is a deliverable, not just a measurement.

## In progress

- [ ] Attach face and slant to the full series. Per-word crops work but are costly; reading from map mosaics
      is cheap but fails for blackletter. Cost and test the hybrid (mosaic everywhere, per-word for
      antiquity candidates).
- [ ] Then the two co-occurrence analyses: word against face, and class of name against face and size.

## Done

- [x] Fetch the full z17 tile corpus to local block storage.
- [x] Spot all 35,514 regions from the local corpus (16,766,274 detections).
- [x] Retrain and re-evaluate the word join nationally (0.578 exact).
- [x] Measure what proportion of non-numeric labels GB1900 and GB-STAMP each miss.

## Known open

- [ ] The join's training set is filtered to labels the recogniser read exactly as the volunteer did, which
      biases it toward legible, conventional lettering. The held-out score cannot reveal this, because the
      test set is filtered the same way. Unusual faces — blackletter, ornate, outline — are likely
      under-represented, and those are where the typographic reading is meant to earn its place.
- [ ] Six of the fifteen inventory faces still carry no verified reference labels.
- [ ] Reduce over-joining, now the commonest error in word assembly (26.7% of labels carry extra words).
- [ ] Test whether whole-word matching lets a label's wording leak into its face reading.
