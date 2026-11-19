import time
from engine.game_state import ConnectFourState


class AlphaBetaEngine:
    CENTER_PRIORITY = [3, 2, 4, 1, 5, 0, 6]

    def __init__(self, max_depth=4, use_pruning=True, use_move_ordering=True):
        self.max_depth = max_depth
        self.use_pruning = use_pruning
        self.use_move_ordering = use_move_ordering
        self.nodes_evaluated = 0
        self.pruned_branches = 0

    def _ordered_moves(self, state):
        legal = state.get_legal_columns()
        if not self.use_move_ordering:
            return legal
        return [col for col in self.CENTER_PRIORITY if col in legal]

    def find_best_move(self, state, ai_piece=ConnectFourState.AI):
        self.nodes_evaluated = 0
        self.pruned_branches = 0
        start_time = time.perf_counter()

        human_piece = (
            ConnectFourState.HUMAN
            if ai_piece == ConnectFourState.AI
            else ConnectFourState.AI
        )

        alpha = -float("inf")
        beta = float("inf")
        best_score = -float("inf")
        best_col = None
        column_scores = {}

        for col in self._ordered_moves(state):
            state.apply_move(col)
            score = self._alphabeta(
                state,
                self.max_depth - 1,
                alpha,
                beta,
                maximizing=False,
                ai_piece=ai_piece,
                human_piece=human_piece,
            )
            state.undo_move()

            column_scores[col] = score
            if score > best_score:
                best_score = score
                best_col = col
            if score > alpha:
                alpha = score

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        metrics = {
            "depth": self.max_depth,
            "use_pruning": self.use_pruning,
            "nodes_evaluated": self.nodes_evaluated,
            "pruned_branches": self.pruned_branches,
            "elapsed_ms": elapsed_ms,
            "best_score": best_score,
            "column_scores": column_scores,
        }
        return best_col, metrics

    def _alphabeta(self, state, depth, alpha, beta, maximizing, ai_piece, human_piece):
        self.nodes_evaluated += 1

        winner = state.check_winner()
        if winner == ai_piece:
            return 100000 + depth
        if winner == human_piece:
            return -100000 - depth
        if state.is_draw():
            return 0
        if depth == 0:
            return state.evaluate_position(ai_piece, human_piece)

        legal_cols = self._ordered_moves(state)

        if maximizing:
            value = -float("inf")
            for idx, col in enumerate(legal_cols):
                state.apply_move(col)
                score = self._alphabeta(
                    state, depth - 1, alpha, beta, False, ai_piece, human_piece
                )
                state.undo_move()

                if score > value:
                    value = score
                if value > alpha:
                    alpha = value
                if self.use_pruning and alpha >= beta:
                    self.pruned_branches += len(legal_cols) - idx - 1
                    break
            return value
        else:
            value = float("inf")
            for idx, col in enumerate(legal_cols):
                state.apply_move(col)
                score = self._alphabeta(
                    state, depth - 1, alpha, beta, True, ai_piece, human_piece
                )
                state.undo_move()

                if score < value:
                    value = score
                if value < beta:
                    beta = value
                if self.use_pruning and alpha >= beta:
                    self.pruned_branches += len(legal_cols) - idx - 1
                    break
            return value