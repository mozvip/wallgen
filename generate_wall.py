import json
import random
import math
import numpy as np
from scipy.spatial import Voronoi, ConvexHull

def generate_stone(width, height, depth, segments=2, noise_scale=0.15):
    """Generates vertices and faces for a single distorted stone primitive."""
    vertices = []
    faces = []
    
    # 1. Create a basic subdivided box grid for the stone
    # For a simple procedural stone, we can distort the 8 corners and add midpoints
    x_coords = [-width/2, 0, width/2]
    y_coords = [-height/2, 0, height/2]
    z_coords = [-depth/2, depth/2]
    
    # Generate vertices with random displacement (noise)
    v_index = 0
    lookup = {}
    for i, x in enumerate(x_coords):
        for j, y in enumerate(y_coords):
            for k, z in enumerate(z_coords):
                # Don't distort the core depth too much to keep the back/front relatively flat
                dx = random.uniform(-noise_scale, noise_scale) * width
                dy = random.uniform(-noise_scale, noise_scale) * height
                dz = random.uniform(-noise_scale, noise_scale) * depth if k != 0 else 0
                
                # Squeeze the corners slightly to give a beveled/rounded look
                cx = x + dx
                cy = y + dy
                cz = z + dz
                
                vertices.append([cx, cy, cz])
                lookup[(i, j, k)] = v_index
                v_index += 1

    # 2. Build simple quad/triangle faces connecting our grid
    # (For brevity in this script, we'll let Three.js handle ConvexGeometry or 
    # we export a simplified bounding box face set. Let's export raw vertices 
    # and use Three.js ConvexGeometry for the organic look!)
    return vertices

def random_stone_color():
    """Return an RGB array (0-1 range) with random grey, brown, or moss green tint."""
    palette = random.choice(['grey', 'brown', 'moss'])
    if palette == 'grey':
        base = random.uniform(0.35, 0.6)
        return [base + random.uniform(-0.03, 0.03),
                base + random.uniform(-0.03, 0.03),
                base + random.uniform(-0.02, 0.02)]
    elif palette == 'brown':
        return [random.uniform(0.4, 0.55),
                random.uniform(0.3, 0.4),
                random.uniform(0.2, 0.3)]
    else:  # moss green
        return [random.uniform(0.3, 0.42),
                random.uniform(0.4, 0.5),
                random.uniform(0.25, 0.35)]


def generate_wall(wall_width, wall_height, avg_stone_w, avg_stone_h):
    wall_stones = []
    current_y = 0.0
    row_index = 0
    
    while current_y < wall_height:
        current_x = 0.0
        # Stagger alternating rows (running bond pattern)
        if row_index % 2 == 1:
            current_x = -random.uniform(0.2, 0.5) * avg_stone_w
            
        row_h = avg_stone_h * random.uniform(0.8, 1.2)
        if current_y + row_h > wall_height:
            row_h = wall_height - current_y
            
        while current_x < wall_width:
            stone_w = avg_stone_w * random.uniform(0.7, 1.3)
            stone_d = random.uniform(0.4, 0.6) # Depth of stones
            
            # Generate the stone geometry vertices
            stone_verts = generate_stone(stone_w, row_h, stone_d)
            
            # Calculate center position for this stone
            pos_x = current_x + (stone_w / 2)
            pos_y = current_y + (row_h / 2)
            pos_z = random.uniform(-0.05, 0.05) # Slight depth stagger
            
            wall_stones.append({
                "position": [pos_x, pos_y, pos_z],
                "vertices": stone_verts,
                "color": random_stone_color()
            })
            
            current_x += stone_w + 0.02 # 0.02 is a tiny mortar gap
            
        current_y += row_h + 0.02
        row_index += 1
        
    return wall_stones

def generate_wall_voronoi(wall_width, wall_height, wall_depth, num_points=200):
    """Generate a wall by shattering a 3D block into irregular stones using Voronoi tessellation."""
    # Scatter random seed points inside the block volume
    points = np.random.uniform(
        low=[0, 0, 0],
        high=[wall_width, wall_height, wall_depth],
        size=(num_points, 3)
    )

    # Add mirror points outside the bounding box to ensure finite Voronoi cells at edges
    margin = max(wall_width, wall_height, wall_depth) * 2
    mirror_points = []
    for axis in range(3):
        for direction in [-1, 1]:
            reflected = points.copy()
            if direction == -1:
                reflected[:, axis] = -reflected[:, axis]
            else:
                high_val = [wall_width, wall_height, wall_depth][axis]
                reflected[:, axis] = 2 * high_val - reflected[:, axis]
            mirror_points.append(reflected)
    all_points = np.vstack([points] + mirror_points)

    # Compute 3D Voronoi diagram
    vor = Voronoi(all_points)

    wall_stones = []
    bbox_min = np.array([0, 0, 0])
    bbox_max = np.array([wall_width, wall_height, wall_depth])

    # Only process regions for our original seed points (first num_points)
    for point_idx in range(num_points):
        region_idx = vor.point_region[point_idx]
        region = vor.regions[region_idx]

        # Skip unbounded regions
        if -1 in region or len(region) < 4:
            continue

        region_vertices = vor.vertices[region]

        # Clip vertices to the bounding box
        clipped = np.clip(region_vertices, bbox_min, bbox_max)

        # Remove degenerate cells (too small volume)
        if len(clipped) < 4:
            continue

        try:
            hull = ConvexHull(clipped)
        except Exception:
            continue

        # Skip very small fragments
        if hull.volume < 1e-4:
            continue

        # Extract hull vertices and faces
        hull_verts = clipped[hull.vertices].tolist()
        # Remap face indices to the hull.vertices subset
        vert_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(hull.vertices)}
        hull_faces = []
        for simplex in hull.simplices:
            face = [vert_remap[s] for s in simplex if s in vert_remap]
            if len(face) == 3:
                hull_faces.append(face)

        # Compute centroid for positioning
        centroid = np.mean(clipped[hull.vertices], axis=0).tolist()

        # Translate vertices to be relative to centroid
        local_verts = (clipped[hull.vertices] - np.array(centroid)).tolist()

        wall_stones.append({
            "position": centroid,
            "vertices": local_verts,
            "faces": hull_faces,
            "color": random_stone_color()
        })

    return wall_stones


def generate_dungeon_wall_tile(tile_size=1.0, wall_height=1.0, wall_depth=0.2, num_points=30, seed=None):
    """Generate a single wall tile sized for a square-grid dungeon crawler.

    Each tile represents one face of a grid cell (tile_size x wall_height x wall_depth).
    Multiple tiles can be placed on grid edges to form dungeon corridors and rooms.
    Uses Voronoi shattering for realistic stone look.

    Args:
        tile_size: width of one grid cell (and the wall segment)
        wall_height: height of the wall
        wall_depth: thickness of the wall
        num_points: number of Voronoi seed points (controls stone count/size)
        seed: optional random seed for reproducibility
    """
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    return generate_wall_voronoi(tile_size, wall_height, wall_depth, num_points)


def generate_dungeon_wall_tile_rowbased(tile_size=1.0, wall_height=1.0, wall_depth=0.2, seed=None):
    """Generate a single wall tile using the row-based stone method, for dungeon use."""
    if seed is not None:
        random.seed(seed)

    stones = []
    avg_stone_w = tile_size / 4
    avg_stone_h = wall_height / 5
    current_y = 0.0
    row_index = 0

    while current_y < wall_height:
        current_x = 0.0
        if row_index % 2 == 1:
            current_x = -random.uniform(0.2, 0.5) * avg_stone_w

        row_h = avg_stone_h * random.uniform(0.8, 1.2)
        if current_y + row_h > wall_height:
            row_h = wall_height - current_y

        while current_x < tile_size:
            stone_w = avg_stone_w * random.uniform(0.7, 1.3)
            stone_d = wall_depth * random.uniform(0.8, 1.0)
            stone_verts = generate_stone(stone_w, row_h, stone_d)

            pos_x = current_x + stone_w / 2
            pos_y = current_y + row_h / 2
            pos_z = wall_depth / 2 + random.uniform(-0.01, 0.01)

            stones.append({
                "position": [pos_x, pos_y, pos_z],
                "vertices": stone_verts,
                "faces": [],
                "color": random_stone_color()
            })
            current_x += stone_w + 0.02
        current_y += row_h + 0.02
        row_index += 1

    return stones


def generate_dungeon_walls(dungeon_map, tile_size=1.0, wall_height=1.0, wall_depth=0.2, num_points=30):
    """Generate wall geometry for an entire dungeon map.

    Args:
        dungeon_map: 2D list where 1 = wall cell, 0 = floor/empty cell
        tile_size: size of each grid square
        wall_height: height of walls
        wall_depth: thickness of each wall segment
        num_points: Voronoi points per wall segment

    Returns:
        dict with 'walls' (list of wall segment instances) and 'metadata'
    """
    rows = len(dungeon_map)
    cols = len(dungeon_map[0]) if rows > 0 else 0

    # Pre-generate a few unique wall tile variants for visual variety
    num_variants = 6

    # Voronoi variants
    voronoi_variants = []
    for i in range(num_variants):
        stones = generate_dungeon_wall_tile(tile_size, wall_height, wall_depth, num_points, seed=i * 42)
        voronoi_variants.append(stones)

    # Row-based variants
    rowbased_variants = []
    for i in range(num_variants):
        stones = generate_dungeon_wall_tile_rowbased(tile_size, wall_height, wall_depth, seed=i * 42 + 7)
        rowbased_variants.append(stones)

    wall_segments = []
    corner_pillars = []

    for row in range(rows):
        for col in range(cols):
            if dungeon_map[row][col] == 0:
                # This is a floor cell - check if we need walls on its edges
                # North wall (between this cell and row-1)
                if row == 0 or dungeon_map[row - 1][col] == 1:
                    wall_segments.append({
                        "grid_pos": [col, row],
                        "face": "north",
                        "world_pos": [col * tile_size + tile_size / 2, 0, row * tile_size],
                        "rotation_y": 0,
                        "variant": random.randint(0, num_variants - 1)
                    })
                # South wall
                if row == rows - 1 or dungeon_map[row + 1][col] == 1:
                    wall_segments.append({
                        "grid_pos": [col, row],
                        "face": "south",
                        "world_pos": [col * tile_size + tile_size / 2, 0, (row + 1) * tile_size],
                        "rotation_y": math.pi,
                        "variant": random.randint(0, num_variants - 1)
                    })
                # West wall
                if col == 0 or dungeon_map[row][col - 1] == 1:
                    wall_segments.append({
                        "grid_pos": [col, row],
                        "face": "west",
                        "world_pos": [col * tile_size, 0, row * tile_size + tile_size / 2],
                        "rotation_y": math.pi / 2,
                        "variant": random.randint(0, num_variants - 1)
                    })
                # East wall
                if col == cols - 1 or dungeon_map[row][col + 1] == 1:
                    wall_segments.append({
                        "grid_pos": [col, row],
                        "face": "east",
                        "world_pos": [col * tile_size + tile_size, 0, row * tile_size + tile_size / 2],
                        "rotation_y": -math.pi / 2,
                        "variant": random.randint(0, num_variants - 1)
                    })

    # Generate corner pillars at grid vertices where walls meet
    # Check every grid vertex (intersection point)
    for row in range(rows + 1):
        for col in range(cols + 1):
            # A corner pillar is needed if walls from adjacent cells converge here
            # Check the 4 cells sharing this vertex
            def is_wall(r, c):
                if r < 0 or r >= rows or c < 0 or c >= cols:
                    return True  # out of bounds = wall
                return dungeon_map[r][c] == 1

            def is_floor(r, c):
                if r < 0 or r >= rows or c < 0 or c >= cols:
                    return False
                return dungeon_map[r][c] == 0

            # The 4 cells around this vertex are (row-1,col-1), (row-1,col), (row,col-1), (row,col)
            tl = is_wall(row - 1, col - 1)
            tr = is_wall(row - 1, col)
            bl = is_wall(row, col - 1)
            br = is_wall(row, col)

            # Need a pillar if at least one adjacent cell is floor AND walls meet at this corner
            has_floor = is_floor(row - 1, col - 1) or is_floor(row - 1, col) or is_floor(row, col - 1) or is_floor(row, col)
            has_wall = tl or tr or bl or br

            # Place pillar only at corners where at least 2 wall cells meet a floor cell
            wall_count = sum([tl, tr, bl, br])
            if has_floor and wall_count >= 1:
                corner_pillars.append({
                    "world_pos": [col * tile_size, 0, row * tile_size],
                })

    return {
        "metadata": {
            "tile_size": tile_size,
            "wall_height": wall_height,
            "wall_depth": wall_depth,
            "grid_rows": rows,
            "grid_cols": cols,
            "dungeon_map": dungeon_map
        },
        "tile_variants_voronoi": [
            [{"position": s["position"], "vertices": s["vertices"], "faces": s["faces"], "color": s["color"]}
             for s in variant]
            for variant in voronoi_variants
        ],
        "tile_variants_rowbased": [
            [{"position": s["position"], "vertices": s["vertices"], "faces": s.get("faces", []), "color": s["color"]}
             for s in variant]
            for variant in rowbased_variants
        ],
        "wall_segments": wall_segments,
        "corner_pillars": corner_pillars
    }


# === Method 1: Row-based procedural wall ===
wall_data = generate_wall(wall_width=10.0, wall_height=5.0, avg_stone_w=1.2, avg_stone_h=0.6)

with open('wall_data.json', 'w') as f:
    json.dump(wall_data, f, indent=4)

print(f"Generated row-based wall with {len(wall_data)} stones saved to wall_data.json")

# === Method 2: Voronoi/Delaunay shattered wall ===
wall_data_voronoi = generate_wall_voronoi(
    wall_width=10.0, wall_height=5.0, wall_depth=0.6, num_points=200
)

with open('wall_data_voronoi.json', 'w') as f:
    json.dump(wall_data_voronoi, f, indent=4)

print(f"Generated Voronoi wall with {len(wall_data_voronoi)} stones saved to wall_data_voronoi.json")

# === Method 3: Dungeon crawler walls (square grid) ===
# Example dungeon map: 1 = solid wall, 0 = walkable floor
dungeon_map = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 1, 1, 0, 1, 1, 0, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
]

dungeon_data = generate_dungeon_walls(
    dungeon_map, tile_size=2.0, wall_height=2.5, wall_depth=0.3, num_points=25
)

with open('dungeon_walls.json', 'w') as f:
    json.dump(dungeon_data, f, indent=4)

print(f"Generated dungeon with {len(dungeon_data['wall_segments'])} wall segments saved to dungeon_walls.json")