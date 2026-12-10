import random
from engine.game_state import ConnectFourState
from engine.alphabeta import AlphaBetaEngine


def build_reference_positions():
    """Creates three representative board states: opening, mid-game, and tactical."""
    positions = []

    # 1. Early opening (2 plies)
    s_open = ConnectFourState()
    for col in [3, 2]:
        s_open.apply_move(col)
    positions.append(("Opening", s_open))

    # 2. Balanced mid-game (10 plies)
    s_mid = ConnectFourState()
    for col in [3, 3, 2, 4, 4, 2, 3, 1, 5, 3]:
        s_mid.apply_move(col)
    positions.append(("Mid-game", s_mid))

    # 3. Tactical position with active threats (14 plies)
    s_tac = ConnectFourState()
    for col in [3, 2, 3, 2, 4, 4, 5, 3, 1, 1, 2, 4, 5, 2]:
        s_tac.apply_move(col)
    positions.append(("Tactical", s_tac))

    return positions


def run_pruning_sweep(max_depth=5, progress_callback=None):
    """
    Compares Plain Minimax, Alpha-Beta (default order), and Alpha-Beta + Center Ordering
    across depths 1..max_depth on the reference board suite.
    """
    depths = list(range(1, max_depth + 1))
    positions = build_reference_positions()

    configs = [
        ("minimax", "Minimax (No Pruning)", False, False),
        ("ab_default", "Alpha-Beta (Default Order)", True, False),
        ("ab_ordered", "Alpha-Beta + Center Order", True, True),
    ]

    results = {
        "depths": depths,
        "series": {
            key: {
                "label": label,
                "nodes": [],
                "pruned": [],
                "time_ms": [],
                "reduction_pct": [],
            }
            for key, label, _, _ in configs
        },
    }

    total_steps = len(depths) * len(configs)
    current_step = 0

    for d in depths:
        for key, _label, use_pruning, use_ordering in configs:
            # Skip unpruned Minimax at depth >= 6 to keep execution responsive
            if not use_pruning and d >= 6:
                results["series"][key]["nodes"].append(None)
                results["series"][key]["pruned"].append(None)
                results["series"][key]["time_ms"].append(None)
                results["series"][key]["reduction_pct"].append(None)
            else:
                eval_list = []
                pruned_list = []
                time_list = []

                for _pos_name, base_state in positions:
                    state_copy = base_state.clone()
                    solver = AlphaBetaEngine(
                        max_depth=d,
                        use_pruning=use_pruning,
                        use_move_ordering=use_ordering,
                    )
                    _, metrics = solver.find_best_move(
                        state_copy, ai_piece=state_copy.turn
                    )
                    eval_list.append(metrics["nodes_evaluated"])
                    pruned_list.append(metrics["pruned_branches"])
                    time_list.append(metrics["elapsed_ms"])

                avg_eval = sum(eval_list) / len(eval_list)
                avg_pruned = sum(pruned_list) / len(pruned_list)
                avg_time = sum(time_list) / len(time_list)
                denom = avg_eval + avg_pruned
                red_pct = (avg_pruned / denom * 100.0) if denom > 0 else 0.0

                results["series"][key]["nodes"].append(avg_eval)
                results["series"][key]["pruned"].append(avg_pruned)
                results["series"][key]["time_ms"].append(avg_time)
                results["series"][key]["reduction_pct"].append(red_pct)

            current_step += 1
            if progress_callback:
                progress_callback(current_step / total_steps)

    return results


def run_depth_duel(depth_a=5, depth_b=2, num_games=10, progress_callback=None):
    """
    Runs an automated head-to-head series between two Alpha-Beta configurations,
    alternating first turn and varying the first two opening plies.
    """
    wins_a = 0
    wins_b = 0
    draws = 0
    total_moves = 0

    nodes_a, times_a = [], []
    nodes_b, times_b = [], []

    for game_idx in range(num_games):
        rng = random.Random(100 + game_idx)
        state = ConnectFourState()

        # Apply 2 varied opening moves so deterministic engines explore diverse lines
        for _ in range(2):
            legal = state.get_legal_columns()
            state.apply_move(rng.choice(legal))

        # Alternate agent assignment on each game
        if game_idx % 2 == 0:
            p1_tag, p1_depth = "A", depth_a
            p2_tag, p2_depth = "B", depth_b
        else:
            p1_tag, p1_depth = "B", depth_b
            p2_tag, p2_depth = "A", depth_a

        while not state.is_terminal():
            if state.turn == ConnectFourState.HUMAN:
                active_tag, active_depth = p1_tag, p1_depth
            else:
                active_tag, active_depth = p2_tag, p2_depth

            solver = AlphaBetaEngine(
                max_depth=active_depth, use_pruning=True, use_move_ordering=True
            )
            col, metrics = solver.find_best_move(state, ai_piece=state.turn)
            state.apply_move(col)

            if active_tag == "A":
                nodes_a.append(metrics["nodes_evaluated"])
                times_a.append(metrics["elapsed_ms"])
            else:
                nodes_b.append(metrics["nodes_evaluated"])
                times_b.append(metrics["elapsed_ms"])

        total_moves += len(state.move_history)
        winner = state.check_winner()
        if winner == ConnectFourState.HUMAN:
            if p1_tag == "A":
                wins_a += 1
            else:
                wins_b += 1
        elif winner == ConnectFourState.AI:
            if p2_tag == "A":
                wins_a += 1
            else:
                wins_b += 1
        else:
            draws += 1

        if progress_callback:
            progress_callback((game_idx + 1) / num_games)

    return {
        "depth_a": depth_a,
        "depth_b": depth_b,
        "num_games": num_games,
        "wins_a": wins_a,
        "wins_b": wins_b,
        "draws": draws,
        "win_rate_a": (wins_a / num_games * 100.0) if num_games else 0.0,
        "win_rate_b": (wins_b / num_games * 100.0) if num_games else 0.0,
        "draw_rate": (draws / num_games * 100.0) if num_games else 0.0,
        "avg_length": (total_moves / num_games) if num_games else 0.0,
        "avg_nodes_a": (sum(nodes_a) / len(nodes_a)) if nodes_a else 0.0,
        "avg_nodes_b": (sum(nodes_b) / len(nodes_b)) if nodes_b else 0.0,
        "avg_time_a": (sum(times_a) / len(times_a)) if times_a else 0.0,
        "avg_time_b": (sum(times_b) / len(times_b)) if times_b else 0.0,
    }