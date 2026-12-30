# Integrazione AssetStore Nebula su Xbox 360

Pin Nebula `4f40d958b58e6d96e5063c68abd56e605c601869`. Il helper `asset_store_le.hpp` già verificato per schema NBSTORE v18 viene usato dalla **vera interfaccia** `galaxy::assets::AssetStore`, senza usare la mappa desktop dell'intero pak e senza mutare l'indice cooked. File target `ports/xbox360/asset_store_x360.cpp`; `scripts/stage_asset_store_x360.py` installa i due sorgenti e modifica header e sorgente CMake target soltanto.

## Applicazione

Dopo `0001-linux-port.patch` e `0002-xbox360-platform.patch`, eseguire una volta sul checkout Nebula dedicato al target:

```sh
python3 scripts/stage_asset_store_x360.py --tree /path/to/nebula
```

Lo staging è idempotente (controllato anche usando il CMake reale ricavato da patch 0002). `NEBULA_XBOX360` sceglie i campi privati e il costruttore nativi; il CMake Xbox compila `${rt}/asset_store_x360.cpp` anziché la sorgente desktop. Non modifica `asset_store.cpp`, e senza macro il vecchio header rimane compilabile. Usare un checkout pulito per riapplicare le patch generali: il reverse-check automatico di patch 0002 può vedere il successivo CMake modificato. La pipeline di build esistente dovrà chiamare lo script dopo l'applicazione iniziale delle patch; non è stata lanciata GHA.

## Semantica e limiti espliciti

- `open()` legge header a 64 bit e solo l'indice resident, senza mmap o arena 4GiB. L'indice rimane vivo per `Entry::name`. `load()` usa la memoria fornita dal chiamante (borrowed come originale), non la libera né la modifica; il chiamante conserva il buffer. Chiusura e riapertura distruggono i nodi/cache.
- `read()` usa `FILE` privato, lock per stream, seek con verifica della rappresentabilità in `off_t` o `_fseeki64`, read a chunk max 1MiB fino a completamento. Offset `uint64_t`; se filesystem/ABI non rappresenta il file >4GiB, viene rifiutato, non troncato. Il backend Microsoft usa `_wfopen`, `_fseeki64`; la compatibilità con l'XDK effettivo non è provata. Newlib xsdk usa `fseeko`, da compilare e verificare sul target. Un singolo store non condivide il cursore con altri store; open/close/attach non concorrenti, read/map concorrenti solo mentre l'istanza resta viva (contratto originale).
- `map()` garantisce risorsa stabile fino a close, riusa un intervallo già contenuto. Non può usare LRU eviction perché l'API originale non rilascia i puntatori read-only. `map_private()` allocazione/copione indipendente: scrittura non cambia cache o file. `unmap_private()` libera soltanto il ptr/size esatto e di tipo writable; doppio rilascio o misura errata non libera un'altra regione. I bit bassi dell'offset sono preservati rispetto a un mapping allineato almeno a 128 byte.
- Budget provvisorio condiviso tra store e overlay: 96 MiB tracked (indice letto + copie residenti incl. padding), max 24 MiB di indice per store, 4096 regioni e 8 overlay. Non è misura di RAM fisica; metadata vettori e memoria borrowed del chiamante sono esterni. Limite regioni impedisce crescita illimitata di metadata; alcune map overlapping non contenute possono occupare più copie, nessuna invalidazione del vecchio puntatore. Una richiesta eccedente il budget ritorna nullptr, non un risultato falso. La compatibilità di questi budget deve essere misurata con il gioco e gli asset dell'utente; successivamente auditare i caller per separare mapping temporanei/duraturi.
- Entry, child, paths case-insensitive, `..`, normalizzazione `store_path`, overlay più recente, tag offset `1<<50`, indice pubblico int32 controllato sul totale overlay, aggiunte e cartelle lingua implementati. Lookup FNV verifica anche il vero path parent/name per evitare falsa associazione da hash corrotto. Nessun formato payload interpretato qui, né verifica semantica completa del pack.

## Prova eseguita

`tests/asset_store_native_test.cpp` compila e chiama le vere funzioni API, non una simulazione. Fixture numerici/campi ASCII artificiali senza asset gioco. Host Linux C++17 `-Wall -Wextra -Werror -pedantic -fsanitize=address,undefined`: **GALAXY_NATIVE_ASSET_STORE PASS**. File sparse con payload oltre 4GiB (solo header/payload/indice scritti), lettura corretta, due thread su medesimo stream, subrange map identico, clone private immutabile rispetto a originale, 4100 cicli di release e 4095 regioni live + map read-only raggiungono cap e recuperano posto, overlay replace/add e namespace offset, load borrowed e rifiuto header corrotto. Pinned sorgente desktop originale verificato `g++ -std=c++20 -fsyntax-only` con header modificato, senza macro target.

CMake standalone `ports/xbox360/native_asset_store_probe` da usare con tree staged (`-DGALAXY_NEBULA_TREE=/...`): su xsdk definisce `GALAXY_PACK_SMALL_FILE=1`, usa fixture piccola (non pretende supporto FATX >4GiB), `xsdk_add_xex`. Questo gate CMake/PPC non è stato eseguito: cmake e compilatore PPC non presenti nell'ambiente host. Il test host è stato eseguito direttamente. La RAM/disco e i path reali console, l'integrazione con i caller giochi e la compatibilità con loro restano da verificare prima di dichiarare AssetStore completo e performante.
