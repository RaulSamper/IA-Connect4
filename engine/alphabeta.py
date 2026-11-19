import time
from engine.game_state import ConnectFourState


class MinimaxSearch:
    def __init__(self, max_depth=4):
        self.max_depth = max_depth
        self.nodes_visited = 0

    def find_best_move(self, state):
        self.nodes_visited = 0
        start_time = time.perf_counter()

        best_score = -float("inf")
        best_col = None
        column_scores = {}

        for col in state.get_legal_columns():
            state.apply_move(col)
            score = self._minimax(state, self.max_depth - 1, maximizing=False)
            state.undo_move()

            column_scores[col] = score
            if score > best_score:
                best_score = score
                best_col = col

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        metrics = {
            "depth": self.max_depth,
            "nodes_visited": self.nodes_visited,
            "elapsed_ms": elapsed_ms,
            "best_score": best_score,
            "column_scores": column_scores,
        }
        return best_col, metrics

    def _minimax(self, state, depth, maximizing):
        self.nodes_visited += 1

        winner = state.check_winner()
        if winner == ConnectFourState.AI:
            return 100000 + depth
        if winner == ConnectFourState.HUMAN:
            return -100000 - depth
        if state.is_draw():
            return 0
        if depth == 0:
            return self._basic_evaluate(state)

        if maximizing:
            max_eval = -float("inf")
            for col in state.get_legal_columns():
                state.apply_move(col)
                eval_score = self._minimax(state, depth - 1, maximizing=False)
                state.undo_move()
                if eval_score > max_eval:
                    max_eval = eval_score
            return max_eval
        else:
            min_eval = float("inf")
            for col in state.get_legal_columns():
                state.apply_move(col)
                eval_score = self._minimax(state, depth - 1, maximizing=True)
                state.undo_move()
                if eval_score < min_eval:
                    min_eval = eval_score
            return min_eval

    def _basic_evaluate(self, state):
        # Simple center-column heuristic for the initial prototype
        score = 0
        center_col = state.COLS // 2
        for row in range(state.ROWS):
            if state.board[row][center_col] == ConnectFourState.AI:
                score += 4
            elif state.board[row][center_col] == ConnectFourState.HUMAN:
                score -= 4
        return score