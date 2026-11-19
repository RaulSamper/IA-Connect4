class ConnectFourState:
    ROWS = 6
    COLS = 7
    EMPTY = 0
    HUMAN = 1
    AI = 2

    def __init__(self):
        self.board = [[self.EMPTY for _ in range(self.COLS)] for _ in range(self.ROWS)]
        self.turn = self.HUMAN
        self.move_history = []
        self.winning_line = []

    def get_legal_columns(self):
        return [col for col in range(self.COLS) if self.board[0][col] == self.EMPTY]

    def apply_move(self, col):
        if col < 0 or col >= self.COLS or self.board[0][col] != self.EMPTY:
            return False

        for row in range(self.ROWS - 1, -1, -1):
            if self.board[row][col] == self.EMPTY:
                player = self.turn
                self.board[row][col] = player
                self.move_history.append((row, col, player))
                self.turn = self.AI if player == self.HUMAN else self.HUMAN
                return True
        return False

    def undo_move(self):
        if not self.move_history:
            return False
        row, col, player = self.move_history.pop()
        self.board[row][col] = self.EMPTY
        self.turn = player
        self.winning_line = []
        return True

    def check_winner(self):
        self.winning_line = []
        if not self.move_history:
            return None

        last_row, last_col, player = self.move_history[-1]
        directions = [(0, 1), (1, 0), (1, 1), (1, -1)]

        for dr, dc in directions:
            line = [(last_row, last_col)]

            r, c = last_row + dr, last_col + dc
            while 0 <= r < self.ROWS and 0 <= c < self.COLS and self.board[r][c] == player:
                line.append((r, c))
                r += dr
                c += dc

            r, c = last_row - dr, last_col - dc
            while 0 <= r < self.ROWS and 0 <= c < self.COLS and self.board[r][c] == player:
                line.append((r, c))
                r -= dr
                c -= dc

            if len(line) >= 4:
                self.winning_line = line
                return player

        return None

    def is_draw(self):
        return len(self.move_history) == self.ROWS * self.COLS and self.check_winner() is None

    def is_terminal(self):
        return self.check_winner() is not None or len(self.move_history) == self.ROWS * self.COLS

    def clone(self):
        copy_state = ConnectFourState()
        copy_state.board = [row[:] for row in self.board]
        copy_state.turn = self.turn
        copy_state.move_history = self.move_history[:]
        copy_state.winning_line = self.winning_line[:]
        return copy_state
    def evaluate_position(self, ai_piece, human_piece):
        score = 0

        # Prioritize center column control
        center_col = self.COLS // 2
        center_count = sum(
            1 for r in range(self.ROWS) if self.board[r][center_col] == ai_piece
        )
        score += center_count * 3

        # Horizontal windows
        for r in range(self.ROWS):
            for c in range(self.COLS - 3):
                window = [self.board[r][c + i] for i in range(4)]
                score += self._score_window(window, ai_piece, human_piece)

        # Vertical windows
        for c in range(self.COLS):
            for r in range(self.ROWS - 3):
                window = [self.board[r + i][c] for i in range(4)]
                score += self._score_window(window, ai_piece, human_piece)

        # Positive diagonal windows
        for r in range(self.ROWS - 3):
            for c in range(self.COLS - 3):
                window = [self.board[r + i][c + i] for i in range(4)]
                score += self._score_window(window, ai_piece, human_piece)

        # Negative diagonal windows
        for r in range(3, self.ROWS):
            for c in range(self.COLS - 3):
                window = [self.board[r - i][c + i] for i in range(4)]
                score += self._score_window(window, ai_piece, human_piece)

        return score

    def _score_window(self, window, ai_piece, human_piece):
        ai_count = window.count(ai_piece)
        human_count = window.count(human_piece)
        empty_count = window.count(self.EMPTY)

        if ai_count == 4:
            return 10000
        if ai_count == 3 and empty_count == 1:
            return 6
        if ai_count == 2 and empty_count == 2:
            return 2

        if human_count == 3 and empty_count == 1:
            return -8
        if human_count == 2 and empty_count == 2:
            return -2

        return 0