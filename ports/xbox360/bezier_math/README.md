# Rotaie Bézier originali Petari

Gate successivo alla matematica e ai record Tunable, già verificati PPC32 in Xenia. Compila l'intero TU originale `native/petari/src/Game/Map/BezierRail.cpp` di Nebula GPL-3.0 fissato `4f40d958b58e6d96e5063c68abd56e605c601869`, e collega il vero `RailPart.cpp` dal provider esistente. Riusati `galaxy_native_math`, `galaxy_petari_math`, `galaxy_native_tunable`, script per-oggetto di rimappatura libm e staging dell'unico attributo di allineamento ELF. Nessuna riscrittura di matematica o nuovi provider falsi.

L'oracolo sintetico usa P0=(0,0), P1=(1,0), P2=(2,1), P3=(3,3), quindi curva esatta (3t,3t²,0), velocità (3,6t,0). L'integrale analitico usuale della velocità è `1.5*t*sqrt(1+4*t²) + 0.75*asinh(2*t)`. **Il codice originale dimezza deliberatamente il peso dei due estremi** nella quadratura Simpson, per conservare le coordinate già misurate sulle rotaie: l'oracolo sottrae `(t/20)*(3+3*sqrt(1+4*t²))/6` al vero integrale, con tolleranza 2/1024 per approssimazione e quantizzazione della lunghezza, e verifica valori multipli esatti di 1/1024. Non correggere questa peculiarità stock per ottenere l'integrale ordinario: cambierebbe le coordinate di gioco. A t=0.0625 l'integrale ordinario è circa 0.187987, il risultato stock 0.184570.

Verificati 17 campioni di posizione/velocità, lunghezza quantizzata, parametro inverso, nearest point, dispatch reale delle funzioni RailPart verso BezierRailPart, caso segmento degenerato e lettura dei cinque record di tuning originali (valori attuali uguali ai valori stock, nessun setter). Oggetti curva su stack per non falsificare l'allocatore del gioco: i costruttori del contenitore completo BezierRail e le funzioni che dipendono da Table/scene sono lasciati nel TU originale, esclusi dal link con GC delle sezioni per il gate.

**Risultato host:** GCC/G++14 UBSan, link separato (veri due TU rail, vero Tunable.cpp, math/libm), passato. Lunghezza stock `4.355469` (esatto 4.35546875). GNU nm non ha trovato import libm da rimappare nei due TU rail su host, quindi il remapper verificato non ha modificato gli oggetti; se il target emette chiamate a floor/floorf il remapper le isola nel provider esistente. Marker:

`GALAXY_BEZIER_RAIL PASS: 17 analytic curve samples, velocity, quantized length=4.355469, nearest, dispatch, 5 stock records`

```sh
cmake -S ports/xbox360/bezier_math -B build/bezier-math \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/bezier-math
```

Per host `-DGALAXY_MATH_HOST=ON`, senza toolchain. Artefatto previsto `galaxy_bezier_rail_probe.xex`: compilazione/esecuzione PPC32 non ancora verificata.

Sparse add al checkout già usato per Petari/Tunable:
`native/petari/src/Game/Map/BezierRail.cpp`,
`native/petari/include/Game/Util/{MathUtil,Table,PlacementUtil,StringUtil}.hpp`,
`native/petari/include/{NebulaGpu.h,ModelFileNumbers.h,NebulaGpuTypes.h}`,
`native/math/include/nebula_color.h`,
`native/include/{nebula_game_api.h,nebula_frame_list.h,nebula_limits.h}`,
`runtime/src/render/materials/nebula_limits.hlsli` (solo limiti numerici, non asset/shader compilato).
Nessun asset del gioco, nessuna modifica al manifest/workflow, nessun lancio.
