import re, sys
f, shards = sys.argv[1], int(sys.argv[2])
S = []; pids = set(); cur = None
for line in open(f):
    line = line.strip()
    m = re.match(r"^(\S+) pids=(.*)$", line)
    if m:
        if cur is not None: S.append(cur)
        pids = set(x for x in m.group(2).split(",") if x); cur = 0; continue
    m = re.match(r"^(\d+), (\d+) MiB$", line)
    if m and cur is not None and m.group(1) in pids: cur += int(m.group(2))
if cur is not None: S.append(cur)
pk = max(S); lim = shards * 1019
print("samples", len(S), "peak MiB", pk, "limit MiB", lim, "shards needed (x1.15):", -(-int(pk * 1.15) // 1019))
