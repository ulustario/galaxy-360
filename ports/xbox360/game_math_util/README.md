# Primitivi collisione e movimento originali MathUtil

Archivia il **TU originale completo** `native/petari/src/Game/Util/MathUtil.cpp`, pin Nebula GPL-3.0 `4f40d958b58e6d96e5063c68abd56e605c601869`. Riusa matematica privata e remapper per-oggetto di Petari, senza sostituire i corpi MR o introdurre simulatori. Le funzioni pura geometria/urto costituiscono provider reali, usati anche da rotaie, collisioni e movimento:

- proiezione su retta/segmento, intersezione segmento-sfera e raggio-piano;
- rimbalzo singolo e verticale/orizzontale, riflessione con soglia, normalizzazione;
- `MR::mod` (usato anche da rotaie chiuse), andamento ease-in-out, rotazione quaternion.
- il TU contiene anche la costante originale `gZeroVec`, utile ad altri game object.

Le funzioni con dipendenze su GameSystem/RNG/scene, MtxUtil ecc. rimangono nel TU originale; il gate seleziona sezioni indipendenti via GC in link, non inserisce finte implementazioni. Non viene esercitato ancora KCollision completo né il costruttore RailRider.

**Semantica stock preservata:** la tangenza al cilindro proiettato sul segmento è inclusiva, ma oltre gli estremi i due rami hanno confronto stretto; il test verifica entrambi. Il raggio-piano usa il verso della normale; il gate usa direzioni non parallele e segmenti non degeneri, per non inventare un comportamento per le precondizioni del codice originale. Nessuna correzione di formule o ottimizzazione.

**Verificato host GCC/G++14 UBSan**: originale MathUtil.cpp linkato insieme ai veri TU math/libm e provider sincos privato. GNU nm ha trovato `sincosf` nel TU, rimappato esattamente a `galaxy_nebula_sincosf` lasciando gli altri simboli intatti. Oltre alle intersezioni e urti, 201 moduli positivi/negativi bit-uguali alla libm privata, 41 rotazioni reali `MR::makeQuatRotateRadian` confrontate con valori analitici e bit della libm privata. Marker:

`GALAXY_GAME_MATH_UTIL PASS: original projections, sphere/plane hits, rebound, normalize, modulo, easing and quaternion`

```sh
cmake -S ports/xbox360/game_math_util -B build/game-math-util \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/game-math-util
```

Per host `-DGALAXY_MATH_HOST=ON`, senza toolchain. Artefatto previsto `galaxy_game_math_util_probe.xex`: esecuzione PPC32/Xenia ancora da verificare.

Sparse add al checkout Bezier/Petari: `native/petari/src/Game/Util/MathUtil.cpp`, `native/petari/include/Game/Util/{MathUtil,MtxUtil,SingletonHolder}.hpp`, `native/petari/include/Game/System/{GameSystem,GameSystemObjHolder,NerveExecutor,NebulaArena,NebulaList}.hpp`. I restanti header NebulaGpu / API / limiti sono già nell'elenco Bezier. Nessun asset del gioco, nessuna modifica al manifest, nessun workflow avviato.
