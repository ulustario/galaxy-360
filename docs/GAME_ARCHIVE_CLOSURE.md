# Compilazione del modulo originale per Xenon (chiusura iniziale)

Pin `keepvaibin/nebula` `4f40d958b58e6d96e5063c68abd56e605c601869`. L'inventario usa
`git ls-tree` del commit, non una stima delle righe di codice. Game contiene
1596 unità (1594 C++, 2 C); il CMake originale non-Windows aggiunge tre C math/CRT,
quindi 1599. Nella variante all xsdk ne risultano 1600 unità: le due math originali
sono compilate tramite wrapper privati verificati, libc rimane originale, e si
aggiunge il pair sincos privato per GCC.

Componenti principali: MapObj314, Boss166, Screen143, Enemy109, Player106,
System87, Map82, Camera79, NPC76, Util75, LiveActor62; la lista completa e l'hash
SHA256 dei path sono scritti in `game_inventory.json`.

## Primo gruppo reale (compile-only)

Il checkout deve avere HEAD esattamente il pin. Sono ammessi checkout sparse:
per il gruppo bootstrap servono `native/petari/include/**`, `native/include/**`,
`native/math/include/**`, `runtime/src/render/materials/nebula_limits.hlsli`,
`native/petari/src/Game/System/*.inc` e questi sette sorgenti nello stesso folder:

- NebulaModule.c, NebulaFormat.c, NebulaArena.cpp
- GameSystem.cpp, GameAssets.cpp, NebulaFrameClock.cpp, NebulaMods.cpp

Nessun dato gioco, asset, ISO, eseguibile originale o SDK proprietario.
Eseguire gli stage arena e Tunable (quelli già verificati dagli altri gate):

```sh
python3 scripts/stage_arena_memory_x360.py --tree "$NEBULA" --arena-only
python3 ports/xbox360/native_tunable/stage_tunable.py \
  "$NEBULA/native/petari/include/Game/Util/Tunable.hpp" \
  "$NEBULA/native/petari/include/Game/Util/Tunable.hpp"
cmake -S ports/xbox360/game_archive -B build/game-bootstrap \
  -DGALAXY_NEBULA_TREE="$NEBULA" -DGALAXY_GAME_GROUP=bootstrap \
  -DCMAKE_TOOLCHAIN_FILE="$XSDK/cmake/xsdk.cmake" -DXSDK_TOOLCHAIN="$XSDK_TOOLCHAIN"
cmake --build build/game-bootstrap --target galaxy_raw_game
```

Per audit locale GNU LP64, al posto della toolchain console si può impostare
`-DGALAXY_GAME_HOST_AUDIT=ON`: **non è una verifica PPC**. Il vero gruppo
bootstrap è stato compilato 7/7 con GCC14.2 host e l'archive contiene sette
TU vere, nessuno stub di logica gioco. Il CMake conserva C11/C++17, vera forced
prelude, fingerprint ABI header, -ffp-contract=off, niente fast-math/LTO,
-fno-rtti/-fno-exceptions/-fcheck-new e no sized/aligned operator new. GCC
non offre tutti i flag Clang (in particolare no-c++-static-destructors): la
semantica statica/distruttori completa rimane da verificare. Il gate non usa
-fpermissive né finge un successo se una TU non compila. Le conversioni
`__builtin_bit_cast` C di NebulaFormat sono memcpy di rappresentazione, non
una conversione numerica.

`-DGALAXY_GAME_GROUP=System` seleziona 87 TU vere; anche queste sono state
compilate 87/87 con GCC14.2 host e l'archive ha 87 membri originali. `all` richiede tutti i
sorgenti Game e gli include locali, e aggiunge i provider C descritti sopra.
I gruppi non completi sono compile-only; l'archive all resta raw fino
all'isolamento completo. Non inviare raw al link host.

## Isolamento CRT/libm e link finale

`isolate_game_crt.py` verifica 17 definizioni strong originali (libc del gioco)
e i 25 nomi libm privati già implementati dal provider math/sincos; rinomina
solo l'archive gioco con objcopy e verifica tutte le definizioni/riferimenti
nm prima/dopo. Eventuali nomi raw libm definiti, provider mancanti, varianti
ABI non supportate, ELF incompatibile e LTO sono errori. Nessun fallback
silenzioso a newlib per i nomi approvati. `game_allocator_link.cmake FULL_CRT`
applica prima il CRT/libm audit, poi il precedente isolamento dei nove
operatori allocatore. Lo stage di link titolo xsdk usa FULL_CRT; il precedente
gate allocatore standalone a due unità lo lascia disattivato.

`python3 scripts/test_game_crt_isolation.py --tree "$NEBULA"` ha compilato
l'originale libc con O2 e le implementazioni vere libm/sincos: host UBSan
PASS per copy/move disallineati, separazione CRT host, sinf privato. Manca
un provider privato: rifiuto verificato e file output precedente intatto.
Non è una prova della stabilità a lungo termine su hardware.

Restano: compilazione reale PPC di gruppi via xsdk, archive completo (eventuali
ulteriori errori di sorgente/ABI), audit effettivo delle dipendenze STL e
lifetime statici, full title host provider link, avvio reale con dati
legalmente forniti. Nessuna risorsa gioco è necessaria per il compile gate.

La policy originale Clang `-Wno-c++11-narrowing` ha un equivalente esplicito
GCC `-Wno-narrowing` per il solo C++: le tabelle legacy con -1 unsigned e flag
bool numerici mantengono le conversioni (verificate ricompilando i tre TU reali
AudBgmSetting, AudStageBgmTable e TripodBossKillerGeneraterCircle). Non sopprime
errori di overload, puntatore, chiamate o formato.
