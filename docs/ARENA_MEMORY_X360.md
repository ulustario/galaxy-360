# Galaxy-360: riserva e commit delle arene PPC32

Fonte pin Nebula `4f40d958b58e6d96e5063c68abd56e605c601869`:
- [NebulaArena.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/petari/src/Game/System/NebulaArena.cpp): `cSpan=1<<32` **per arena**, commit in passi di 1 MiB e memoria a classi riusabile. [Arenas.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/petari/src/Game/System/Arenas.cpp): root + permanent + game + sceneFiles + scene, oltre alle eventuali arene figlie. Il modello desktop usa molto spazio virtuale, non 4 GiB fisici per arena.
- [host_main.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/host/host_main.cpp#L2142) riserva con cast `size_t`, mmap `MAP_NORESERVE`, commit POSIX no-op. Su PPC32 la richiesta 4 GiB si tronca a zero; inoltre [xsdk mman.c](https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/src/mman.c#L60) accetta soltanto `MAP_PRIVATE|MAP_ANONYMOUS`, e committa subito. Le primitive native NtReserve/NtCommit/NtDecommit/NtRelease sono realmente disponibili, come mostra `xsdk/src/sbrk.c`.

## Componente

`arena_memory_x360.hpp/.cpp` usa tabelle fisse (16 regioni; bitmap per pagine 4 KiB; mutex e nessuna allocazione dinamica di metadati VM) e implementa reserve/commit/decommit/release senza cast silenziosi. `__XSDK__`: NtAllocateVirtualMemory MEM_RESERVE e MEM_COMMIT, NtFreeVirtualMemory MEM_DECOMMIT/MEM_RELEASE; check status, base, size e allineamento. Host usa mmap PROT_NONE, mprotect/madvise, munmap. Commit contabilizza solo pagine nuove, azzera soltanto quelle appena ottenute senza alterare dati esistenti, preserva pagine sovrapposte; decommit mantiene indirizzi riservati e recommit azzera. Rifiuta range invalidi, release non esatta, dimensioni >limite. Se il kernel fallisce in un run, regione poisoned fino a release e nessun nuovo commit prima (non fingere contabilità certa dopo un errore). Contatori riserva, commit, picco, regioni, errori; callback void decommit/release segnalano errore sul log.

**Budget provvisorio**: span virtuale 128 MiB per arena, commit complessivo 128 MiB. Cinque arene principali osservate nel pin: riserva 640 MiB virtuale, non fisica. Il README storico propone 68 MiB di game heap ma non misurato; qui si concede margine con limite condiviso (96 MiB pak resident proposto, 128 texture, 48 geometry, 36 audio, 128 arena, 4 shader = 440 MiB teorici, altre allocazioni e OS separati). Non garantisce disponibilità reale né arena pack di ogni scena; Nt* può fallire anche prima del cap. Lavorare con `stats()` e hardware prima di aggiustare budget. Il port non riserva 4 GiB e non finge successo.

## Staging target

Dopo patch 0001/0002 e prima della build dell'archive gioco/host:

```sh
python3 scripts/stage_arena_memory_x360.py --tree /path/to/nebula
```

Sostituzioni **solo `NEBULA_XBOX360`**: cSpan 128 MiB, controllo del range prima dell'addizione puntatori, validazione alignment mantenendo normalizzazione <=16, errore realloc registry, confronto indirizzi interi e ripristino root/current su distruzione finale. Servizi reali host reindirizzati a reserve/commit/decommit/release; CMake Xbox aggiunge nuovo TU. Staging testato due volte su host_main.cpp e header/sorgente reali del pin e CMake effettivo da patch 0002. Nessun cambio desktop al suo algoritmo e nessun override globale malloc/new qui. La build game archive **deve** definire `NEBULA_XBOX360` come host; se no 4 GiB vengono rifiutati esplicitamente.

## Test disponibili

- `tests/arena_memory_x360_test.cpp`: riserva senza commit, rifiuto 4GiB/allineamento/range/release errati, nuovi byte zero, overlap non azzerato, cap condiviso, decommit/recommit zero, bilanciamento finale. Host C++17 Werror + ASan/UBSan PASS `GALAXY_ARENA_VM PASS`.
- `tests/arena_memory_nt_host_support.cpp`: mock esplicito solo per Nt* con reali mmap/mprotect/munmap host, header kernel pin. Iniezione fallimento commit: stop ulteriore commit fino a release. Host marker `GALAXY_ARENA_NT_HOST PASS` 2/2 reserve/release, 3 commit,1 decommit run; nessuna prova console in questo test.
- `scripts/test_arena_nebula_host.py --tree <pin>`: compila realmente `NebulaArena.cpp`, `NebulaArena.hpp`, `NebulaList.hpp` e `NebulaHostServices` del pin dopo staging, con VM provider di sopra. Non interporre global new/delete di quel TU sul CRT del test, le dipendenze esterne RenderTexture/GameAssets sono callback sentinella di cleanup (non mock arena). ASan/UBSan PASS `GALAXY_NEBULA_ARENA`: crea 5 arene, scope current, allineamento 128, riuso con zero, ownership ArenaOwned, commit multiplo e teardown ricorsivo con 5 rilasci esatti. Nessun asset.
- `ports/xbox360/arena_vm_probe/CMakeLists.txt`: build indipendente `xsdk_add_xex`, marker `GALAXY_ARENA_VM PASS`, prova VM piccola (due riserve virtuali da 128 MiB, poche pagine fisiche). PPC/Xenia ancora non eseguito. Host CMake facoltativo `GALAXY_ARENA_NT_AUDIT` con path solo header kernel; CMake non disponibile localmente, compilazione diretta usata.

## Altri blocchi osservati, separati

Il pin usa modulo dinamico con proprio C++ runtime ([nebula_game_api.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/include/nebula_game_api.h)); `NebulaArena.cpp` definisce global `operator new/delete` per il game thread e quando `sCurrent==nullptr` restituisce nullptr/ignora free esterni. Nel link statico console tali simboli possono interporre sul CRT host prima di init o allocare host su arena gioco (AssetStore, rendering, audio): serve isolamento esplicito dei simboli game archive (e audit di varianti sized/aligned/nothrow, ABI STL) prima del full link, non sostituzione globale alla cieca. Questo checkpoint non lo risolve.

`runtime/include/galaxy/platform_paths.h` non ha ramo X360: non-Windows assume HOME/XDG e `/proc/self/exe`; `host_main.cpp` richiede --pak/--saves e carica modulo .so/dll. La console richiede percorsi game:/ e store scrivibile scelto esplicitamente, e static attach. Sono altri punti concreti da integrare senza toccare la piattaforma desktop; non è corretto dichiarare bootstrap completo solo con arena/AssetStore.

## Correzione del primo avvio reale (run17)

[Run17, log guest](https://github.com/ulustario/galaxy-360/actions/runs/52949350972): i dieci test save e il vero attach completano, ma all'ingresso del game_main il kernel Xenia segnala `BaseHeap::Alloc failed to find contiguous range`; NebulaArena.cpp:127 termina con status 3. La memoria virtuale rilasciata al termine e' 784478208 byte, non RAM fisica occupata.

La causa strutturale e' il conflitto di fasce: [xsdk sbrk.c](https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/src/sbrk.c) riserva in una volta la memoria fisica titolo inizialmente libera, pur committandola soltanto a fronte di crescita. [Xenia xboxkrnl_memory.h](https://github.com/xenia-canary/xenia-canary/blob/canary_experimental/src/xenia/kernel/xboxkrnl/xboxkrnl_memory.h) e [xboxkrnl_memory.cc](https://github.com/xenia-canary/xenia-canary/blob/canary_experimental/src/xenia/kernel/xboxkrnl/xboxkrnl_memory.cc) distinguono la fascia titolo virtuale a 4 KiB (0x00010000..0x2FFF0000) da quella a 64 KiB (0x40000000..0x6FFF0000) e scelgono la seconda se il chiamante usa `MEM_LARGE_PAGES`. Questo flag e' definito nel kernel header xsdk al pin. Non ridurre arbitrariamente le arene o il CRT.

La richiesta effettiva di 128 MiB del gioco segue ora un percorso esplicito `reserve_game_span()` con `MEM_RESERVE|MEM_LARGE_PAGES`; ogni regione conserva la propria granularita'. Il commit originale e' sempre in passi di 1 MiB e il limite condiviso resta 128 MiB. Le altre richieste conservano pagine da 4 KiB; niente fallback silenzioso, il kernel rifiuta l'esaurimento. La nuova prova mantiene cinque span contemporanei (640 MiB virtuali, 5 MiB committed), verifica granularita', non-sovrapposizione, zero, overlap, decommit/recommit, release e contatori. Host POSIX e mock NT con header pin PASS; prova PowerPC/Xenia e soprattutto hardware reale da eseguire. Il marker e' `GALAXY_ARENA_LARGE_SPANS PASS regions=5 reserved_delta=671088640 committed_delta=5242880 granularity=65536`. L'oracolo dell'ingresso reale rimane invariato. La fascia separata e' documentata dal sorgente dell'emulatore, non una misurazione di disponibilita' sul devkit.


## Profilo diagnostico Boot a sette arene

Il guest Boot della run 52982841613 ha eseguito entrambe le nerve prima
di fermarsi in NebulaArena.cpp:127 durante la creazione delle due arene
scena: richiesta virtuale 134217728 byte, pagine 65536, NT 0xc0000017,
BaseHeap contiguous range exhausted. Cinque arene precedenti + sceneFiles
e scene richiedono 896 MiB virtuali con il profilo 128MiB, oltre la fascia
di circa 768 MiB dei large pages osservata in Xenia. Non è un errore nei
dati della scena.

Per il solo collaudo esplicito GALAXY_X360_BOOT_DIAGNOSTIC_ARENA, il
gioco riserva 64MiB virtuali per arena. Il massimo generico 128MiB,
budget commit aggregato 128MiB, granularita' 64KiB, contabilita' e
rilascio esatto restano identici. Il codice non tenta fallback. Il profilo
standard senza macro conserva 128MiB per arena; non è ancora una
soluzione produttiva per scene grandi. Il budget futuro dovrà essere
calibrato per ruolo e misure dei veri asset prima di scegliere limiti.
La prossima prova esige sette riserve native contemporanee (448 MiB
virtuali, 7 MiB committed), con le vecchie prove generiche di limite e
overlap invariate.
