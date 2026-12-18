import sys, os, json, re, collections
sys.path.insert(0, "scripts/dataprep"); import msad_map as mm
M="/home/mazaveri/hpc-prog/humayun/Dessertation/data/msad/meta"; S="/home/mazaveri/hpc-prog/humayun/Dessertation/data/surveillancevqa/github"
cat=json.load(open(f"{S}/6_find_normal_abnormal/output/MSAD_qwen_category.json")); meta=mm.read_xlsx(f"{M}/video_msad_all_720.xlsx")
norm=lambda s: s.replace("restaurant&bar","restaurant").replace("perdestrian","pedestrian")
meta={norm(k): v for k, v in meta.items()}
KW={"shop":r"shop|store|supermarket|retail|aisle|shelf|shelves|counter|cashier","office":r"office|desk|cubicle|workspace|computer",
 "road":r"road|street|vehicle|car|traffic|intersection","frontdoor":r"door|entrance|porch|doorway|house|home|front",
 "highway":r"highway|freeway|lanes|traffic|vehicles","mall":r"mall|shopping|escalator|atrium","park":r"park|grass|trees|bench|lawn",
 "parkinglot":r"parking|parked|lot|garage","pedestrian street":r"pedestrian|street|walkway|plaza|shops","restaurant":r"restaurant|bar|dining|table|cafe|diner|kitchen",
 "sidewalk":r"sidewalk|pavement|street|walkway|pedestrian","street highview":r"street|road|aerial|overhead|high|above|intersection|traffic",
 "train":r"train|platform|station|railway|subway|carriage|metro","warehouse":r"warehouse|storage|shelves|forklift|pallet|boxes|industrial"}
files=[l.split("\t")[0] for l in open(f"{M}/files_3a314ef.txt") if l.split("\t")[0].endswith(".mp4") and not l.startswith("VALU_")]
st=lambda p: norm(os.path.splitext(os.path.basename(p))[0])
kg=collections.defaultdict(list); fg=collections.defaultdict(list)
for k in cat:
    g,n=mm.svqa_group(k); kg[g.replace(" ","_")].append((n,k))
for p in files:
    g=mm.file_group(p)
    if g: fg[g.replace(" ","_")].append(p)
orders={"numeric":lambda ps: sorted(ps,key=lambda p:(mm.trailing_int(st(p)),st(p))),"lexicographic":lambda ps: sorted(ps,key=st)}
tot=collections.Counter(); unk=set()
print(f"{'group':36s} n   numeric  lexicographic   (scenario keyword found in SVQA sentences)")
for g in sorted(kg):
    ks=[k for _,k in sorted(kg[g])]; ps=fg.get(g,[])
    if len(ks)!=len(ps): print(g,"count mismatch"); continue
    row={}
    for o,fn in orders.items():
        hit=0
        for k,p in zip(ks,fn(ps)):
            sc=meta[st(p)]["scenario"]; kw=KW.get(sc)
            if kw is None: unk.add(sc); continue
            hit+=bool(re.search(r"\b(%s)"%kw," ".join(cat[k]["sentences"]).lower()))
        row[o]=hit; tot[o]+=hit
    if g.startswith("anomaly") or g=="normal_testing": print(f"{g:36s} {len(ks):3d}  {row['numeric']:7d}  {row['lexicographic']:13d}")
print("ALL 720 (normal_training rows cannot discriminate: one scenario per folder):", dict(tot), "unknown scenarios:", unk)
