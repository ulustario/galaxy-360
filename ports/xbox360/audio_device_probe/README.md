# Galaxy360: gate XEX indipendente del provider audio reale

Questo target prova `ports/xbox360/io/audio_device_xsdk.cpp` su PowerPC, SDL-xenon e XSDK reali. Nessun mock SDL/XAM, gioco, ISO, musica o firmware. La callback usa silenzio con un singolo impulso diagnostico, non ricostruisce brani.

`stage_probe.py` blocca il commit Nebula originale, applica il medesimo stager lifecycle del provider e separa il vero `NullAudioDevice` + factory pubblica dal resto di native_audio.cpp in una TU temporanea (non reimplementazione). Il fallback è pertanto disponibile realmente al linker, ma **non** può far passare il gate: serve SDL_INIT_AUDIO e driver xsdk attivo. Non si apre un secondo client XSDK.

Il probe verifica 48k stereo sorgente e usa il provider che controlla formato fisico 48k F32BE, 6 canali, 256 frame. Richiede più callback prima e dopo pausa/ripresa, zero ulteriori callback dopo doppio shutdown e audio SDL deinizializzato. Marker:
- `GALAXY360_AUDIO_XSDK_ACTIVE`
- `GALAXY360_AUDIO_XSDK_RESUME`
- `GALAXY360_AUDIO_PROVIDER_XEX PASS rc=0 rate=48000`
- exit guest 0.

È un test di avanzamento callback/device su Xenia (APU xaudio2), **non prova audio fisico/uscita DAC o gioco completo**, né full mixer Nebula. Un fallback null o una sola callback non bastano.

## Build standalone, da integrare nel runner coordinato

SDK 6fc921789543ca47eb869419dfef9fac35912999 e SDL-xenon adb87a744ae056f1849718770cf198fa6c4899f9, toolchain XSDK identica. Riusa la libreria SDL-xenon installata già provata per Jet2 quando disponibile (cache solo se stessi pin/compiler e configure flags, non depot proprietario). Se assente, secondo README-xsdk upstream:

```bash
cmake -S "$SDL_XENON" -B "$WORK/sdl-build" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$XSDK/cmake/xsdk.cmake" -DXSDK_TOOLCHAIN="$XSDK_GCC" \
  -DCMAKE_BUILD_TYPE=Release -DSDL_STATIC=ON -DSDL_SHARED=OFF \
  -DSDL_TESTS=OFF -DSDL_TEST_LIBRARY=OFF
cmake --build "$WORK/sdl-build" --target SDL3-static
cmake --install "$WORK/sdl-build" --prefix "$WORK/sdl-prefix"
cmake -S ports/xbox360/audio_device_probe -B "$WORK/audio-probe" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$XSDK/cmake/xsdk.cmake" -DXSDK_TOOLCHAIN="$XSDK_GCC" \
  -DCMAKE_BUILD_TYPE=Release -DNEBULA_SOURCE="$NEBULA_CODE" \
  -DSDL3_DIR="$WORK/sdl-prefix/lib/cmake/SDL3"
cmake --build "$WORK/audio-probe" --target galaxy_audio_provider_probe
```

Per l'eventuale manifest `gates.json` (non modificato qui), id `audio-provider`, source `ports/xbox360/audio_device_probe`, target `galaxy_audio_provider_probe`, script `ports/xbox360/test_guest_cpu.ps1`, apu true, timeout 120. Il builder deve passare `-DSDL3_DIR` solo per questo nuovo gate e preparare SDL statico con i pin sopra. Lista Nebula code-only esatta:

- runtime/include/galaxy/audio_device.h
- runtime/include/galaxy/content_viewport.h
- runtime/include/galaxy/input_bindings.h
- runtime/include/galaxy/native_input.h
- runtime/include/galaxy/pointer_control.h
- runtime/include/galaxy/portable.h
- runtime/include/galaxy/run_options.h
- runtime/src/native_audio.cpp

Commit Nebula 4f40d958b58e6d96e5063c68abd56e605c601869. Non acquisire asset. Staging su pin reale **PASS**, sintassi host dell'insieme sorgente factory reale/provider/probe con header Nebula/SDL/XSDK esatti e Werror **PASS**; link PPC/XEX e test Xenia non ancora eseguiti. Nessuna GHA o modifica manifest avviata.
