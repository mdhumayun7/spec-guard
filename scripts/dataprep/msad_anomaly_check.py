import sys, os, json, csv, collections
sys.path.insert(0, "scripts/dataprep"); import msad_map as mm
M="/home/mazaveri/hpc-prog/humayun/Dessertation/data/msad/meta"; S="/home/mazaveri/hpc-prog/humayun/Dessertation/data/surveillancevqa/github"
cat=json.load(open(f"{S}/6_find_normal_abnormal/output/MSAD_qwen_category.json")); meta=mm.read_xlsx(f"{M}/video_msad_all_720.xlsx")
ann={r["name"]: r for r in csv.DictReader(open(f"{M}/anomaly_annotation.csv"))}
ex=cat["MSAD_anomaly_videos_Assault_1"]; print("category field example:", ex["category"])
files=[l.split("\t")[0] for l in open(f"{M}/files_3a314ef.txt") if l.startswith("MSAD_anomaly/") and l.split("\t")[0].endswith(".mp4")]
st=lambda p: os.path.splitext(os.path.basename(p))[0]
kg=collections.defaultdict(list); fg=collections.defaultdict(list)
for k in cat:
    g,n=mm.svqa_group(k)
    if g.startswith("anomaly/"): kg[g].append((n,k))
for p in files: fg[mm.file_group(p)].append(p)
def abn(k):
    c=cat[k]; labs=c["category"] if isinstance(c["category"],list) else [c["category"]]*len(c["timestamps"])
    return [tuple(t) for t,l in zip(c["timestamps"],labs) if str(l).strip().lower() != "normal"]
def iou(segs, a, b):
    if not segs: return 0.0
    m=[]
    for s,e in sorted(segs):
        if m and s<=m[-1][1]: m[-1][1]=max(m[-1][1],e)
        else: m.append([s,e])
    segs=m
    inter=sum(max(0,min(e,b)-max(s,a)) for s,e in segs); un=(b-a)+sum(e-s for s,e in segs)-inter
    return inter/un if un>0 else 0.0
orders={"numeric":lambda ps: sorted(ps,key=lambda p:(mm.trailing_int(st(p)),st(p))),"lexicographic":lambda ps: sorted(ps,key=st)}
tot={o:[] for o in orders}
print(f"{'group':28s} n  mean tIoU numeric  lexicographic  (SVQA abnormal segments vs MSAD anomaly frames)")
for g in sorted(kg):
    ks=[k for _,k in sorted(kg[g])]; ps=fg[g]; row={}
    for o,fn in orders.items():
        v=[]
        for k,p in zip(ks,fn(ps)):
            r=ann[st(p)]; fps=meta[st(p)]["fps"]
            v.append(iou(abn(k),(int(r["starting frame of anomaly"])-1)/fps,int(r["ending frame of anomaly"])/fps))
        row[o]=sum(v)/len(v); tot[o]+=v
    print(f"{g:28s} {len(ks):3d}  {row['numeric']:16.3f}  {row['lexicographic']:13.3f}")
print("ALL 240:", {o: round(sum(v)/len(v),3) for o,v in tot.items()}, "| keys with no abnormal segment:", sum(1 for k in cat if k.startswith("MSAD_anomaly") and not abn(k)))
