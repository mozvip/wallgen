# wallgen

Procedural stone wall generator. A Python script produces wall geometry as JSON, and Three.js viewers render it in the browser.

## Generation methods

`generate_wall.py` produces three datasets:

- **Row-based wall** (`wall_data.json`) — stones laid in a running-bond pattern, each a randomly distorted box.
- **Voronoi shattered wall** (`wall_data_voronoi.json`) — a 3D block fractured into irregular stones via Voronoi tessellation, giving a more organic, broken-rock look.
- **Dungeon tileset** (`dungeon_walls.json`) — wall segments and corner pillars laid out on a square grid from a 2D dungeon map, with multiple pre-generated tile variants (both Voronoi and row-based) for visual variety.

Stones are randomly tinted grey, brown, or moss-green.

## Usage

Generate the data:

```bash
python generate_wall.py
```

Requires `numpy` and `scipy`.

Then serve the directory over HTTP (Three.js needs `fetch` against a real origin) and open one of:

- [generator.html](generator.html) — **live JS generator** with a GUI to tune wall size, stone parameters, Voronoi point count, seed, etc. Everything runs in the browser; no Python step needed.
- [index.html](index.html) — orbit-camera viewer of the pre-generated Voronoi wall (loads `wall_data_voronoi.json`).
- [dungeon.html](dungeon.html) — first-person WASD walkthrough of the dungeon map. Press `T` to toggle between Voronoi and row-based wall styles.

Example:

```bash
python -m http.server 8000
```

Then visit `http://localhost:8000/index.html` or `http://localhost:8000/dungeon.html`.

## Files

- [generator.html](generator.html) — live in-browser generator + viewer with GUI controls (no Python needed).
- [generate_wall.py](generate_wall.py) — Python generation logic for all three methods, emits JSON.
- [index.html](index.html) — Three.js viewer for a single Voronoi wall (loads JSON).
- [dungeon.html](dungeon.html) — Three.js first-person dungeon viewer (loads JSON).
