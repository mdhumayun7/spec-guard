import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ordinal_template import parse, select, group_lines

p = parse("from left {fourth} person")
assert p == {"noun": "person", "clauses": [("left", 4, None)]}, p
p = parse("from top {first} row from left {ninth} person")
assert p == {"noun": "person", "clauses": [("top", 1, "row"), ("left", 9, None)]}, p
p = parse("from left {fifth} column from top {first} person")
assert p["clauses"] == [("left", 5, "column"), ("top", 1, None)]
assert parse("from left {second} column from top {third} peach")["noun"] == "peach"
assert parse("from bottom {first} row from left {ninth} red car")["noun"] == "red car"
assert parse("the man on the left") is None
assert parse("from left {fourth}") is None
assert parse("from left {umpteenth} person") is None
assert parse("from left {nineth} column from top {first} person")["clauses"] == [("left", 9, "column"), ("top", 1, None)]
assert parse("from right {eight} person")["clauses"] == [("right", 8, None)]

# 3x3 grid of unit boxes, centres at 0.5, 2.5, 4.5 in each axis
grid = [[x, y, x + 1, y + 1] for y in (0, 2, 4) for x in (0, 2, 4)]
rows = group_lines(grid, "y", 0.5)
assert len(rows) == 3 and all(len(r) == 3 for r in rows)
B = lambda x, y: [x, y, x + 1, y + 1]
assert select(parse("from left {second} person"), [B(4,0), B(0,0), B(2,0)], 0.5) == B(2,0)
assert select(parse("from right {first} person"), [B(4,0), B(0,0), B(2,0)], 0.5) == B(4,0)
assert select(parse("from top {first} row from left {third} person"), grid, 0.5) == B(4,0)
assert select(parse("from bottom {first} row from right {second} person"), grid, 0.5) == B(2,4)
assert select(parse("from left {first} column from top {third} person"), grid, 0.5) == B(0,4)
assert select(parse("from left {ninth} person"), grid[:3], 0.5) is None   # k beyond count
# jittered row still one row
jit = [[0, 0, 1, 1], [2, 0.3, 3, 1.3], [4, -0.2, 5, 0.8]]
assert len(group_lines(jit, "y", 0.5)) == 1
print("ALL ORDINAL TEMPLATE TESTS PASSED")
