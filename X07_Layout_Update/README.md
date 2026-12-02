# X07 Improvement

Local X-Plane 12 scenery update for Lake Wales Municipal Airport (X07), Florida.
Built from the 2019 Airport Scenery Gateway package #66839, with runway data
updated from FAA NASR cycle 2026-11-26 and taxiways/aprons digitized against
georeferenced aerial imagery and the airport's 2023 plan.

**Version 0.2.0: experimental local scenery.** Geometry/file checks passed, and
the airport was loaded in X-Plane 12.4.4 for daytime marking and night-light
checks. This is not an official Gateway release or a surveyed reconstruction.
The checks and their limits are recorded in `X07_Layout_Update/runtime-checks.json`.

## Included changes

- Runway 06/24 endpoints updated for the published 5,400 x 100 ft runway.
- Runway 17/35 uses FAA endpoints and a 75 ft width (published length 3,860 ft).
  Coordinate-derived distances may differ slightly from rounded published lengths.
- Rebuilt full-length Taxiways A and B, connecting routes and apron pavement.
  Main A/B widths are 35 ft, following the airport plan.
- Added the missing B4 runway 17/35 connection, using the plan's 49.5 ft width.
- Twelve general-aviation parking starts with short parking guide lines.
- Access centerline ends snapped to the parent taxiway guides; two redundant
  overlapping route traces removed.
- Sixteen curved runway lead-off guides drawn as open DSF painted-line overlays.
- Ten full-width holding bars and ten matching mandatory runway-holding signs.
  The solid side faces waiting aircraft; the dashed side faces the runway.
- An airport-shaped exclusion suppresses old pavement, wear, lines and clutter
  from lower overlays such as AEP Overlays, preventing duplicate taxiway strips.
- 170 individually placed blue edge-light fixtures replace generated light strings.
  Nominal setback is 2 m; measured minimum pavement clearance is 1.715 m.
  Placement targets 30 m spacing on straight sections and 10 m around curves;
  the measured minimum distance between any pair is 9.878 m.
  Fixtures are omitted near runway crossings, parking areas and hangar-access aprons.
- PAPI types/angles follow FAA data; beacon/windsocks and original Gateway
  hangar/FBO/fuel object placements are retained.

## Install

1. Close X-Plane.
2. Copy **X07_Layout_Update** into your X-Plane 12 **Custom Scenery** directory.
   Avoid nesting the package inside a second folder with the same name.
3. Keep only one X07 override active. Disable/remove the older
   `X07_Scenery_Pack` and `X07_Runway_Correction` overrides if installed.
4. Place this entry above **AEP Overlays**, `*GLOBAL_AIRPORTS*` and regional overlays in
   `Custom Scenery/scenery_packs.ini`:

```ini
SCENERY_PACK Custom Scenery/X07_Layout_Update/
```

5. Restart X-Plane and load X07. Inspect taxi routes, parking starts, runway
   entries and night lighting before treating this as your regular scenery.

## AEP, simHeaven and AutoOrtho

The package references standard X-Plane library objects. AEP is optional and
can replace supported library assets with its enhanced models/materials.
AEP files are not included. AEP Overlays uses pre-generated airport geometry;
this package excludes its old pavement/wear/clutter at X07, following the
[developer's guidance](https://forums.x-plane.org/forums/topic/349380-issues-with-aep-v2-after-editing-a-scenery/).
AEP's supported library replacements still apply. Its old overlay wear is not
automatically regenerated for the new layout. Keep X07 above **AEP Overlays**.
simHeaven Pro and AutoOrtho are also optional;
keep their regional overlays/terrain below the airport. Start AutoOrtho before
X-Plane if using streamed terrain. Default X-Plane scenery files are not edited.

## Accuracy limits and remaining checks

- Taxiway/apron shapes are traced from aerial imagery, not survey-grade vectors.
- Small hangar-access routes use estimated 25 ft widths; only the main A/B
  35 ft widths are taken from the published plan.
- Parking positions/headings are interpretations of visible tie-down areas,
  not an official stand-number or parking-allocation database.
- Holding positions are geometry-generated approximations. Their exact
  locations need manual comparison with current field markings; their orientation
  and full pavement coverage are checked in the build. An ATC taxi-route network
  is not included. Direction signs beyond the mandatory runway-holding signs
  have not been reconstructed.
- PAPI positions use a level-runway calculation from published threshold
  crossing heights and glidepath angles, not surveyed light locations.
- Old hangar/FBO/fuel objects are preserved; this is not a building-footprint rebuild.
- Individual light coordinates have pavement, runway, parking and pair-spacing
  checks. Blue-light emission was observed at night, and daytime guides/holding
  bars were observed from overhead. Every parking position and aircraft turn has
  not been taxi-tested. The source imagery has finite positional accuracy.
- No WorldEditor validation/export pass has been completed.

## Validation performed

- Pavement polygons are valid and form one connected network.
- Runway endpoints/widths are sourced from FAA data.
- Two runway definitions, one airport, and twelve parking starts are present.
- Individual fixtures lie outside pavement/runway clipping zones and clear of
  parking-start points. These checks do not certify clearance for every aircraft.
- Every modeled runway approach branch has a holding bar/sign; every lead-off
  guide remains on modeled runway or taxiway pavement.
- Original Gateway hangar/FBO/fuel placements remain in the overlay; the DSF
  also contains the added markings and individual lights.
- The overlay compiles with Laminar Research's official DSFTool and decodes
  successfully for a round-trip count and coordinate check.
- Installed files are compared with the packaged files by SHA-256.
- One X07 override entry is enabled above Global Airports.
- Daytime runway/taxiway crossing guides and holding bars render in X-Plane 12.4.4.
- Nighttime blue-light emission and spacing were reviewed around the main taxiway
  and curved connector. This is a sample visual review, not an all-aircraft clearance test.
- After reloading the corrected exclusion, the extra old pavement disappeared at
  the runway crossing/aprons and the runway 06/24 midfield connector. AEP remained enabled.

See `X07_Layout_Update/LOCAL_UPDATE.json` for the build summary.
Build summaries describe static checks; `runtime-checks.json` records the separate
installed-simulator review.

## Rebuild

Requires Python 3.10+, the packages listed in `requirements.txt`, and the
[official DSFTool](https://developer.x-plane.com/tools/xptools/).
Put DSFTool on PATH or set the `DSFTOOL` environment variable to its executable:

```sh
python -m pip install -r requirements.txt
python tools/build.py
# Or rebuild with additional geometry checks:
python tools/verify_geometry.py
# Check the distributable package with official DSFTool:
python tools/verify_overlay.py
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
  The recent airport coverage was identified as Vantor imagery captured
  **January 20, 2026**, checked December 2, 2026. The service also offers a
  separate January 2023 county layer at its highest zoom; these dates are not
  interchangeable. The recent layer's attribution reports 8.47 m accuracy,
  so this is not survey-level placement.
- [X-Plane airport-data format](https://developer.x-plane.com/article/airport-data-apt-dat-12-00-file-format-specification/).

Distributed under GNU GPL version 2 or later, consistent with the original
Gateway package; see `LICENSE`. No AEP/simHeaven commercial assets are included.

## Revert

Close X-Plane, remove/disable `X07_Layout_Update`, remove/disable its scenery-list
entry, then restart. X-Plane falls back to its unchanged Global Airports layout,
which still contains the older X07 runway/taxiways. Reverting does not modernize
that default layout.
