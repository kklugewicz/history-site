"""Border years between 900 and 1000 for China, which historical-basemaps does not have.

    python3 scripts/build_five_dynasties.py data

historical-basemaps has a map for 900 and the next for 1000, so every year from 900 to 999 showed the Tang Empire whole:
the Five Dynasties and Ten Kingdoms (907 to 979) never appeared, nor the Song before 1000. This builds eighteen border
years from the 900 file and cuts China up as it was then. Everything outside East Asia is the 900 file unchanged.

  907  the Tang falls: Later Liang in the north; the Shatuo Jin in Shanxi; Qi west of Chang'an; Yan at Youzhou (Beijing);
       Former Shu, Yang Wu, Wuyue, Min, Ma Chu, Jingnan and Southern Han in the south; Tinh Hai (northern Vietnam)
       autonomous; the Khitans take Liaoxi and Liaodong; Korea's Later Three Kingdoms (Silla, Taebong, Later Baekje)
  916  Abaoji proclaims the Liao; Jin holds Yan (913) and Hebei to the Yellow River (915); Former Shu takes Qin and Cheng
  924  Later Tang conquers Later Liang (923) and Qi submits (924); Taebong has become Goryeo (918)
  926  Later Tang conquers Former Shu (925); the Liao destroy Balhae (926)
  934  Later Shu in Sichuan
  937  Later Jin (936) cedes the Sixteen Prefectures to the Liao; Southern Tang replaces Yang Wu; the Dali kingdom
       replaces Nanzhao; Goryeo reunites Korea (936)
  939  Ngo Quyen frees Vietnam after the battle of Bach Dang (938)
  947  Later Han; Southern Tang has conquered Min (945); Wuyue holds Fuzhou and Qingyuan Circuit holds Quanzhou;
       Later Shu has taken Qin, Cheng, Jie and Feng
  951  Later Zhou and the Northern Han; Southern Tang takes Hunan from the Ma Chu, Southern Han takes Guilin
  952  Wuping (Liu Yan, then Zhou Xingfeng) holds Hunan
  958  Later Zhou takes Qin and Cheng back (955) and Huainan from Southern Tang (958)
  960  the Song dynasty; Zhou's gains from the Liao (959)
  963  Song takes Jingnan and Hunan
  965  Song conquers Later Shu
  971  Song conquers Southern Han
  976  Song conquers Southern Tang (975)
  978  Wuyue and Qingyuan submit to the Song
  979  Song conquers the Northern Han: China reunited, with the Liao in the north and the Tangut Dingnan in the Ordos

The lines are drawn by hand along the old prefecture borders (the rivers, the Nanling and Wuyi ranges, the Huai and the
Yangtze, the Taihang) and clipped to the 900 file's Tang Empire, so they are approximate. Run after
scripts/build_data.py, which lists these years in timeline.json (FIVE_DYNASTY_FILES there). Every year is built from
the 900 file, so running it again gives the same files."""
import ast, json, os, sys
from shapely.geometry import shape, Point, Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

OUT = sys.argv[1] if len(sys.argv) > 1 else 'data'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# the region anchors of scripts/build_data.py, read from it so the two never differ
_src = open(os.path.join(ROOT, 'scripts', 'build_data.py')).read()
REGIONS = next(ast.literal_eval(n.value) for n in ast.parse(_src).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'REGIONS')
anchors = [(r, Point(p)) for r, ps in REGIONS.items() for p in ps]
order = list(REGIONS)


def fmt(p): return round(p, 2)


def clean(geom, tol=0.02):
    geom = geom.simplify(tol, preserve_topology=True).buffer(0)
    polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
    polys = [orient(p, sign=-1.0) for p in polys if p.geom_type == 'Polygon' and p.area > 0.004]
    if not polys: return None
    coords = []
    for p in polys:
        rings = [[[fmt(x), fmt(y)] for x, y, *_ in p.exterior.coords]]
        rings += [[[fmt(x), fmt(y)] for x, y, *_ in r.coords] for r in p.interiors]
        coords.append(rings)
    return {'type': 'MultiPolygon', 'coordinates': coords}


def regions_of(g):
    parts = list(g.geoms) if hasattr(g, 'geoms') else [g]
    big = max(parts, key=lambda p: p.area)
    rp = big.representative_point()
    inside = big.buffer(0.05)
    home = next((r for r, p in anchors if inside.contains(p) and p.distance(rp) < 8), None) \
        or min(anchors, key=lambda a: a[1].distance(big))[0]
    regs = {r for r, p in anchors if g.buffer(0.05).contains(p)}
    return [home] + sorted(regs - {home}, key=order.index)


class Map:
    """a border file being edited (as in build_midcentury.py): [props, geometry, the source geometry while untouched]"""

    def __init__(self, path):
        d = json.load(open(path))
        self.f = [[dict(ft['properties']), shape(ft['geometry']).buffer(0), ft['geometry']] for ft in d['features']]

    def get(self, name):
        return next((x[1] for x in self.f if x[0]['name'] == name), None)

    def drop(self, *names):
        self.f = [x for x in self.f if x[0]['name'] not in names]

    def put(self, name, geom):
        """add (or replace) a state; its land is taken from every other state"""
        geom = geom.buffer(0)
        if geom.is_empty: return
        for x in self.f:
            if x[0]['name'] != name and x[1].intersects(geom) and x[1].intersection(geom).area > 1e-6:
                x[1] = x[1].difference(geom).buffer(0); x[2] = None
        for x in self.f:
            if x[0]['name'] == name:
                x[0] = {'name': name}; x[1] = geom; x[2] = None; return
        self.f.append([{'name': name}, geom, None])

    def write(self, f, tol=0.02):
        feats = []
        for p, g, raw in self.f:
            if raw:
                feats.append({'type': 'Feature', 'properties': p, 'geometry': raw}); continue
            if g.is_empty: continue
            geo = clean(g, tol)
            if not geo: continue
            props = {'name': p['name'], 'regions': regions_of(g)}
            for k in ('sub', 'part'):
                if p.get(k): props[k] = p[k]
            feats.append({'type': 'Feature', 'properties': props, 'geometry': geo})
        path = os.path.join(OUT, 'borders_%s.json' % f)
        json.dump({'type': 'FeatureCollection', 'features': feats}, open(path, 'w'), separators=(',', ':'), ensure_ascii=False)
        print(f, len(feats), os.path.getsize(path) // 1024, 'KB')


BASE = os.path.join(OUT, 'borders_900.json')
TANG = Map(BASE).get('Tang Empire')
U = lambda *gs: unary_union([g for g in gs if g is not None]).buffer(0)
P = lambda *pts: Polygon(pts)
T = lambda *polys: U(*polys).intersection(TANG).buffer(0)   # the part of the Tang's land inside these lines

# ---------- the lines ----------
# Shu: the Sichuan basin, Chongqing and Hanzhong; its north (Qin, Cheng, Jie and Feng prefectures, in south Gansu)
# changed hands between Qi, Shu and the northern dynasties
SHU = P((100, 28.4), (102.3, 28.4), (103.2, 28.3), (104.0, 28.0), (104.5, 27.6), (108.6, 27.4), (109.0, 27.3),
        (108.8, 28.3), (109.3, 28.9), (109.6, 29.5), (110.2, 30.0), (110.2, 31.5), (109.4, 32.2), (108.4, 32.65),
        (107.8, 33.55), (106.9, 33.6), (106.3, 33.2), (104.0, 33.0), (100, 33.0))
SHU_NORTH = P((104.0, 33.0), (106.3, 33.2), (106.9, 33.6), (106.9, 34.3), (106.3, 34.95), (104.0, 34.95))
# the Tang's land south of Shu and west of Hunan and Guangxi (north Guizhou, northeast Yunnan): Nanzhao's, then Dali's
SOUTHWEST = P((100, 25.0), (108.6, 25.0), (108.6, 27.4), (104.5, 27.6), (104.0, 28.0), (103.2, 28.3), (102.3, 28.4), (100, 28.4))
# Qi: Li Maozhen's Fengxiang, west of Chang'an (to 924)
QI = P((103.0, 34.1), (106.9, 34.25), (107.5, 34.2), (108.4, 34.3), (108.4, 35.3), (108.0, 36.0), (106.8, 36.6), (103.0, 36.6))
# Jingnan: Gao Jixing's Jiangling, Gui and Xia prefectures on the Yangtze
JINGNAN = P((110.2, 31.5), (111.8, 31.3), (112.8, 30.8), (113.1, 30.2), (112.4, 29.85), (110.2, 30.0))
# Hunan (Ma Chu, then Wuping); Chu also held the northeast of Guangxi (Guilin, Liuzhou) until 951
HUNAN = P((110.2, 30.0), (112.4, 29.85), (113.1, 30.2), (113.6, 29.9), (113.9, 29.4), (114.1, 28.8), (113.7, 28.0),
          (114.0, 27.0), (113.9, 26.2), (114.0, 25.5), (113.0, 25.25), (112.2, 24.75), (111.4, 25.1), (110.8, 25.9),
          (110.2, 26.1), (109.5, 26.0), (108.9, 26.1), (109.0, 27.3), (108.8, 28.3), (109.3, 28.9), (109.6, 29.5))
CHU_GUANGXI = P((108.3, 26.1), (110.2, 26.1), (110.8, 25.9), (111.4, 25.1), (112.2, 24.75), (111.7, 24.0), (108.3, 24.0))
# Yang Wu, then Southern Tang: Jiangxi, Huainan between the Huai and the Yangtze, Jinling (Nanjing) and Changzhou
WU = P((113.9, 29.4), (114.0, 30.3), (114.2, 30.8), (114.6, 31.3), (114.6, 32.3), (115.6, 32.5), (116.8, 32.75),
       (117.5, 33.0), (118.5, 33.2), (119.0, 33.7), (118.8, 34.4), (119.1, 35.0), (122.5, 35.0), (122.5, 32.0),
       (121.5, 31.75), (120.6, 31.95), (120.45, 32.0), (120.4, 31.6), (120.15, 31.35), (119.8, 31.2), (119.6, 30.95),
       (119.3, 30.6), (118.8, 30.25), (118.3, 29.4), (118.1, 28.9), (118.2, 28.3), (117.6, 27.8), (117.0, 27.2),
       (116.5, 26.6), (116.25, 26.0), (115.95, 25.4), (115.95, 24.75), (115.5, 24.65), (114.9, 25.0), (114.4, 25.35),
       (114.0, 25.5), (113.9, 26.2), (114.0, 27.0), (113.7, 28.0), (114.1, 28.8))
# Huainan, north of the Yangtze, which Southern Tang lost to the Later Zhou in 958
HUAINAN = P((113.8, 30.5), (114.3, 30.6), (114.9, 30.4), (115.5, 30.0), (116.1, 29.8), (116.7, 30.2), (117.1, 30.5),
            (117.8, 30.9), (118.3, 31.4), (118.7, 32.0), (119.4, 32.2), (120.0, 32.0), (120.6, 31.95), (121.5, 31.7),
            (122.5, 32.0), (122.5, 36), (113.8, 36))
# Wuyue: Zhejiang and Suzhou
WUYUE = P((120.45, 32.0), (120.4, 31.6), (120.15, 31.35), (119.8, 31.2), (119.6, 30.95), (119.3, 30.6), (118.8, 30.25),
          (118.3, 29.4), (118.1, 28.9), (118.2, 28.3), (118.7, 28.0), (119.2, 27.5), (119.6, 27.55), (120.0, 27.3),
          (120.4, 27.15), (122.5, 27.0), (122.5, 31.75), (121.5, 31.75), (120.6, 31.95))
# Min: Fujian; after 945 split between Southern Tang (the inland), Wuyue (Fuzhou) and Qingyuan Circuit (Quanzhou, Zhangzhou)
MIN = P((118.2, 28.3), (118.7, 28.0), (119.2, 27.5), (119.6, 27.55), (120.0, 27.3), (120.4, 27.15), (121.5, 26.5),
        (119.5, 23.0), (117.2, 23.6), (116.9, 24.2), (116.5, 24.6), (115.95, 24.75), (115.95, 25.4), (116.25, 26.0),
        (116.5, 26.6), (117.0, 27.2), (117.6, 27.8))
FUZHOU = P((119.2, 27.5), (118.8, 27.1), (118.7, 26.6), (118.75, 26.0), (119.0, 25.7), (119.6, 25.55), (121.5, 25.5),
           (121.5, 26.5), (120.4, 27.15), (120.0, 27.3), (119.6, 27.55))
QINGYUAN = P((119.6, 25.55), (119.0, 25.7), (118.3, 25.65), (117.6, 25.3), (117.0, 25.0), (116.9, 24.2), (117.2, 23.6),
             (119.6, 23.0))
# Southern Han: Guangdong and Guangxi (Hainan is drawn on its own in the source)
LINGNAN = P((117.2, 23.6), (116.9, 24.2), (116.5, 24.6), (115.95, 24.75), (115.5, 24.65), (114.9, 25.0), (114.4, 25.35),
            (114.0, 25.5), (113.0, 25.25), (112.2, 24.75), (111.4, 25.1), (110.8, 25.9), (110.2, 26.1), (109.5, 26.0),
            (108.9, 26.1), (108.6, 25.0), (106.0, 25.0), (106.0, 18.0), (117.5, 18.0), (117.5, 23.4))
# Tinh Hai, northern Vietnam, south of today's border
VIETNAM = P((108.0, 21.55), (107.4, 21.8), (106.7, 22.4), (106.5, 22.9), (105.8, 23.1), (105.3, 23.3), (104.0, 22.8),
            (100, 22.5), (100, 10), (108.5, 10), (108.5, 21.4))
# the Shatuo Jin: Hedong (Shanxi) without its southwest, which stayed Later Liang's
JIN = P((110.4, 36.4), (110.6, 37.5), (111.0, 38.5), (111.2, 39.5), (110.8, 41.5), (110.8, 42.5), (114.4, 42.5),
        (114.4, 39.6), (114.0, 38.9), (113.7, 38.3), (113.75, 37.4), (113.6, 36.6), (113.6, 36.0), (112.6, 35.9),
        (112.3, 36.3), (111.6, 36.5))
# Yan: Liu Shouguang's Youzhou (Beijing), Lulong and Cangzhou (to 913)
YAN = P((114.4, 40.6), (114.4, 39.6), (114.8, 39.2), (115.6, 38.95), (116.3, 38.6), (116.6, 38.0), (117.8, 37.9),
        (120, 38.0), (120, 41.5), (117.5, 42.5), (114.4, 42.5))
# Hebei to the Yellow River, Jin's from 915 (Chengde, Yiwu and Weibo went over to it)
HEBEI = P((113.6, 36.0), (114.3, 35.6), (115.0, 35.75), (115.8, 36.2), (116.6, 37.2), (117.8, 37.8), (119.0, 38.0),
          (119.0, 39.0), (114.8, 39.2), (114.0, 38.9), (113.7, 38.3), (113.75, 37.4), (113.6, 36.6))
# the Khitans' gains from the start: Liaoxi beyond the Shanhai Pass, and Liaodong
KHITAN_NE = P((117.5, 40.3), (119.7, 40.0), (120.3, 39.2), (121.0, 38.5), (127, 38.5), (127, 44), (117.5, 44))
# the Sixteen Prefectures, ceded to the Liao by the Later Jin (936-938): Youzhou (Beijing) and Yunzhou (Datong),
# down to Yingzhou and Mozhou in Hebei; the Later Zhou took those two and the Wa Bridge pass back in 959
SIXTEEN = P((110.8, 41.5), (111.2, 39.5), (112.0, 39.15), (113.0, 39.1), (113.9, 39.25), (114.6, 39.35), (115.3, 39.15),
            (115.8, 38.9), (115.9, 38.3), (116.7, 38.3), (117.3, 38.7), (117.9, 38.9), (120, 38.9), (120, 42), (110.8, 42))
SIXTEEN_959 = P((110.8, 41.5), (111.2, 39.5), (112.0, 39.15), (113.0, 39.1), (113.9, 39.25), (114.6, 39.35),
                (115.3, 39.15), (116.3, 39.05), (117.3, 39.0), (117.9, 38.95), (120, 38.9), (120, 42), (110.8, 42))
# the Northern Han: Taiyuan and Hedong north of Jinzhou and Luzhou (951 to 979)
NORTHERN_HAN = P((110.4, 36.8), (111.5, 36.75), (112.5, 36.8), (113.0, 36.75), (113.7, 37.1), (113.75, 37.4),
                 (113.7, 38.3), (114.0, 38.9), (114.4, 39.6), (114.4, 40.6), (111.3, 40.6), (111.2, 39.5), (111.0, 38.5),
                 (110.6, 37.5))
# Dingnan: the Tanguts of Xiazhou in the Ordos, all but independent, the later Western Xia
DINGNAN = P((106.8, 37.4), (108.5, 37.2), (110.4, 37.3), (110.6, 37.5), (111.0, 38.5), (111.2, 39.5), (110.8, 41.5),
            (106.8, 41.5))
# Korea's Later Three Kingdoms, cut from the 900 file's Silla
LATER_BAEKJE = P((124, 33.0), (127.75, 34.5), (127.65, 35.4), (127.95, 36.1), (127.4, 36.7), (126.6, 36.95), (124, 37.0))
LATE_SILLA = P((127.75, 33.0), (131, 33), (131, 37.0), (129.3, 37.0), (128.3, 36.8), (127.95, 36.1), (127.65, 35.4),
               (127.75, 34.5))

NORTH = {907: 'Later Liang', 923: 'Later Tang', 936: 'Later Jin', 947: 'Later Han', 951: 'Later Zhou', 960: 'Song Empire'}
YEARS = [907, 916, 924, 926, 934, 937, 939, 947, 951, 952, 958, 960, 963, 965, 971, 976, 978, 979]


def build(y):
    m = Map(BASE)
    north = NORTH[max(k for k in NORTH if k <= y)]
    m.drop('Tang Empire')
    m.put(north, TANG)
    # the north: Jin, Qi and Yan until the Later Tang; then the Northern Han
    if y < 923:
        m.put('Jin (Shatuo)', T(JIN, HEBEI) if y >= 915 else T(JIN))
        if y >= 913: m.put('Jin (Shatuo)', U(m.get('Jin (Shatuo)'), T(YAN)))
        else: m.put('Yan', T(YAN))
    if y < 924: m.put('Qi', T(QI))
    if 951 <= y < 979: m.put('Northern Han', T(NORTHERN_HAN))
    m.put('Dingnan (Tanguts)', T(DINGNAN))
    # Sichuan
    shu = 'Former Shu' if y < 925 else 'Later Shu' if 934 <= y < 965 else None
    if shu:
        m.put(shu, T(SHU, SHU_NORTH) if (915 <= y < 925 or 947 <= y < 955) else T(SHU))
    m.put('Nan Chao' if y < 937 else 'Dali Kingdom', U(m.get('Nan Chao'), T(SOUTHWEST)))
    if y >= 937: m.drop('Nan Chao')
    # the middle Yangtze
    if y < 963: m.put('Jingnan', T(JINGNAN))
    if y < 951: m.put('Ma Chu', T(HUNAN))
    elif y < 952: pass   # Hunan goes to Southern Tang below
    elif y < 963: m.put('Wuping', T(HUNAN))
    # the lower Yangtze and the coast
    wu = 'Yang Wu' if y < 937 else 'Southern Tang' if y < 975 else None
    if wu:
        land = T(WU).difference(HUAINAN) if y >= 958 else T(WU)
        if y >= 945: land = U(land, T(MIN).difference(FUZHOU).difference(QINGYUAN))
        if 951 <= y < 952: land = U(land, T(HUNAN))
        m.put(wu, land)
    if y < 978:
        m.put('Wuyue', T(WUYUE, FUZHOU) if y >= 947 else T(WUYUE))
        if y < 945: m.put('Min', T(MIN))
        else: m.put('Qingyuan Circuit', T(QINGYUAN))
    if y < 971:
        m.put('Southern Han', T(LINGNAN))
        if y < 951: m.put('Ma Chu', U(m.get('Ma Chu'), T(CHU_GUANGXI)))
    # Vietnam
    m.put('Tĩnh Hải' if y < 939 else 'Annam', T(VIETNAM))
    # the Khitans, the Liao from 916
    kh = 'Khitans' if y < 916 else 'Liao'
    land = U(m.get('Khitans'), T(KHITAN_NE))
    if y >= 926: land = U(land, m.get('Balhae'))
    if y >= 937: land = U(land, T(SIXTEEN_959 if y >= 959 else SIXTEEN))
    land = land.buffer(0.01).buffer(-0.01)   # closes the slit left where the source's Khitan and Tang lines meet
    m.drop('Khitans')
    if y >= 926: m.drop('Balhae')
    m.put(kh, land)
    # Korea
    silla = m.get('Silla')
    if y < 936:
        m.put('Later Baekje', silla.intersection(LATER_BAEKJE))
        m.put('Taebong' if y < 918 else 'Goryeo', silla.difference(LATER_BAEKJE).difference(LATE_SILLA))
        m.put('Silla', silla.intersection(LATE_SILLA))
    else:
        m.drop('Silla'); m.put('Goryeo', silla)
    # pieces of the northern dynasty cut off from it by the hand-drawn lines go to the neighbour they share most border with
    x = next(x for x in m.f if x[0]['name'] == north)
    parts = sorted(getattr(x[1], 'geoms', [x[1]]), key=lambda p: -p.area)
    for piece in parts[1:]:
        if piece.area > 2: continue
        edge = lambda o: o[1].intersection(piece.buffer(0.03)).area
        best = max((o for o in m.f if o is not x and o[1].intersects(piece.buffer(0.03))), key=edge, default=None)
        if best:
            x[1] = x[1].difference(piece).buffer(0); x[2] = None
            best[1] = U(best[1], piece.buffer(0.005)); best[2] = None
    # nothing of the Tang may be left over
    rest = [x for x in m.f if x[0]['name'] == 'Tang Empire']
    assert not rest, y
    m.write(str(y))


for y in YEARS: build(y)
