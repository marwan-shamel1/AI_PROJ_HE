"""Minimax engine for the Intelligent Cubic Player.

This is the search from the desktop version (main.py in this repo) lifted out of
the Tkinter GUI so it can run behind an HTTP endpoint. The winning-line table,
the heuristic weights, the alpha-beta search and the difficulty settings are the
same ones the desktop game uses.

Board coordinates: (layer, row, column), each 0-3. The wire format is a flat
list of 64 cells, index = layer * 16 + row * 4 + column.
"""

import math
import random
import time

def _build_winning_lines():
    """All 76 winning 4-in-a-row lines in a 4x4x4 cube."""
    lines = []

    # Rows within each layer (16)
    for l in range(4):
        for r in range(4):
            lines.append(((l, r, 0), (l, r, 1), (l, r, 2), (l, r, 3)))

    # Columns within each layer (16)
    for l in range(4):
        for c in range(4):
            lines.append(((l, 0, c), (l, 1, c), (l, 2, c), (l, 3, c)))

    # Diagonals within each layer (8)
    for l in range(4):
        lines.append(((l, 0, 0), (l, 1, 1), (l, 2, 2), (l, 3, 3)))
        lines.append(((l, 0, 3), (l, 1, 2), (l, 2, 1), (l, 3, 0)))

    # Vertical pillars across layers (16)
    for r in range(4):
        for c in range(4):
            lines.append(((0, r, c), (1, r, c), (2, r, c), (3, r, c)))

    # Diagonals across layers in each row plane (8)
    for r in range(4):
        lines.append(((0, r, 0), (1, r, 1), (2, r, 2), (3, r, 3)))
        lines.append(((0, r, 3), (1, r, 2), (2, r, 1), (3, r, 0)))

    # Diagonals across layers in each column plane (8)
    for c in range(4):
        lines.append(((0, 0, c), (1, 1, c), (2, 2, c), (3, 3, c)))
        lines.append(((0, 3, c), (1, 2, c), (2, 1, c), (3, 0, c)))

    # Main 3D space diagonals (4)
    lines.append(((0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 3, 3)))
    lines.append(((0, 0, 3), (1, 1, 2), (2, 2, 1), (3, 3, 0)))
    lines.append(((0, 3, 0), (1, 2, 1), (2, 1, 2), (3, 0, 3)))
    lines.append(((0, 3, 3), (1, 2, 2), (2, 1, 1), (3, 0, 0)))

    return tuple(lines)


WINNING_LINES = _build_winning_lines()

# Center cells are tactically stronger: they appear in more winning lines.
CENTER_CELLS = {(l, r, c) for l in (1, 2) for r in (1, 2) for c in (1, 2)}

# Difficulty settings, matching the desktop game.
DIFFICULTY = {
    'easy': {'depth': 1, 'deadline': None, 'random_chance': 0.4},
    'medium': {'depth': 2, 'deadline': 0.4, 'random_chance': 0.0},
    'hard': {'depth': 3, 'deadline': 0.7, 'random_chance': 0.0},
}


class Board:
    """The 4x4x4 board and the minimax search over it."""

    def __init__(self, cells=None, ai_player='O', human_player='X'):
        self.board = [[['' for _ in range(4)] for _ in range(4)] for _ in range(4)]
        self.ai_player = ai_player
        self.human_player = human_player
        self.nodes = 0
        if cells:
            for index, value in enumerate(cells[:64]):
                if value in ('X', 'O'):
                    l, r, c = index // 16, (index % 16) // 4, index % 4
                    self.board[l][r][c] = value

    def to_cells(self):
        return [
            self.board[l][r][c]
            for l in range(4)
            for r in range(4)
            for c in range(4)
        ]

    def get_available_moves(self):
        moves = [
            (l, r, c)
            for l in range(4)
            for r in range(4)
            for c in range(4)
            if self.board[l][r][c] == ''
        ]
        moves.sort(key=lambda m: 0 if m in CENTER_CELLS else 1)
        return moves

    def is_full(self):
        return all(
            self.board[l][r][c] != ''
            for l in range(4)
            for r in range(4)
            for c in range(4)
        )

    def get_winning_line(self, player):
        b = self.board
        for line in WINNING_LINES:
            if all(b[l][r][c] == player for l, r, c in line):
                return line
        return None

    def is_win(self, player):
        return self.get_winning_line(player) is not None

    def heuristic_evaluation(self):
        """Symmetric evaluation across all 76 lines of the cube."""
        b = self.board
        ai = self.ai_player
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

            # A line holding both players can never be completed.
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
        self.nodes += 1

        if self.is_win(self.ai_player):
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
                self.board[l][r][c] = self.ai_player
                eval_score = self.minimax(depth - 1, alpha, beta, False, deadline)
                self.board[l][r][c] = ''
                if eval_score > max_eval:
                    max_eval = eval_score
                if eval_score > alpha:
                    alpha = eval_score
                if beta <= alpha:
                    break
            return max_eval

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

    def best_move(self, difficulty='medium', seed=None):
        """The desktop game's get_best_move, minus the Tkinter widgets."""
        settings = DIFFICULTY.get(str(difficulty).lower(), DIFFICULTY['medium'])
        rng = random.Random(seed) if seed is not None else random
        started = time.time()
        self.nodes = 0

        available = self.get_available_moves()
        if not available:
            return None

        if settings['random_chance'] and rng.random() < settings['random_chance']:
            move = rng.choice(available)
            return self._result(move, None, settings, started, 'random')

        win_move = self.find_immediate_winning_move(self.ai_player)
        if win_move:
            return self._result(win_move, 10000, settings, started, 'immediate win')

        block_move = self.find_immediate_winning_move(self.human_player)
        if block_move:
            return self._result(block_move, -10000, settings, started, 'blocked a win')

        depth = settings['depth']
        deadline = None if settings['deadline'] is None else started + settings['deadline']

        best_move = available[0]
        best_eval = -math.inf
        alpha = -math.inf
        beta = math.inf

        for l, r, c in available:
            self.board[l][r][c] = self.ai_player
            eval_score = self.minimax(depth - 1, alpha, beta, False, deadline)
            self.board[l][r][c] = ''

            if eval_score > best_eval:
                best_eval = eval_score
                best_move = (l, r, c)
            if eval_score > alpha:
                alpha = eval_score

            if deadline is not None and time.time() >= deadline:
                break

        return self._result(best_move, best_eval, settings, started, 'search')

    def _result(self, move, evaluation, settings, started, reason):
        l, r, c = move
        return {
            'move': l * 16 + r * 4 + c,
            'layer': l,
            'row': r,
            'col': c,
            'evaluation': None if evaluation is None else float(evaluation),
            'depth': settings['depth'],
            'nodes': self.nodes,
            'ms': int((time.time() - started) * 1000),
            'reason': reason,
        }


def evaluate_position(cells, ai_player='O', human_player='X'):
    """Static evaluation of a position, for the UI readout."""
    return Board(cells, ai_player, human_player).heuristic_evaluation()


def winning_line_for(cells, player):
    board = Board(cells)
    line = board.get_winning_line(player)
    if not line:
        return None
    return [l * 16 + r * 4 + c for l, r, c in line]
