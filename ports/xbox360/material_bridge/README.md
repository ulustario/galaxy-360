# Galaxy: primo bridge materiali UBO per Xenos

Gate separato dal gioco e dal primo smoke GPU. Stato: tutti e quattro gli stage HLSL sono stati compilati con DXC in SPIR-V 1.0, validati con spirv-val e abbassati nativamente da xost pinned; reflection e UBO conformi. Il bundle C/H originale sintetico è stato generato realmente, compilazione sintattica C superata. Test C++ host con header reali Nebula/Vulkan e UBSan **PASS**. Esecuzione PPC e pixel del renderer restano **da verificare**. Risultati e SHA in [VERIFICATION.md](VERIFICATION.md).

## Confine effettivo del renderer

Il primo sottogruppo è limitato a `NEBULA_ITEM_ONE_MATRIX` registrato, senza ring/particle/wide/instances, e a due materiali scritti originali: [flat_color](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/src/render/materials/flat_color.hlsl) e [tex_modulate](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/src/render/materials/tex_modulate.hlsl). Non è traduzione generale GX/TEV. In [draw_walker.cpp](https://github.com/keepvaibin/nebula/blob/4f40d958b58e6d96e5063c68abd56e605c601869/runtime/src/render/core/draw_walker.cpp) la riga instance.x per un draw rigido include già item.matrix * 6; è un indice assoluto nel ring. `resolve` sottrae walk_.rows_base e verifica sei righe esistenti, copia soltanto tre position row e projection già composta. Non riapplica item.matrix. Il caller garantisce lifetime/validazione degli span; memcpy evita alias ed allineamenti non validi.

- Vertex UBO: 128 B (projection 0..63, eye 64..111, material 112..127), binding 0 set 0.
- Pixel UBO della variante texture: 16 B params, binding 1 set 0.
- Una singola texture/sampler combined binding 2 set 0 via `[[vk::combinedImageSampler]]`, senza storage buffer o descriptor array, 1 texture per draw.
- Vertex stream 48 B, position/colour/UV float4; flat legge solo la posizione. Vertex shader dot product di righe esplicite; DXC inverte Y come percorso Vulkan di Nebula.
- TexModulate: RGB texture * vertex, alpha costante o texture.a * costante, discard originale `round(a*255)<=0` equivalente al confronto <=0.5 per il round-to-nearest-even; clamp colore finale. Flat usa colore materiale. Mock verifica descrittori e span, **non** disegno vero.
- Sampler segue wrap, mip, min/mag, LOD; anisotropy non supportata o limite superato è errore esplicito, non downgrade silenzioso. Texture format capability e upload saranno verificati nel gate grafico.
- Niente UBO o texture riscritti mentre i comandi V4X sono in volo. Il caller deve conservare risorse fino a fence, poi può riutilizzarle; il bridge non implementa ring asincrono.

## Test CPU e compilazione shader offline

CMake `ports/xbox360/material_bridge`, target `galaxy_material_bridge_test` (XEX con xsdk, host con `-DGALAXY_MATERIAL_HOST=ON`). Esige Nebula commit 4f40d958b58e6d96e5063c68abd56e605c601869 e V4X 077b5e2a6e1d2944922e1402c712b5e50bcc3740. Dipendenze Nebula code-only: native/include/nebula_frame_list.h, native/include/nebula_limits.h, runtime/src/render/materials/nebula_limits.hlsli (shared defines). Marker `GALAXY_MATERIAL_UBO PASS`, guest exit status0; test di riga assoluta, offset non allineati, sampler, descrittori, invalidi e flag unsupported.

```sh
python3 ports/xbox360/material_bridge/compile_shaders.py \
  --dxc /path/to/dxc --spirv-val /path/to/spirv-val --spirv-dis /path/to/spirv-dis \
  --xsdk /path/to/xsdk --v4x /path/to/vulkan4xenon --out build/materials
```

Compiler DXC archive 1.8.2505.1 Linux SHA256 f2213da1fc99dc8778c8823078e16ba97c7f80f86a1d4520ab1adf4b462bc48c già usato per test precedenti; xsdk pin 6fc921789543ca47eb869419dfef9fac35912999. Costruire libxsc host come da xsdk. Script riflette tutte le binding e offset, vieta runtime array/SSBO/array/sampler separati; poi usa il writer ufficiale pinned V4X e produce galaxy_material_bundle.c/h con shader SPIR-V e contenitori Xenos. `--spirv-only` esplicito è solo check host, non produce un Xenos bundle. Manifest registra SHA output e risorse Xenos. Nessun asset/programma shader del gioco distribuito.

Prossimi gate: vero VkDevice/VkPipeline shader flat/texture, BGRA/BC1 capability, UV/alpha/discard/depth oracle su Xenia; poi integrare record draw_walker con subset rigido e test sintetico per NebulaFrameList. Per multi-matrix/lighting/TEV generato serve CPU decode o UBO bounded per matrice, generator Xenos dedicato, cache e prove per ciascun operatore; non prendere la Vulkan 1.1 moderna né cambiare soltanto il numero di versione.
