# Connect 4 — Minimax & Alpha-Beta Pruning Studio

An interactive desktop application and automated experimentation suite for **Connect 4** built in Python, implementing **depth-limited Minimax search with Alpha-Beta pruning**, **center-first move ordering**, and a **sliding-window heuristic evaluation function**.

---

## Key Features

* **Adversarial Search Engine (`engine/alphabeta.py`):**
  * Exact Minimax with $\alpha$-$\beta$ cutoffs and depth-weighted terminal utilities ($\pm 100{,}000 \pm d$) to prioritize faster wins and delay forced losses.
  * Configurable **static center-first move ordering** (`[3, 2, 4, 1, 5, 0, 6]`) to maximize early pruning efficiency.
  * Real-time runtime toggles to compare **Plain Minimax**, **Alpha-Beta Pruning**, and **Alpha-Beta + Move Ordering** mid-match.
* **Fast Make/Unmake State Representation (`engine/game_state.py`):**
  * $O(1)$ amortized `apply_move()` and `undo_move()` transitions backed by a lightweight move stack.
  * Sliding-window heuristic evaluating all 69 four-cell alignments (horizontal, vertical, and both diagonals) plus central column control.
* **Multithreaded CustomTkinter GUI (`interface/main_window.py`):**
  * Responsive board canvas with column hover preview, winning-line highlight, per-column root utility cards, and live turn telemetry (nodes evaluated, branches pruned, pruning reduction %, and search latency).
  * Background worker threads (`threading.Thread`) keeping the interface responsive at search depths of 6–7 plies.
* **Automated Benchmark & Matplotlib Lab (`engine/benchmarks.py`):**
  * **Pruning & Move Ordering Sweep:** Benchmarks depths `1..6` across representative opening, mid-game, and tactical board states.
  * **Depth vs. Depth Matchup:** Runs alternating-color head-to-head tournaments between two depth configurations with varied opening plies.
  * One-click high-DPI (`180 DPI`) chart export to `exports/`.

---

## Project Structure

```text
IA-Connect4/
├── engine/
│   ├── __init__.py
│   ├── game_state.py      # 6x7 board state, make/unmake stack, win detection & window heuristic
│   ├── alphabeta.py       # AlphaBetaEngine with pruning, move ordering & telemetry metrics
│   └── benchmarks.py      # Multi-depth complexity sweeps & automated depth-vs-depth duels
├── interface/
│   ├── __init__.py
│   └── main_window.py     # CustomTkinter desktop UI, worker threads & embedded Matplotlib plots
├── exports/               # Saved high-resolution PNG benchmark charts (git-ignored)
├── run.py                 # Application entry point
├── requirements.txt       # Python dependencies
└── README.md