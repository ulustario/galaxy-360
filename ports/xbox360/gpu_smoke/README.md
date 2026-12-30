# Galaxy 360: primo gate GPU open toolchain

Stato: codice originale sintetico, compilazione sintattica host con header reali pinned effettuata, **non ancora compilato PPC né eseguito**. Non usa il renderer D3D9 proprietario, dati, shader del gioco, ROM, SDK Microsoft o audio. Il target standalone verifica Vulkan4Xenon reale: istanza 1.0, device/queue, BGRA8 attachment, colore blu con rettangolo rosso asimmetrico, resolve render pass, DMA readback, fence, 4096 pixel BGRA esatti (alpha inclusa) e PPM. Buffer inizialmente poison; non viene generato il risultato via CPU. Il verifier host ricontrolla i 4096 pixel RGB indipendentemente. Nessun display/swapchain: la WSI fisica è un gate separato; nessun FPS dedotto da WARP.

## Build Linux (standard runner Ubuntu-24.04 o Debian)

CMake >=3.25, Python >=3.11. Toolchain e layer già verificati in un progetto separato con payload sintetici, non ancora in Galaxy. Eseguire dal root Galaxy, con directory dipendenze separata (non committare toolchain).

```bash
sudo apt-get update
sudo apt-get install -y build-essential bison flex texinfo libgmp-dev libmpfr-dev libmpc-dev curl xz-utils patch python3 cmake ninja-build git
export DEP="$HOME/galaxy-open-deps"
mkdir -p "$DEP"
git clone https://github.com/xenosworks/xsdk.git "$DEP/xsdk"
git -C "$DEP/xsdk" checkout --detach 6fc921789543ca47eb869419dfef9fac35912999
git -C "$DEP/xsdk" submodule update --init --recursive
git clone https://github.com/xenosworks/vulkan4xenon.git "$DEP/v4x"
git -C "$DEP/v4x" checkout --detach 077b5e2a6e1d2944922e1402c712b5e50bcc3740
git -C "$DEP/v4x" submodule update --init --recursive
PREFIX="$DEP/toolchain" WORK="$DEP/work" JOBS="$(nproc)" bash "$DEP/xsdk/tools/toolchain/build.sh"
make -C "$DEP/xsdk" -j"$(nproc)" TOOLCHAIN="$DEP/toolchain/bin/powerpc-xsdk-elf-" build/libxsdk.a
make -C "$DEP/v4x" -j"$(nproc)" XSDK="$DEP/xsdk" TOOLCHAIN="$DEP/toolchain/bin/powerpc-xsdk-elf-" build/libvulkan4xenon.a
cmake -S ports/xbox360/gpu_smoke -B build/galaxy-gpu -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$DEP/xsdk/cmake/xsdk.cmake" -DXSDK_TOOLCHAIN="$DEP/toolchain" -DV4X_ROOT="$DEP/v4x" -DCMAKE_BUILD_TYPE=Release
cmake --build build/galaxy-gpu
```

Cache eventuale: solamente installazione toolchain e archivio Xenia verificato; chiave include versione SDK, OS, compiler pin; niente work temporaneo. Artifact: `build/galaxy-gpu/galaxy_gpu_smoke.xex` (non contiene gioco); l'ELF e log build utili per debug, non mantenere versioni superate.

## Xenia su runner Windows-2022

Archivio Canary 1abdb0b conservato dall'altro progetto con SHA256 verificato. Il comando usa WARP (D3D12 software), readback completo e compilazione shader sincrona; non è prestazione reale della 360. Il runner deve avere 7-Zip e Python.

```powershell
Invoke-WebRequest 'https://github.com/ulustario/Jet2/releases/download/tools-xenia-canary-1abdb0b/xenia_canary_windows.7z' -OutFile xenia_canary_windows.7z
pwsh -File ports/xbox360/gpu_smoke/test_xenia.ps1 -Xex build/galaxy-gpu/galaxy_gpu_smoke.xex -Archive xenia_canary_windows.7z -Output galaxy-test
```

SHA256 `43204eb2fcf12c8e0ffaca3c2fa9f399f4f00bc8ef689b8c30f1d4d5ab18c3b3`. Verificare guest marker `GALAXY_GPU OFFSCREEN checked=4096 errors=0 ppm=1`, `GALAXY_GPU OFFSCREEN PASS`, `exit: status 0` e oracle host `GALAXY_GPU HOST_PPM checked=4096 errors=0`. Trattenere log e PPM; timeout e marker mancanti sono FAIL. Il processo Xenia può restare alla dashboard, l'uscita guest è distinta dall'uscita processo. Script per runner effimero; non è stato eseguito.

## Audit renderer reale Nebula, baseline 4f40d95

`patches/0002-xbox360-platform.patch` aggiunge piattaforma/XenosDevice/Window/audio D3D9, ma non renderer_d3d9.cpp né encoder_d3d9.cpp. Il CMake effettivo non usa NEBULA_X360_RENDERER documentato: ritorna anticipatamente se NEBULA_X360_GAME_OBJECTS non è fornito; free60 linker xenon/m non implementa le API D3D9/XAudio2/XG invocate dalle sorgenti. Il gate sopra è deliberatamente indipendente da questa impalcatura.

- [NebulaFrameList](https://github.com/keepvaibin/nebula/blob/4f40d95/native/include/nebula_frame_list.h) contiene record di pass, draw, mesh, costanti, texture e puntatori native. Controllare ABI e lifetime 32-bit PPC senza cambiare la logica.
- [Encoder Vulkan](https://github.com/keepvaibin/nebula/blob/4f40d95/runtime/src/render/core/encoder_vk.cpp) è in core/encoder_vk.cpp, non nel path vk/encoder_vk.cpp della documentazione patch. Ha tre offset UBO dinamici più rows/instances/lists.
- [vk_context.cpp](https://github.com/keepvaibin/nebula/blob/4f40d95/runtime/src/render/vk/vk_context.cpp) esclude dispositivi <1.1 e usa features2, timeline, VMA/optional 1.2/1.3. Layer pinned non esporta ad esempio vkGetPhysicalDeviceFeatures2, vkWaitSemaphores, vkGetSemaphoreCounterValue; [renderer_vk.cpp](https://github.com/keepvaibin/nebula/blob/4f40d95/runtime/src/render/vk/renderer_vk.cpp) invoca anche capability2/layout support/present timing/HDR non esportati. Molte sono opzionali, non tutte blocker attivi; non basta cambiare apiVersion.
- [program.hlsli](https://github.com/keepvaibin/nebula/blob/4f40d95/runtime/src/render/materials/program.hlsli) usa StructuredBuffer rows t16, instances t17, draw_tables t18, array texture/sampler anche nel percorso NEBULA_BOUND_TABLES. V4X 1.0 supporta UBO/dynamic UBO e combined image-sampler singleton, non SSBO/array. Serve variante Xenos: risolvere righe/indici/instance CPU (o UBO bounded ove dimostrato), texture binding espliciti, generator shader offline SPIR-V 1.0/xost, validazione reflection e real readback. Usare [draw_walker](https://github.com/keepvaibin/nebula/blob/4f40d95/runtime/src/render/core/draw_walker.cpp), compose/program_table/registries come punti di adattamento, non riscrivere game logic.
- [Aurora Xenon](https://github.com/xenosworks/aurora-xenon/blob/xenon/docs/README-xsdk.md) usa un proprio GX→V4X backend e CPU-decode GX; [Galaxy-Box](https://github.com/TechProGabe/Galaxy-Box/blob/main/docs/renderer.md) traduce GX su NV2A, utile come metodo ma non come sostituto Xenos. Rispettare licenze; nessuna integrazione GPL in Jet2.

Prossimo gate: una quad con vero shader sintetico SPIR-V 1.0 precompilato, BGRA8/BC1 capability per formato, depth/alpha/UV; poi fixture originale che produce NebulaFrameList e record walker con shader GX/TEV equivalenti. Hardware WSI separata da Xenia offscreen. Nessuna ottimizzazione o contenuto del gioco prima della baseline.
