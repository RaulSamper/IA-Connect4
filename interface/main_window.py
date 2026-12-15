import os
import threading
from datetime import datetime
import tkinter as tk
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from engine.game_state import ConnectFourState
from engine.alphabeta import AlphaBetaEngine
from engine.benchmarks import run_pruning_sweep, run_depth_duel


class ConnectFourAlphaBetaWindow(ctk.CTk):
    BG_MAIN = "#F3F5F8"
    BG_CARD = "#FFFFFF"
    BORDER_COLOR = "#D8DEE9"
    BOARD_FRAME = "#1E293B"
    SLOT_EMPTY = "#F8FAFC"
    HUMAN_COLOR = "#16A34A"
    HUMAN_BORDER = "#15803D"
    HUMAN_PREVIEW = "#86EFAC"
    AI_COLOR = "#7C3AED"
    AI_BORDER = "#5B21B6"
    AI_PREVIEW = "#C4B5FD"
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
        self.geometry("1240x810")
        self.minsize(1120, 740)
        self.configure(fg_color=self.BG_MAIN)

        self.board_state = ConnectFourState()
        self.game_locked = False
        self.bench_running = False
        self.has_chart_data = False
        self.hover_col = None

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
            values=["Human Starts (Green)", "AI Starts (Purple)"],
            height=32,
        )
        self.starter_menu.set("Human Starts (Green)")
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
            text="Your Turn (Green) — Click any column from 0 to 6",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        self.status_lbl.pack(expand=True)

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

        # View 2: Depth & Pruning Benchmark Lab
        self._build_benchmark_view()

    def _build_benchmark_view(self):
        self.benchmark_view = ctk.CTkFrame(self.workspace, fg_color="transparent")

        ctrl_card = ctk.CTkFrame(
            self.benchmark_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        ctrl_card.pack(fill="x", pady=(0, 12))

        top_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(12, 8))

        mode_lbl = ctk.CTkLabel(
            top_row,
            text="Experiment Type:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.TEXT_PRIMARY,
        )
        mode_lbl.pack(side="left", padx=(0, 8))

        self.bench_mode_menu = ctk.CTkOptionMenu(
            top_row,
            values=["Pruning & Move Ordering Sweep", "Depth vs. Depth Matchup"],
            width=245,
            command=self._on_bench_mode_change,
        )
        self.bench_mode_menu.set("Pruning & Move Ordering Sweep")
        self.bench_mode_menu.pack(side="left", padx=(0, 14))

        self.bench_params_frame = ctk.CTkFrame(top_row, fg_color="transparent")
        self.bench_params_frame.pack(side="left", fill="x", expand=True)

        self.export_btn = ctk.CTkButton(
            top_row,
            text="Export PNG",
            font=ctk.CTkFont(size=12, weight="bold"),
            height=34,
            width=105,
            fg_color="#334155",
            hover_color="#1E293B",
            state="disabled",
            command=self._export_chart_png,
        )
        self.export_btn.pack(side="right", padx=(8, 0))

        self.run_bench_btn = ctk.CTkButton(
            top_row,
            text="Run Experiment",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=34,
            fg_color="#047857",
            hover_color="#065F46",
            command=self._execute_benchmark,
        )
        self.run_bench_btn.pack(side="right")

        prog_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        prog_row.pack(fill="x", padx=16, pady=(0, 12))

        self.bench_progress = ctk.CTkProgressBar(prog_row, height=10)
        self.bench_progress.set(0)
        self.bench_progress.pack(side="left", fill="x", expand=True, padx=(0, 14))

        self.bench_status_lbl = ctk.CTkLabel(
            prog_row,
            text="Ready to run experiment",
            font=ctk.CTkFont(size=12),
            text_color=self.TEXT_MUTED,
        )
        self.bench_status_lbl.pack(side="right")

        self._populate_bench_params("Pruning & Move Ordering Sweep")

        chart_card = ctk.CTkFrame(
            self.benchmark_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        chart_card.pack(fill="both", expand=True, pady=(0, 12))

        self.bench_fig = Figure(figsize=(8.6, 3.8), dpi=100, facecolor="#FFFFFF")
        self.bench_canvas = FigureCanvasTkAgg(self.bench_fig, master=chart_card)
        self.bench_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
        self._draw_empty_chart()

        table_card = ctk.CTkFrame(
            self.benchmark_view,
            fg_color=self.BG_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.BORDER_COLOR,
        )
        table_card.pack(fill="x")

        self.bench_log = ctk.CTkTextbox(
            table_card,
            height=135,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#F8FAFC",
            text_color=self.TEXT_PRIMARY,
            border_width=0,
        )
        self.bench_log.pack(fill="both", expand=True, padx=10, pady=8)
        self.bench_log.insert(
            "end",
            "Select an experiment above and click 'Run Experiment' to generate charts and metrics.\n",
        )
        self.bench_log.configure(state="disabled")

    def _populate_bench_params(self, mode):
        for w in self.bench_params_frame.winfo_children():
            w.destroy()

        if mode == "Pruning & Move Ordering Sweep":
            ctk.CTkLabel(
                self.bench_params_frame,
                text="Max Depth (1-6):",
                font=ctk.CTkFont(size=12),
                text_color=self.TEXT_MUTED,
            ).pack(side="left", padx=(0, 6))

            self.sweep_depth_menu = ctk.CTkOptionMenu(
                self.bench_params_frame, values=["1", "2", "3", "4", "5", "6"], width=70
            )
            self.sweep_depth_menu.set("5")
            self.sweep_depth_menu.pack(side="left")
        else:
            ctk.CTkLabel(
                self.bench_params_frame,
                text="Depth A:",
                font=ctk.CTkFont(size=12),
                text_color=self.TEXT_MUTED,
            ).pack(side="left", padx=(0, 4))
            self.duel_a_menu = ctk.CTkOptionMenu(
                self.bench_params_frame, values=["2", "3", "4", "5"], width=62
            )
            self.duel_a_menu.set("5")
            self.duel_a_menu.pack(side="left", padx=(0, 10))

            ctk.CTkLabel(
                self.bench_params_frame,
                text="Depth B:",
                font=ctk.CTkFont(size=12),
                text_color=self.TEXT_MUTED,
            ).pack(side="left", padx=(0, 4))
            self.duel_b_menu = ctk.CTkOptionMenu(
                self.bench_params_frame, values=["1", "2", "3", "4"], width=62
            )
            self.duel_b_menu.set("2")
            self.duel_b_menu.pack(side="left", padx=(0, 10))

            ctk.CTkLabel(
                self.bench_params_frame,
                text="Games:",
                font=ctk.CTkFont(size=12),
                text_color=self.TEXT_MUTED,
            ).pack(side="left", padx=(0, 4))
            self.duel_games_menu = ctk.CTkOptionMenu(
                self.bench_params_frame, values=["6", "10", "16"], width=68
            )
            self.duel_games_menu.set("10")
            self.duel_games_menu.pack(side="left")

    def _on_bench_mode_change(self, selected):
        self._populate_bench_params(selected)

    def _draw_empty_chart(self):
        self.bench_fig.clear()
        ax = self.bench_fig.add_subplot(111)
        ax.set_facecolor("#F8FAFC")
        ax.text(
            0.5,
            0.5,
            "No benchmark data yet — Run an experiment to visualize results",
            ha="center",
            va="center",
            fontsize=11,
            color="#64748B",
        )
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("#CBD5E1")
        self.bench_canvas.draw()

    def _execute_benchmark(self):
        if self.bench_running:
            return

        mode = self.bench_mode_menu.get()
        self.bench_running = True
        self.run_bench_btn.configure(state="disabled")
        self.export_btn.configure(state="disabled")
        self.bench_progress.set(0)
        self.bench_status_lbl.configure(text="Running experiment...", text_color="#B45309")

        if mode == "Pruning & Move Ordering Sweep":
            max_d = int(self.sweep_depth_menu.get())

            def worker():
                data = run_pruning_sweep(
                    max_depth=max_d,
                    progress_callback=lambda f: self.after(0, self.bench_progress.set, f),
                )
                self.after(0, self._finish_sweep_ui, data)

        else:
            da = int(self.duel_a_menu.get())
            db = int(self.duel_b_menu.get())
            ng = int(self.duel_games_menu.get())

            def worker():
                data = run_depth_duel(
                    depth_a=da,
                    depth_b=db,
                    num_games=ng,
                    progress_callback=lambda f: self.after(0, self.bench_progress.set, f),
                )
                self.after(0, self._finish_duel_ui, data)

        threading.Thread(target=worker, daemon=True).start()

    def _finish_sweep_ui(self, data):
        self._render_sweep_results(data)
        self.bench_running = False
        self.has_chart_data = True
        self.bench_status_lbl.configure(text="Experiment completed", text_color="#047857")
        self.run_bench_btn.configure(state="normal")
        self.export_btn.configure(state="normal")

    def _finish_duel_ui(self, data):
        self._render_duel_results(data)
        self.bench_running = False
        self.has_chart_data = True
        self.bench_status_lbl.configure(text="Experiment completed", text_color="#047857")
        self.run_bench_btn.configure(state="normal")
        self.export_btn.configure(state="normal")

    def _export_chart_png(self):
        if not self.has_chart_data:
            return
        os.makedirs("exports", exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        mode_slug = (
            "pruning_sweep"
            if self.bench_mode_menu.get() == "Pruning & Move Ordering Sweep"
            else "depth_matchup"
        )
        out_path = os.path.join("exports", f"{mode_slug}_{stamp}.png")
        self.bench_fig.savefig(out_path, dpi=180, bbox_inches="tight")
        self.bench_status_lbl.configure(
            text=f"Saved chart to {out_path}", text_color="#047857"
        )

    def _render_sweep_results(self, data):
        depths = data["depths"]
        s_mm = data["series"]["minimax"]
        s_ab = data["series"]["ab_default"]
        s_ord = data["series"]["ab_ordered"]

        self.bench_fig.clear()
        ax1, ax2 = self.bench_fig.subplots(1, 2)
        self.bench_fig.subplots_adjust(wspace=0.28, bottom=0.16, top=0.86, left=0.09, right=0.97)

        mm_d = [d for d, v in zip(depths, s_mm["nodes"]) if v is not None]
        mm_n = [v for v in s_mm["nodes"] if v is not None]
        ax1.plot(mm_d, mm_n, marker="o", linewidth=2, color="#E11D48", label=s_mm["label"])
        ax1.plot(depths, s_ab["nodes"], marker="s", linewidth=2, color="#F59E0B", label=s_ab["label"])
        ax1.plot(depths, s_ord["nodes"], marker="^", linewidth=2, color="#10B981", label=s_ord["label"])
        ax1.set_title("Average Nodes Evaluated vs. Depth", fontsize=11, fontweight="bold")
        ax1.set_xlabel("Search Depth (plies)", fontsize=9.5)
        ax1.set_ylabel("Nodes Evaluated", fontsize=9.5)
        ax1.set_xticks(depths)
        ax1.grid(True, linestyle="--", alpha=0.45)
        ax1.legend(fontsize=8)

        mm_t = [v for v in s_mm["time_ms"] if v is not None]
        ax2.plot(mm_d, mm_t, marker="o", linewidth=2, color="#E11D48", label=s_mm["label"])
        ax2.plot(depths, s_ab["time_ms"], marker="s", linewidth=2, color="#F59E0B", label=s_ab["label"])
        ax2.plot(depths, s_ord["time_ms"], marker="^", linewidth=2, color="#10B981", label=s_ord["label"])
        ax2.set_title("Average Computation Time vs. Depth", fontsize=11, fontweight="bold")
        ax2.set_xlabel("Search Depth (plies)", fontsize=9.5)
        ax2.set_ylabel("Time per Move (ms)", fontsize=9.5)
        ax2.set_xticks(depths)
        ax2.grid(True, linestyle="--", alpha=0.45)
        ax2.legend(fontsize=8)

        self.bench_canvas.draw()

        lines = [
            "Depth | Minimax Nodes (Time)   | AB Default Nodes (Time) | AB + Center Order Nodes (Time) | Pruning Cut %",
            "-" * 106,
        ]
        for idx, d in enumerate(depths):
            mm_str = (
                f"{s_mm['nodes'][idx]:8.1f} ({s_mm['time_ms'][idx]:6.2f} ms)"
                if s_mm["nodes"][idx] is not None
                else "       Skipped (d>=6)   "
            )
            ab_str = f"{s_ab['nodes'][idx]:8.1f} ({s_ab['time_ms'][idx]:6.2f} ms)"
            ord_str = f"{s_ord['nodes'][idx]:8.1f} ({s_ord['time_ms'][idx]:6.2f} ms)"
            cut_pct = s_ord["reduction_pct"][idx]
            lines.append(f"  {d}   | {mm_str} | {ab_str} | {ord_str} |   {cut_pct:5.1f}%")

        self.bench_log.configure(state="normal")
        self.bench_log.delete("1.0", "end")
        self.bench_log.insert("end", "\n".join(lines) + "\n")
        self.bench_log.configure(state="disabled")

    def _render_duel_results(self, data):
        self.bench_fig.clear()
        ax1, ax2 = self.bench_fig.subplots(1, 2)
        self.bench_fig.subplots_adjust(wspace=0.30, bottom=0.16, top=0.85, left=0.09, right=0.97)

        labels = [f"Agent A\n(Depth {data['depth_a']})", "Draws", f"Agent B\n(Depth {data['depth_b']})"]
        rates = [data["win_rate_a"], data["draw_rate"], data["win_rate_b"]]
        colors = ["#10B981", "#94A3B8", "#E11D48"]

        bars1 = ax1.bar(labels, rates, color=colors, width=0.52)
        ax1.set_ylim(0, 112)
        ax1.set_title("Matchup Outcome Distribution (%)", fontsize=11, fontweight="bold")
        ax1.set_ylabel("Games (%)", fontsize=9.5)
        ax1.grid(axis="y", linestyle="--", alpha=0.45)
        for bar, val in zip(bars1, rates):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                val + 2.5,
                f"{val:.1f}%",
                ha="center",
                fontsize=9,
                fontweight="bold",
            )

        ag_labels = [f"Agent A (d={data['depth_a']})", f"Agent B (d={data['depth_b']})"]
        avg_nodes = [data["avg_nodes_a"], data["avg_nodes_b"]]
        bars2 = ax2.bar(ag_labels, avg_nodes, color=["#0F172A", "#F59E0B"], width=0.45)
        ax2.set_title("Average Nodes Evaluated per Move", fontsize=11, fontweight="bold")
        ax2.set_ylabel("Nodes / Turn", fontsize=9.5)
        ax2.grid(axis="y", linestyle="--", alpha=0.45)
        for bar, val in zip(bars2, avg_nodes):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                val + max(avg_nodes) * 0.03,
                f"{val:.1f}",
                ha="center",
                fontsize=9,
                fontweight="bold",
            )

        self.bench_canvas.draw()

        summary = (
            f"Head-to-Head Matchup: Agent A (Depth={data['depth_a']}) vs Agent B (Depth={data['depth_b']}) | "
            f"Games={data['num_games']} | Avg Game Length={data['avg_length']:.1f} moves\n"
            f"  - Agent A Wins: {data['wins_a']}/{data['num_games']} ({data['win_rate_a']:.1f}%) | "
            f"Avg Nodes/Turn: {data['avg_nodes_a']:.1f} | Avg Time/Turn: {data['avg_time_a']:.2f} ms\n"
            f"  - Agent B Wins: {data['wins_b']}/{data['num_games']} ({data['win_rate_b']:.1f}%) | "
            f"Avg Nodes/Turn: {data['avg_nodes_b']:.1f} | Avg Time/Turn: {data['avg_time_b']:.2f} ms\n"
            f"  - Draws       : {data['draws']}/{data['num_games']} ({data['draw_rate']:.1f}%)\n"
        )
        self.bench_log.configure(state="normal")
        self.bench_log.delete("1.0", "end")
        self.bench_log.insert("end", summary)
        self.bench_log.configure(state="disabled")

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
        if self.game_locked:
            return
        self.board_state = ConnectFourState()
        self.game_locked = False
        self._clear_log()

        for _key, lbl in self.telemetry_labels.items():
            lbl.configure(text="—")
        for c in range(ConnectFourState.COLS):
            self.col_score_boxes[c].configure(
                fg_color=self.BG_MAIN, border_color=self.BORDER_COLOR
            )
            self.col_score_labels[c].configure(text="—", text_color=self.TEXT_PRIMARY)

        if self.starter_menu.get() == "AI Starts (Purple)":
            self.board_state.turn = ConnectFourState.AI
            self._draw_board()
            self.game_locked = True
            self.status_lbl.configure(
                text="AI is evaluating opening move...", text_color=self.AI_COLOR
            )
            self._start_ai_worker()
        else:
            self.board_state.turn = ConnectFourState.HUMAN
            self.status_lbl.configure(
                text="Your Turn (Green) — Click any column from 0 to 6",
                text_color=self.HUMAN_COLOR,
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
            text="AI is evaluating game tree...", text_color=self.AI_COLOR
        )
        self._start_ai_worker()

    def _start_ai_worker(self):
        depth = int(round(self.depth_var.get()))
        use_pruning = self.pruning_var.get()
        use_ordering = self.ordering_var.get()
        board_copy = self.board_state.clone()

        def worker():
            solver = AlphaBetaEngine(
                max_depth=depth,
                use_pruning=use_pruning,
                use_move_ordering=use_ordering,
            )
            col, metrics = solver.find_best_move(board_copy, ai_piece=ConnectFourState.AI)
            self.after(0, self._apply_ai_result, col, metrics)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_ai_result(self, col, metrics):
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
                text="Your Turn (Green) — Click any column from 0 to 6",
                text_color=self.HUMAN_COLOR,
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
                text_color=self.HUMAN_COLOR,
            )
            self._append_log("=== RESULT: Human wins! ===")
            self._draw_board()
            return True
        if winner == ConnectFourState.AI:
            self.status_lbl.configure(
                text=f"Match Over — Alpha-Beta AI wins in {len(self.board_state.move_history)} moves.",
                text_color=self.AI_COLOR,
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

        if (
            not self.game_locked
            and self.hover_col is not None
            and self.board_state.turn == ConnectFourState.HUMAN
            and not self.board_state.is_terminal()
            and self.hover_col in self.board_state.get_legal_columns()
        ):
            cx = self.BOARD_PAD + self.hover_col * self.CELL_SIZE + self.CELL_SIZE / 2
            self.canvas.create_oval(
                cx - 10,
                3,
                cx + 10,
                21,
                fill=self.HUMAN_PREVIEW,
                outline=self.HUMAN_BORDER,
            )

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
                    outline = self.HUMAN_BORDER
                elif cell_val == ConnectFourState.AI:
                    fill = self.AI_COLOR
                    outline = self.AI_BORDER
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