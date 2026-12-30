# Galaxy 360 — prima verifica nativa senza XDK

Baseline repo `694f56bc17719e394df6258f1c5adbdf793ac13c`, Nebula fissato a [4f40d958b58e6d96e5063c68abd56e605c601869](https://github.com/keepvaibin/nebula/commit/4f40d958b58e6d96e5063c68abd56e605c601869) (GPL-3.0). Questa sezione **non** è un XEX del gioco, non usa risorse Nintendo e non attesta un'uscita video. Nessun SDK proprietario è richiesto o fornito.

## 1. Primo confine realmente compilabile

La libreria `native/math` è già stata riscritta in C per Nebula; [nebula_math.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/math/include/nebula_math.h) contiene percorsi SSE2/NEON **e scalare**. [nebula_math.c](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/math/src/nebula_math.c) completa inverse, rotazioni, LookAt e quaternioni. Il test esistente [math_tests.c](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/math/tests/math_tests.c) è indipendente dal gioco.

`tools/xsdk-math-probe` compila il **vero file upstream dalla copia fissata**, senza riversarlo nel fork e senza applicare le patch desktop/SDK. Il codice del test locale usa dati sintetici per:

- ABI: tipi s8/16/32/64, float/double, Vec 12 byte, Quaternion 16, Mtx 48, Mtx44 64; sul target pointer size 4, BE.
- Matrici affine, concat con alias di entrambi gli input, inversione, singolarità senza scrivere l'output, normalizzazione e quaternione.
- Riduzione di angoli binary32 (inclusi grandi esponenti con prodotto integer 192-bit) e confronto contro libm di sistema indipendente; tripletta mista verifica il percorso scalare originale. Non usare fast-math/FMA.

**Effettivamente verificato:** GCC14 host LP64, percorso scalare forzato, `-O2 -fno-fast-math -ffp-contract=off`, UBSan. I 10.000 casi matriciali e i due gruppi da 100.000 casi trigonometrici del test upstream sono passati, errore relativo massimo 4,37×10⁻⁶; il benchmark upstream fa crescere le matrici sino a NaN, non è una misura utilizzabile per la console. Il nuovo probe locale è passato: marker `GALAXY_NEBULA_NATIVE_MATH PASS: matrix ABI, aliases, inverse, quaternion, 2041 binary32 angles`. Compilazione xsdk PPC32/Xenia **ancora da eseguire**.

Primo test target, dopo aver già installato la toolchain open-source xsdk:

```sh
cmake -S tools/xsdk-math-probe -B build/xsdk-math -G Ninja \
  -DNEBULA_SOURCE=/path/to/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/to/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/to/xsdk-gcc -DCMAKE_BUILD_TYPE=Release
cmake --build build/xsdk-math
# galaxy_nebula_math_probe.xex
```

Per host audit, omettere xsdk e passare `-DGALAXY_MATH_HOST=ON`, poi `ctest --test-dir build/xsdk-math`. Il CMake verifica SHA e integrità dei tre file della libreria. `nebula_libm.c` **non è collegato** al gate: definisce sin/cos ecc. che qui servono da riferimento indipendente e usa il builtin C di clang `__builtin_bit_cast` (non portabile al GCC C di xsdk); in seguito usare memcpy bit-cast con stessa semantica, valutando anche collisioni tra simboli libc/CRT. Nessuna riscrittura VMX necessaria per la prima prova.

## 2. Cosa non diventa compatibile per il solo fatto che le CPU sono PPC32 BE

| Confine | Codice/prova primaria | Adattamento necessario |
|---|---|---|
| CPU/game logic | [docs/NATIVE_PORT.md](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/docs/NATIVE_PORT.md), [native/CMakeLists.txt](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/CMakeLists.txt) | Il PowerPC Broadway/Gekko usa ABI CodeWarrior, paired-single/GX; Xenon usa GCC/xsdk PPC32 e GPU Xenos. Nebula è già una ricostruzione C/C++ con tipi a larghezza fissa, più scalare. Non tradurre codice macchina né importare l'ABI Wii; compilare ogni TU, verificare vtable/member-pointers/alignment/char signedness e bitfield. Il build upstream forza clang e flag non tutti GCC, incl. float-cast saturation. |
| Modulo/host ABI | [native/include/nebula_game_api.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/include/nebula_game_api.h) API 150, [native/include/nebula_types.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/include/nebula_types.h) | Conservare u64 per offset file e indirizzi virtuali renderer, ma pointer/size_t 32 bit. Testare tutte le struct di interscambio e le funzioni host; il gioco desktop è DLL/SO, `operator new/delete` resta nella sua arena. In un XEX statico separare allocator symbol/ownership invece di sovrascrivere quello CRT/host. |
| Dati del disco vs. dati cotti | [cook/ui_layout.rs](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/crates/nebula-import/src/cook/ui_layout.rs), [UiData.hpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/petari/include/Game/Ui/UiData.hpp) | I raw file Wii sono BE ma la pipeline desktop li legge BE e produce esplicitamente **LE** (to_le_bytes) anche se il manuale dice "host order". NLYT/NLAN sono flat records letti in-place con offset e size assert. Tenere un formato canonico versionato; scegliere conversione dei campi a confine/una volta, non swap generico di file/pixel. Bitfield LSB-first del codice PC richiedono maschere esplicite su BE. Non riusare i raw reader GC automaticamente per il Wii. |
| Store game.pak | [cook/store.rs](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/crates/nebula-import/src/cook/store.rs), [runtime/src/asset_store.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/src/asset_store.cpp), [asset_store.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/include/galaxy/asset_store.h) | Header 64, Node 40, Hash 16, tutti campi numerici LE e offset u64; parser attuale usa memcpy nativo e reinterpret_cast Node/Hash (BE errato) e mappa l'intero file. Primo gate dati successivo: tiny synthetic pack, decode LE a indice native, lookup percorso/hash, invalid offset/count/overlap, streaming finestre limitate su 512 MB; preservare 64-bit seek con controllo prima del cast size_t. |
| Allocatore | [NebulaArena.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/native/petari/src/Game/System/NebulaArena.cpp) | `cSpan=1ull<<32` riservato **per ogni arena** e aritmetica mEnd=mStart+cSpan sono impossibili PPC32. Servono range reali/bounded per parent+child, proprietà e free class conservati, commit a blocchi senza assumere 4GB per identificare l'arena, misura high-water e release/texture/model fences. Non sostituire 4GB con 512MB per arena. |
| Rendering | [docs/GRAPHICS_ARCHITECTURE.md](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/docs/GRAPHICS_ARCHITECTURE.md), [runtime/include/galaxy/render/gpu_types.h](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/include/galaxy/render/gpu_types.h) | Nebula produce typed records, D3D12/Vulkan desktop; non raw GX. Percorso open XSDK/Vulkan4Xenon deve ricevere gli stessi records, convertire shader/texture/copy e testare draw reali. Aurora-xenon è utile come metodo, non interfaccia binaria identica. Nessun ray-tracing/DLSS/effetto moderno nella baseline. |
| Audio/input/framework | [docs/ARCHITECTURE.md](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/docs/ARCHITECTURE.md) | HostServices separa tempo 60 Hz logica/presentazione, mixer 400 tick/s, sample input tipizzati, storage, crash. Portare provider reali xsdk, testare senza assets (48 kHz, input held, scene/release) prima del gioco. Non dipendere da XAudio2/D3D9 proprietari previsti dalle patch esistenti. |

Il fork esistente contiene patch Windows/XDK e README che qualificano quel percorso come non eseguito. Il probe nuovo è **parallelo** e non modifica o sostituisce le patch; compila solo math open-source. Priorità successiva dopo questo gate: store indice LE/seek bounded, allocazione arena, primo bootstrap game_module+HostServices. Non una ricompilazione diretta del vecchio XDK.

Nessun dato Nintendo/ISO/audio/plugin protetto incluso o scaricato. Le prove con dati reali saranno da una copia locale autorizzata fornita dall'utente, tenuta fuori dal repo. Jet2 rimane prioritario; nessuna GitHub Action è stata avviata per Galaxy in questa analisi.
