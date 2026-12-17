# Futoshiki Blitz Solver

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/cholick0/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/cholick0/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fast batch Futoshiki solver for the make.fun bounty above. `main.py` keeps
each cell's possible values as a bitmask. Starting domains are first
trimmed by inequality-chain bounds (a cell above a chain of smaller cells
cannot take the smallest values, and vice versa), then propagation runs
off a work queue seeded with the trimmed cells: a fixed value leaves its
row and column, and each inequality trims the smaller cell below the
larger one's maximum and the larger cell above the smaller one's minimum.
Hidden singles in rows and columns are assigned as they appear, then
search branches on the cell with the fewest values left (ties broken by
inequality degree), trying values in the direction its inequalities lean.

Reads the batch from `$MAKEFUN_INPUT_DIR` (default `/input`) and writes the
solved grids to `$MAKEFUN_OUTPUT_DIR` (default `/output`); with no input
file present it reads standard input and writes standard output.
