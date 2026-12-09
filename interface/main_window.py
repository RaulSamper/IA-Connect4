import tkinter as tk
import customtkinter as ctk
from engine.game_state import ConnectFourState
from engine.alphabeta import AlphaBetaEngine


class ConnectFourAlphaBetaWindow(ctk.CTk):
    BG_MAIN = "#F3F5F8"
    BG_CARD = "#FFFFFF"
    BORDER_COLOR = "#D8DEE9"
    BOARD_FRAME = "#1E293B"
    SLOT_EMPTY = "#F8FAFC"
    HUMAN_COLOR = "#E11D48"   # Coral Red
    AI_COLOR = "#F59E0B"      # Amber Gold
    WIN_RING = "#10B981"      # Emerald Green
    TEXT_PRIMARY = "#0F172A"
    TEXT_MUTED = "#475569"

    CELL_SIZE = 74
    BOARD_PAD = 18

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("Light")
        ctk.set_default_color_theme("blue")

        self.title("Connect 4 — Minimax & Alpha-Beta Pruning Studio")
        self.geometry("1220x790")
        self.minsize(1100, 720)
        self.configure(fg_color=self.BG_MAIN)

        self.board_state = ConnectFourState()
        self.game_locked = False
        self.hover_col = None
        self.last_column_scores = {}
        self.last_chosen_col = None

        self._build_layout()
        self._draw_board()

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ==================== LEFT SIDEBAR ====================
        self.sidebar = ctk.CTkFrame(
            self,
            width=330,
            corner_radius=0,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        title_lbl = ctk.CTkLabel(
            self.sidebar,
            text="Connect 4 • Alpha-Beta",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        title_lbl.pack(anchor="w", padx=20, pady=(20, 2))

        sub_lbl = ctk.CTkLabel(
            self.sidebar,
            text="Adversarial Search Experimentation Tool",
            font=ctk.CTkFont(size=12),
            text_color=self.TEXT_MUTED,
        )
        sub_lbl.pack(anchor="w", padx=20, pady=(0, 14))

        # View Switcher (Interactive vs Benchmark)
        self.view_selector = ctk.CTkSegmentedButton(
            self.sidebar,
            values=["Interactive Match", "Depth Benchmark"],
            command=self._on_view_change,
            height=34,
        )
        self.view_selector.set("Interactive Match")
        self.view_selector.pack(fill="x", padx=20, pady=(0, 16))

        # Search Parameters Card
        params_card = ctk.CTkFrame(
            self.sidebar,
            fg_color=self.BG_MAIN,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        params_card.pack(fill="x", padx=20, pady=(0, 14))

        self.depth_var = tk.IntVar(value=5)
        self.depth_lbl = ctk.CTkLabel(
            params_card,
            text="Search Depth Limit: 5 plies",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        self.depth_lbl.pack(anchor="w", padx=14, pady=(12, 4))

        self.depth_slider = ctk.CTkSlider(
            params_card,
            from_=1,
            to=7,
            number_of_steps=6,
            variable=self.depth_var,
            command=self._on_depth_slider,
        )
        self.depth_slider.pack(fill="x", padx=14, pady=(0, 12))

        self.pruning_var = tk.BooleanVar(value=True)
        self.pruning_switch = ctk.CTkSwitch(
            params_card,
            text="Enable Alpha-Beta Pruning",
            variable=self.pruning_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        self.pruning_switch.pack(anchor="w", padx=14, pady=(2, 8))

        self.ordering_var = tk.BooleanVar(value=True)
        self.ordering_switch = ctk.CTkSwitch(
            params_card,
            text="Center-First Move Ordering",
            variable=self.ordering_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        self.ordering_switch.pack(anchor="w", padx=14, pady=(0, 12))

        starter_lbl = ctk.CTkLabel(
            params_card,
            text="First Player:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.TEXT_MUTED,
        )
        starter_lbl.pack(anchor="w", padx=14, pady=(0, 4))

        self.starter_menu = ctk.CTkOptionMenu(
            params_card,
            values=["Human Starts (Red)", "AI Starts (Amber)"],
            height=32,
        )
        self.starter_menu.set("Human Starts (Red)")
        self.starter_menu.pack(fill="x", padx=14, pady=(0, 12))

        self.new_game_btn = ctk.CTkButton(
            params_card,
            text="Start New Match",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            fg_color="#0F172A",
            hover_color="#334155",
            command=self.reset_match,
        )
        self.new_game_btn.pack(fill="x", padx=14, pady=(0, 14))

        # Live Telemetry Card
        telemetry_card = ctk.CTkFrame(
            self.sidebar,
            fg_color=self.BG_MAIN,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        telemetry_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tel_title = ctk.CTkLabel(
            telemetry_card,
            text="Last AI Turn Telemetry",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        tel_title.pack(anchor="w", padx=14, pady=(12, 8))

        self.telemetry_labels = {}
        metrics_fields = [
            ("selected_col", "Selected Column:"),
            ("depth", "Configured Depth:"),
            ("evaluated", "Nodes Evaluated:"),
            ("pruned", "Branches Pruned:"),
            ("efficiency", "Pruning Reduction:"),
            ("time_ms", "Search Time:"),
            ("best_score", "Root Best Value:"),
        ]

        for key, caption in metrics_fields:
            row_f = ctk.CTkFrame(telemetry_card, fg_color="transparent")
            row_f.pack(fill="x", padx=14, pady=3)

            c_lbl = ctk.CTkLabel(
                row_f,
                text=caption,
                font=ctk.CTkFont(size=12),
                text_color=self.TEXT_MUTED,
            )
            c_lbl.pack(side="left")

            v_lbl = ctk.CTkLabel(
                row_f,
                text="—",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=self.TEXT_PRIMARY,
            )
            v_lbl.pack(side="right")
            self.telemetry_labels[key] = v_lbl

        # ==================== MAIN RIGHT WORKSPACE ====================
        self.workspace = ctk.CTkFrame(self, fg_color=self.BG_MAIN, corner_radius=0)
        self.workspace.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.workspace.grid_rowconfigure(0, weight=1)
        self.workspace.grid_columnconfigure(0, weight=1)

        # View 1: Interactive Match
        self.match_view = ctk.CTkFrame(self.workspace, fg_color="transparent")
        self.match_view.grid(row=0, column=0, sticky="nsew")

        # Status Banner
        self.status_banner = ctk.CTkFrame(
            self.match_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
            height=48,
        )
        self.status_banner.pack(fill="x", pady=(0, 12))
        self.status_banner.pack_propagate(False)

        self.status_lbl = ctk.CTkLabel(
            self.status_banner,
            text="Your Turn (Coral Red) — Click any column from 0 to 6",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        self.status_lbl.pack(expand=True)

        # Board Container
        board_card = ctk.CTkFrame(
            self.match_view,
            fg_color=self.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        board_card.pack(pady=(0, 10))

        canvas_w = ConnectFourState.COLS * self.CELL_SIZE + 2 * self.BOARD_PAD
        canvas_h = ConnectFourState.ROWS * self.CELL_SIZE + 2 * self.BOARD_PAD + 26

        self.canvas = tk.Canvas(
            board_card,
            width=canvas_w,
            height=canvas_h,
            bg=self.BG_CARD,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack(padx=16, pady=12)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<Leave>", self._on_canvas_leave)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Column Heuristic Evaluation Strip
        eval_card = ctk.CTkFrame(
            self.match_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        eval_card.pack(fill="x", pady=(0, 10))

        eval_header = ctk.CTkLabel(
            eval_card,
            text="Minimax Column Evaluation Scores (Last AI Turn)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.TEXT_MUTED,
        )
        eval_header.pack(anchor="w", padx=14, pady=(8, 4))

        cols_grid = ctk.CTkFrame(eval_card, fg_color="transparent")
        cols_grid.pack(fill="x", padx=12, pady=(0, 10))

        self.col_score_boxes = []
        self.col_score_labels = []
        for c in range(ConnectFourState.COLS):
            cols_grid.grid_columnconfigure(c, weight=1)
            box = ctk.CTkFrame(
                cols_grid,
                fg_color=self.BG_MAIN,
                corner_radius=6,
                border_width=1,
                border_color=self.BORDER_COLOR,
            )
            box.grid(row=0, column=c, padx=4, sticky="ew")

            c_hdr = ctk.CTkLabel(
                box,
                text=f"Col {c}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=self.TEXT_MUTED,
            )
            c_hdr.pack(pady=(4, 0))

            s_lbl = ctk.CTkLabel(
                box,
                text="—",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=self.TEXT_PRIMARY,
            )
            s_lbl.pack(pady=(0, 5))
            self.col_score_boxes.append(box)
            self.col_score_labels.append(s_lbl)

        # Match Move Log
        log_card = ctk.CTkFrame(
            self.match_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        log_card.pack(fill="both", expand=True)

        self.log_box = ctk.CTkTextbox(
            log_card,
            height=90,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#F8FAFC",
            text_color=self.TEXT_PRIMARY,
            border_width=0,
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=8)
        self.log_box.configure(state="disabled")

        # View 2: Benchmark Placeholder (to be populated in Milestone 5)
        self.benchmark_view = ctk.CTkFrame(
            self.workspace,
            fg_color=self.BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        placeholder_lbl = ctk.CTkLabel(
            self.benchmark_view,
            text="Depth & Pruning Benchmark Lab\n(Automated depth sweep and Matplotlib charts will be integrated in the next step)",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.TEXT_MUTED,
        )
        placeholder_lbl.pack(expand=True)

    # ==================== UI CALLBACKS ====================
    def _on_view_change(self, selected):
        if selected == "Interactive Match":
            self.benchmark_view.grid_forget()
            self.match_view.grid(row=0, column=0, sticky="nsew")
        else:
            self.match_view.grid_forget()
            self.benchmark_view.grid(row=0, column=0, sticky="nsew")

    def _on_depth_slider(self, value):
        d = int(round(value))
        self.depth_lbl.configure(text=f"Search Depth Limit: {d} plies")

    def _append_log(self, line):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def reset_match(self):
        self.board_state = ConnectFourState()
        self.game_locked = False
        self.last_column_scores = {}
        self.last_chosen_col = None
        self._clear_log()

        for key, lbl in self.telemetry_labels.items():
            lbl.configure(text="—")
        for c in range(ConnectFourState.COLS):
            self.col_score_boxes[c].configure(
                fg_color=self.BG_MAIN, border_color=self.BORDER_COLOR
            )
            self.col_score_labels[c].configure(text="—", text_color=self.TEXT_PRIMARY)

        if self.starter_menu.get() == "AI Starts (Amber)":
            self.board_state.turn = ConnectFourState.AI
            self._draw_board()
            self.after(120, self._trigger_ai_turn)
        else:
            self.board_state.turn = ConnectFourState.HUMAN
            self.status_lbl.configure(
                text="Your Turn (Coral Red) — Click any column from 0 to 6",
                text_color=self.TEXT_PRIMARY,
            )
            self._draw_board()

    # ==================== BOARD DRAWING & INPUT ====================
    def _col_from_x(self, x):
        rel_x = x - self.BOARD_PAD
        if rel_x < 0 or rel_x >= ConnectFourState.COLS * self.CELL_SIZE:
            return None
        return int(rel_x // self.CELL_SIZE)

    def _on_canvas_motion(self, event):
        col = self._col_from_x(event.x)
        if col != self.hover_col:
            self.hover_col = col
            self._draw_board()

    def _on_canvas_leave(self, _event):
        if self.hover_col is not None:
            self.hover_col = None
            self._draw_board()

    def _on_canvas_click(self, event):
        if self.game_locked or self.board_state.turn != ConnectFourState.HUMAN:
            return
        if self.board_state.is_terminal():
            return

        col = self._col_from_x(event.x)
        if col is None or not self.board_state.apply_move(col):
            return

        move_num = len(self.board_state.move_history)
        row_placed = self.board_state.move_history[-1][0]
        self._append_log(f"[Move {move_num:02d}] Human -> Column {col} (Row {row_placed})")
        self._draw_board()

        if self._check_game_end():
            return

        self.game_locked = True
        self.status_lbl.configure(
            text="AI is evaluating game tree...", text_color="#B45309"
        )
        self.update_idletasks()
        self.after(60, self._trigger_ai_turn)

    def _trigger_ai_turn(self):
        depth = int(round(self.depth_var.get()))
        use_pruning = self.pruning_var.get()
        use_ordering = self.ordering_var.get()

        solver = AlphaBetaEngine(
            max_depth=depth,
            use_pruning=use_pruning,
            use_move_ordering=use_ordering,
        )
        col, metrics = solver.find_best_move(self.board_state, ai_piece=ConnectFourState.AI)
        if col is None:
            self.game_locked = False
            return

        self.board_state.apply_move(col)
        move_num = len(self.board_state.move_history)
        row_placed = self.board_state.move_history[-1][0]

        self._update_telemetry(col, metrics)
        self._append_log(
            f"[Move {move_num:02d}] AI    -> Column {col} (Row {row_placed}) | "
            f"Depth={metrics['depth']} | Eval={metrics['nodes_evaluated']} | "
            f"Pruned={metrics['pruned_branches']} | {metrics['elapsed_ms']:.2f} ms"
        )
        self._draw_board()

        self.game_locked = False
        if not self._check_game_end():
            self.status_lbl.configure(
                text="Your Turn (Coral Red) — Click any column from 0 to 6",
                text_color=self.TEXT_PRIMARY,
            )

    def _update_telemetry(self, chosen_col, metrics):
        evaluated = metrics["nodes_evaluated"]
        pruned = metrics["pruned_branches"]
        total_est = evaluated + pruned
        reduction = (pruned / total_est * 100.0) if total_est > 0 else 0.0

        self.telemetry_labels["selected_col"].configure(text=f"Column {chosen_col}")
        self.telemetry_labels["depth"].configure(text=f"{metrics['depth']} plies")
        self.telemetry_labels["evaluated"].configure(text=f"{evaluated:,}")
        self.telemetry_labels["pruned"].configure(text=f"{pruned:,}")
        self.telemetry_labels["efficiency"].configure(text=f"{reduction:.1f}%")
        self.telemetry_labels["time_ms"].configure(text=f"{metrics['elapsed_ms']:.2f} ms")
        self.telemetry_labels["best_score"].configure(
            text=self._format_score(metrics["best_score"])
        )

        col_scores = metrics.get("column_scores", {})
        for c in range(ConnectFourState.COLS):
            if c in col_scores:
                score_txt = self._format_score(col_scores[c])
                if c == chosen_col:
                    self.col_score_boxes[c].configure(
                        fg_color="#ECFDF5", border_color=self.WIN_RING
                    )
                    self.col_score_labels[c].configure(
                        text=score_txt, text_color="#047857"
                    )
                else:
                    self.col_score_boxes[c].configure(
                        fg_color=self.BG_MAIN, border_color=self.BORDER_COLOR
                    )
                    self.col_score_labels[c].configure(
                        text=score_txt, text_color=self.TEXT_PRIMARY
                    )
            else:
                self.col_score_boxes[c].configure(
                    fg_color="#F1F5F9", border_color=self.BORDER_COLOR
                )
                self.col_score_labels[c].configure(text="FULL", text_color="#94A3B8")

    @staticmethod
    def _format_score(val):
        if val >= 90000:
            return "+WIN"
        if val <= -90000:
            return "-LOSS"
        return f"{int(val):+d}"

    def _check_game_end(self):
        winner = self.board_state.check_winner()
        if winner == ConnectFourState.HUMAN:
            self.status_lbl.configure(
                text=f"Victory! Human wins in {len(self.board_state.move_history)} moves.",
                text_color="#047857",
            )
            self._append_log("=== RESULT: Human wins! ===")
            self._draw_board()
            return True
        if winner == ConnectFourState.AI:
            self.status_lbl.configure(
                text=f"Match Over — Alpha-Beta AI wins in {len(self.board_state.move_history)} moves.",
                text_color="#B45309",
            )
            self._append_log("=== RESULT: Alpha-Beta AI wins! ===")
            self._draw_board()
            return True
        if self.board_state.is_draw():
            self.status_lbl.configure(
                text="Match Over — Draw (42 moves played).",
                text_color=self.TEXT_MUTED,
            )
            self._append_log("=== RESULT: Draw ===")
            self._draw_board()
            return True
        return False

    def _draw_board(self):
        self.canvas.delete("all")
        top_offset = 24
        w = ConnectFourState.COLS * self.CELL_SIZE + 2 * self.BOARD_PAD
        h = ConnectFourState.ROWS * self.CELL_SIZE + 2 * self.BOARD_PAD

        # Hover preview piece above board
        if (
            not self.game_locked
            and self.hover_col is not None
            and self.board_state.turn == ConnectFourState.HUMAN
            and not self.board_state.is_terminal()
            and self.hover_col in self.board_state.get_legal_columns()
        ):
            cx = self.BOARD_PAD + self.hover_col * self.CELL_SIZE + self.CELL_SIZE / 2
            self.canvas.create_oval(
                cx - 10, 3, cx + 10, 21, fill=self.HUMAN_COLOR, outline=""
            )

        # Rounded-style board rectangle
        self.canvas.create_rectangle(
            0, top_offset, w, top_offset + h, fill=self.BOARD_FRAME, outline=""
        )

        win_set = set(self.board_state.winning_line)
        last_cell = (
            (self.board_state.move_history[-1][0], self.board_state.move_history[-1][1])
            if self.board_state.move_history
            else None
        )

        for r in range(ConnectFourState.ROWS):
            for c in range(ConnectFourState.COLS):
                cx = self.BOARD_PAD + c * self.CELL_SIZE + self.CELL_SIZE / 2
                cy = top_offset + self.BOARD_PAD + r * self.CELL_SIZE + self.CELL_SIZE / 2
                radius = self.CELL_SIZE * 0.39

                cell_val = self.board_state.board[r][c]
                if cell_val == ConnectFourState.HUMAN:
                    fill = self.HUMAN_COLOR
                elif cell_val == ConnectFourState.AI:
                    fill = self.AI_COLOR
                else:
                    fill = self.SLOT_EMPTY

                outline = ""
                outline_w = 0
                if (r, c) in win_set:
                    outline = self.WIN_RING
                    outline_w = 4
                elif (r, c) == last_cell:
                    outline = "#FFFFFF"
                    outline_w = 2

                self.canvas.create_oval(
                    cx - radius,
                    cy - radius,
                    cx + radius,
                    cy + radius,
                    fill=fill,
                    outline=outline,
                    width=outline_w,
                )