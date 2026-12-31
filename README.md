# Mapes d'OpenStreetMap per a Rutes i cims

Mapa i camins, amb la dificultat (`sac_scale`), de Catalunya, els Pirineus i els Alps, refets cada mes per a [Rutes i cims](https://github.com/daniroes/rutes-i-cims).

- `fes.sh`: baixa els extractes de [Geofabrik](https://download.geofabrik.de), hi deixa només el que surt al mapa (`filtra.sh`) i en fa trossos vectorials amb [Planetiler](https://github.com/onthegomap/planetiler) (`mapa.yml`).
- `empaqueta.py`: ho parteix en peces de 6 MB i en fa l'índex, `mapes.json`. Si una zona surt molt més petita que la d'abans, no es publica.
- `relleu.py`: si [Mapterhorn](https://mapterhorn.com) ha publicat un relleu nou, el compara amb el dels mapes que ja són als mòbils i en publica només els trossos que canvien d'un metre o més.
- GitHub Actions ho fa el dia 3 de cada mes i ho deixa a GitHub Pages. `historial.csv`: cada mapa publicat.

© col·laboradors d'[OpenStreetMap](https://www.openstreetmap.org/copyright), llicència ODbL. Relleu: [Mapterhorn](https://mapterhorn.com/attribution).
