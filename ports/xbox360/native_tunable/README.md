# Allineamento ELF delle tabelle di tuning originali

Prerequisito ABI per TUs Petari che usano `NEBULA_TUNABLE` (es. BezierRail). Non aggiunge opzioni o modifiche ai valori di gioco. Il sorgente originale `Game/Util/Tunable.cpp` percorre l'intervallo linker `__start_nebtun…__stop_nebtun` a passi di sizeof(Tunable); GCC può allineare singoli record più di alignof(Tunable), creando padding non multiplo del record.

Riproduzione host GCC14 LP64, **prima**: 2 record in un TU e 3 in un altro, record 40 byte, allineamento naturale 8. readelf mostra sezioni `nebtun` 104 e 168 byte, allineamento 32; a link la sezione è **296 byte** invece di 200; il gate interrompe prima della traversal. **Dopo** il solo attributo ELF `aligned(alignof(::nebula::Tunable))`, readelf mostra 80 e 120 byte, allineamento 8; sezione finale 200 byte; traversal originale di 5 record e 7 posti effettivi superata con valori intatti.

Provider `galaxy_native_tunable` compila il TU originale dalla revisione Nebula GPL-3.0 fissata `4f40d958b58e6d96e5063c68abd56e605c601869`. Lo staging produce un header di build con un solo anchor sostituito (nessuna copia upstream committata). Il futuro target gioco deve includere la directory di staging prima degli include originali quando compila TU con `Game/Util/Tunable.hpp`; non basta correggere soltanto il walker. I record sono nativi, non asset serializzati e non vanno byte-swappati.

```sh
cmake -S ports/xbox360/native_tunable -B build/native-tunable \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/native-tunable
```

Per host usare `-DGALAXY_TUNABLE_HOST=ON` e nessuna toolchain. Il gate usa cinque veri record macro con valori sintetici, due TUs, il vero `getTunable` e `tunableAt`; non chiama setter. Marker effettivo host `GALAXY_TUNABLE_ABI PASS: record=40 section=200 alignment=8 slots=7`.

**PPC32 big-endian atteso**, non ancora confermato: record 24, allineamento 4, sezione 120 byte e 7 posti; assert ABI e marker del guest richiesti. Verificare anche la specifica toolchain/linker xsdk/binary XEX, non assumere il risultato host per il target. Nessun workflow lanciato.
