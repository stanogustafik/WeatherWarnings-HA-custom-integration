#!/usr/bin/env python3
"""Nafituje prevod pixelov SVG mapy ORP ČHMÚ na WGS84 (pre build_geodata.CZ_GEOREF).

Mapa ČHMÚ nemá súradnice. Hraničné body ORP sa iteratívne (ICP) priraďujú
k presným hraniciam Slovenska (SHMÚ) a Poľska (Geoportal) a krajné body ČR
slúžia ako pevné väzby. Model: affine | merc | quad (použitý quad).

Použitie: python scripts/fit_cz_georef.py quad   (cesty k zdrojom v premennej S)
Vyžaduje numpy.
"""
import json, math, re, sys
from collections import Counter
import numpy as np

S = "/tmp/claude-0/s/676385712426/scratchpad"
svg = open(f"{S}/cz/map.svg", encoding="utf-8").read()
groups = re.findall(r'<g id="cz\.chmi\.orp:(\d+)"[^>]*>(.*?)</g>', svg, re.S)
raw = {}
for code, body in groups:
    rings = []
    for d in re.findall(r' d="([^"]+)"', body):
        for part in re.split(r"[Mm]", d):
            pts = re.findall(r"(-?\d+(?:\.\d+)?)[ ,]+(-?\d+(?:\.\d+)?)", part)
            if len(pts) >= 3:
                rings.append([(float(x), float(y)) for x, y in pts])
    raw[code] = rings
xs = [x for rs in raw.values() for r in rs for x, _ in r]
ys = [y for rs in raw.values() for r in rs for _, y in r]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
W, E, Sth, N = 12.0905, 18.8592, 48.5518, 51.0557
def lin(x, y):
    return W + (x - x0) / (x1 - x0) * (E - W), N - (y - y0) / (y1 - y0) * (N - Sth)

# CZ outline points: points whose ring segments are not shared (approx via rounded points count)
cnt = Counter((round(x, 1), round(y, 1)) for rs in raw.values() for r in rs for x, y in r)
cz_pts = np.array([(x, y) for rs in raw.values() for r in rs for x, y in r if cnt[(round(x,1), round(y,1))] == 1])
print("cz outline-ish pts", len(cz_pts))

def outline_edges(polys):
    ec = Counter()
    for ring in polys:
        for i in range(len(ring) - 1):
            a, b = tuple(ring[i]), tuple(ring[i + 1])
            ec[(a, b) if a < b else (b, a)] += 1
    return [e for e, c in ec.items() if c == 1]

def rings_of(features):
    out = []
    for f in features:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in polys:
            out.append([tuple(map(lambda v: round(v, 5), pt)) for pt in p[0]])
    return out

sk = rings_of(json.load(open(f"{S}/dl/meteo_map.json"))["features"])
pl = rings_of(json.load(open(f"{S}/pl/geo/w/wojewodztwa.json"))["features"])
edges = outline_edges(sk) + outline_edges(pl)
# keep only edges in the CZ neighbourhood
edges = [e for e in edges if 12 < e[0][0] < 19.5 and 48.4 < e[0][1] < 51.3]
A = np.array([e[0] for e in edges]); B = np.array([e[1] for e in edges])
print("target edges", len(edges))

def nearest(p):  # p lon,lat arrays -> nearest point on edges, dist km
    kx = 111.32 * math.cos(math.radians(50)); ky = 110.57
    a = (A - p) * [kx, ky]; b = (B - p) * [kx, ky]; d = b - a
    seg = (d * d).sum(1); t = np.clip(-(a * d).sum(1) / np.where(seg == 0, 1, seg), 0, 1)
    q = a + t[:, None] * d; dist = np.hypot(q[:, 0], q[:, 1]); i = dist.argmin()
    return p + q[i] / [kx, ky], dist[i]

MODEL = sys.argv[1] if len(sys.argv) > 1 else "affine"
def feats(pts):
    pts = np.atleast_2d(pts); x, y = pts[:, 0], pts[:, 1]
    if MODEL == "quad":
        return np.c_[x, y, np.ones(len(x)), x*x/1e3, x*y/1e3, y*y/1e3]
    return np.c_[x, y, np.ones(len(x))]
def merc(lat): return np.log(np.tan(np.pi/4 + np.radians(lat)/2))
def imerc(m): return np.degrees(2*np.arctan(np.exp(m)) - np.pi/2)
def fwd(Fm, M):
    out = Fm @ M.T
    if MODEL == "merc":
        out[:, 1] = imerc(out[:, 1])
    return out
def tgt_lat(lat): return merc(lat) if MODEL == "merc" else lat
P = feats(cz_pts)
# initial: fit to linear mapping
L = np.array([lin(x, y) for x, y in cz_pts]); L2 = L.copy(); L2[:, 1] = tgt_lat(L[:, 1])
M = np.linalg.lstsq(P, L2, rcond=None)[0].T
for it, thr in enumerate([4, 3, 2, 1.5, 1.2, 1, 1, 1, 1, 1]):
    cur = fwd(P, M)
    src, dst, ds = [], [], []
    for row, p in zip(P, cur):
        q, d = nearest(p)
        if d < thr:
            src.append(row); dst.append(q); ds.append(d)
    src = np.array(src); dst = np.array(dst)
    # krajné body ČR sú známe – silné väzby, aby sa mapa „neutiekla“ na západe a juhu
    allp = np.array([(x, y) for rs in raw.values() for r in rs for x, y in r])
    pw, pe = allp[allp[:, 0].argmin()], allp[allp[:, 0].argmax()]
    pn, ps = allp[allp[:, 1].argmin()], allp[allp[:, 1].argmax()]
    wgt = 60.0
    r0A = np.vstack([src, wgt * feats(np.array([pw, pe]))])
    r0b = np.concatenate([dst[:, 0], wgt * np.array([W, E])])
    r1A = np.vstack([src, wgt * feats(np.array([pn, ps]))])
    r1b = np.concatenate([tgt_lat(dst[:, 1]), wgt * tgt_lat(np.array([N, Sth]))])
    m0, *_ = np.linalg.lstsq(r0A, r0b, rcond=None)
    m1, *_ = np.linalg.lstsq(r1A, r1b, rcond=None)
    M = np.vstack([m0, m1])
    print(it, "matched", len(src), "mean km before", round(float(np.mean(ds)), 3))
print("M=", M.tolist())
# residual after
cur = fwd(P, M)
res = [nearest(p)[1] for p in cur]; res = [r for r in res if r < 2]
print("final mean km", np.mean(res), "p90", np.percentile(res, 90))
json.dump({"model": MODEL, "M": M.tolist()}, open(f"{S}/fit/{MODEL}.json", "w"))

# displacement vs linear at corners
for name, (x, y) in {"W": (x0, (y0+y1)/2), "E": (x1, (y0+y1)/2), "N": ((x0+x1)/2, y0), "S": ((x0+x1)/2, y1), "SW":(x0,y1)}.items():
    l = np.array(lin(x, y)); a = fwd(feats(np.array([[x, y]])), M)[0]
    print(name, "shift km", round(float(np.hypot((a[0]-l[0])*71.6, (a[1]-l[1])*111)), 2))
