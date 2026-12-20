import tkinter as tk
from tkinter import messagebox, ttk
import math
import time
import random


def _build_winning_lines():
    """Precompute all 76 winning 4-in-a-row lines in a 4x4x4 cube."""
    lines = []

    # 1. Rows within each layer (16)
    for l in range(4):
        for r in range(4):
            lines.append(((l, r, 0), (l, r, 1), (l, r, 2), (l, r, 3)))

    # 2. Columns within each layer (16)
    for l in range(4):
        for c in range(4):
            lines.append(((l, 0, c), (l, 1, c), (l, 2, c), (l, 3, c)))

    # 3. Diagonals within each layer (8)
    for l in range(4):
        lines.append(((l, 0, 0), (l, 1, 1), (l, 2, 2), (l, 3, 3)))
        lines.append(((l, 0, 3), (l, 1, 2), (l, 2, 1), (l, 3, 0)))

    # 4. Vertical pillars across layers (16)
    for r in range(4):
        for c in range(4):
            lines.append(((0, r, c), (1, r, c), (2, r, c), (3, r, c)))

    # 5. Diagonals across layers in each row plane (8)
    for r in range(4):
        lines.append(((0, r, 0), (1, r, 1), (2, r, 2), (3, r, 3)))
        lines.append(((0, r, 3), (1, r, 2), (2, r, 1), (3, r, 0)))

    # 6. Diagonals across layers in each column plane (8)
    for c in range(4):
        lines.append(((0, 0, c), (1, 1, c), (2, 2, c), (3, 3, c)))
        lines.append(((0, 3, c), (1, 2, c), (2, 1, c), (3, 0, c)))

    # 7. Main 3D space diagonals (4)
    lines.append(((0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 3, 3)))
    lines.append(((0, 0, 3), (1, 1, 2), (2, 2, 1), (3, 3, 0)))
    lines.append(((0, 3, 0), (1, 2, 1), (2, 1, 2), (3, 0, 3)))
    lines.append(((0, 3, 3), (1, 2, 2), (2, 1, 1), (3, 0, 0)))

    return tuple(lines)


WINNING_LINES = _build_winning_lines()

# Center cells in a 4x4x4 cube are stronger tactically (appear in more winning lines)
CENTER_CELLS = {
    (l, r, c)
    for l in (1, 2)
    for r in (1, 2)
    for c in (1, 2)
}


class Board:
    players = ['X', 'O', '']

    def __init__(self):
        self.board = [[['' for _ in range(4)] for _ in range(4)] for _ in range(4)]
        self.current_player = 'X'
        self.human_player = 'X'
        self.AI_player = 'O'

    def set_players(self, human_player='X'):
        if human_player not in ('X', 'O'):
            raise ValueError("Invalid player. Choose 'X' or 'O'.")
        self.human_player = human_player
        self.AI_player = 'O' if human_player == 'X' else 'X'

    def set_value(self, layer, row, column, player=None):
        if self.board[layer][row][column] == '':
            self.board[layer][row][column] = player if player is not None else self.current_player
            return True
        return False

    def get_value(self, layer, row, column):
        return self.board[layer][row][column]

    def undo_move(self, layer, row, column):
        self.board[layer][row][column] = ''

    def turn(self):
        self.current_player = 'O' if self.current_player == 'X' else 'X'

    def get_winning_line(self, player):
        b = self.board
        for line in WINNING_LINES:
            if all(b[l][r][c] == player for l, r, c in line):
                return line
        return None

    def is_win(self, player):
        return self.get_winning_line(player) is not None

    def is_full(self):
        return all(
            self.board[l][r][c] != ''
            for l in range(4)
            for r in range(4)
            for c in range(4)
        )

    def get_available_moves(self):
        moves = [
            (l, r, c)
            for l in range(4)
            for r in range(4)
            for c in range(4)
            if self.board[l][r][c] == ''
        ]
        # Order center cells first to improve alpha-beta pruning efficiency
        moves.sort(key=lambda m: 0 if m in CENTER_CELLS else 1)
        return moves

    def reset_board(self):
        for l in range(4):
            for r in range(4):
                for c in range(4):
                    self.board[l][r][c] = ''

    def heuristic_evaluation(self):
        """Symmetric evaluation across all 76 lines of the 4x4x4 cube."""
        b = self.board
        ai = self.AI_player
        hu = self.human_player
        score = 0

        for line in WINNING_LINES:
            ai_count = 0
            hu_count = 0
            for l, r, c in line:
                cell = b[l][r][c]
                if cell == ai:
                    ai_count += 1
                elif cell == hu:
                    hu_count += 1

            # Blocked lines (both players present) cannot produce a win
            if ai_count > 0 and hu_count > 0:
                continue

            if ai_count == 4:
                return 10000
            if hu_count == 4:
                return -10000

            if ai_count == 3:
                score += 100
            elif ai_count == 2:
                score += 15
            elif ai_count == 1:
                score += 2
            elif hu_count == 3:
                score -= 120
            elif hu_count == 2:
                score -= 15
            elif hu_count == 1:
                score -= 2

        return score

    def minimax(self, depth, alpha, beta, maximizing_player, deadline=None):
        if self.is_win(self.AI_player):
            return 10000 + depth
        if self.is_win(self.human_player):
            return -10000 - depth
        if depth == 0 or self.is_full():
            return self.heuristic_evaluation()
        if deadline is not None and time.time() >= deadline:
            return self.heuristic_evaluation()

        available = self.get_available_moves()

        if maximizing_player:
            max_eval = -math.inf
            for l, r, c in available:
                self.board[l][r][c] = self.AI_player
                eval_score = self.minimax(depth - 1, alpha, beta, False, deadline)
                self.board[l][r][c] = ''
                if eval_score > max_eval:
                    max_eval = eval_score
                if eval_score > alpha:
                    alpha = eval_score
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = math.inf
            for l, r, c in available:
                self.board[l][r][c] = self.human_player
                eval_score = self.minimax(depth - 1, alpha, beta, True, deadline)
                self.board[l][r][c] = ''
                if eval_score < min_eval:
                    min_eval = eval_score
                if eval_score < beta:
                    beta = eval_score
                if beta <= alpha:
                    break
            return min_eval

    def find_immediate_winning_move(self, player):
        for l, r, c in self.get_available_moves():
            self.board[l][r][c] = player
            won = self.is_win(player)
            self.board[l][r][c] = ''
            if won:
                return (l, r, c)
        return None


class TicTacToeGUI:
    BG_COLOR = '#1e1e2e'
    CARD_BG = '#2a2a3c'
    CELL_BG = '#313244'
    CELL_OUTLINE = '#585b70'
    CELL_HOVER = '#45475a'
    PILLAR_HIGHLIGHT_BG = '#3b3e5b'
    PILLAR_OUTLINE = '#89dceb'
    LAST_MOVE_BG = '#494d64'
    WIN_BG = '#a6e3a1'
    WIN_FG = '#11111b'
    X_COLOR = '#89b4fa'
    O_COLOR = '#f38ba8'
    TEXT_COLOR = '#cdd6f4'
    MUTED_TEXT = '#a6adc8'
    ACCENT_BTN = '#45475a'

    # 2.5D Isometric geometry constants
    CANVAS_W = 500
    CANVAS_H = 505
    DX = 28
    DY = 12
    LAYER_GAP = 120
    ORIGIN_X = 270
    TOP_OFFSET_Y = 22

    def __init__(self, master):
        self.master = master
        self.master.title("4×4×4 Cubic Tic-Tac-Toe")
        self.master.configure(bg=self.BG_COLOR)
        self.master.resizable(False, False)

        self.board = Board()
        self.difficulty_var = tk.StringVar(value="Medium")
        self.starter_var = tk.StringVar(value="Player (X)")

        self.scores = {'Player': 0, 'AI': 0, 'Draw': 0}
        self.game_over = False
        self.ai_thinking = False
        self.last_ai_move = None
        self.hover_cell = None
        self.winning_cells = set()
        self.cell_polys = {}
        self.cell_texts = {}

        self._configure_styles()
        self.create_widgets()
        self.start_game()

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure(
            'Dark.TCombobox',
            fieldbackground=self.CELL_BG,
            background=self.CARD_BG,
            foreground=self.TEXT_COLOR,
            arrowcolor=self.TEXT_COLOR,
        )

    def _layer_origin_y(self, layer):
        # Layer 3 (Layer 4 - Top) at top, down to Layer 0 (Layer 1 - Base) at bottom
        visual_index = 3 - layer
        return self.TOP_OFFSET_Y + visual_index * self.LAYER_GAP

    def _cell_diamond_points(self, layer, row, col):
        ox = self.ORIGIN_X
        oy = self._layer_origin_y(layer)
        dx = self.DX
        dy = self.DY

        top_x = ox + (col - row) * dx
        top_y = oy + (col + row) * dy
        right_x = ox + (col + 1 - row) * dx
        right_y = oy + (col + 1 + row) * dy
        bottom_x = ox + (col - row) * dx
        bottom_y = oy + (col + row + 2) * dy
        left_x = ox + (col - row - 1) * dx
        left_y = oy + (col + row + 1) * dy

        return (top_x, top_y, right_x, right_y, bottom_x, bottom_y, left_x, left_y)

    def _cell_center(self, layer, row, col):
        ox = self.ORIGIN_X
        oy = self._layer_origin_y(layer)
        return ox + (col - row) * self.DX, oy + (col + row + 1) * self.DY

    def _hit_test(self, x, y):
        for layer in range(4):
            oy = self._layer_origin_y(layer)
            u = (x - self.ORIGIN_X) / self.DX
            v = (y - oy) / self.DY
            col = math.floor((u + v) / 2.0)
            row = math.floor((v - u) / 2.0)
            if 0 <= row < 4 and 0 <= col < 4:
                return (layer, row, col)
        return None

    def create_widgets(self):
        main_frame = tk.Frame(self.master, bg=self.BG_COLOR, padx=14, pady=10)
        main_frame.pack()

        # Header
        tk.Label(
            main_frame,
            text="4×4×4 Cubic Tic-Tac-Toe",
            font=("Segoe UI", 15, "bold"),
            bg=self.BG_COLOR,
            fg=self.TEXT_COLOR,
        ).pack(pady=(0, 6))

        # Controls bar (Difficulty + First Turn)
        controls_frame = tk.Frame(main_frame, bg=self.CARD_BG, padx=12, pady=6)
        controls_frame.pack(fill='x', pady=(0, 6))

        tk.Label(
            controls_frame, text="Difficulty:", font=("Segoe UI", 10, "bold"),
            bg=self.CARD_BG, fg=self.TEXT_COLOR
        ).pack(side='left', padx=(0, 6))

        diff_menu = ttk.Combobox(
            controls_frame,
            textvariable=self.difficulty_var,
            values=("Easy", "Medium", "Hard"),
            state="readonly",
            width=9,
            style='Dark.TCombobox',
        )
        diff_menu.pack(side='left', padx=(0, 18))

        tk.Label(
            controls_frame, text="Starts First:", font=("Segoe UI", 10, "bold"),
            bg=self.CARD_BG, fg=self.TEXT_COLOR
        ).pack(side='left', padx=(0, 6))

        starter_menu = ttk.Combobox(
            controls_frame,
            textvariable=self.starter_var,
            values=("Player (X)", "AI (O)"),
            state="readonly",
            width=11,
            style='Dark.TCombobox',
        )
        starter_menu.pack(side='left')
        starter_menu.bind("<<ComboboxSelected>>", lambda _e: self.start_game())

        # Scoreboard
        score_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        score_frame.pack(fill='x', pady=(0, 4))

        self.player_score_lbl = tk.Label(
            score_frame, text="You (X): 0", font=("Segoe UI", 10, "bold"),
            bg=self.BG_COLOR, fg=self.X_COLOR
        )
        self.player_score_lbl.pack(side='left', expand=True)

        self.draw_score_lbl = tk.Label(
            score_frame, text="Draws: 0", font=("Segoe UI", 10, "bold"),
            bg=self.BG_COLOR, fg=self.MUTED_TEXT
        )
        self.draw_score_lbl.pack(side='left', expand=True)

        self.ai_score_lbl = tk.Label(
            score_frame, text="AI (O): 0", font=("Segoe UI", 10, "bold"),
            bg=self.BG_COLOR, fg=self.O_COLOR
        )
        self.ai_score_lbl.pack(side='left', expand=True)

        # Status Label
        self.status_label = tk.Label(
            main_frame,
            text="Your Turn (X)",
            font=("Segoe UI", 11, "bold"),
            bg=self.CARD_BG,
            fg=self.TEXT_COLOR,
            pady=5,
        )
        self.status_label.pack(fill='x', pady=(0, 6))

        # 2.5D Isometric Stacked Tower Canvas
        self.canvas = tk.Canvas(
            main_frame,
            width=self.CANVAS_W,
            height=self.CANVAS_H,
            bg=self.CARD_BG,
            highlightthickness=1,
            highlightbackground=self.CELL_OUTLINE,
            cursor='hand2',
        )
        self.canvas.pack()

        self._draw_isometric_cube()
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<Leave>", self._on_canvas_leave)

        # Action Buttons
        btn_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        btn_frame.pack(fill='x', pady=(8, 0))

        tk.Button(
            btn_frame, text="New Game", command=self.start_game,
            font=("Segoe UI", 10, "bold"), bg=self.ACCENT_BTN, fg=self.TEXT_COLOR,
            activebackground=self.CELL_HOVER, relief='flat', padx=14, pady=5, cursor='hand2'
        ).pack(side='left', expand=True, padx=4)

        tk.Button(
            btn_frame, text="Reset Score", command=self.reset_scores,
            font=("Segoe UI", 10, "bold"), bg=self.ACCENT_BTN, fg=self.TEXT_COLOR,
            activebackground=self.CELL_HOVER, relief='flat', padx=14, pady=5, cursor='hand2'
        ).pack(side='left', expand=True, padx=4)

        tk.Button(
            btn_frame, text="Exit", command=self.master.destroy,
            font=("Segoe UI", 10, "bold"), bg='#583745', fg=self.TEXT_COLOR,
            activebackground='#734559', relief='flat', padx=14, pady=5, cursor='hand2'
        ).pack(side='left', expand=True, padx=4)

    def _draw_isometric_cube(self):
        # Subtle vertical 3D guide lines at outer corners (top layer to bottom layer)
        top_oy = self._layer_origin_y(3)
        bot_oy = self._layer_origin_y(0)
        corners = [
            (self.ORIGIN_X, top_oy, self.ORIGIN_X, bot_oy),
            (self.ORIGIN_X + 4 * self.DX, top_oy + 4 * self.DY,
             self.ORIGIN_X + 4 * self.DX, bot_oy + 4 * self.DY),
            (self.ORIGIN_X - 4 * self.DX, top_oy + 4 * self.DY,
             self.ORIGIN_X - 4 * self.DX, bot_oy + 4 * self.DY),
            (self.ORIGIN_X, top_oy + 8 * self.DY, self.ORIGIN_X, bot_oy + 8 * self.DY),
        ]
        for x1, y1, x2, y2 in corners:
            self.canvas.create_line(x1, y1, x2, y2, fill='#3b3d54', dash=(3, 4), width=1)

        # Draw layers from bottom (0) to top (3)
        layer_names = {
            3: "Layer 4 (Top)",
            2: "Layer 3",
            1: "Layer 2",
            0: "Layer 1 (Base)",
        }

        for layer in range(4):
            oy = self._layer_origin_y(layer)
            self.canvas.create_text(
                18, oy + 4 * self.DY,
                text=layer_names[layer],
                anchor='w',
                font=("Segoe UI", 10, "bold"),
                fill=self.MUTED_TEXT,
            )

            for row in range(4):
                for col in range(4):
                    pts = self._cell_diamond_points(layer, row, col)
                    poly_id = self.canvas.create_polygon(
                        *pts,
                        fill=self.CELL_BG,
                        outline=self.CELL_OUTLINE,
                        width=1.5,
                    )
                    cx, cy = self._cell_center(layer, row, col)
                    text_id = self.canvas.create_text(
                        cx, cy,
                        text='',
                        font=("Segoe UI", 11, "bold"),
                        fill=self.TEXT_COLOR,
                    )
                    self.cell_polys[(layer, row, col)] = poly_id
                    self.cell_texts[(layer, row, col)] = text_id

    def _on_canvas_click(self, event):
        hit = self._hit_test(event.x, event.y)
        if hit:
            self.make_move(*hit)

    def _on_canvas_motion(self, event):
        hit = self._hit_test(event.x, event.y)
        if hit != self.hover_cell:
            self.hover_cell = hit
            self._refresh_cell_colors()

    def _on_canvas_leave(self, _event):
        if self.hover_cell is not None:
            self.hover_cell = None
            self._refresh_cell_colors()

    def update_scoreboard(self):
        self.player_score_lbl.config(text=f"You (X): {self.scores['Player']}")
        self.draw_score_lbl.config(text=f"Draws: {self.scores['Draw']}")
        self.ai_score_lbl.config(text=f"AI (O): {self.scores['AI']}")

    def reset_scores(self):
        self.scores = {'Player': 0, 'AI': 0, 'Draw': 0}
        self.update_scoreboard()

    def start_game(self):
        self.board.reset_board()
        self.board.set_players('X')
        self.game_over = False
        self.ai_thinking = False
        self.last_ai_move = None
        self.hover_cell = None
        self.winning_cells.clear()

        for l in range(4):
            for r in range(4):
                for c in range(4):
                    self.canvas.itemconfig(self.cell_texts[(l, r, c)], text='')

        self._refresh_cell_colors()

        if self.starter_var.get() == "AI (O)":
            self.board.current_player = self.board.AI_player
            self.trigger_ai_turn()
        else:
            self.board.current_player = self.board.human_player
            self.update_status("Your Turn (X)", self.X_COLOR)

    def update_status(self, message, color=None):
        self.status_label.config(text=message, fg=color or self.TEXT_COLOR)

    def _refresh_cell_colors(self):
        hover_rc = (self.hover_cell[1], self.hover_cell[2]) if self.hover_cell else None

        for l in range(4):
            for r in range(4):
                for c in range(4):
                    val = self.board.get_value(l, r, c)
                    poly_id = self.cell_polys[(l, r, c)]
                    text_id = self.cell_texts[(l, r, c)]

                    is_win_cell = (l, r, c) in self.winning_cells
                    is_hovered = (l, r, c) == self.hover_cell
                    is_same_pillar = hover_rc == (r, c)
                    is_last_ai = (l, r, c) == self.last_ai_move

                    if is_win_cell:
                        bg = self.WIN_BG
                        fg = self.WIN_FG
                        outline = '#ffffff'
                        width = 2.0
                    elif is_hovered and not self.game_over:
                        bg = self.CELL_HOVER
                        fg = self.X_COLOR if val == 'X' else (self.O_COLOR if val == 'O' else self.TEXT_COLOR)
                        outline = self.PILLAR_OUTLINE
                        width = 2.2
                    elif is_same_pillar and not self.game_over:
                        bg = self.PILLAR_HIGHLIGHT_BG
                        fg = self.X_COLOR if val == 'X' else (self.O_COLOR if val == 'O' else self.TEXT_COLOR)
                        outline = self.PILLAR_OUTLINE
                        width = 1.8
                    elif is_last_ai:
                        bg = self.LAST_MOVE_BG
                        fg = self.O_COLOR if val == 'O' else self.X_COLOR
                        outline = self.O_COLOR
                        width = 1.8
                    else:
                        bg = self.CELL_BG
                        fg = self.X_COLOR if val == 'X' else (self.O_COLOR if val == 'O' else self.TEXT_COLOR)
                        outline = self.CELL_OUTLINE
                        width = 1.2

                    self.canvas.itemconfig(poly_id, fill=bg, outline=outline, width=width)
                    self.canvas.itemconfig(text_id, text=val, fill=fg)

    def get_best_move(self):
        available = self.board.get_available_moves()
        if not available:
            return None

        difficulty = self.difficulty_var.get()

        # Easy: occasionally plays a random move, otherwise shallow depth 1
        if difficulty == "Easy":
            if random.random() < 0.4:
                return random.choice(available)
            depth = 1
            deadline = None
        elif difficulty == "Medium":
            # Immediate win check, then depth 2 alpha-beta
            win_move = self.board.find_immediate_winning_move(self.board.AI_player)
            if win_move:
                return win_move
            block_move = self.board.find_immediate_winning_move(self.board.human_player)
            if block_move:
                return block_move
            depth = 2
            deadline = time.time() + 0.4
        else:  # Hard
            win_move = self.board.find_immediate_winning_move(self.board.AI_player)
            if win_move:
                return win_move
            block_move = self.board.find_immediate_winning_move(self.board.human_player)
            if block_move:
                return block_move
            depth = 3
            deadline = time.time() + 0.7

        best_move = available[0]
        best_eval = -math.inf

        # Shuffle equally-tiered moves slightly so games feel varied
        random.shuffle(available)
        available.sort(key=lambda m: 0 if m in CENTER_CELLS else 1)

        alpha = -math.inf
        beta = math.inf

        for l, r, c in available:
            self.board.board[l][r][c] = self.board.AI_player
            eval_score = self.board.minimax(depth - 1, alpha, beta, False, deadline)
            self.board.board[l][r][c] = ''

            if eval_score > best_eval:
                best_eval = eval_score
                best_move = (l, r, c)
            if eval_score > alpha:
                alpha = eval_score

            if deadline is not None and time.time() >= deadline:
                break

        return best_move

    def make_move(self, layer, row, col):
        if self.game_over or self.ai_thinking:
            return
        if self.board.current_player != self.board.human_player:
            return
        if self.board.get_value(layer, row, col) != '':
            return

        self.board.set_value(layer, row, col, self.board.human_player)
        self._refresh_cell_colors()

        if self.check_game_over():
            return

        self.board.turn()
        self.trigger_ai_turn()

    def trigger_ai_turn(self):
        self.ai_thinking = True
        self.update_status("AI is thinking...", self.O_COLOR)
        self.master.after(50, self._execute_ai_move)

    def _execute_ai_move(self):
        if self.game_over:
            self.ai_thinking = False
            return

        best_move = self.get_best_move()
        self.ai_thinking = False

        if best_move:
            l, r, c = best_move
            self.board.set_value(l, r, c, self.board.AI_player)
            self.last_ai_move = (l, r, c)
            self._refresh_cell_colors()

            if self.check_game_over():
                return

        self.board.turn()
        self.update_status("Your Turn (X)", self.X_COLOR)

    def check_game_over(self):
        human_line = self.board.get_winning_line(self.board.human_player)
        if human_line:
            self.game_over = True
            self.winning_cells = set(human_line)
            self._refresh_cell_colors()
            self.scores['Player'] += 1
            self.update_scoreboard()
            self.update_status("You Win! 🎉", self.WIN_BG)
            messagebox.showinfo("Game Over", "You win! (Player X)")
            return True

        ai_line = self.board.get_winning_line(self.board.AI_player)
        if ai_line:
            self.game_over = True
            self.winning_cells = set(ai_line)
            self._refresh_cell_colors()
            self.scores['AI'] += 1
            self.update_scoreboard()
            self.update_status("AI Wins!", self.O_COLOR)
            messagebox.showinfo("Game Over", "AI (O) wins!")
            return True

        if self.board.is_full():
            self.game_over = True
            self.scores['Draw'] += 1
            self.update_scoreboard()
            self.update_status("It's a Draw!", self.MUTED_TEXT)
            messagebox.showinfo("Game Over", "It's a draw!")
            return True

        return False


if __name__ == "__main__":
    root = tk.Tk()
    app = TicTacToeGUI(root)
    root.mainloop()
