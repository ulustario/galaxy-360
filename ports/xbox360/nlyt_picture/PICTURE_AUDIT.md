# Picture NLYT reale: primo sottoinsieme del cooker, non Draw

Fonte pubblica Nebula fissata `4f40d958b58e6d96e5063c68abd56e605c601869`; licenza GPL-3.0-only. Input interamente inventato, non contiene contenuto del gioco.

## Riproduzione dell'oracolo originale

`generate_brlyt.py --out synthetic.brlyt` scrive un RLYT inventato con root e picture, un materiale/texture Color.tpl, coordinate. SHA256 input `79a2aeeedfb636c03cf84652f3ec1966851ed3bcda3f0c37fd46f0089fa13ade`. Il **vero cooker Rust** è stato eseguito localmente su questo input, usando Rust1.88.0 (lockfile richiede almeno1.88 per encoding_rs) con dipendenze `--locked`; nessun accesso ad ISO o asset originali. I sorgenti effettivi sono `crates/nebula-import/src/cook/ui_layout.rs`, `material_layout.rs`, `programs.rs`, e `runtime/src/render/materials/program.hlsli`. Il programma di esempio `galaxy_synthetic_picture.rs` invoca `read_layout`, `write_layout`, `material::layout::file_programs/form`, `programs::generate/finish_text` e ricontrolla le 4 forme rispetto all'IR e ai veri hash HLSL.

Per rigenerare (toolchain Rust locale già installata):

```sh
repo=$(pwd)
python3 "$repo/ports/xbox360/nlyt_picture/generate_brlyt.py" --out /tmp/galaxy-synthetic.brlyt
git clone --filter=blob:none --no-checkout https://github.com/keepvaibin/nebula.git /tmp/galaxy-nebula-cooker
git -C /tmp/galaxy-nebula-cooker sparse-checkout init --cone
git -C /tmp/galaxy-nebula-cooker sparse-checkout set crates/nebula-import runtime/include runtime/src/render/materials runtime/src/render/programs native/include
git -C /tmp/galaxy-nebula-cooker checkout --detach 4f40d958b58e6d96e5063c68abd56e605c601869
mkdir -p /tmp/galaxy-nebula-cooker/crates/nebula-import/examples
cp "$repo/ports/xbox360/nlyt_picture/galaxy_synthetic_picture.rs" /tmp/galaxy-nebula-cooker/crates/nebula-import/examples/
(cd /tmp/galaxy-nebula-cooker && cargo +1.88.0 run --locked --package nebula-import --example galaxy_synthetic_picture -- /tmp/galaxy-synthetic.brlyt /tmp/galaxy-picture-cooked)
python3 "$repo/ports/xbox360/nlyt_picture/oracle.py" --fixture-hex "$repo/ports/xbox360/nlyt_picture/cooked_picture_fixture.hex" --out-dir /tmp/galaxy-picture-oracle --verify-cooker-output /tmp/galaxy-picture-cooked/synthetic.nlyt
```

Il piccolo fixture testuale `cooked_picture_fixture.hex` conserva i 832B generati realmente, verificati SHA256 `c0f3aa1a028578f046513969109b894c99252a25e2f58fcb83a2850290be0afd`. Non ricompiliamo l'importer Rust ad ogni run PPC: il CI verifica esattamente questo output e rigenera l'oracolo BE indipendente schema Python, SHA `3f0121d213b2c5cb0a7a5cab64b609cfd09e73029b95ce6cd4fca7ba06cf886e`. `--verify-cooker-output` confronta l'output appena rigenerato. La fixture NBSTORE originale target è costruita con il TPL sintetico precedente + NLYT; 2207B SHA `812eb52d92d0a84ae39f47c2afe00b27f9b61711d9e9bca1b275179dfcdd6d67`.

Forme effettive (hash del sorgente, non SPIR-V o Xenos):

- 0 e 2: vertex `6a6515b720571d3d`, pixel `7230324e0d89e0a6`, input16.
- 1 e 3: vertex `1d68dfd5b18dffb7`, pixel `f6590e19fef03d5d`, input1,16.
- Tutte: rows `[196608,196609,0,1]`, vertexRows2, map0, flags0. Il sottoinsieme bounded rifiuta hash/row/slot/input diversi; non sostituisce i materiali generali.

## Prova reale CPU

Il parser `nlyt_picture.hpp` convalida prima della scrittura i limiti e ordine canonico del cooker, root+un picture, un materiale/texture/map/SRT/generatore/coordinate-map, gruppi vuoti, string pool e hash esatti, ogni scalar e float finito, UV e materiali; niente animazioni, font, finestre o form non riconosciuti. 16MiB esplicito, non limite dichiarato dell'intero gioco. Pure ASan+UBSan host: 869 neg (832 troncamenti), 832 mutazioni, buffer origine e destinazione intatti in caso rifiuto, BE oracle esatto. Source stage nonvirtual `Layout::BuildPictureSized` richiede il vecchio stage plain identico e holder reale. Solo dopo completa convalida, richiede PreparePlainTpl del vero nome e clone nativo posseduto, poi originale `Build`. Non modifica il `LayoutManager` comune o il percorso desktop.

`picture_probe.cpp`: vero target AssetStore→AssetFolder→LayoutHolder→cold `BuildPictureSized`→original Layout/Picture/Material/RenderTexture. Prima chiamata avviene con texture *non* preparata, i fallimenti non la cambiano, poi effettivo holder ownership/cache. Due Layout reali e clone NLYT diversi, stessa texture posseduta, materiali validano hash e rows reali, coord UV, alpha e world transform. RenderTexture registra 3 record e riusa ID; nessun target improprio, tutti liberati dopo distruzione arena e raw invariati. Host O3 combinato nuovo archive1600 CRT17/586 allocator9/2540 PASS, target BE attende run. Non viene chiamato `Material::Setup`, `Picture::DrawSelf` o output grafico: il backend corrente usa shader rigidi e non supporta ancora lo shader generato con matrix attribute e buffer strutturati `rows/instances`. Il prossimo lavoro è su quell'ABI reale, senza sostituire i pixel con J2D_PICTURE o TexModulate.
