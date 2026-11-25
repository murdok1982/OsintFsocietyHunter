# Design References

The images in this folder were provided by the user as **visual references** for the rebrand to
OsintFsocietyHunter. They are not shipped as UI assets and no screenshot from them is used as a static
interface.

| File | Reference |
|---|---|
| `00_concept_board_full.png` | Overall cyber-intelligence concept, dark navy surfaces, orange/blue accents |
| `01_brand_and_dashboard.png` | Brand mark, left rail, dashboard cards, map and activity feed |
| `02_relationship_graph.png` | Graph canvas with node types and a detail panel |
| `03_geospatial_map.png` | Dark map, layers, contextual panel |
| `04_timeline.png` | Chronological event cards |
| `05_intelligence_report.png` | Report cover and executive layout |

## Direction applied

- **Brand:** OsintFsocietyHunter (OSINT + FSOCIETY + HUNTER), hooded/reticle mark, tagline
  *ADVANCED INTELLIGENCE PLATFORM*, motto *DISCOVER · CORRELATE · VERIFY · UNDERSTAND*.
- **Palette:**
  - Canvas `#080D16`, surface `#101927`, secondary `#172437`.
  - Border `#25374B`, strong `#35506B`.
  - Primary accent `#FF8A00`, secondary accent `#00A8FF`.
  - Success `#20C997`, warning `#FFC857`, danger `#FF5263`.
  - Text `#EAF1FA`, secondary `#9AAAC0`, muted `#6E8199`.
- **Layout:** persistent icon rail, dark top bar with case selector, dense but readable cards,
  metric grid, split panels, data tables with sticky headers.
- **Graph/map/timeline:** preserve real interactive components (Cytoscape/Leaflet), not static images.
- **Density:** 4px spacing rhythm, 10–14px radii, subtle borders and shadows, restrained glow.
- **States:** skeleton loading, empty-state CTA, recoverable error banner, responsive rail/bottom nav.

The production implementation lives in `web/style.css`, `web/platform.css`, `web/index.html`,
`web/platform.js` and `web/logo.svg`.
