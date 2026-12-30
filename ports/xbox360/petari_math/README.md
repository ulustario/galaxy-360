# Oggetti matematici reali Petari (PPC32 big-endian)

Questo archivio seleziona i due TU **originali** del Nebula fissato (`4f40d958b58e6d96e5063c68abd56e605c601869`), senza ricopiare codice o dati:

- `native/petari/src/Game/Particle/ParticleMath.cpp`: matrici di orientamento, rotazioni angoli s16, split scala/rotazione/traslazione, interpolazione Hermite delle chiavi delle particelle.
- `native/petari/src/Game/Map/RailPart.cpp`: percorso lineare, proiezione e lunghezza, caso segmento degenerato. I rami Bezier e le allocazioni originali rimangono nel TU ma non sono esercitati né fittiziamente risolti: linker GC delle sezioni per questo gate.

I due TU sono compilati in oggetti veri, il gate C++ richiama i loro simboli effettivi. Le sole tre librerie OBJECT del gate (due originali + il piccolo consumer `geometry_calls.cpp`) vengono trasformate con GNU objcopy. Lo script confronta gli import e le definizioni globali prima/dopo, rimappa soltanto gli esatti simboli libm effettivamente importati e rifiuta varianti ABI non coperte (long double, `__sincos*`). Nessuna macro globale sulle chiamate C++, nessun `--wrap` sull'intero eseguibile o sulle librerie host. Le funzioni private `galaxy_nebula_sincos[f]` inoltrano ai due componenti originali della libm isolata e risolvono la fusione automatica del compilatore; sqrt e altre primitive non toccate.

**Host verificato** con GCC/G++14 UBSan e link separato in sette unità reali. GNU nm ha trovato zero import libm da rimappare nei due TU originali, e **sincosf** nel consumer della classe geometrica originale `Rot3f::setEulerX` (più la coppia built-in equivalente a UiCommon). Objcopy ha sostituito quell'import con `galaxy_nebula_sincosf`, verificando nessun altro delta; test 257 angolazioni e bit uguali alla libm privata originale, oltre a rotazioni, curve, scala degenerata e segmenti lineari, marker `GALAXY_PETARI_MATH PASS: original particle and rail objects, Hermite, geometry private libm`.

Rilevanza per l'integrazione successiva: il codice originale di `native/math/include/nebula_geometry.hpp` usa libm in `Angle::libSin/libCos`, `Rot3f::setEulerX/Y/Z`, rotazioni quaternion/Slerp; `native/petari/include/Game/Ui/UiCommon.hpp` invoca esplicitamente `__builtin_sinf/cosf`; `Game/Util/MathUtil.cpp` contiene fmod e `Game/Map/BezierRail.cpp` floor per quantizzare la lunghezza. Questi ultimi TU non sono ancora nel gate, richiedono le effettive dipendenze gioco. L'inventario dei simboli a link completo dovrà rilevare anche funzioni libm ulteriori non coperte dalla lista del modulo originale. Non si introduce un allocatore globale e non si cambia la semantica dei dati.

```sh
cmake -S ports/xbox360/petari_math -B build/petari-math \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/petari-math
```

Per host usare `-DGALAXY_MATH_HOST=ON` senza toolchain. Il compilatore e linker target xsdk e il marker guest Xenia restano da verificare. Nessuna risorsa gioco, shader, audio o SDK proprietario incluso.
