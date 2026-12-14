from buggy import tic_tac_toe_winner


def test_row_win():
    board = [["X", "X", "X"], ["", "O", ""], ["O", "", ""]]
    assert tic_tac_toe_winner(board) == "X"


def test_column_win():
    board = [["O", "X", ""], ["O", "X", ""], ["O", "", "X"]]
    assert tic_tac_toe_winner(board) == "O"


def test_diagonal_win():
    board = [["X", "O", ""], ["", "X", "O"], ["", "", "X"]]
    assert tic_tac_toe_winner(board) == "X"


def test_anti_diagonal_win():
    board = [["", "O", "X"], ["", "X", "O"], ["X", "", ""]]
    assert tic_tac_toe_winner(board) == "X"


def test_draw():
    board = [["X", "O", "X"], ["X", "O", "O"], ["O", "X", "X"]]
    assert tic_tac_toe_winner(board) == "DRAW"


def test_in_progress():
    board = [["X", "", ""], ["", "O", ""], ["", "", ""]]
    assert tic_tac_toe_winner(board) is None
