# Isolamento dei simboli allocatore nel link statico Galaxy-360

## Collisione vera, non ipotesi

Pin Nebula `4f40d958b58e6d96e5063c68abd56e605c601869`:
- [native/CMakeLists.txt](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/CMakeLists.txt#L126) compila il gioco `smg_game SHARED`, con `-fno-sized-deallocation -fno-aligned-allocation -fcheck-new -fno-exceptions`. Il commento SDK Windows dice esplicitamente che gli operatori new/delete del gioco sono quelli di NebulaArena e il processo host conserva i propri; su Linux il modulo usa `-Bsymbolic` (righe 145–148).
- [NebulaArena.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/petari/src/Game/System/NebulaArena.cpp#L303): nove definizioni globali `operator new/delete` (scalare,array,align tag,arena tag). Plain `new` rimanda a `sCurrent`: se non c'è ancora root restituisce null; free cerca l'arena proprietaria e ignora puntatore esterno. Il link statico Xbox 360 non ha il confine DSO originale. Abbiamo **osservato** che il vero archive statico non isolato sostituisce host `::operator new(32)` e restituisce null prima dell'avvio gioco, senza usare o dereferenziare quel null.

## Soluzione delimitata al solo archive gioco

`scripts/isolate_game_allocator.py`: rinomina i nove simboli strong e tutti i riferimenti *nei membri del solo archive gioco* con `objcopy --redefine-syms`, ricostruisce la tabella `ranlib`, verifica tutti i symbol count/type globali `nm` prima/dopo. Mapping Itanium size_t `j` o `m` determinato dalle definizioni reali, nomi target `__galaxy_game_alloc_*`. Le varianti standard placement new/delete, che non allocano, rimangono invariate; sized/aligned/nothrow o altri overload non implementati vengono **rifiutati**, non inoltrati al CRT host. Richiede un'unica definizione strong T per ognuno dei 9 operatori; il gioco deve conservare i flag di compilazione originali. Destinazione pubblicata solo dopo audit completo, nessuna modifica dell'input. Archive normale ELF relocabile PPC32 BE in produzione; reject thin, LTO/fat LTO/bitcode, input uguale a output, architettura diversa; `--host-audit` esclusivamente per test x86. Nessun `--wrap` globale, nessuna modifica delle librerie SDK/CRT e nessuna scelta del proprietario basata sullo stato corrente a runtime.

### Integrazione della build

Compilare **tutte** le TU del gioco nel medesimo archive regolare (non includere oggetti host, SDL, xsdk o libstdc++ host), senza LTO. Se il build usa più archive game, creare prima un aggregate dei relativi object del gioco, includendo il vero `NebulaArena.cpp`: non isolare solo la sua TU, perché gli altri riferimenti `new/delete` devono essere riscritti nella stessa operazione. Controllare che nessun altro archive game non isolato sia passato al link. Su target con toolchain xsdk:

```sh
python3 scripts/isolate_game_allocator.py build/game.raw.a build/game.isolated.a \
  --nm "$XSDK_TOOLCHAIN/bin/powerpc-xsdk-elf-nm" \
  --objcopy "$XSDK_TOOLCHAIN/bin/powerpc-xsdk-elf-objcopy" \
  --ranlib "$XSDK_TOOLCHAIN/bin/powerpc-xsdk-elf-ranlib"
# NEBULA_X360_GAME_OBJECTS deve indicare game.isolated.a, mai game.raw.a.
```

Il linker può poi risolvere gli operatori CRT standard dell'host normalmente; quelli del gioco usano solo i nomi privati. Il gate PPC e link statico completo dell'archive gioco restano da eseguire. L'originale modulo ha inoltre altri simboli C (`nebula_libc.c` definisce memcpy/memset ecc.), librerie e runtime propri: questo audit isola **solo** gli operatori allocazione e non garantisce assenza di ogni collisione C/libstdc++ o compatibilità ABI STL. In particolare verificare chiamate STL non inline risolte dalla libreria host: eventuali allocazioni cross-domain non possono essere liberate con il delete dell'altro dominio. Non nascondere collisioni con `--allow-multiple-definition`.

### Proprietà, oltre i simboli

Il confine `NebulaHostServices` è C, non trasferisce arbitrariamente oggetti C++ da distruggere col delete dell'altro lato. I buffer del provider (AssetStore cache read-only, file view privata) conservano lifetime e rilascio del provider: `asset_unmap` per la privata, read-only resta borrowed. L'arena game ottiene VM via memory_reserve/commit/release, e game opera le proprie classi/free; host non deve liberare un puntatore arena tramite CRT. Se un'API deve trasferire ownership, aggiungere un destroy/release esplicito del proprietario o copiare i dati, non usare `delete` generico su un puntatore dell'altra parte. La funzione di test rifiuta esplicitamente sia tentativo game-release di pointer host sia host-release di pointer game prima di chiamare il relativo allocator; non invoca davvero la free sbagliata. Nessun claim che ogni API gioco sia già auditata.

## Test host eseguito

`python3 scripts/test_game_allocator_isolation.py --tree <checkout pin>` compila i veri `NebulaArena.cpp`, `NebulaArena.hpp`, `NebulaList.hpp` e `NebulaHostServices` dopo staging arena, **con** i nove global operator originali nell'archive. Solo callback cleanup renderer/file sono stub sentinella; game allocate/free è reale. Due TU archive game separate, host compilato normalmente (sized delete incluso). Test:

- `GALAXY_UNISOLATED_COLLISION OBSERVED`: host global new pre-root risolto a game allocator → null (nessuna dereferenziazione).
- `GALAXY_GAME_ALLOC_ISOLATION PASS`: 2 membri ELF, 9 definizioni e 6 riferimenti game rinominati, invariati tutti gli altri simboli globali nm.
- `GALAXY_GAME_ALLOC_HOST PASS`: host CRT prima/durante/dopo arena, std::vector host non appartiene all'arena, allocazioni game scalar/array/alignment/arena dentro reale arena, ownership esplicita, teardown e risorse bilanciate, host UBSan.
- `GALAXY_GAME_ALLOC_NEGATIVE PASS`: archive con sized delete non supportato rifiutato, ELF host in modalità produzione rifiutato, thin e LTO rifiutati, destinazione preesistente conservata.

Tutti PASS host. Non compilato PPC, non eseguito Xenia, nessun workflow e nessun dato gioco. Questo è un checkpoint del linker che dovrà essere richiesto dalla futura build statica completa, non un port terminato.

## Prerequisiti boot/path coordinati

L'audio agent ha confermato che `stage_host_io.py` modifica inizio `main`/input/audio e non i valori argomenti o static attach. Da affrontare in un passaggio separato: `platform_paths.h` non-Windows assume HOME/XDG e `/proc/self/exe`; `host_main.cpp` richiede `--pak --saves` e `load_module(.so/.dll)`. Usare i percorsi console del layout effettivo (game:/, root scrivibile indicato dall'utente), non inventare un percorso valido o creare directory fuori scope. Per evitare collisione con anchor `main`, eseguire stage host I/O prima della futura sostituzione del default argomento. Static attach deve fornire le vere entry del modulo, nessun placeholder.


## Gate reale PPC32 e wiring del titolo xsdk
`ports/xbox360/game_allocator_probe/CMakeLists.txt` compila le due TU del vero
archive gioco (classe NebulaArena pinned e fixture scalar/array/align) separato
dal CRT host. `game_allocator_link.cmake` rende l'archive isolato una dipendenza
di build del titolo, e collega esclusivamente quell'output. I tool sono
esplicitamente quelli xsdk: non accetta un ELF host né un elenco di .o/.a.

```sh
cmake -S ports/xbox360/game_allocator_probe -B build/alloc-ppc \
  -DCMAKE_TOOLCHAIN_FILE="$XSDK/cmake/xsdk.cmake" \
  -DXSDK_TOOLCHAIN="$XSDK_TOOLCHAIN" \
  -DGALAXY_NEBULA_TREE="<checkout-sparse-raw-pin>"
cmake --build build/alloc-ppc --target galaxy_game_allocator_test
```

Gli otto file codice sono elencati in `scripts/stage_allocator_probe.py`; non
servono asset. Il marker guest atteso è `GALAXY_GAME_ALLOC_PPC PASS` e exit 0.
Il gate usa i veri provider VM native, non la simulazione host; gli unici stub
sono callback renderer/asset esterni alla classe allocator, con sentinelle.
Host prima/durante/dopo l'arena, allocazione gioco e rilascio del proprietario,
rifiuto del cross-free e zero regioni VM dopo teardown sono verificati.

`scripts/stage_game_allocator_x360.py --tree <checkout-Nebula-patchato>`
installa helper e script e modifica **solo** il ramo XSDK del link completo
platform/xbox360/CMakeLists.txt (dopo gli altri stage CMake). Il nome
`NEBULA_X360_GAME_OBJECTS` resta per compatibilità, ma con xsdk richiede
esattamente un archive statico completo assoluto o un target CMake statico.
L'elenco raw e `-lxenon` non entrano nel link XSDK; gli altri toolchain restano
invariati. È un wiring reale, non un'asserzione che il titolo completo sia già
compilabile: restano build dell'intero gioco, static attach e altri provider.

Verifiche locali: staging di tutti gli otto file pin, i quattro marker host
originali, CMake strict configure e compilazione delle due TU su host; la
verifica di architettura ha respinto l'archive ELF host prima della creazione
dell'eseguibile. Link command contiene solo .game.isolated.a (non raw).
Staging titolo testato sulla patch 0002 esatta e idempotente. Il gate PPC e il
link completo richiedono ancora xsdk e la verifica guest: non eseguiti qui.
