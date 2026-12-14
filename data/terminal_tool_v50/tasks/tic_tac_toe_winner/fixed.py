def tic_tac_toe_winner(board):
    """Return "X", "O", "DRAW" or None for a 3x3 tic-tac-toe board."""
    lines = []
    lines.extend(board)
    for column in range(3):
        lines.append([board[row][column] for row in range(3)])
    lines.append([board[index][index] for index in range(3)])
    lines.append([board[index][2 - index] for index in range(3)])
    for line in lines:
        if line[0] != "" and line.count(line[0]) == 3:
            return line[0]
    if all(cell != "" for row in board for cell in row):
        return "DRAW"
    return None
