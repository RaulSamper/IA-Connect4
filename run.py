from engine.game_state import ConnectFourState
from engine.alphabeta import MinimaxSearch


def print_board(state):
    symbols = {
        ConnectFourState.EMPTY: ".",
        ConnectFourState.HUMAN: "X",
        ConnectFourState.AI: "O",
    }
    print("\n  0 1 2 3 4 5 6")
    for row in state.board:
        print("  " + " ".join(symbols[cell] for cell in row))
    print()


def main():
    state = ConnectFourState()
    solver = MinimaxSearch(max_depth=4)
    print("Connect 4 - Minimax Prototype (enter 'q' to exit)")

    while not state.is_terminal():
        print_board(state)
        if state.turn == ConnectFourState.HUMAN:
            raw = input("Your move (0-6): ").strip()
            if raw.lower() == "q":
                break
            if not raw.isdigit() or not state.apply_move(int(raw)):
                print("Invalid column, try again.")
                continue
        else:
            col, stats = solver.find_best_move(state)
            state.apply_move(col)
            print(
                f"AI plays col {col} | Depth: {stats['depth']} | "
                f"Nodes: {stats['nodes_visited']} | Time: {stats['elapsed_ms']:.2f} ms"
            )

    print_board(state)
    winner = state.check_winner()
    if winner == ConnectFourState.HUMAN:
        print("Human wins!")
    elif winner == ConnectFourState.AI:
        print("AI wins!")
    elif state.is_draw():
        print("Draw!")


if __name__ == "__main__":
    main()