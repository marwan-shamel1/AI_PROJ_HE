"""POST /api/move

Body: { "cells": [64 strings, "" | "X" | "O"], "ai": "O", "human": "X", "difficulty": "easy|medium|hard" }

Returns the AI's move plus the search statistics: which cell, the evaluation,
the depth searched, nodes visited and the time it took.

The board is stateless: the browser sends the whole position every time, so the
function holds no session between calls.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import Board, DIFFICULTY  # noqa: E402


def _move_for(payload):
    cells = payload.get('cells') or []
    if not isinstance(cells, list) or len(cells) != 64:
        return 400, {'error': 'cells must be a list of 64 values'}

    cleaned = [c if c in ('X', 'O') else '' for c in cells]
    ai = payload.get('ai') if payload.get('ai') in ('X', 'O') else 'O'
    human = 'X' if ai == 'O' else 'O'
    difficulty = str(payload.get('difficulty') or 'medium').lower()
    if difficulty not in DIFFICULTY:
        difficulty = 'medium'

    board = Board(cleaned, ai_player=ai, human_player=human)

    if board.is_win(ai):
        return 200, {'move': None, 'status': 'ai_won', 'evaluation': 10000, 'depth': 0, 'nodes': 0, 'ms': 0}
    if board.is_win(human):
        return 200, {'move': None, 'status': 'human_won', 'evaluation': -10000, 'depth': 0, 'nodes': 0, 'ms': 0}
    if board.is_full():
        return 200, {'move': None, 'status': 'draw', 'evaluation': 0, 'depth': 0, 'nodes': 0, 'ms': 0}

    result = board.best_move(difficulty)
    if result is None:
        return 200, {'move': None, 'status': 'draw', 'evaluation': 0, 'depth': 0, 'nodes': 0, 'ms': 0}

    result['status'] = 'playing'
    result['difficulty'] = difficulty
    return 200, result


class handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        payload = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self._send(200, {'ok': True, 'service': 'cubic-player-engine', 'post': '{"cells": [...64], "difficulty": "hard"}'})

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length') or 0)
            raw = self.rfile.read(length) if length else b'{}'
            payload = json.loads(raw.decode('utf-8') or '{}')
            if not isinstance(payload, dict):
                raise ValueError('body must be a JSON object')
        except Exception as err:  # malformed input is the caller's problem
            self._send(400, {'error': 'invalid JSON body', 'detail': str(err)})
            return

        try:
            status, body = _move_for(payload)
            self._send(status, body)
        except Exception as err:
            self._send(500, {'error': 'engine failed', 'detail': str(err)})

    def log_message(self, *args):
        return
