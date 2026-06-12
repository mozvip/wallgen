---
description: "Use when writing or modifying Three.js viewers, procedural geometry, or JavaScript code in this project. Covers scene setup, materials, module loading, and rendering patterns."
applyTo: "**/*.html"
---
# Three.js & JavaScript Conventions

## Module Loading
- Use ES module `<script type="module">` with an import map pointing to unpkg CDN
- Pin Three.js at version **0.160.0**: `https://unpkg.com/three@0.160.0/build/three.module.js`
- Import addons from `three/addons/` (e.g., `OrbitControls`, `ConvexGeometry`)
- Use `lil-gui@0.19.2` for GUI controls when needed

## Scene Structure
Follow this order in every viewer:
1. Scene, camera, renderer setup
2. Lighting (ambient + directional or point lights)
3. Controls (OrbitControls for static viewers, PointerLock for FPS)
4. Content loading / procedural generation
5. Animation loop (`requestAnimationFrame`)

## Materials & Rendering
- Use `MeshStandardMaterial` with PBR properties (`roughness`, `metalness`)
- Stone materials: `roughness: 0.85`, `metalness: 0.05`, `flatShading: true`
- Enable shadow mapping on the renderer (`renderer.shadowMap.enabled = true`)
- Use `PCFSoftShadowMap` for quality shadows in dungeon/indoor scenes

## Procedural Geometry
- Represent stones as vertex arrays and build with `ConvexGeometry`
- Each stone object has: `{ position: [x,y,z], vertices: [[x,y,z]...], color: [r,g,b] }`
- Colors in 0–1 float range, not 0–255

## JavaScript Style
- Use `const` and `let`; never `var`
- Prefer arrow functions for short callbacks
- Keep all script code inline in the HTML file (no separate .js bundles)
- Use template literals for string interpolation
- Handle `window.resize` to update camera aspect and renderer size
