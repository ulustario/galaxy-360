# Server collisione originale

Usa KCollision.cpp, KCollisionPlus.cpp, Table.cpp **interi e originali** del pin Nebula GPL-3.0 `4f40d958b58e6d96e5063c68abd56e605c601869`. Compila e riusa i provider già verificati MathUtil, libm e la sezione Tunable. Il costruttore reale crea una Table; il probe rilascia tale Table (il tipo originale non la distrugge). Il modello native KCLFile viene passato al vero setModel, lo stesso percorso di DynamicCollisionObj. Nessuna emulazione logica, nessun asset del gioco, nessun NCOL malformato. Gli import non raggiunti legati a scene/camera o file serializzati rimangono esclusi tramite GC delle sezioni e non sono simulati.

Il triangolo sintetico è (0,0,0)/(4,0,0)/(0,4,0) con una foglia octree reale e una lista prismatica. Verifiche geometriche indipendenti: ricostruzione delle tre posizioni, nove campioni di point hit (profondità 0.5), arrow hit (frazione 0.5), sphere hit (penetrazione 0.25), miss per lato/opposto/fuori spessore, AABB area, distanza sul bordo e sul vertice. Le due ultime usano rispettivamente sqrt(0.25-0.01)-0.25 e sqrt(0.25-0.02)-0.25. Il test non inventa un comportamento fuori dalle precondizioni stock.

**Host GCC14/G++14 UBSan**: TU separati compilati, GNU nm/objcopy remap verifica nessun import libm diretto nei tre nuovi TU, link e runtime exit0. Marker `GALAXY_KCOLLISION PASS: native triangle, prism, octree, 9 point/arrow/sphere samples, area, edge and corner`. Target PPC32 Xenia da eseguire.

```sh
cmake -S ports/xbox360/kcollision -B build/kcollision \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/kcollision
```

Per host GNU ELF `-DGALAXY_MATH_HOST=ON`. Target `galaxy_kcollision_probe.xex`.

Sparse aggiuntivo al gate MathUtil/Bezier:
- native/petari/src/Game/Map/{KCollision,KCollisionPlus}.cpp
- native/petari/src/Game/Util/Table.cpp
- native/petari/include/Game/Map/{KCollision,CollisionCode,CollisionDirector}.hpp
- native/petari/include/Game/Camera/CameraPolygonCodeUtil.hpp
- native/petari/include/Game/NameObj/NameObj.hpp
- native/petari/include/Game/Util/{NameIndex,Functor,HashUtil}.hpp
- native/include/{nebula_prelude,nebula_float_cast,nebula_format}.h
- tools/test_driver/test_actions.h (incluso da nebula_game_api.h quando abilitato)

Nessuna modifica alla sorgente originale salvo l'allineamento Tunable già verificato nei gate precedenti, nessun workflow avviato. Restano conversione NCOL/NTBL reale, collisioni da stage e integrazione movimento/camera.
