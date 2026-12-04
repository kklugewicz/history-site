"""The Holy Roman Empire as its member states inside a red dashed outline, and the Habsburgs' lands as one country.

    python3 scripts/build_hre.py <source dir> data

historical-basemaps draws the Empire as one blob from 1000 to 1715. This cuts the blob into the Empire's states, from the
stem duchies of the Ottonians to Bavaria, Saxony, Brandenburg, the Palatinate, Württemberg, the prince-bishoprics and
the Imperial Circles that grouped the small ones, as listed in content/hre/realm.py, and writes the Empire itself into
each border file as a realm the page draws over the states:

    "realms": {"Holy Roman Empire": {"from": 962, "to": 1806, "outline": <MultiPolygon>}}

with properties.realm = "Holy Roman Empire" on every state in it (or partly in it). 1715, 1783 and 1800 already have
their states, so they only get the outline and the tags.

It also makes the Habsburgs' lands one country while they held Spain: from 1516 to 1700 (and Portugal from 1580 to 1640)
Spain, its Italian kingdoms and colonies, the Netherlands, Franche-Comté, Austria, Bohemia and Royal Hungary share
sub = "Habsburg Empire", which the page colours as one. Three border years are added for it: 1516 (from 1500, with
Castile, Aragon and Navarre made Spain), 1580 (from 1530) and 1640 (from 1600).

Sources, fetched into <source dir> when missing: Cliopatria (Seshat Global History Databank, CC BY 4.0) for the
Habsburg lands, the Papal States, Savoy, Florence and the Swiss, and Eurostat's NUTS-3 regions (2021, 1:10 million,
© EuroGeographics for the administrative boundaries) for the rest. Needs shapely 2.1 or later.

Run after scripts/build_data.py (which lists the new years in timeline.json) and before the builds that read the border
files (lineages, wars, events, people, story states, flags). A file that already has its realm is left as it is, so
running it again changes nothing; rebuild the border files first to apply a change here."""
import ast, json, os, re, sys, urllib.request, zipfile
from shapely import coverage_simplify
from shapely.geometry import shape, mapping, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'content', 'hre'))
import realm as RM  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
CLIO_URL = 'https://raw.githubusercontent.com/Seshat-Global-History-Databank/cliopatria/main/cliopatria.geojson.zip'
NUTS_URL = 'https://raw.githubusercontent.com/eurostat/Nuts2json/master/pub/v2/2021/4326/10M/nutsrg_3.json'

_src = open(os.path.join(ROOT, 'scripts', 'build_data.py')).read()
REGIONS = next(ast.literal_eval(n.value) for n in ast.parse(_src).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'REGIONS')
anchors = [(r, Point(p)) for r, ps in REGIONS.items() for p in ps]
order = list(REGIONS)
fy = lambda f: -int(f[2:]) if f.startswith('bc') else int(f)


# ---------- sources ----------
def fetch(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print('fetching', url)
        urllib.request.urlretrieve(url, path)
    return path


def load_clio():
    z = fetch(CLIO_URL, os.path.join(SRC, 'cliopatria', 'cliopatria.geojson.zip'))
    gj = os.path.join(SRC, 'cliopatria', 'cliopatria.geojson')
    if not os.path.exists(gj):
        with zipfile.ZipFile(z) as f: f.extractall(os.path.dirname(gj))
    rows = {}
    want = {t[2:] for r in RM.RULES for t in r['tokens'] if t.startswith('C:')}
    for ft in json.load(open(gj))['features']:
        p = ft['properties']
        if p['Name'] in want:
            rows.setdefault(p['Name'], []).append((p['FromYear'], p['ToYear'], ft['geometry']))
    return rows


def load_cells():
    """NUTS-3 districts of the Empire's lands and its neighbours, simplified together so neighbours share their edges"""
    d = json.load(open(fetch(NUTS_URL, os.path.join(SRC, 'nuts', 'nutsrg_3_2021_10M.json'))))
    area = box(-6, 36, 26, 58)
    ids, geoms = [], []
    for ft in d['features']:
        g = shape(ft['geometry']).buffer(0)
        if g.intersects(area):
            ids.append(ft['properties']['id']); geoms.append(g)
    geoms = list(coverage_simplify(geoms, 0.012))
    return [(i, g.buffer(0)) for i, g in zip(ids, geoms)]


CLIO, CELLS = None, None
fy_now = [None]
_clio_cache = {}


def clio(name, y):
    k = (name, y)
    if k not in _clio_cache:
        g = next((shape(geo).buffer(0) for a, b, geo in CLIO.get(name, []) if a <= y <= b), None)
        _clio_cache[k] = g
    return _clio_cache[k]


# ---------- rules ----------
def prefix_score(tokens, cid):
    """the longest prefix token matching the district: +len for a positive one, -len for an exclusion (positive wins ties)"""
    best = 0
    for t in tokens:
        if t.startswith('C:') or t.startswith('&'): continue
        neg = t.startswith('-'); p = t[1:] if neg else t
        if cid.startswith(p):
            if len(p) > abs(best) or (len(p) == abs(best) and not neg): best = -len(p) if neg else len(p)
    return best


def matches(rule, cid, piece, y):
    toks = rule['tokens']
    masks = [t[1:] for t in toks if t.startswith('&')]
    if masks and not any(cid.startswith(m) for m in masks): return False
    s = prefix_score(toks, cid)
    if s > 0: return True
    if s < 0: return False
    for t in toks:
        if t.startswith('C:'):
            g = clio(t[2:], y)
            if g is not None and piece.area > 0 and g.intersection(piece).area >= .5 * piece.area: return True
    return False


def first_prefix(table, cid):
    """the key of a {key: [prefixes]} table whose longest prefix matches"""
    best, bl = None, 0
    for k, ps in table.items():
        for p in ps:
            if cid.startswith(p) and len(p) > bl: best, bl = k, len(p)
    return best


# ---------- geometry out ----------
def regions_of(g):
    parts = list(g.geoms) if hasattr(g, 'geoms') else [g]
    big = max(parts, key=lambda p: p.area)
    rp = big.representative_point()
    inside = big.buffer(0.05)
    home = next((r for r, p in anchors if inside.contains(p) and p.distance(rp) < 8), None) \
        or min(anchors, key=lambda a: a[1].distance(big))[0]
    regs = {r for r, p in anchors if g.buffer(0.05).contains(p)}
    return [home] + sorted(regs - {home}, key=order.index)


def geo_out(g, min_area=0.002, tol=0):
    if tol: g = g.simplify(tol, preserve_topology=True)
    g = g.buffer(0)
    polys = [g] if g.geom_type == 'Polygon' else [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
    polys = [orient(p, sign=-1.0) for p in polys if p.area > min_area]
    if not polys: return None
    r = lambda c: [round(c[0], 2), round(c[1], 2)]
    out = []
    for p in polys:
        rings = [[r(c) for c in p.exterior.coords]]
        rings += [[r(c) for c in i.coords] for i in p.interiors if abs(shape({'type': 'Polygon', 'coordinates': [list(i.coords)]}).area) > min_area]
        out.append(rings)
    return {'type': 'MultiPolygon', 'coordinates': out}


def mask_of(y):
    pos = []
    for prefs, last in RM.MASK:
        if y <= last: pos += prefs
    keep = [g for cid, g in CELLS if prefix_score(pos, cid) > 0]
    return unary_union(keep).buffer(0)


# ---------- one border file ----------
def cut(fn, fc):
    y = fy(fn)
    fy_now[0] = fn
    feats = fc['features']
    blob_feats = [f for f in feats if f['properties']['name'] == RM.REALM or
                  RM.REALM in (f['properties'].get('sub'), f['properties'].get('part'))]
    if not blob_feats: return [], None
    blob = unary_union([shape(f['geometry']).buffer(0) for f in blob_feats]).buffer(0)
    rules = [r for r in RM.RULES if r['a'] <= y <= r['b']]
    tree = STRtree([g for _, g in CELLS])
    pieces = []   # [cid or None, geometry, owner]
    for i in tree.query(blob):
        cid, g = CELLS[int(i)]
        if not g.intersects(blob): continue
        p = g.intersection(blob).buffer(0)
        if p.area < 1e-5: continue
        owner = next((r['name'] for r in rules if matches(r, cid, p, y)), None)
        pieces.append([cid, p, owner])
    # what no rule took: Italy's leftovers, then the Imperial Circles, else the neighbour
    for pc in pieces:
        if pc[2]: continue
        cid = pc[0]
        if any(cid.startswith(p) for p in RM.ITALY_PREFIX):
            pc[2] = next(n for a, b, n in RM.ITALY_LEFTOVER if a <= y <= b)
        elif y >= RM.CIRCLES_FROM:
            pc[2] = first_prefix(RM.CIRCLES, cid)
    covered = unary_union([p[1] for p in pieces]) if pieces else None
    rest = blob.difference(covered).buffer(0) if covered is not None else blob
    for g in (list(rest.geoms) if hasattr(rest, 'geoms') else [rest]):
        if g.area > 1e-6: pieces.append([None, g, None])
    # leftovers join the neighbour they share most border with (repeat: a leftover may only touch other leftovers)
    for reach in [.02] * 8 + [.05, .1, .2, .4]:
        todo = [pc for pc in pieces if not pc[2]]
        if not todo: break
        owned = [pc for pc in pieces if pc[2]]
        otree = STRtree([pc[1] for pc in owned])
        for pc in todo:
            best, bl = None, 0
            for j in otree.query(pc[1].buffer(reach)):
                o = owned[int(j)]
                l = pc[1].buffer(reach).intersection(o[1]).area
                if l > bl: best, bl = o[2], l
            if best: pc[2] = best
    for pc in pieces:
        if not pc[2]:   # an island no state reaches
            c = pc[1].centroid; print("   %s: leftover island %.3f at %.2f,%.2f (%s)" % (fy_now[0], pc[1].area, c.x, c.y, pc[0])); pc[2] = RM.REALM
    members = {}
    for cid, g, owner in pieces:
        members.setdefault(owner, []).append(g)
    members = {n: unary_union(gs).buffer(0) for n, gs in members.items()}
    # a circle or leftover reduced to crumbs joins its neighbour
    rule_of = {}
    for r in rules: rule_of.setdefault(r['name'], r)
    return [(n, g, rule_of.get(n)) for n, g in members.items()], blob


def build_file(fn, fc):
    y = fy(fn)
    feats = fc['features']
    if any(f['properties'].get('realm') for f in feats) or fc.get('realms'):
        print(fn, 'already has its realm: left as it is'); return False
    in_realm = RM.REALM_YEARS[0] <= y <= RM.REALM_YEARS[1]
    # the 1650 source puts a speck called Austrian Empire in Ducal Prussia
    if fn == '1650':
        for f in feats:
            if f['properties']['name'] == 'Austrian Empire' and shape(f['geometry']).centroid.x > 19:
                pr = next(x for x in feats if x['properties']['name'] == 'Prussia')
                pr['geometry'] = geo_out(shape(pr['geometry']).buffer(0).union(shape(f['geometry']).buffer(0)))
                f['_drop'] = True
        feats[:] = [f for f in feats if not f.get('_drop')]
    members, blob = cut(fn, fc) if in_realm else ([], None)
    by_name = {f['properties']['name']: f for f in feats}
    outline_parts, not_realm = [], []
    if blob is not None:
        outline_parts.append(blob)
        feats[:] = [f for f in feats if not (f['properties']['name'] == RM.REALM or
                                             RM.REALM in (f['properties'].get('sub'), f['properties'].get('part')))]
        by_name = {f['properties']['name']: f for f in feats}
        for name, g, rule in members:
            realm_ok = rule['realm'] if rule else True
            if not realm_ok: not_realm.append(g)
            if name in by_name:   # a state the file already draws (the Swiss, Savoy, the Papal States): it grows
                f = by_name[name]
                g2 = shape(f['geometry']).buffer(0).union(g).buffer(0)
                f['geometry'] = geo_out(g2)
                if realm_ok: f['properties']['realm'] = RM.REALM
                if rule and rule['sub'] and not f['properties'].get('sub'): f['properties']['sub'] = rule['sub']
                continue
            geo = geo_out(g)
            if not geo: continue
            props = {'name': name, 'regions': regions_of(g)}
            if rule and rule['sub']: props['sub'] = rule['sub']
            if realm_ok: props['realm'] = RM.REALM
            f = {'type': 'Feature', 'properties': props, 'geometry': geo}
            feats.append(f); by_name[name] = f
    if in_realm:
        for n in RM.TAG.get(fn, []):
            f = by_name.get(n)
            if not f: raise SystemExit('%s: no %s to put in the Empire' % (fn, n))
            f['properties']['realm'] = RM.REALM
            outline_parts.append(shape(f['geometry']).buffer(0))
        if fn in RM.MASK_FILES:
            m = mask_of(y)
            for f in feats:
                p = f['properties']
                if p['name'] in RM.MASK_SKIP: continue
                g = shape(f['geometry']).buffer(0)
                if not g.intersects(m): continue
                inside = g.intersection(m).buffer(0)
                if inside.area < .03 and inside.area < .5 * g.area: continue
                p['realm'] = RM.REALM
                if inside.area < .5 * g.area: p['realm_part'] = True   # Sweden for Pomerania, Prussia, Austria with Hungary
                outline_parts.append(g if inside.area > .97 * g.area else inside)
        if outline_parts:
            ol = unary_union(outline_parts).buffer(0)
            if not_realm: ol = ol.difference(unary_union(not_realm)).buffer(0)
            # close the hairline gaps between pieces cut from different sources
            ol = ol.buffer(.03).buffer(-.03)
            # the Empire had no holes: a gap in the source (Silesia in 1783) or an enclave is inside it
            polys = [ol] if ol.geom_type == 'Polygon' else list(ol.geoms)
            ol = unary_union([Polygon(p.exterior) for p in polys])
            fc['realms'] = {RM.REALM: {'from': RM.REALM_YEARS[0], 'to': RM.REALM_YEARS[1], 'outline': geo_out(ol, .01, .01)}}
    # the Habsburgs' lands as one country
    hb = RM.HABSBURG.get(fn)
    if hb is not None:
        for f in feats:
            p = f['properties']
            if p['name'] in hb or p.get('sub') == 'Spanish Habsburg' or p.get('part') == 'Spanish Habsburg':
                p['sub'] = RM.HABSBURG_GROUP
                if p.get('part') == 'Spanish Habsburg': del p['part']
    if fn == '1700':   # Charles II died in 1700: Spain to the Bourbons, Franche-Comté French since 1678
        for f in feats:
            p = f['properties']
            if p['name'] == 'Spain':
                p.pop('sub', None); p.pop('part', None)
            elif p['name'] == 'Franche-Comté': p['sub'] = 'France'
            elif p.get('sub') == 'Spanish Habsburg': p['sub'] = 'Spain'
    return True


def new_file(fn, base):
    fc = json.load(open(os.path.join(OUT, 'borders_%s.json' % base)))
    if fn == '1516':   # Castile, Aragon and Navarre under one king; Aragon's Italian kingdoms apart
        feats = fc['features']
        get = lambda n: next(f for f in feats if f['properties']['name'] == n)
        crowns = unary_union([shape(get(n)['geometry']).buffer(0) for n in ('Castille', 'Aragón', 'Navarre')]).buffer(0)
        italy = {'Naples': ['ITF'], 'Sicily': ['ITG1'], 'Sardinia': ['ITG2']}
        out = [f for f in feats if f['properties']['name'] not in ('Castille', 'Aragón', 'Navarre')]
        for n, prefs in italy.items():
            m = unary_union([g for cid, g in CELLS if any(cid.startswith(p) for p in prefs)]).buffer(.15)
            part = crowns.intersection(m).buffer(0)
            crowns = crowns.difference(m).buffer(0)
            if part.area > .01: out.append({'type': 'Feature', 'properties': {'name': n, 'regions': regions_of(part)}, 'geometry': geo_out(part)})
        out.append({'type': 'Feature', 'properties': {'name': 'Spain', 'regions': regions_of(crowns)}, 'geometry': geo_out(crowns)})
        fc['features'] = out
    return fc


def manchus_1640(fc):
    """The 1640 year is copied from 1600, before the Manchus: give them what they held by 1640 (Liaodong from 1621,
    the Qing name from 1636), the part of the 1650 Manchu Empire north of the Great Wall that 1600 draws as Ming."""
    feats = fc['features']
    if any(f['properties']['name'] == 'Manchu Empire' for f in feats): return False
    later = json.load(open(os.path.join(OUT, 'borders_1650.json')))['features']
    q = next(f for f in later if f['properties']['name'] == 'Manchu Empire')
    qing = shape(q['geometry']).buffer(0)
    ming = next(f for f in feats if f['properties']['name'] == 'Ming Chinese Empire')
    mg = shape(ming['geometry']).buffer(0)
    north = box(117.5, 40.4, 150, 60).union(box(120.5, 38.6, 150, 60))   # beyond Shanhai Pass, Liaodong to the Amur
    part = mg.intersection(qing).intersection(north).buffer(0)
    if part.area < 1: return False
    ming['geometry'] = geo_out(mg.difference(part).buffer(0))
    feats.append({'type': 'Feature', 'properties': {'name': 'Manchu Empire', 'regions': q['properties']['regions']},
                  'geometry': geo_out(part)})
    return True


def main():
    global CLIO, CELLS
    CLIO = load_clio()
    CELLS = load_cells()
    tl = json.load(open(os.path.join(OUT, 'timeline.json')))
    files = tl['borderFiles']
    for fn, base in RM.NEW_FILES.items():
        if fn not in files: raise SystemExit('timeline.json lacks %s: run scripts/build_data.py first' % fn)
    # the new years first, from their base files as they come from scripts/build_data.py
    made = {}
    for fn, base in RM.NEW_FILES.items():
        path = os.path.join(OUT, 'borders_%s.json' % fn)
        if not os.path.exists(path):
            if json.load(open(os.path.join(OUT, 'borders_%s.json' % base))).get('realms'):
                raise SystemExit('borders_%s.json is already cut: rebuild it before making %s from it' % (base, fn))
            made[fn] = new_file(fn, base)
    p1640 = os.path.join(OUT, 'borders_1640.json')
    fc = made.get('1640') or json.load(open(p1640))
    if manchus_1640(fc) and '1640' not in made:
        with open(p1640, 'w') as fo: json.dump(fc, fo, ensure_ascii=False, separators=(',', ':'))
    todo = [f for f in files if (RM.REALM_YEARS[0] <= fy(f) <= RM.REALM_YEARS[1] and fy(f) >= 1000) or f in RM.HABSBURG]
    for fn in todo:
        path = os.path.join(OUT, 'borders_%s.json' % fn)
        fc = made.get(fn) or json.load(open(path))
        if build_file(fn, fc):
            with open(path, 'w') as fo: json.dump(fc, fo, ensure_ascii=False, separators=(',', ':'))
            ms = sorted({f['properties']['name'] for f in fc['features'] if f['properties'].get('realm')})
            print('%s: %d states in the Empire: %s' % (fn, len(ms), ', '.join(ms)))


if __name__ == '__main__':
    main()
