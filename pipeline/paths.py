"""Where the pipeline reads and writes. Override with environment variables; nothing else is site-specific.

GBSTAMP_DATA     large inputs and outputs (gazetteer, tiles, detections).   Default: ../data (gitignored)
GBSTAMP_WORK     labels, reference sets and models.                         Default: this directory
GBSTAMP_MAPTEXT  MapTextPipeline install, holding configs/ and weights/.    Default: $GBSTAMP_DATA/maptext
TILE_STORE       the SQLite tile corpus built by build_tile_corpus.py.      Default: $GBSTAMP_DATA/tilestore
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("GBSTAMP_DATA") or os.path.join(os.path.dirname(_HERE), "data")
WORK = os.environ.get("GBSTAMP_WORK") or _HERE
MAPTEXT = os.environ.get("GBSTAMP_MAPTEXT") or os.path.join(DATA, "maptext")
EDITION = os.path.join(DATA, "edition")
TILESTORE = os.environ.get("TILE_STORE") or os.path.join(DATA, "tilestore")
TILES = os.path.join(DATA, "tiles17")
TILES_ARCHIVE = os.path.join(DATA, "tiles17_archive")
