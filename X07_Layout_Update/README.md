# X07 Improvement

Local X-Plane 12 scenery update for Lake Wales Municipal Airport (X07), Florida.
Built from the 2019 Airport Scenery Gateway package #66839, with runway data
updated from FAA NASR cycle 2026-11-26 and taxiways/aprons digitized against
georeferenced aerial imagery and the airport's 2023 plan.

**Status: experimental local scenery.** Static geometry/file checks passed.
The revised lighting has not yet been verified in X-Plane. This is not an
official Gateway release or a surveyed airport reconstruction.

## Included changes

- Runway 06/24 endpoints updated for the published 5,400 x 100 ft runway.
- Runway 17/35 uses FAA endpoints and a 75 ft width (published length 3,860 ft).
  Coordinate-derived distances may differ slightly from rounded published lengths.
- Rebuilt full-length Taxiways A and B, connecting routes and apron pavement.
  Main A/B widths are 35 ft, following the airport plan.
- Twelve general-aviation parking starts with short parking guide lines.
- Taxiway centerlines and runway holding-position markings.
- Revised blue taxiway-light paths set 1.5 m outside pavement, omitted around
  parking aprons/hangar access, and kept at least 8 m from parking-start points.
- PAPI types/angles follow FAA data; beacon/windsocks and original Gateway
  hangar/FBO/fuel object placements are retained.

## Install

1. Close X-Plane.
2. Copy **X07_Layout_Update** into your X-Plane 12 **Custom Scenery** directory.
   Avoid nesting the package inside a second folder with the same name.
3. Keep only one X07 override active. Disable/remove the older
   `X07_Scenery_Pack` and `X07_Runway_Correction` overrides if installed.
4. Place this entry above `*GLOBAL_AIRPORTS*` and regional overlays in
   `Custom Scenery/scenery_packs.ini`:

```ini
SCENERY_PACK Custom Scenery/X07_Layout_Update/
```

5. Restart X-Plane and load X07. Inspect taxi routes, parking starts, runway
   entries and night lighting before treating this as your regular scenery.

## AEP, simHeaven and AutoOrtho

The package references standard X-Plane library objects. AEP is optional and
can replace supported library assets with its enhanced models/materials.
AEP files are not included. simHeaven Pro and AutoOrtho are also optional;
keep their regional overlays/terrain below the airport. Start AutoOrtho before
X-Plane if using streamed terrain. Default X-Plane scenery files are not edited.

## Accuracy limits and remaining checks

- Taxiway/apron shapes are traced from aerial imagery, not survey-grade vectors.
- Small hangar-access routes use estimated 25 ft widths; only the main A/B
  35 ft widths are taken from the published plan.
- Parking positions/headings are interpretations of visible tie-down areas,
  not an official stand-number or parking-allocation database.
- Holding positions are geometry-generated approximations. Their exact
  locations and solid/broken-line orientation need manual comparison with
  current markings. Taxiway signs and an ATC taxi-route network are not included.
- PAPI positions use a level-runway calculation from published threshold
  crossing heights and glidepath angles, not surveyed light locations.
- Old hangar/FBO/fuel objects are preserved; this is not a building-footprint rebuild.
- The light **paths** have clearance checks. Individual rendered fixture spacing,
  aircraft wing clearance, night appearance and AEP interactions need in-sim review.
- No WorldEditor validation/export pass has been completed.

## Validation performed

- Pavement polygons are valid and form one connected network.
- Runway endpoints/widths are sourced from FAA data.
- Two runway definitions, one airport, and twelve parking starts are present.
- Light paths lie outside pavement, outside runway clipping zones, and clear of
  parking-start points. These checks do not certify clearance for every aircraft.
- Original Gateway DSF object file is preserved byte-for-byte.
- Installed files are compared with the packaged files by SHA-256.
- One X07 override entry is enabled above Global Airports.

See `X07_Layout_Update/LOCAL_UPDATE.json` for the build summary.

## Rebuild

Requires Python 3.10+ and the packages listed in `requirements.txt`:

```sh
python -m pip install -r requirements.txt
python tools/build.py
```

The rebuilt package is written to `build/X07_Layout_Update`. Building never
installs or edits an X-Plane installation. Digitization coordinates and route
widths are defined in `tools/build.py`; the imagery's geographic extent is in
`source/x07-imagery-georeference.json`. The imagery itself is not distributed.

## Sources and attribution

- Original Gateway #66839, uploaded in 2019 by the author identified as
  `mattrauch` in the original package README. Original COPYING/README retained
  under `source/gateway-base/`; original licensing terms apply.
- [X07 Scenery Gateway record](https://gateway.x-plane.com/airports/X07/show).
- [FAA NASR cycle 2026-11-26](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/),
  X07 records from APT_RWY and APT_RWY_END.
- [City airport layout plan, September 2023](https://lakewalesfl.gov/DocumentCenter/View/7499/Lake-Wales-Master-Plan).
  Proposed future construction in that plan is not treated as existing pavement.
- Esri World Imagery was used as a visual digitization reference. No imagery
  textures are bundled or installed by this package.
- [X-Plane airport-data format](https://developer.x-plane.com/article/airport-data-apt-dat-12-00-file-format-specification/).

Distributed under GNU GPL version 2 or later, consistent with the original
Gateway package; see `LICENSE`. No AEP/simHeaven commercial assets are included.

## Revert

Close X-Plane, remove/disable `X07_Layout_Update`, remove/disable its scenery-list
entry, then restart. X-Plane falls back to its unchanged Global Airports layout,
which still contains the older X07 runway/taxiways. Reverting does not modernize
that default layout.
