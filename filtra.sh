# ús: filtra.sh entrada.osm.pbf sortida.osm.pbf   (cal osmium-tool)
osmium tags-filter -O -o "$2" "$1" \
 n/place=city,town,village,hamlet,suburb,isolated_dwelling n/natural=peak,saddle,spring,volcano n/mountain_pass=yes nwr/tourism=alpine_hut,wilderness_hut n/amenity=shelter \
 w/highway=motorway,motorway_link,trunk,trunk_link,primary,primary_link,secondary,secondary_link,tertiary,tertiary_link,unclassified,residential,living_street,pedestrian,service,road,track,path,footway,bridleway,steps,cycleway,via_ferrata \
 w/waterway=river,stream,canal wr/waterway=riverbank wr/natural=water,glacier,wood,scree,bare_rock,rock,wetland,grassland,heath,scrub,sand,shingle,fell w/natural=cliff,arete,ridge \
 wr/landuse=forest,residential,commercial,industrial,retail,meadow,reservoir w/railway=rail,narrow_gauge,light_rail,funicular w/aerialway=cable_car,gondola,chair_lift,mixed_lift,drag_lift \
 wr/leisure=nature_reserve wr/boundary=national_park r/admin_level=2,4
