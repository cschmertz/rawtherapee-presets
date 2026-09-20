# RawTherapee Film Looks

Grain-free, film-inspired color profiles and a batch JPEG pipeline for Nikon NEF
files. Includes 42 variants across 13 look families.

The pipeline applies a RawTherapee grade, writes a losslessly compressed 8-bit
TIFF, optionally adds warm highlight glow (halation), and encodes a full-resolution
JPEG at quality 95 with no chroma subsampling. No synthetic grain or resizing is
applied to full-resolution renders. Source camera noise can still be visible.

## Quick start

Requires RawTherapee 5.12+, Python 3.8+, NumPy, and Pillow.
The launcher setup below targets macOS.

```sh
python3 -m pip install -r requirements.txt
python3 bin/doctor.py
./bin/process.sh /path/to/photos boardwalk 01 --no-halation
```

Set `RAWTHERAPEE_CLI=/path/to/rawtherapee-cli` to use an installed CLI, or
create the local `bin/rtcli` launcher described under Setup.

## Processing photos

```sh
./bin/process.sh /path/to/photos                           # all Boardwalk variants
./bin/process.sh /path/to/photos 01                        # Boardwalk Classic
./bin/process.sh /path/to/photos night all                 # all Night variants
./bin/process.sh /path/to/photos portra 02 --no-halation    # color and tone, no glow
./bin/process.sh /path/to/photos landscape all --web       # also create web copies
```

Outputs are placed beside the source photos:

| Location | Contents |
| --- | --- |
| `renders/<look>/*.jpg` | Full-resolution finished images |
| `renders/<look>/contact/` | Labeled comparisons for multi-variant runs |
| `renders/<look>/web/` | Copies with a maximum 2048px long edge, with `--web` |

Use full-resolution renders to assess detail; contact sheets and web copies are
smaller previews. Web copies receive light sharpening after resizing.

Originals are never modified. Finished files are replaced atomically after each
successful render. Comparisons use only the current run. Running without
`--web` removes affected stale web copies.

## Looks

All variants are grain-free. Film-stock numbers identify color transforms,
not added noise or camera ISO settings.

| Family | Variants | Character |
| --- | --- | --- |
| `boardwalk` | 00 Color Only · 01 Classic · 02 Punchy · 03 Faded | Warm coastal color, teal blues, pastel options |
| `cinema` | 01 Soft · 02 Classic · 03 Deep · 04 Bleach Bypass | Moody teal/sage and amber, matte blacks |
| `postcard` | 01 Cream · 02 Sunfade · 03 Candy | Bright vintage pastels, cream highlights |
| `night` | 01 Tungsten · 02 Neon · 03 Sodium | Mixed-light color and warm practical lights |
| `editorial` | 01 Clean · 02 Warm · 03 Cool | Restrained portrait and fashion color |
| `flash` | 01 Disposable · 02 Afterparty · 03 Gloss | Color for photographs taken with direct flash |
| `bleach-bypass` | 01 Half · 02 Silver · 03 Grit | Progressively harder contrast and less color |
| `landscape` | 01 Golden · 02 Alpine · 03 Forest | Warm earth, cool alpine tones, deep greens |
| `fuji` | 01 Classic Chrome · 02 Velvia · 03 Astia · 04 Acros | Camera-derived CLUTs; Acros is monochrome |
| `portra` | 01 160 · 02 400 · 03 800 | Warm, soft negative-film color |
| `kodachrome` | 01 25 · 02 64 · 03 200 | Vintage slide-film color |
| `polaroid` | 01 669 · 02 PX-680 · 03 Lomo X-Pro | Instant-film and cross-processed color |
| `bw` | 01 Tri-X 400 · 02 HP5 Plus · 03 Delta 3200 | Monochrome tonal treatments |

Boardwalk 00 omits the extra exposure compensation, contrast curve, vignette,
and halation. Its legacy “Color Only” label does not mean tone-neutral:
RawTherapee histogram matching and the color curves still affect tone.

Cinema 04 is retained for existing workflows. Its grade is nearly identical
to Bleach Bypass 02 Silver, with slightly different vignette and halation.
For new work, the standalone Bleach Bypass family offers three intensities.

Flash profiles do not synthesize flash lighting. Editorial and Flash still
need broader validation on close portraits and direct-flash source images.
See [look research](docs/LOOK-RESEARCH.md) for creative targets and calibration limits.

## Setup

The following machine-local assets are excluded from Git:

- `bin/rtcli`: a local RawTherapee CLI. On macOS, if the bundled CLI crashes
  when launched from a terminal, copy `rawtherapee-cli` from
  `RawTherapee.app/Contents/MacOS/` into `bin/rtcli`, then re-sign the copy:
  `codesign --remove-signature bin/rtcli` and
  `codesign --force --sign - bin/rtcli`. Recreate it after RawTherapee updates.
- Four `cluts/Fuji XTrans III - *.png` files: download these separately from
  the [profile author's page](https://blog.sowerby.me/fuji-film-simulation-profiles/).
  Exact filenames are listed in [cluts/OPTIONAL.txt](cluts/OPTIONAL.txt).
  Other families work without these files.

Source profiles use portable `cluts/<filename>` references. The pipeline
resolves them to local absolute paths in temporary profiles at render time.

For RawTherapee's GUI, export machine-ready profiles:

```sh
python3 bin/export_gui_profiles.py /path/to/gui-profiles boardwalk portra
```

Omit the family names to export all families (requires all CLUTs). Load exported
files through Processing Profiles → load from file. Curve-only source profiles
can also be loaded directly. GUI profiles contain the color grade; CLI halation
is a separate finishing step.

## Layout and customization

```text
bin/                  shared processing and utility scripts
cluts/                HaldCLUT assets and attribution
docs/                 look research
tests/                automated checks
<look>/
  rawtherapee/*.pp3    portable color profiles
  fx.conf             per-variant halation doses
```

To add a look, copy an existing family and edit its profiles and `fx.conf`.
Profile filenames must contain ` NN - Label.pp3`. The effects file must contain
one matching `NN halation` row per variant; doses range from 0 to 2, where 0
disables glow. Use 0 for monochrome profiles to avoid adding a warm tint.

Color and tone are set in the `.pp3` files. Vignette is controlled by
`[PCVignette] Strength`. Halation is set in `fx.conf`, or disabled for a run
with `--no-halation`.

Older four-column effects files must be migrated from
`NN grain_strength grain_size halation` to `NN halation`.
Grain options, including `--random-grain`, have been removed.
Existing JPEGs keep their old appearance until rerendered.

## Validation

```sh
python3 bin/validate.py
python3 bin/validate.py --strict-assets
python3 -m unittest discover -s tests -v
```

Validation checks profile structure, variant consistency, portable CLUT paths,
and missing assets. Strict mode also requires the optional Fuji CLUTs.
Pipeline tests use a simulated CLI; they do not establish visual quality.

See [CLUT credits](cluts/CREDITS.md) for source attribution and redistribution
terms. Keep private photographs, generated renders, credentials, and local agent
notes out of commits.
