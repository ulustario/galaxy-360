# Galaxy-360: confini memoria e pack su PowerPC32 (audit, non port finito)

## Fonte esatta

Nebula pin `4f40d958b58e6d96e5063c68abd56e605c601869`:
- [writer del pack](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/crates/nebula-import/src/cook/store.rs), [header](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/include/galaxy/asset_store.h), [versione pin 18](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/include/galaxy/store_version.inc).
- [AssetStore runtime](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/src/asset_store.cpp): `parse()` usa memcpy per LE scalars e `reinterpret_cast<Node/Hash*>` dell'indice; `open()` legge indice e tenta mappatura **intero** file; `map_private()`/`unmap_private()` dipendono da mapping page-granularity, non un semplice buffer heap.

Il pack è `NBSTORE\0`, v18, header 64 byte (u32 versione/count; u64 nodes/hashes/names/names_size; id6+disc+revision). Tabelle contigue alla fine del file: Node 40 (u64 posizione/lunghezza, sei u32), Hash 16 (FNV-1a lower-case path u64, node/reserved u32), nomi NUL. Il writer produce BFS (figli consecutivi), nomi in ordine record e hash crescenti senza collisioni. Tutti i campi numerici **LE**, anche quando il CPU è BE. Un folder ha span dal primo payload alla fine dell'ultimo, non una singola risorsa. Il significato dei dati dentro il payload è separato dall'indice cooked e va verificato per ogni formato.

## Componente nuovo, cosa è provato

`ports/xbox360/asset_store_le.hpp`: lettore originale indipendente, senza cast da disco a struttura nativa. Header/indice validati con sottrazioni a 64 bit; nessun indirizzo assoluto del pak convertito in `size_t`, budget residente esplicito, indice >UINT32_MAX rifiutato, nessuna allocazione nascosta. Offset Node a 64 bit preservati; validazione ordinamento hash, figli/parent BFS, span parent/payload, name NUL, record riservati e indice contiguo. Rifiuta strutture non canoniche (nomi vuoti non-root, trailing bytes, campo riservato nonzero): writer v18 produce lo schema canonico; verificare con asset utente prima di promettere compatibilità. Ricerca hash numerica, **non** ricostruzione/verifica semantica dei percorsi o sovrapposizioni di overlay. `read_range` controlla posizione assoluta e lunghezza massima del singolo trasferimento; non esegue syscall e non restituisce puntatore al file.

`tests/asset_store_le_test.cpp` fixture interamente sintetica, nessun asset/ISO/musica: header e indice volutamente disallineati, offset payload e tabelle oltre 4 GiB senza allocare 4 GiB, chiavi FNV ordinate, test truncation/overflow/campi incoerenti. Host C++17 ASan+UBSan PASS:

```sh
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined tests/asset_store_le_test.cpp -o /tmp/galaxy-store-test
ASAN_OPTIONS=detect_leaks=0 /tmp/galaxy-store-test
```

Marker `GALAXY_NBSTORE_LE PASS`. Non è stata eseguita una build PPC né un accesso fisico al pak oltre 4 GiB: prova la rappresentazione/range aritmetica, non il filesystem. Nessun fake `AssetStore::map` o mapping virtuale implementato.

## Integrazione reale necessaria

1. Sostituire il parser del runtime sul target con IndexView/letture LE esplicite; mantenere il buffer indice vivo finché Entry::name è utilizzato. Documentare un budget indice reale (da misurare sul pack dell'utente), separato dal budget cache. Se indice non rientra, rifiutare con errore chiaro, non troncatura. Host originale invariato.
2. Separare I/O 64-bit offset dal buffer 32-bit. Verificare effettivo `off_t`/API PPC e limiti del filesystem; non fare cast di posizione LE64 a `long`/`size_t`. Se gli offset sono supportati, adottare read posizionale o handle privato per thread e lock di posizione; read loop short read/EINTR e ownership/close deterministici. Se il volume non supporta file >4 GiB, serve layout a chunk esplicito e cooker corrispondente; non assumere che un'estensione aggiri il limite FATX/FAT32.
3. Eliminare l'obbligo di mappare l'intero pak e l'arena desktop da 4 GiB sul PPC32 con 512 MiB fisici. Per `map` serve cache paginata/finestre residenti **pinnate** finché i puntatori sono usati, e gestione esplicita della durata. Per `map_private` copia proprietaria con allocazione contata, allineamento e `unmap_private` corrispondente (o appropriato per-call read buffer). Un puntatore restituito non può essere invalidato da LRU mentre il gioco lo usa. Non introdurre eviction alla cieca; audit dei caller per lifetime e sincronizzazione. Overlay deve conservare offset/tag a 64 bit (sentinel 1<<50) e indice int32 senza overflow, o rimanere esplicitamente non supportato fino all'integrazione.
4. 512 MiB sono condivisi CPU/GPU, OS e runtime: somma delle riserve 192+128+48+36+68=472 MiB dichiarate nel README è **budget teorico**, non misurato e non garantisce spazio OS/targets/decompressione/doppia copia durante trasferimento scena. Prima verifica asset-free I/O e ownership; poi misurare commit/picco durante scene reali, frammentazione, occupazioni GPU/audio. Nessun claim FPS o memoria disponibile su console prima del test fisico.

Questo checkpoint isola il formato e prova il primo componente portabile. Non esegue il gioco, non risolve shader/decoder/cooker, né distribuisce dati Nintendo.

Standalone xsdk gate: `cmake -S ports/xbox360/asset_store_probe -B build-store -DCMAKE_TOOLCHAIN_FILE=<xsdk-toolchain>` then build. CMake configuration not run here (cmake unavailable); direct host compiler regression executed.
