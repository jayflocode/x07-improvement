# X07 0.3 candidate — test-pilot card

This candidate corrects the runway24 east parking apron and cleans airport
guidance. WED validation and the final live Earth sweep are still pending because
desktop control became unavailable. Static geometry, footprint, duplicate-line
and compiled-coordinate checks passed. This is a local test build, not final acceptance.

Use a C172/Skyhawk-sized airplane for the first test (offline checks used an
11 m wingspan and 8.3 m length). Every parking position/turn still needs flight-test
evidence. Larger aircraft have not been cleared by these checks.

1. In daylight choose `East apron SE 1`. Check its painted T marking, heading,
   wing/tail clearance and the internal rounded U guide. Taxi out through the
   open maneuvering area to the apron entrance, then join A in both directions.
   The U guide has two open ends in the imagery; no unsupported paint links were added.
2. Try `East apron NE 4` and one `East apron NW` position. Check parking spacing,
   usable turns and the route back to A. Look for missing, doubled or broken paint.
3. Taxi A toward both runway06/24 ends, using the midfield branch on one pass.
   Check forks, hold bars and pavement joins, including the crossing with17/35.
4. Check B from the FBO toward both17/35 ends, including B4 and the newly added
   northern runway connector. Check `FBO unmarked apron 1` clears the building;
   these three FBO starts deliberately have no invented parking guide paint.
5. Repeat the main taxi routes at night. Fixture locations changed to follow
   corrected pavement; check gaps, clustering, grass placement and wing clearance.
6. During takeoff/landing check runway geometry/markings and unexpected seams.
   Runway definitions retain the existing FAA-based endpoints and dimensions.

Report a screenshot, nearby runway/taxiway or start name, aircraft and day/night
condition for each defect. Mark each route pass/fail; no need to diagnose the code.
Do not treat the absence of an observed defect as proof of every aircraft/position.

Rollback: close X-Plane and restore the full pre-install folder recorded in the
project's `X07-installation-report.json`. Keep the same single scenery-pack entry.
Engineer has not launched the simulator for this candidate; the user is the test pilot.
