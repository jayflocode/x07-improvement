# Improvements

## 0.3.0 candidate - December 4, 2026

- Replaced east-apron parking and internal guide with native-registered traces.
- Retraced taxiway/connector paint and 11 observed holding patterns.
- Added the northern B runway connector; removed unsupported automatic paint.
- Relocated unmarked FBO starts and checked small-GA footprints.
- Updated 182 fixture positions; night regression remains pending.
- Added reference inventory, footprint and compiled-coordinate acceptance checks.
- User is the test pilot; no simulator acceptance is claimed for this candidate.


## 0.2.0 - December 2, 2026

- Added the missing wider B4 connection from runway 17/35 to Taxiway B.
- Added airport-shaped exclusions for lower-priority polygons, lines, objects and
  strings after the live check exposed old pavement from AEP Overlays beneath
  the new layout. AEP's library replacements remain available.
- Removed two short traces that duplicated existing taxiway routes.
- Joined access centerlines to their parent taxiway centerlines, eliminating gaps.
- Added sixteen curved runway lead-off guides, with pavement fillets where needed.
- Replaced incomplete holding markings with ten full-width, correctly oriented bars.
- Added ten mandatory holding-position signs alongside those bars.
- Replaced automatic blue light strings with 170 explicit fixtures.
- Checked each fixture's clearance from pavement, runway crossings, parking and other fixtures.
- Checked pavement connectivity, guide coverage, hold-bar orientation and sign clearance.
- Compiled and decoded the overlay using official DSFTool.
- Loaded in X-Plane 12.4.4, reviewed daytime exit/holding markings and nighttime
  blue-light emission, and confirmed old AEP pavement disappears after exclusion.
- Compared modeled features with imagery identified as captured January 20, 2026.
- Preserved existing hangar/FBO/fuel object placements and standard-library/AEP support.

The README lists remaining accuracy and runtime-verification limits.

## 0.1.0 - December 1, 2026

Initial local runway/taxiway/apron reconstruction with estimated access routes
and parking positions. Initial boundary-based lighting and runway-exit coverage
were incomplete and are superseded by 0.2.0.
