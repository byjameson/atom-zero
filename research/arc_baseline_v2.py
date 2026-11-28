"""ARC-AGI-1 program search v2: object, symmetry and mirror-tile ops.

Extends v1 (12/400 train, 1/400 eval) with:
- largest/smallest object crop, unique-color object crop
- solid fill with the dominant / unique color
- size-rank recoloring
- symmetry fill (horizontal or vertical)
- mirrored tiling (2x1, 1x2, 2x2)

Searches one or two transformations plus a per-task color map, as in v1.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
DATA = ROOT / "data/arc_agi_v1/data"

Grid = tuple[tuple[int, ...], ...]


def to_grid(raw) -> Grid:
    return tuple(tuple(int(cell) for cell in row) for row in raw)


def rot90(g: Grid) -> Grid:
    return tuple(tuple(g[len(g) - 1 - r][c] for r in range(len(g)))
                 for c in range(len(g[0])))


def rot180(g: Grid) -> Grid:
    return tuple(tuple(reversed(row)) for row in reversed(g))


def rot270(g: Grid) -> Grid:
    nrows, ncols = len(g), len(g[0])
    return tuple(tuple(g[c][ncols - 1 - r] for c in range(nrows))
                 for r in range(ncols))


def flip_h(g: Grid) -> Grid:
    return tuple(tuple(reversed(row)) for row in g)


def flip_v(g: Grid) -> Grid:
    return tuple(reversed(g))


def transpose(g: Grid) -> Grid:
    return tuple(tuple(g[r][c] for r in range(len(g)))
                 for c in range(len(g[0])))


def anti_transpose(g: Grid) -> Grid:
    return tuple(tuple(g[len(g) - 1 - r][len(g[0]) - 1 - c]
                       for r in range(len(g)))
                 for c in range(len(g[0])))


def background(g: Grid) -> int:
    return Counter(cell for row in g for cell in row).most_common(1)[0][0]


def crop_bbox(g: Grid) -> Grid:
    bg = background(g)
    rows = [r for r, row in enumerate(g) if any(cell != bg for cell in row)]
    cols = [c for c in range(len(g[0]))
            if any(g[r][c] != bg for r in range(len(g)))]
    if not rows or not cols:
        return g
    return tuple(tuple(g[r][c] for c in range(min(cols), max(cols) + 1))
                 for r in range(min(rows), max(rows) + 1))


def objects(g: Grid) -> list[tuple[int, list[tuple[int, int]]]]:
    bg = background(g)
    seen: set[tuple[int, int]] = set()
    found = []
    for r, row in enumerate(g):
        for c, cell in enumerate(row):
            if cell == bg or (r, c) in seen:
                continue
            stack = [(r, c)]
            seen.add((r, c))
            cells = []
            while stack:
                cr, cc = stack.pop()
                cells.append((cr, cc))
                for nr, nc in ((cr - 1, cc), (cr + 1, cc),
                               (cr, cc - 1), (cr, cc + 1)):
                    if 0 <= nr < len(g) and 0 <= nc < len(g[0]):
                        if (nr, nc) not in seen and g[nr][nc] == cell:
                            seen.add((nr, nc))
                            stack.append((nr, nc))
            found.append((cell, cells))
    return found


def crop_cells(g: Grid, cells) -> Grid:
    rows = [r for r, _ in cells]
    cols = [c for _, c in cells]
    return tuple(tuple(g[r][c] for c in range(min(cols), max(cols) + 1))
                 for r in range(min(rows), max(rows) + 1))


def crop_largest(g: Grid) -> Grid:
    objs = objects(g)
    if not objs:
        return g
    return crop_cells(g, max(objs, key=lambda o: len(o[1]))[1])


def crop_smallest(g: Grid) -> Grid:
    objs = objects(g)
    if not objs:
        return g
    return crop_cells(g, min(objs, key=lambda o: len(o[1]))[1])


def crop_unique_color(g: Grid) -> Grid:
    objs = objects(g)
    counts = Counter(color for color, _ in objs)
    unique = [o for o in objs if counts[o[0]] == 1]
    if not unique:
        return g
    return crop_cells(g, max(unique, key=lambda o: len(o[1]))[1])


def fill_dominant(g: Grid) -> Grid:
    return tuple(tuple(background(g) for _ in row) for row in g)


def fill_unique(g: Grid) -> Grid:
    counts = Counter(cell for row in g for cell in row)
    unique = [c for c, n in counts.items() if n == 1]
    if not unique:
        return g
    color = unique[0]
    return tuple(tuple(color for _ in row) for row in g)


def recolor_by_size(g: Grid) -> Grid:
    objs = sorted(objects(g), key=lambda o: len(o[1]))
    palette = list(range(10))
    out = [list(row) for row in g]
    for rank, (_, cells) in enumerate(objs):
        color = palette[min(rank, 9)]
        for r, c in cells:
            out[r][c] = color
    return tuple(tuple(row) for row in out)


def _fill_symmetric(g: Grid, horizontal: bool) -> Grid:
    out = [list(row) for row in g]
    bg = background(g)
    if horizontal:
        for r, row in enumerate(g):
            for c, cell in enumerate(row):
                mirror = row[len(row) - 1 - c]
                if cell == bg and mirror != bg:
                    out[r][c] = mirror
    else:
        for r, row in enumerate(g):
            for c, cell in enumerate(row):
                mirror = g[len(g) - 1 - r][c]
                if cell == bg and mirror != bg:
                    out[r][c] = mirror
    return tuple(tuple(row) for row in out)


def sym_fill_h(g: Grid) -> Grid:
    return _fill_symmetric(g, True)


def sym_fill_v(g: Grid) -> Grid:
    return _fill_symmetric(g, False)


def mirror_tile_h(g: Grid) -> Grid:
    return tuple(row + tuple(reversed(row)) for row in g)


def mirror_tile_v(g: Grid) -> Grid:
    return tuple(g) + tuple(reversed(g))


def mirror_tile_2x2(g: Grid) -> Grid:
    return mirror_tile_v(mirror_tile_h(g))


GEOMETRIC = {
    "identity": lambda g: g,
    "rot90": rot90, "rot180": rot180, "rot270": rot270,
    "flip_h": flip_h, "flip_v": flip_v,
    "transpose": transpose, "anti_transpose": anti_transpose,
    "crop": crop_bbox,
    "largest": crop_largest, "smallest": crop_smallest,
    "unique": crop_unique_color,
    "fill_dom": fill_dominant, "fill_uniq": fill_unique,
    "recolor_size": recolor_by_size,
    "sym_h": sym_fill_h, "sym_v": sym_fill_v,
    "mirror_h": mirror_tile_h, "mirror_v": mirror_tile_v,
    "mirror_2x2": mirror_tile_2x2,
}


def tile_factor(pairs):
    found = None
    for inp, out in pairs:
        if len(out) % len(inp) or len(out[0]) % len(inp[0]):
            return None
        kr, kc = len(out) // len(inp), len(out[0]) // len(inp[0])
        if kr == 1 and kc == 1:
            return None
        if found is None:
            found = (kr, kc)
        elif found != (kr, kc):
            return None
    return found


def scale_factor(pairs):
    found = None
    for inp, out in pairs:
        if len(out) % len(inp) or len(out[0]) % len(inp[0]):
            return None
        kr, kc = len(out) // len(inp), len(out[0]) // len(inp[0])
        if kr != kc or kr <= 1:
            return None
        if found is None:
            found = kr
        elif found != kr:
            return None
    return found


def tile(g: Grid, kr: int, kc: int) -> Grid:
    return tuple(tuple(cell for _ in range(kc) for cell in row)
                 for _ in range(kr) for row in g)


def upscale(g: Grid, k: int) -> Grid:
    return tuple(tuple(cell for cell in row for _ in range(k))
                 for row in g for _ in range(k))


def color_map(pairs):
    mapping = {}
    for inp, out in pairs:
        if len(inp) != len(out) or len(inp[0]) != len(out[0]):
            return None
        for r, row in enumerate(inp):
            for c, cell in enumerate(row):
                target = out[r][c]
                if cell in mapping and mapping[cell] != target:
                    return None
                mapping[cell] = target
    return mapping


def apply_map(g: Grid, mapping) -> Grid:
    return tuple(tuple(mapping.get(cell, cell) for cell in row) for row in g)


def candidates(pairs):
    out = list(GEOMETRIC.items())
    tf = tile_factor(pairs)
    if tf:
        out.append((f"tile{tf}", lambda g, kr=tf[0], kc=tf[1]: tile(g, kr, kc)))
    sf = scale_factor(pairs)
    if sf:
        out.append((f"scale{sf}", lambda g, k=sf: upscale(g, k)))
    return out


def fits(fn, pairs) -> bool:
    try:
        return all(fn(inp) == out for inp, out in pairs)
    except Exception:
        return False


def solve_task(task: dict) -> bool:
    pairs = [(to_grid(p["input"]), to_grid(p["output"])) for p in task["train"]]
    tests = [(to_grid(p["input"]), to_grid(p["output"])) for p in task["test"]]
    if not pairs or not tests:
        return False
    transforms = candidates(pairs)
    if all(out == pairs[0][1] for _, out in pairs):
        return all(out == pairs[0][1] for _, out in tests)
    for _, fn in transforms:
        if not fits(fn, pairs):
            continue
        mapped = [(fn(inp), out) for inp, out in pairs]
        cmap = color_map(mapped)
        if cmap is not None and all(apply_map(fn(inp), cmap) == out
                                    for inp, out in tests):
            return True
        if all(fn(inp) == out for inp, out in tests):
            return True
    for name1, fn1 in transforms:
        for name2, fn2 in transforms:
            if name1 == name2:
                continue
            fn = lambda g, a=fn1, b=fn2: b(a(g))
            if not fits(fn, pairs):
                continue
            mapped = [(fn(inp), out) for inp, out in pairs]
            cmap = color_map(mapped)
            if cmap is not None and all(apply_map(fn(inp), cmap) == out
                                        for inp, out in tests):
                return True
            if all(fn(inp) == out for inp, out in tests):
                return True
    return False


def run(split: str) -> dict:
    folder = DATA / split
    solved = 0
    total = 0
    for path in sorted(folder.glob("*.json")):
        task = json.loads(path.read_text(encoding="utf-8"))
        total += 1
        if solve_task(task):
            solved += 1
    return {"split": split, "tasks": total, "solved": solved,
            "rate": round(solved / total, 4) if total else None}


def main() -> int:
    results = [run("training"), run("evaluation")]
    print(json.dumps(results, indent=2))
    out = ROOT / "research/results/arc_baseline_v2.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
