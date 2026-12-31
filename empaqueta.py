"""Empaqueta el mapa d'una zona com el vol l'app: «RICM1», llargada del text, un text JSON i els trossos (PMTiles). Partit en peces de 6 MB."""
import sys, json, struct, os, time, urllib.request, hashlib, datetime as D
TALL = 6 << 20
def paquet(id_, nom, data, bb, pol, o, site):
    v = int(D.datetime.fromisoformat(data.replace('Z', '+00:00')).timestamp()); n = os.path.getsize(o)
    with open(o, 'rb') as g: assert g.read(7) == b'PMTiles', 'no es un PMTiles'
    j = {'id': id_, 'nom': nom, 'data': data[:10], 'v': v, 'sol': 'o', 'bb': [float(x) for x in bb.split(',')], 'pol': None if pol == '-' else json.load(open(pol))['geometry']['coordinates'][0],
         'font': 'Mapa i camins: OpenStreetMap (ODbL), via Geofabrik', 'parts': [{'k': 'o', 'len': n}]}
    t = json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode(); cap = b'RICM1\n' + struct.pack('<I', len(t)) + t; tot = len(cap) + n; os.makedirs(f'{site}/{id_}', exist_ok=True); h = hashlib.sha256()
    with open(o, 'rb') as g:
        b = cap + g.read(TALL - len(cap)); k = 0
        while b: h.update(b); open(f'{site}/{id_}/{k:03d}.bin', 'wb').write(b); k += 1; b = g.read(TALL)
    json.dump({'v': v, 'data': data[:10], 'bytes': tot, 'peces': k, 'sha256': h.hexdigest()}, open(f'{site}/{id_}.json', 'w')); print(id_, round(tot / 1e6, 1), 'MB,', k, 'peces')
def tanca(site, data, web):
    L = {i: json.load(open(f'{site}/{i}.json')) for i in ('catalunya', 'pirineus', 'alps', 'dolomites')}
    MIN = {'catalunya': 60e6, 'pirineus': 80e6, 'alps': 380e6, 'dolomites': 45e6}; vell = {}
    try: vell = json.load(urllib.request.urlopen(web + '?' + str(int(time.time())), timeout=30))['L']
    except Exception as e: print('sense versio anterior:', e)
    for i, x in L.items():
        m = max(MIN[i], .85 * vell.get(i, {}).get('bytes', 0))
        if x['bytes'] < m: raise SystemExit(f"{i}: nomes {x['bytes'] / 1e6:.0f} MB, massa petit. No es publica")
        os.remove(f'{site}/{i}.json')
    tot = sum(x['bytes'] for x in L.values())
    if tot > 960e6: raise SystemExit(f'{tot / 1e6:.0f} MB: no hi cap, a GitHub Pages')
    json.dump({'v': min(x['v'] for x in L.values()), 'data': data[:10], 'tall': TALL, 'L': L}, open(f'{site}/mapes.json', 'w'), separators=(',', ':')); print(open(f'{site}/mapes.json').read())
if sys.argv[1] == '--tanca': tanca(*sys.argv[2:5])
else: paquet(*sys.argv[1:8])
