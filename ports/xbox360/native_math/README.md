# Libreria matematica nativa Galaxy 360

Provider statico `galaxy_native_math`, indipendente dai gate grafici e dagli asset. Compila i **due TU reali** `native/math/src/nebula_math.c` e `nebula_libm.c` del checkout Nebula GPL-3.0 fissato a `4f40d958b58e6d96e5063c68abd56e605c601869`; nessuna copia dei sorgenti nel repository. CMake verifica commit e stato pulito dei quattro file di matematica/tipi.

Su Xenon i tipi/puntatori e il byte order sono verificati in compilazione (PPC32 big-endian, `long` a 32 bit, float/double IEEE). Il fallback scalare originale rimane senza contrazione FMA, senza fast-math. L'adattamento GCC C del bit cast usa memcpy, senza modificare algoritmi o costanti. Le funzioni libm originali hanno prefisso `galaxy_nebula_`, così il CRT del futuro host e la libm di riferimento non vengono sostituiti globalmente. Le due unità C usano la stessa libm isolata; `sqrt`/memcpy restano primitive reali del compilatore/CRT.

Il consumer C++ include `galaxy_math_abi.h`, usa i tipi e le funzioni Nebula esistenti, e può invocare esplicitamente le funzioni libm isolate. Lo staging di TU del gioco che chiamano direttamente sinf/pow/etc dovrà indirizzare quei punti alla libm isolata, senza rimappare indiscriminatamente `std::` o libc di sistema. Non è avvenuto alcun link del gioco completo. Non si introduce inoltre il `nebula_libc.c` globale: prima va definita la separazione allocator/CRT.

```sh
cmake -S ports/xbox360/native_math -B build/native-math \
  -DNEBULA_SOURCE=/path/nebula \
  -DCMAKE_TOOLCHAIN_FILE=/path/xsdk/cmake/xsdk.cmake \
  -DXSDK_TOOLCHAIN=/path/xsdk/toolchain -DCMAKE_BUILD_TYPE=Release
cmake --build build/native-math
```

Per host: `-DGALAXY_MATH_HOST=ON`, omettendo il file toolchain. Il test di closure è separato dal precedente test ampio `tools/xsdk-math-probe`: qui verifica due TU effettivamente linkati insieme, chiamate C/C++, libm privata, zeri con segno e rotazione/slerp/proiezione che attraversano le funzioni C. Nessuna riscrittura del gioco o delle sue risorse.

**Verificato host:** GCC/G++14 UBSan, due oggetti C e consumer C++ linkati separatamente, marker `GALAXY_NEBULA_MATH_CLOSURE PASS: scoped libm, C/C++ ABI, rotation, slerp, perspective`. Build XEX e marker Xenia ancora da eseguire. Il gate precedente testa anche la riduzione angolare completa binary32; non si estende automaticamente tale garanzia a `sin(double)` dell'upstream, che ha un proprio percorso di riduzione oltre 2^30. Nessuna modifica di precisione, VMX o benchmark prematuro.
