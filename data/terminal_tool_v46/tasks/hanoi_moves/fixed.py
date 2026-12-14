def hanoi_moves(disks):
    """Return the moves that solve the Towers of Hanoi with the given disks."""
    moves = []

    def solve(count, source, target, spare):
        if count == 0:
            return
        solve(count - 1, source, spare, target)
        moves.append((count, source, target))
        solve(count - 1, spare, target, source)

    solve(disks, "A", "C", "B")
    return moves
