#!/bin/bash
# Mapa i camins d'OpenStreetMap per a «Rutes i cims»: Catalunya, Pirineus i Alps, amb la dificultat dels camins.
# Baixa els extractes de Geofabrik, en fa trossos vectorials amb Planetiler i els deixa a site/, partits en peces de 6 MB.
# El relleu ja és al mòbil: només si Mapterhorn en publica un de nou, relleu.py hi afegeix els trossos que han canviat.
set -eo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; T="${TREBALL:-$AQUI/treball}"; S="${SITE:-$AQUI/site}"; MEM="${MEM:-10g}"; JAVA="${JAVA:-java}"; GF=https://download.geofabrik.de/europe
WEB=https://daniroes.github.io/rutes-i-cims-mapes; mkdir -p "$T"; rm -rf "$S"; mkdir -p "$S"; cd "$T"; cp "$AQUI/mapa.yml" .
diu() { echo "$(date +%H:%M:%S) $*"; }
porta() { [ -s "$2" ] && return 0; curl -fsSL --retry 6 --retry-delay 20 --retry-all-errors -A 'rutes-i-cims (github.com/daniroes)' -o "$2.part" "$1"; mv "$2.part" "$2"; }
porta https://github.com/onthegomap/planetiler/releases/download/v0.11.2/planetiler.jar planetiler.jar
porta https://osmdata.openstreetmap.de/download/water-polygons-split-4326.zip aigua.zip; diu "eines a punt"
DATA=""
# cada extracte es filtra de seguida i s'esborra: així no s'omple el disc
regio() { local n; n=$(basename "$1"); [ -s "$n.f.pbf" ] && return 0; porta "$GF/$1/$n-latest.osm.pbf" "$n.osm.pbf"
  local d; d=$(osmium fileinfo -g header.option.osmosis_replication_timestamp "$n.osm.pbf" 2>/dev/null || true); [ -n "$d" ] && { [ -z "$DATA" ] || [[ "$d" < "$DATA" ]]; } && DATA="$d"
  bash "$AQUI/filtra.sh" "$n.osm.pbf" "$n.f.pbf"; rm -f "$n.osm.pbf"; diu "$1 $(du -m "$n.f.pbf" | cut -f1) MB"; }
if [ ! -s pir.pbf ]; then L=(); for r in spain/cataluna spain/aragon spain/navarra spain/pais-vasco spain/valencia andorra france/aquitaine france/midi-pyrenees france/languedoc-roussillon; do regio $r; L+=("$(basename $r).f.pbf"); done; osmium merge -O -o pir.pbf "${L[@]}"; rm -f "${L[@]}"; fi
[ -s alps.pbf ] || { regio alps; mv alps.f.pbf alps.pbf; }
[ -n "$DATA" ] || DATA="$(date -u +%FT00:00:00Z)"; diu "dades del $DATA"
mapa() { # id, nom, fitxer, límits, polígon
  "$JAVA" -Xmx$MEM -jar planetiler.jar generate-custom --schema=mapa.yml --pbf="$3" --bounds="$4" --minzoom=5 --maxzoom=13 --output="$1.pmtiles" --force --nodemap-type=sparsearray --storage=mmap > "$1.log" 2>&1 || { tail -40 "$1.log"; exit 1; }
  python3 "$AQUI/empaqueta.py" "$1" "$2" "$DATA" "$6" "$5" "$1.pmtiles" "$S"; rm -f "$1.pmtiles"; diu "$1 fet"; }
mapa catalunya Catalunya pir.pbf 0.1,40.5,3.4,42.95 - 0.1,40.5,3.4,42.95
mapa pirineus Pirineus pir.pbf -2.1,41.9,3.4,43.4 - -2.1,41.9,3.4,43.4
mapa alps Alps alps.pbf 5,43.4,16.6,48.3 "$AQUI/alps.geojson" 5.0,43.4,16.77,48.41
mapa dolomites 'Dolomites i Tarvisio' alps.pbf 11.95,46.0,14.65,47.05 - 11.95,46.0,14.65,47.05
# si alguna zona ha sortit molt més petita que la d'abans, alguna cosa ha fallat: no es publica
python3 "$AQUI/empaqueta.py" --tanca "$S" "$DATA" "$WEB/mapes.json"; touch "$S/.nojekyll"
# si el relleu falla, els mapes es publiquen igualment
rm -f ./*.pbf; python3 -m pip install -q --break-system-packages pmtiles numpy pillow || true; python3 "$AQUI/relleu.py" "$S" "$T" "$WEB" || diu "sense relleu"
diu "tot fet: $(du -sm "$S" | cut -f1) MB"
