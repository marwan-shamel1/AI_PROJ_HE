# Web version

The same game and the same search as the desktop version, running in a browser. The board is drawn in HTML, and every move is a call to a Python serverless function that runs the engine from `engine.py`.

Live: https://intelligent-cubic-player.vercel.app

## What is here

```
engine.py           the search, lifted out of main.py: 76 winning lines, heuristic
                    weights, minimax with alpha-beta and centre-first move ordering,
                    the same Easy / Medium / Hard settings
api/move.py         POST /api/move - takes the 64 cells, returns the move plus stats
public/index.html   the board: four 4x4 layers, click to play, engine readout
dev.py              local server: python3 dev.py, then http://localhost:8000
vercel.json         raises the function timeout and bundles engine.py with it
```

## Difference from the desktop version

The desktop game keeps the board in a `Board` object inside `main.py` and draws it with Tkinter on an isometric canvas. Here the board travels over the wire as a flat list of 64 cells (`index = layer * 16 + row * 4 + column`) and the browser draws it as four flat layers. The search itself is unchanged: same winning-line table, same `heuristic_evaluation` weights (three in an open line +100 for the engine, -120 for the opponent), same immediate win and block checks, same depth and time caps per difficulty.

## Run it

```bash
python3 dev.py      # http://localhost:8000
```

No dependencies: standard-library Python and plain JavaScript.

## Deploy

The Vercel project uses this directory as its root. Either point the project's root directory at `web`, or run `vercel` from inside this folder.
