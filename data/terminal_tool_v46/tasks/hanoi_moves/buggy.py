def hanoi_moves(disks):
    """Return the moves that solve the Towers of Hanoi with the given disks."""
    return [(disk, "A", "C") for disk in range(1, disks + 1)]
