# X07 Improvement

Local X-Plane 12 scenery for Lake Wales Municipal Airport, Florida.
**0.3.0 candidate: offline review build; user flight/taxi acceptance pending.**
This is an experimental local correction based on Gateway #66839. It is not
an official Gateway release or a surveyed airport reconstruction.

## Changes from 0.2.0

- Replaced the runway 24 east-apron estimates with 11 traced T parking patterns,
  11 small-GA starts and the separate internal U-shaped apron taxi guide.
  The guide has two open ends in the reference; no extra links are invented.
- Retraced A/B centerlines, entry loops and connecting branches in registered
  Google Earth Pro overhead views. Corrected apron entrances and joins.
- Added the missing northern runway 17/35 connector. Eleven visible holding
  patterns replace ten offset-generated bars; matching signs remain estimates.
- Removed 16 automatic runway lead-off curves that lacked individual paint
  references, three invented FBO parking guides and unresolved hangar-access paint.
  Dark runway wear is not treated as painted guidance.
- Relocated three unmarked FBO starts to clear apron space. Offline Skyhawk
  rectangles (11 m span, 8.3 m length) clear the observed building footprint.
- Repositioned 182 blue edge fixtures against corrected pavement using the same
  library asset and spacing method. Their revised positions need a night test.
- Retained FAA runway endpoints, original Gateway building/fuel objects and
  exclusions that suppress the old layout in lower-priority overlays such as AEP.

## Evidence and limits

Source selections, coordinates, image hashes and registration transforms are in
`source/x07-east-apron-trace.json` and `source/x07-network-trace.json`.
Google imagery is a reference, not bundled simulator textures.
The local review screenshots and native KML exports remain in the project record.

Native east-apron fit/check residuals are below 0.08 m within the same image;
network registration initially differed from native points by about 2–3 m.
A native-control translation reduced withheld errors to below 0.2 m in the east
and about 1 m at runway 06. Neither establishes absolute ground accuracy. The network trace carries
a 3 m working uncertainty, not a survey guarantee. Google photography dates are
unknown for the principal views; dated apron views corroborate obscured positions.
The earlier Esri January 20, 2026 capture is a separate reference.

Main A/B widths use 35 ft from the airport plan. Small access widths, sign
placement, PAPI location and some retained pavement/building placements remain
approximations. This is not a building reconstruction or AI/ATC taxi-network task.
Parking checks cover a small GA aircraft; they do not establish larger-aircraft
clearance or turn feasibility. No new simulator run was performed for this build.
Earlier 0.2.0 runtime observations do not verify these changes.

## Checks

`geometry-audit.json` checks pavement connectivity, paint containment, complete
duplicate lines, hold orientation, fixture clearance/spacing, parking footprints
and the east-apron feature inventory. `overlay-audit.json` checks the compiled
DSF against the source, including ordered hold endpoints. These are static checks.
WorldEditor validation and installed-file verification are recorded separately;
their absence must not be interpreted as a pass.

The test pilot should check daytime parking and apron-guide transitions first,
then A/B branches, holding bars and runway entries, followed by a night-light
regression. Capture a screenshot and position for any defect. Acceptance remains
pending until that review is complete.

## Install and rollback

Close X-Plane. Back up the existing `Custom Scenery/X07_Layout_Update` folder,
then replace it with this package. Keep exactly one X07 override enabled, above
AEP Overlays, Global Airports and regional overlays in `scenery_packs.ini`:

```ini
SCENERY_PACK Custom Scenery/X07_Layout_Update/
```

Verify the installed files against the package hashes before loading. To roll
back, close X-Plane and restore the backed-up folder. Default scenery is unchanged.
Standard X-Plane library assets are used; AEP/simHeaven/AutoOrtho are optional and
their commercial assets are not distributed. Keep any regional overlays below X07.

## Rebuild

Python 3.10+, `requirements.txt` and official DSFTool are required. Set `DSFTOOL`
to its executable, then run:

```sh
python tools/export_review.py /absolute/path/X07-review.kml
python tools/verify_geometry.py
python tools/verify_overlay.py
python tools/verify_lines.py
```

The first two commands rebuild `build/X07_Layout_Update`; run final checks after
the last rebuild. They do not install the scenery. Source coordinates are in
`source/`; Python generates apt.dat pavement/paint/starts and compiles DSF overlays.

## Sources and license

- [Gateway X07](https://gateway.x-plane.com/airports/X07/show), base #66839 (2019,
  mattrauch attribution retained under `source/gateway-base`).
- [FAA NASR November 26, 2026](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/).
- [City airport plan, September 2023](https://lakewalesfl.gov/DocumentCenter/View/7499/Lake-Wales-Master-Plan).
  Proposed construction is not treated as existing pavement.
- Google Earth Pro and earlier Esri World Imagery, used as visual references.
- [WorldEditor](https://developer.x-plane.com/manuals/wed/) and
  [apt.dat format](https://developer.x-plane.com/article/airport-data-apt-dat-12-00-file-format-specification/).

GNU GPL version 2 or later, consistent with the Gateway base; see `LICENSE`.
The separate airport-map-learn skill retains its own proprietary license.
Historical 0.2.0 checks and limitations are in `docs/history/README-0.2.0.md`.
