# Material bridge: verifica host effettiva

30 dicembre 2026. Sorgenti branch galaxy-xenon-material, checkpoint 8078af7104039aeb1cf56bcef8a3dcc5f31c38de.

- SDK pin 6fc921789543ca47eb869419dfef9fac35912999, V4X pin 077b5e2a6e1d2944922e1402c712b5e50bcc3740, verificati con git rev-parse.
- Costruito soltanto compilatore host `make -C xsdk -j4 build/host/libxsc.so`; nessuna ricostruzione toolchain PPC.
- DXC, spirv-val, spirv-dis e writer V4X pinned; esecuzione reale di `compile_shaders.py` senza --spirv-only.
- Host regression GCC17-mode `-std=c++17 -Wall -Wextra -Werror -UNDEBUG -fsanitize=undefined` con i veri header Nebula 4f40d958b58e6d96e5063c68abd56e605c601869/Vulkan: `GALAXY_MATERIAL_UBO PASS: rigid row selection, singleton descriptors, bounded spans and sampler validation`. Nessun errore UBSan.
- Script package: `GALAXY_MATERIAL_SPIRV PASS: 4 stages, exact singleton descriptor and UBO ABI`; `GALAXY_MATERIAL_XOST PASS: 4 native Xenos stages`.
- C sorgente generato verificato con GCC GNU17 -Wall -Wextra -Werror -fsyntax-only e header V4X/Vulkan pinned.

| Stage | Native bytes | Xenos resources | SHA256 |
|---|---:|---|---|
| flat.vert | 704 | uniform set0 b0 8 rows | 5351a6bef78e1c52963c297fcd610f90f1a1735970a003dff4607c854f91a588 |
| flat.frag | 140 | none | dcf718b48e9a8854d782e429079c57a932120c33ba339c7622e44cfb0b1edb0b |
| texmod.vert | 756 | uniform set0 b0 8 rows | 031e4c4fd21defef48b524489a1eba9600e2cb0f86a294ab2b06a6d150b05f23 |
| texmod.frag | 560 | uniform set0 b1 1 row; sampler set0 b2 singleton | 26bc35fac585e60e830f56d669f0c9ca0d616a1a5044525d9b2f74ab366d5544 |

Output sintetici in scratch, non nel repository:
- galaxy_material_bundle.c SHA256 7d129f388ec9e71397691de5de6dcdac8bebf5acf8e640fd80622e44111a7bda
- galaxy_material_bundle.h SHA256 74862f95e06d1e690f180c2316863ee225162a45cb839a6f0ebbcf9e9b1a66f5
- manifest JSON completo: può essere conservato con i quattro SPIR-V e bundle come artifact del prossimo run.

Questa verifica attesta né gioco avviabile né pixel emulati o hardware. Il prossimo gate è l'esecuzione di una vera pipeline OFFSCREEN con queste quattro stage. Il gate CPU XEX della struttura è separato, non ancora eseguito. Nessun dato, asset, musica o shader originale Nintendo estratto.

## Aggiornamento default bundle per pipeline

I due SHA C/H sopra sono del primo writer con nome custom. Per il gate render, il writer genera il simbolo globale `v4x_shader_bundle`, richiesto dalla lookup V4X (nm host verificato), mantenendo invariati tutti e quattro shader nativi. Nuovi SHA C/H: d51a569416e9ad70b4fb6b9354d88a1fcbc9bab302d3e277db135b723e41ae7a / 1483f00b98d1457570d27c8d6bead27b6477064642ab7a5aaec1d417d855b69c. Il workflow conserva bundle/manifest come artifact temporaneo, non cache o sorgenti committati; cache solo compiler host libxsc.so e archivio DXC verificati.
