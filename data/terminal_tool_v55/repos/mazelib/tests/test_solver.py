from mazelib.maze import Maze
from mazelib.solver import dead_end_count, open_neighbors


def test_single_exit_cells_on_border_rows():
    maze = Maze([
        "###.#",
        "#...#",
        "#.#.#",
        "#...#",
        "###.#",
    ])
    assert dead_end_count(maze) == 2


def test_narrow_corridor_ends():
    maze = Maze([
        "##.##",
        "##.##",
        "#####",
    ])
    assert dead_end_count(maze) == 2


def test_interior_open_cell_neighbour_count():
    maze = Maze(["###", "#.#", "###"])
    assert open_neighbors(maze, 1, 1) == 0
