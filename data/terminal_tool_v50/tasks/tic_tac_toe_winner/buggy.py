def tic_tac_toe_winner(board):
    """Return "X", "O", "DRAW" or None for a 3x3 tic-tac-toe board."""
    for row in board:
        if row[0] != "" and row.count(row[0]) == 3:
            return row[0]
    return None
