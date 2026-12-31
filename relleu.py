"""El relleu al dia. ús: relleu.py site treball web   (es crida després d'empaqueta.py --tanca)
Mapterhorn publica de tant en tant una versió nova del relleu. Si ha canviat, es compara amb el dels paquets que ja són als mòbils i se'n
publica només el que és diferent de debò: un paquet petit per zona, que l'app posa a sobre del que té. Si no ha canviat, es torna a publicar el d'abans."""
import sys, os, io, json, math, time, struct, hashlib, subprocess, shutil, urllib.request
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from pmtiles.reader import Reader, MmapSource, all_tiles
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid, tileid_to_zxy
TALL = 6 << 20; MAX = 940e6; LLINDAR = 1.0; BASE = 1
# la versió de Mapterhorn dels paquets de la v29 ençà (23 de desembre del 2026) i d'on es baixen. Si es refan, cal canviar-ho i apujar BASE
CLAU0 = '4bf586b043f7619d9a9442b43c163f36'; PAQ = 'https://github.com/daniroes/rutes-i-cims/releases/download/mapes/'
MH = os.environ.get('MAPTERHORN', 'https://download.mapterhorn.com/'); Z = {'catalunya': 'Catalunya', 'pirineus': 'Pirineus', 'alps': 'Alps'}
DOL = {'nom': 'Dolomites i Tarvisio', 'bb': [11.95, 46.0, 14.65, 47.05], 'pol': None}   # és un bocí dels Alps
AQUI = os.path.dirname(os.path.abspath(__file__)); diu = lambda *a: print(time.strftime('%H:%M:%S'), 'relleu:', *a, flush=True)
def agafa(u, n=5):
    for k in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'rutes-i-cims (github.com/daniroes)'}), timeout=60).read()
        except Exception as e:
            if k == n - 1 or getattr(e, 'code', 0) == 404: raise
            time.sleep(5 * 2 ** k)
def alt(b): q = np.asarray(Image.open(io.BytesIO(b)).convert('RGB')).astype(np.float32); return q[..., 0] * 256 + q[..., 1] + q[..., 2] / 256 - 32768
def compara(t):   # quants metres canvia el tros: el valor que només supera l'1 % dels punts
    i, a, b = t
    if a == b: return i, 0.
    A, B = alt(a), alt(b)
    if A.shape != B.shape: return i, 1e4
    return i, float(np.percentile(np.abs(A - B), 99))
class Tros:   # el relleu de dins d'un paquet .ricmapa
    def __init__(s, cami):
        f = open(cami, 'rb'); assert f.read(6) == b'RICM1\n'; n = struct.unpack('<I', f.read(4))[0]; s.j = json.loads(f.read(n)); o = 10 + n
        for p in s.j['parts']:
            if p['k'] == 'h': s.o, s.n = o, p['len']
            o += p['len']
        m = MmapSource(f); s.get = lambda a, b: m(s.o + a, b)
def baixa(u, o):
    if not os.path.exists(o): subprocess.run(['curl', '-fsSL', '--retry', '6', '--retry-delay', '15', '--retry-all-errors', '-o', o + '.part', u], check=True); os.replace(o + '.part', o)
def nous(id_, t):   # [puntuació, zxy, bytes] dels trossos que han canviat
    vell = f'{t}/{id_}.ricmapa'; baixa(PAQ + Z[id_] + '.ricmapa', vell); V = Tros(vell); bb = Reader(V.get).header(); nou = f'{t}/{id_}-h.pmtiles'
    zona = [f'--region={AQUI}/alps.geojson'] if id_ == 'alps' else ['--bbox=' + ','.join(str(bb[k] / 1e7) for k in ('min_lon_e7', 'min_lat_e7', 'max_lon_e7', 'max_lat_e7'))]
    subprocess.run([t + '/pmtiles', 'extract', MH + 'planet.pmtiles', nou, *zona, '--maxzoom=12', '--quiet'], check=True); g = open(nou, 'rb'); N = {}
    for zxy, d in all_tiles(MmapSource(g)): N[zxy] = d
    R = []; n = falten = 0
    def parells():
        nonlocal n, falten
        for zxy, d in all_tiles(V.get):
            n += 1
            if zxy in N: yield zxy, d, N[zxy]
            else: falten += 1
    with ProcessPoolExecutor() as ex:
        for zxy, s in ex.map(compara, parells(), chunksize=32):
            if s >= LLINDAR: R.append((s, zxy, N[zxy]))
    if falten > n * .02: raise SystemExit(f'{id_}: falten {falten} trossos de {n} al relleu nou')
    diu(id_, n, 'trossos,', len(R), 'canviats,', round(sum(len(r[2]) for r in R) / 1e6, 1), 'MB'); cap = {'nom': V.j['nom'], 'bb': V.j['bb'], 'pol': V.j.get('pol')}; g.close(); os.remove(vell); os.remove(nou); return R, cap
def dins(zxy, bb):
    z, x, y = zxy; N = 2 ** z; X = lambda lo: (lo + 180) / 360 * N; Y = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * N
    return x + 1 > X(bb[0]) and x < X(bb[2]) and y + 1 > Y(bb[3]) and y < Y(bb[1])
def escriu(R, o):
    with open(o, 'wb') as f:
        w = Writer(f)
        for _, zxy, d in sorted(R, key=lambda r: zxy_to_tileid(*r[1])): w.write_tile(zxy_to_tileid(*zxy), d)
        z = [r[1][0] for r in R]; from pmtiles.tile import TileType, Compression
        w.finalize({'tile_type': TileType.WEBP, 'tile_compression': Compression.NONE, 'min_zoom': min(z), 'max_zoom': max(z), 'min_lon_e7': int(-180e7), 'min_lat_e7': int(-85e7), 'max_lon_e7': int(180e7), 'max_lat_e7': int(85e7), 'center_zoom': 0, 'center_lon_e7': 0, 'center_lat_e7': 0}, {'attribution': 'Mapterhorn, mapterhorn.com/attribution'})
def parteix(id_, cap, o, v, ver, site):
    n = os.path.getsize(o); ph = hashlib.sha256(open(o, 'rb').read()).hexdigest(); t = json.dumps({'id': id_, **cap, 'data': time.strftime('%Y-%m-%d', time.gmtime(v)), 'v': v, 'sol': 'h', 'hb': BASE, 'font': f'Relleu: Mapterhorn {ver}, mapterhorn.com/attribution', 'parts': [{'k': 'h', 'len': n}]}, ensure_ascii=False, separators=(',', ':')).encode()
    c = b'RICM1\n' + struct.pack('<I', len(t)) + t; d = f'{site}/{id_}-h'; os.makedirs(d); h = hashlib.sha256(); k = 0
    with open(o, 'rb') as g:
        b = c + g.read(TALL - len(c))
        while b: h.update(b); open(f'{d}/{k:03d}.bin', 'wb').write(b); k += 1; b = g.read(TALL)
    return {'v': v, 'bytes': len(c) + n, 'peces': k, 'sha256': h.hexdigest(), 'ph': ph}
def copia(vell, web, tmp):   # el que ja hi ha publicat, tal com és
    for id_, x in vell['L'].items():
        h = hashlib.sha256(); os.makedirs(f'{tmp}/{id_}-h')
        for k in range(x['peces']): b = agafa(f'{web}/{id_}-h/{k:03d}.bin?{x["v"]}'); h.update(b); open(f'{tmp}/{id_}-h/{k:03d}.bin', 'wb').write(b)
        if h.hexdigest() != x['sha256']: raise RuntimeError(id_ + ': la còpia no quadra')
    return vell
def fes(tmp, t, web, vell, lliure):
    J = json.loads(agafa(MH + 'download_urls.json')); clau = next(i['md5sum'] for i in J['items'] if i['name'] == 'planet.pmtiles'); ver = J['version']; diu('Mapterhorn', ver, clau[:8])
    if clau == CLAU0: diu('és el mateix que ja porten els mapes'); return {'b': BASE, 'k': clau, 'ver': ver, 'L': {}}
    if vell and vell.get('k') == clau and vell.get('b') == BASE:
        try: r = copia(vell, web, tmp); diu('igual que el mes passat'); return r
        except Exception as e: diu('no s\'ha pogut copiar:', e); shutil.rmtree(tmp); os.makedirs(tmp)
    if not os.path.exists(t + '/pmtiles'):
        u = 'https://github.com/protomaps/go-pmtiles/releases/download/v1.31.2/go-pmtiles_1.31.2_Linux_x86_64.tar.gz'; baixa(u, t + '/pm.tgz'); subprocess.run(['tar', 'xzf', t + '/pm.tgz', '-C', t, 'pmtiles'], check=True)
    T = {i: nous(i, t) for i in Z}; T['dolomites'] = ([x for x in T['alps'][0] if dins(x[1], DOL['bb'])], DOL); tot = lambda s: sum(len(r[2]) for R, _ in T.values() for r in R if r[0] >= s); s = LLINDAR
    while tot(s) * 1.01 > lliure and s < 1e4: s *= 1.25   # si no hi cap tot, primer el que canvia més
    if s > LLINDAR: diu(f'no hi cap tot: només el que canvia més de {s:.1f} m')
    L = {}; ara = int(time.time())
    for i, (R, cap) in T.items():
        R = [r for r in R if r[0] >= s]
        if not R: continue
        o = f'{t}/{i}-n.pmtiles'; escriu(R, o); a = (vell or {}).get('L', {}).get(i); ph = hashlib.sha256(open(o, 'rb').read()).hexdigest(); v = a['v'] if a and a.get('ph') == ph and vell.get('b') == BASE else ara
        L[i] = parteix(i, cap, o, v, ver, tmp); os.remove(o); diu(i, len(R), 'trossos', round(L[i]['bytes'] / 1e6, 1), 'MB')
    return {'b': BASE, 'k': clau, 'ver': ver, 'L': L}
if __name__ == '__main__':
    site, t, web = sys.argv[1:4]; f = site + '/mapes.json'; M = json.load(open(f)); tmp = t + '/relleu'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp); vell = None
    try: vell = json.loads(agafa(f'{web}/mapes.json?{int(time.time())}')).get('r')
    except Exception as e: diu('sense versió anterior:', e)
    try: r = fes(tmp, t, web, vell, MAX - sum(x['bytes'] for x in M['L'].values()))
    except BaseException as e:   # el relleu no ha d'aturar mai els mapes: si falla, es queda el que hi havia
        diu('HA FALLAT:', repr(e)); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp); r = None
        if vell and vell.get('L'):
            try: r = copia(vell, web, tmp)
            except Exception as e2: diu('tampoc la còpia:', e2); shutil.rmtree(tmp); os.makedirs(tmp); r = None
    if r:
        for d in os.listdir(tmp): shutil.move(f'{tmp}/{d}', f'{site}/{d}')
        M['r'] = r; json.dump(M, open(f + '.nou', 'w'), separators=(',', ':')); os.replace(f + '.nou', f)
    diu('fet:', json.dumps(r)[:600])
