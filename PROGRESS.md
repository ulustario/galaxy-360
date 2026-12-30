# Galaxy 360 — registro vivo

Aggiornato 30 dicembre 2026, 17:42 CET. Fork pubblico di [fakerdoeslinux/galaxy-360](https://github.com/fakerdoeslinux/galaxy-360), baseline `c9dc30e013e77d4971080b0459600c11b1bda0f4`. Ramo di sviluppo separato; main invariato. Priorità del programma generale: Jet2 rimane prioritario.

## Stato verificato
- Fork pubblico creato; upstream GPL-3.0, licenza e attribuzioni da conservare. Nove XEX sintetici nativi PowerPC compilati e verificati su Xenia, incluso il percorso materiali con shader Xenos precompilati; il gioco completo e la console fisica non sono ancora collaudati.
- Upstream usa Nebula `4f40d95`, patch Linux/platform Xbox 360, XDK 2.0.21256.3 e Visual Studio 2010. Documentazione di build, renderer e prestazioni presente; game module, renderer definitivo e shader cooking richiedono implementazione/verifica.
- Obiettivo: port nativo fedele, prima stabilità e compatibilità, poi eventuale ottimizzazione. Nessun bene originale, ROM, ISO, musica o SDK proprietario nel repository. Test con fixture originali sintetiche; dati della propria copia autorizzata solo fuori dal repository.

## Ambiente riproducibile
Per il percorso upstream: CMake ≥3.22, Python ≥3.9, dipendenze Git e XDK/VS indicati in [docs/BUILD.md](docs/BUILD.md); XDK non disponibile qui. Primo percorso da verificare: xsdk PowerPC e Vulkan4Xenon, runner standard gratuito, programmi XEX minimi e Xenia per CPU/API; hardware reale per display e prestazioni. Pin esatti da fissare dopo verifica. Non scaricare SDK proprietario da fonti non autorizzate.

## Riferimenti e limiti
- [Dusklight Xenon](https://github.com/xenosworks/dusklight-xenon/blob/xenon/README.md): port nativo GameCube su 360 con xsdk/V4X. [Resoconto utente](https://www.reddit.com/r/360hacks/comments/1xv5ba0/i_finished_twilight_princess_on_the_xbox_360/) dichiara completamento della storia; non equivale a certificazione di tutti i test né a un port Wii. GameCube e Wii condividono architettura PowerPC big-endian e molte caratteristiche GX: riferimento tecnico prioritario, rispettando differenze di periferiche/API.
- [Galaxy-Box](https://github.com/TechProGabe/Galaxy-Box): stesso titolo su prima Xbox, [autore Reddit](https://www.reddit.com/r/originalxbox/comments/1yv708d/super_mario_galaxy_running_on_an_original_xbox_no/) ha riportato intro e alcune galassie funzionanti; non tutto il gioco. Analizzare pipeline e asset, non copiare contenuti proprietari.
- [Wii2Xenon](https://github.com/EliasXbox/Wii2Xenon): adattamento API Wii/Xbox 360 sperimentale, non port completo.
- [Petari](https://github.com/SMGCommunity/Petari) e [Nebula](https://github.com/keepvaibin/nebula): riferimenti del gioco e port desktop; rispettare le regole dei progetti e le licenze; nessun contributo upstream non richiesto.
- [HarissaCube](https://github.com/kernel64/HarissaCube): emulazione, non port nativo; riferimento hardware soltanto.

## Prossimi passi
1. Inventario sorgenti e dipendenze, confronto GameCube/Wii e port Nebula.
2. Test minimo open toolchain XEX e staging riproducibile.
3. ABI, GX/GPU, heap, input Wii e filesystem con test sintetici separati.
4. Bootstrap e render pipeline; collaudo con asset autorizzati, Xenia e console reale.

Ogni aggiornamento specifica commit/run/test, distingue host, PowerPC, Xenia e hardware, e documenta gli ostacoli senza dichiarare il gioco completo prima del collaudo.

## Prima integrazione tecnica (30 dicembre, 17:00 CET)

Baseline sviluppo `4f7ee4d32b938cf3e1a64340b1013d4a56c27bd7`; `RESEARCH.md` conservato senza modifiche. Sorgenti e gate: matematica `555ba483`, input/audio `0718848d`, asset store `fb081b28`, GPU/manifest CI `1fa37e17`. Nessun asset commerciale né SDK proprietario incluso.

| Gate | Stato verificato prima della pipeline |
|---|---|
| Math Nebula | Host GCC, matrice/alias/inversione/quaternioni, 2041 angoli binary32: PASS |
| NBSTORE v18 | Host GCC con ASan/UBSan, LE, offset >4 GiB, buffer disallineato e lettura limitata: PASS |
| Input/audio | Host GCC con veri provider Nebula pinned, mapping Xbox, tilt da stick e buffer PCM 48 kHz: PASS |
| GPU | Shader/triangolo sintetico, Vulkan4Xenon offscreen; manifest verificato, PowerPC e Xenia ancora da eseguire |

Il gate input/audio rimane **solo host**: non è una prova XAM/driver fisico né del mixer del gioco. La prima pipeline gratuita compila i gate indipendenti GPU, math e asset-store su xsdk PPC32, prova gli XEX in Xenia e conserva log e artefatti. Non compila il gioco completo.

Documentazione: [math e ABI](docs/XSDK_NATIVE_AUDIT.md), [input/audio](docs/AUDIO_INPUT_XSDK.md), [NBSTORE](docs/ASSET_STORE_X360.md), [GPU](ports/xbox360/gpu_smoke/README.md).

Pin: xsdk `6fc921789543ca47eb869419dfef9fac35912999`, V4X `077b5e2a6e1d2944922e1402c712b5e50bcc3740`, Nebula code-only `4f40d958b58e6d96e5063c68abd56e605c601869`, Xenia Canary `1abdb0b` (archivio verificato SHA-256). Workflow [Galaxy 360 open synthetic gates](https://github.com/ulustario/galaxy-360/actions/workflows/galaxy-xenon-gates.yml), esclusivamente ramo `xbox360-development`. Stato target: **tre gate iniziali PASS** su Xenia, non su console fisica. Cache solo toolchain installata e archivi nativi, artefatti di durata 7 giorni.

Prima pipeline target avviata sul commit `fd40d9e911f91e0a5aa4c44d59958ef0e7ae3e2b`: [run 52786574537](https://github.com/ulustario/galaxy-360/actions/runs/52786574537). La pipeline è conclusa con successo (4 job verdi); tre guest XEX hanno emesso i marker richiesti e terminato con exit0. Aggiornamento del rapporto non rilancia la pipeline.

### Provider statico math/libm (integrazione preparata)

Provider `galaxy_native_math` dal commit `300313ea17ba7ffaea1276b4102cb4418a260db7`, sorgenti Nebula fissati e letti code-only (due TU C reali, libm isolata). Il test host UBSan già superato dall'agente; primo gate PPC32 C/C++ `native-math` ancora **pending**. Aggiunta al manifest distinta dal precedente test ampio di angoli e matrici, nessuna duplicazione del medesimo target. Nessun nuovo workflow avviato finché il primo run non è concluso.

### Bridge materiali GPU (integrazione preparata)

Commit provider `8078af7104039aeb1cf56bcef8a3dcc5f31c38de`. Gate `material-bridge` verifica il contratto CPU dei dati/draw rigid ONE_MATRIX e UBO con header reali Nebula/V4X e descrittore simulato; **non** disegna, non conferma pixel né hardware. L'agente ha validato quattro stage SPIR-V 1.0; la traduzione Xenos via xost è stata verificata per tutti e quattro gli shader, con bundle generato; un vero VkPipeline con questi shader resta da verificare in guest. Manifest aggiunge solo tre file sorgente/header esatti, estendendo allowlist code-only a `.hlsli`; nessun download di asset. Marker `GALAXY_MATERIAL_UBO PASS` e status0 in attesa di PPC/Xenia.

### AssetStore nativo reale (integrazione preparata)

Provider `b8d9fff0ff9c49f2b4696b389ee0813b0ee4b3ab`: vero API AssetStore Nebula, indice bounded LE, FILE seek e ownership. Test host ASan/UBSan PASS anche con file sparse oltre 4 GiB; il gate PPC usa fixture piccola e non presume FATX >4 GiB. La preparazione `native-asset-store` copia soltanto i due header originali pinned (`asset_store.h`, `store_version.inc` versione 18) in un tree privato, invoca lo staging `--header-only`, lascia intatto il checkout di matematica/materiale e compila mediante `GALAXY_NEBULA_TREE`. Target xsdk e marker `GALAXY_NATIVE_ASSET_STORE PASS` **pending**; integrazione nei caller e runtime del backend nativo ancora da verificare.

Verifica dell'integrazione prima di pubblicare: `PRIVATE_NATIVE_STAGE PASS` (hash dei due header condivisi invariato) e `GALAXY_NATIVE_ASSET_STORE PASS` con la vera implementazione staged, GCC C++17 Werror + ASan/UBSan, fixture host sparse >4 GiB. La preparazione è funzionale su host; compilazione e runtime PPC restano da verificare.

Aggiornamento `66b264c729cfa55a086ad825b793f386c4675d95`: xsdk pinned usa `off_t` a 32 bit; il percorso target non usa più fseeko, bensì l'API NT con offset esplicito 64 bit, path resolver xsdk e read bounded. Test host con backend NT simulato e API AssetStore reale PASS: 16.693 letture oltre 4 GiB, 8.510 letture corte, 7/7 handle chiusi. Non equivale a test filesystem FATX su console. Il gate PPC verifica anche `GALAXY_XSDK_NATIVE_IO PASS` su fixture piccola; entrambi i marker e exit0 obbligatori, ancora pending.

## Prima pipeline completata — evidenza effettiva
- [Run 52786574537](https://github.com/ulustario/galaxy-360/actions/runs/52786574537): build-gates + tre job Xenia riusciti; cache compilatore e librerie salvate. [Tre XEX](https://github.com/ulustario/galaxy-360/actions/runs/52786574537/artifacts/18256544709), [log compilazione](https://github.com/ulustario/galaxy-360/actions/runs/52786574537/artifacts/18257497641).
- [GPU](https://github.com/ulustario/galaxy-360/actions/runs/52786574537/artifacts/18256838196) API 1.0, queue0, 4096 pixel verificati, zero errori, PPM P6 64×64 12.301 byte, PASS e guest exit0.
- [Math](https://github.com/ulustario/galaxy-360/actions/runs/52786574537/artifacts/18258206297) ABI matrici, alias, inverse, quaternion, 2041 angoli binary32, PASS e guest exit0.
- [Asset store](https://github.com/ulustario/galaxy-360/actions/runs/52786574537/artifacts/18257682207) NBSTORE v18, indice disallineato, offset sintetici >4 GiB, lettura limitata e rifiuto dati malformati, PASS e guest exit0. Non equivale a file reale >4 GiB su FATX o intero gioco.

## Seconda integrazione tecnica
Commit di integrazione `05bfa52321b1cf90ae6447ec20df3912deb29eab`: nove gate, precedenti tre preservati. Nuovi moduli static math, material bridge CPU, AssetStore reale NT64, material-render offscreen, Petari math, Tunable ABI. [Material-render](https://github.com/ulustario/galaxy-360/commit/3c6f2d78943b20c5074d221792a3d3c6b6ddf381): bundle reale quattro shader Xenos tradotto con xost; shader pack genera simbolo globale richiesto, oracle 4096 pixel BGRA indipendente, quattro draw, depth/alpha/texture sintetiche. Compilazione host/UBSan e lowering verificati, guest ancora da provare. [Petari math](https://github.com/ulustario/galaxy-360/commit/d1b3b7b4166d54d99165bab82b797efacf6284de): veri ParticleMath/RailPart, remap per singolo oggetto, 257 angoli esatti e prove Hermite/rail, host UBSan PASS. [Tunable ABI](https://github.com/ulustario/galaxy-360/commit/fc8ec9fa7718f6e280da153aa59640655cb0c787): GCC host 5 record, 200 byte dopo allineamento invece di 296, 7 valori intatti; PPC32 attesi 120 byte, da verificare. Provider input/audio nativo in sviluppo separato, non ancora nel manifest. Nessun bene originale, nessuna compilazione duplicata. Tutti i nuovi gate PPC/Xenia in attesa di esito.

Seconda pipeline sul commit `35023ef9464e3b826c83f43c8af52e00226b2687`: [run 52792398809](https://github.com/ulustario/galaxy-360/actions/runs/52792398809), conclusa. Otto target compilati e otto job Xenia riusciti, un solo errore nel builder per material-render. Il report non rilancia la pipeline.
- [Native math](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18258815740): scoped libm, ABI C/C++, rotation/slerp/perspective PASS exit0.
- [Petari math](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18258446610): oggetti originali particle/rail, Hermite e geometria libm privata PASS exit0.
- [Tunable ABI](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18259011057): record24, sezione120, allineamento4, slot7, esattamente il layout PPC32 atteso, PASS exit0.
- [AssetStore nativo](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18258381807): marker GALAXY_XSDK_NATIVE_IO PASS e GALAXY_NATIVE_ASSET_STORE PASS, exit0. API NT posizionale a 64 bit su fixture piccola reale guest, lettura controllata, map pinned, private release, overlay, cursori concorrenti e close. I file fisici >4 GiB restano non testati.
- Material bridge CPU PASS, anche i tre gate iniziali PASS. [Bundle Xenos](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18258396595) generato e oggetto C compilato. [Diagnostica](https://github.com/ulustario/galaxy-360/actions/runs/52792398809/artifacts/18258067260): solo `-Werror=misleading-indentation` in helper `ok()`, riga25, material_render_probe.cpp. Correzione di stile in corso, nessun errore di shader o rendering runtime osservato.
- Provider audio/input nativo ancora su ramo isolato `e0f0da0`: entrambi i test host effettivi uscita0, controller XAM e shutdown callback con un render, una submit, 48 kHz nativi; target ancora da integrare.


## Campagna 3 — 30 dicembre, 17:35 CET
[Correzione fd0ce39b](https://github.com/ulustario/galaxy-360/commit/fd0ce39b60220e15126cca2c75ed4d11d25bd36c): solo parentesi graffe e nuove righe per eliminare l'avviso GCC15 in `ok()`; `-Werror` mantenuto. [Run 52793199372](https://github.com/ulustario/galaxy-360/actions/runs/52793199372) concluso: tutti i nove XEX compilati, otto test Xenia riusciti, un solo fallimento guest material-render. Moduli ulteriori (I/O audio/controller e arene native) restano su rami di lavoro, test distinti.

## Campagna 4 — 30 dicembre, 17:39 CET
[Correzione 5bf0cf8](https://github.com/ulustario/galaxy-360/commit/5bf0cf8bec3de646501daa25417c8b369e35013f): [log della prova materiali](https://github.com/ulustario/galaxy-360/actions/runs/52793199372/artifacts/18258776518) conferma quattro shader bundle corrispondenti e uscita1 prima del referto pixel. Il driver Vulkan4Xenon pinned espone minUniformBufferOffsetAlignment=256; la fixture richiedeva erroneamente che fosse divisore di 128/64. Ora padding slot VS/PS da256 byte, contenuti 128/16 byte invariati, offset e range dei descrittori distinti; oracolo pixel invariato e diagnostica per fase. Host sintassi con header reali pinned -Wall -Wextra -Werror PASS. [Run 52793835917](https://github.com/ulustario/galaxy-360/actions/runs/52793835917) concluso: tutti i dieci job (builder + nove guest) riusciti. [Log effettivo materiali](https://github.com/ulustario/galaxy-360/actions/runs/52793835917/artifacts/18258108548): BUNDLE entries=4 matched=4, UBO alignment=256 stride=256, checked=4096 errors=0 ppm=1 runtime_compiled=0 runtime_read=0, PASS e guest exit0; PPM P6 64×64 12301 byte SHA256 `bc8ae6324dd6ac18fcd5cf095f2004d14abc55db08a41ea46a0979d93980d997`. Quattro draw reali con shader Xenos precompilati, riuso, depth e alpha sintetici. Nessuna prova del display fisico o gioco completo.
- [Rotaie Bézier originali](https://github.com/ulustario/galaxy-360/commit/cca1cd18f0b2e68ec58b82b56bb47ef3f34d6281), ramo separato: host GCC14 UBSan PASS, 17 campioni analitici, velocità, nearest, dispatch, lunghezza stock quantizzata 4.35546875, cinque record stock. Conservata l'originale mezza ponderazione degli estremi; non è una modifica prestazionale. PPC/Xenia in attesa, non ancora nel manifest.
- Arene memoria nativa: prova host RAW VM e confine NT simulato riuscita; compilazione del vero NebulaArena e budget 360 ancora da verificare. Nessun input originale o file del gioco pubblicato.

## Campagna 5 — integrazione preparata, non avviata

Conservati integralmente i nove gate e i risultati della campagna 4. Aggiunti due target PPC32 indipendenti e un job host:

- `bezier-rail`, provider `cca1cd18f0b2e68ec58b82b56bb47ef3f34d6281`: veri BezierRail/RailPart/Tunable, matematica/libm originale; host GCC14 UBSan PASS (17 campioni, lunghezza stock 4.35546875, cinque record). Checkout Nebula file-only include tutte le dipendenze dichiarate dei gruppi math/Tunable e Bezier; XEX/Xenia **in attesa**.
- `arena-vm`, provider `d218c9339c5ae32e19b2f9f779fe54db141b853d`: gate VM/allocator standalone senza asset o dipendenza Nebula, host API NebulaArena e confine NT simulato PASS; marker PPC `GALAXY_ARENA_VM PASS` in attesa. Interposizione new/delete globale e integrazione host principale non verificate.
- `host-io` indipendente dai runner PPC e dal risultato build-gates; integra `e0f0da069e544dac74333d00852212f58d347c0d`→`9cff3aed1cff7cd3b35fe48faaa96540d8a8b604`, shell `ci_host.sh` con Nebula/xsdk/SDL-xenon pinned code-only, XAM e audio callback/teardown host test già riusciti. Confini hardware simulati; nessuna prova XEX/audio fisico. Nuovo job host CI pending, nessun artifact di gioco.

Totale configurato: 11 target XEX + test host I/O separato. Gli ulteriori adattatori host_main/controller in fase di verifica non sono integrati. Nessun workflow avviato da questo ramo isolato.

## Campagna 5 — risultati effettivi

[Run 52794739392](https://github.com/ulustario/galaxy-360/actions/runs/52794739392) concluso: builder **11/11 XEX compilati**, guest **10/11 PASS**, job host I/O separato PASS. I gate della campagna 4 restano verdi.
- [Bezier guest](https://github.com/ulustario/galaxy-360/actions/runs/52794739392/artifacts/18259006895): marker effettivo DbgPrint, 17 campioni analitici, lunghezza quantizzata 4.355469, cinque record stock, exit0.
- [Host I/O](https://github.com/ulustario/galaxy-360/actions/runs/52794739392/artifacts/18259123433): PASS confini simulati hardware, non audio fisico.
- [Arena VM](https://github.com/ulustario/galaxy-360/actions/runs/52794739392/artifacts/18258422941): fallisce un controllo composto della fixture, riga14. La prova assumeva erroneamente che l'indirizzo one-past di A fosse sempre invalido anche quando è esattamente il base della riserva B. Il fix `adc46dd90214330552a459f7214474bdde6cccfa` cambia solo due test per identificare esplicitamente l'attraversamento contiguo di riserve distinte, con host ASan/UBSan PASS. Provider VM invariato; non dichiarato risolto su guest prima della prossima prova.

## Campagna 6 — integrazione preparata, non avviata

- Tutti gli 11 gate originali e il job host I/O restano invariati quanto a scope e marker. Aggiunti `site-draw` e `site-state` (13 gate XEX totali); [bridge](https://github.com/ulustario/galaxy-360/commit/6f56dd8d006436c9e335516cfcffa523f5ec46e3) e [stati](https://github.com/ulustario/galaxy-360/commit/cd2521cca182e65fac11da87ffdd2c596bf73506) host GCC14 UBSan PASS con header reali pinned. I due nuovi gate sono solo CPU: ABI frame list TypedDraw, geometry/indices/rgba e material UBO real site IDs; fixed state stock, reversed Z, 100 coppie blend, stencil condizionale e alpha. Prossimo gate grafico: utilizzare questi piani nel renderer; niente prova del gioco completo o display.
- [I/O host esteso](https://github.com/ulustario/galaxy-360/commit/7c3f08eeeb51bf4b84f42cfb4d5caa7dd72235ec): provider stage host_main e routing exit/impostazioni, host effettivo exit0 con marker HOST_IO_EXIT_OVERLAY_PASS e XAM_PROVIDER_PASS. Lo stesso job host-io ora include check stage code-only e prove estese, senza dichiarare link/game nativo.
- [Sampler risorse Linux](https://github.com/ulustario/galaxy-360/commit/14298271627b792cfe22295f176ccc682db64c43): avvolge soltanto l'esistente fase build-gates, intervallo 12 s, nessuna modifica al parallelismo/toolchain/cache. Log RESOURCE e TSV `galaxy-build-resource-telemetry` separato anche se il builder fallisce; stesso codice d'uscita. Nessun dato di gioco, nessuna richiesta di rete dal sampler. Intervallo e metriche documentati, non misure console.

## Campagna 6 — risultati effettivi

[Run 52797375501](https://github.com/ulustario/galaxy-360/actions/runs/52797375501) concluso: **15/15 job riusciti** (builder, 13 guest Xenia, host I/O). Correzione fixture arena ora confermata in guest, nessuna modifica al provider VM.
- [Site draw](https://github.com/ulustario/galaxy-360/actions/runs/52797375501/artifacts/18259053703): marker effettivo in DbgPrint e file guest `GALAXY_SITE_DRAW PASS: real TypedDraw frame item, site program IDs, native RGBA/UV, local triangle indices and rigid UBO`, exit0.
- [Site state](https://github.com/ulustario/galaxy-360/actions/runs/52797375501/artifacts/18261160042): marker effettivo `GALAXY_SITE_STATE PASS: native orbit/flag/cocoon, reverse-Z compares, 100 blends, masks and bounded stencil`, exit0. Sono gate CPU su PPC emulato, non ancora un draw walker grafico integrato.
- [Material render](https://github.com/ulustario/galaxy-360/actions/runs/52797375501/artifacts/18260692150): bundle 4/4, alignment/stride256, checked4096/errors0/ppm1/runtime_compiled0/runtime_read0, exit0; PPM 12.301 byte SHA256 `bc8ae6324dd6ac18fcd5cf095f2004d14abc55db08a41ea46a0979d93980d997`, identico al gate precedente.

### Prima telemetria reale del runner

[TSV effettivo](https://github.com/ulustario/galaxy-360/actions/runs/52797375501/artifacts/18259874634): fase build-gates durata 12,33 s, tre campioni (due intervalli CPU), quattro CPU visibili e affinity4, CPU busy25,20–29,79%, iowait2,36–3,99%, cgroup CPU0,97–1,19 core; quota non esposta. RAM totale15983,89 MiB, disponibile minima14641,59 MiB, cgroup RAM picco3105,19 MiB (limite non esposto), RSS process group picco campionato26,07 MiB (campionamento troppo rado per catturare ogni compilatore). Disco della VM massimo R0,98/W37,56 MiB/s; cgroup W0,27 MiB/s; spazio lavoro minimo84939,50 MiB, /dev/shm7991,86 MiB. Overhead campionamento13,81ms totali (0,112% wall). Non misura hardware Xbox, nessuna stima FPS. La fase è breve e warm-cache: non giustifica RAM disk né cambio indiscriminato del parallelismo. Se una futura fase lunga mostra CPU stabilmente sotto utilizzo e margine RAM, valutare massimo due worker di gate indipendenti, ciascuno con CMake/Ninja al massimo due job, stessa toolchain/cache/pin, checkout sparse e staging completati una sola volta prima dei worker. Preservare log/exit per gate e confrontare timing. Nessuna modifica di parallelismo in questa integrazione.

## Campagna 7 — integrazione preparata, non avviata

- Tutti i 13 gate precedenti, job host I/O, sampler/TSV e cache conservati. Aggiunti `game-math-util` ([3086fb2](https://github.com/ulustario/galaxy-360/commit/3086fb2b472c9a67630c6027c8eb7493427c74f1)) e `audio-provider` ([f1c63e2](https://github.com/ulustario/galaxy-360/commit/f1c63e25315887a262e93928fef7948222ea800f)), totale 15 target XEX. MathUtil originale: proiezioni, collisione, rebound e quaternion host UBSan PASS; PPC/Xenia in attesa. Audio: staging factory Nebula/pin e sintassi effettiva host PASS; nuovo gate XEX usa vero SDL-xenon statico + xsdk, callback sintetica con impulso, 48 kHz, pausa/ripresa e shutdown, richiede driver xsdk (fallback null non può passare). APU xaudio2 e marker/exit guest obbligatori; non prova DAC fisico, full mixer o gioco. Setup SDL usa pin e opzioni audio-only già provate dal port Jet2, cache solo installato target, configurazione e archivio PowerPC verificati. Se SDL fallisce, fallisce solo il relativo gate; gli altri proseguono.
- [Isolamento allocatore](https://github.com/ulustario/galaxy-360/commit/152af9ac4705d21a7727bc700e38f4a56cfbbee9): aggiunto job host separato, vero NebulaArena da otto file code-only pinned, collisione globale osservata prima dell'isolamento, remap simboli archive e ownership CRT/game, input invalidi rifiutati. Host UBSan effettivo PASS in lavoro isolato, nuovo job CI in attesa. Non implica link statico completo/PPC del gioco. Nessun bene originale, nessuna GHA avviata da questo ramo.

## Campagna 7 — 30 dicembre, 18:19 CET
[Run 52800689974](https://github.com/ulustario/galaxy-360/actions/runs/52800689974) su commit `ac6ab05b8807118c3ebfe18738853cad84bbfa9f` in corso. Quindici XEX (aggiunti MathUtil originale, audio SDL-xenon reale), test host I/O e isolamento allocatore separati, builder. [Arena guest run6](https://github.com/ulustario/galaxy-360/actions/runs/52797375501/artifacts/18258973769): riserve contigue A=0x1ec30000 e B=0x26c30000, span128MiB; attraversamento invalido respinto, regioni=2, committed0, failure delta3 e contatori invariati; marker GALAXY_ARENA_VM PASS e uscita0. Conferma del provider nativo effettivo, non una misura dei 512MiB fisici. [Isolamento allocatore PPC](https://github.com/ulustario/galaxy-360/commit/484e0d4558b3fe92cf281ddc3fede4c01aa67cba) preparato su ramo isolato, test host veri passati, gate target in attesa di integrazione. [Telemetria v2](https://github.com/ulustario/galaxy-360/commit/60a91e4fdd5388835ebc70c39cc5cbcda38d29e3) rileva anche i figli separati via PPID, test host di processo detached 48MiB riuscito. Nessuna nuova release pubblica del gioco.

### Campagna 7 — risultati conclusivi
[Run 52800689974](https://github.com/ulustario/galaxy-360/actions/runs/52800689974) concluso: **18/18 job riusciti** (builder, 15 guest Xenia, 2 host). [MathUtil originale](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18262650274) effettivo PASS ed exit0. [Audio provider reale](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18261652161): driver xsdk F32BE 48000 stereo → 6ch; ACTIVE rate48000/render4/frames1024, RESUME paused4 now8, PASS rc0/renders8/frames2048 e guest exit0. Non è fallback nullo, ma ancora non è prova DAC fisico o mixer completo. [Allocatore host](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18261551454): collisione OBSERVED prima di init; 2 membri ELF, 9 definizioni/6 riferimenti rinominati, altri globali invariati; CRT e arena separati, rifiuto casi non supportati, PASS. [Material](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18262655245) 4096 pixel zero errori, zero compilazioni/letture runtime, exit0 e PPM identico; [site draw](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18262495370) e [site state](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18261531740) entrambi PASS guest exit0.

[Telemetria run7](https://github.com/ulustario/galaxy-360/actions/runs/52800689974/artifacts/18262107219): 19,07 s, tre campioni, quattro CPU, CPU busy30,46–38,53%, iowait6,17–9,64%, cgroup CPU1,21–1,53 core; RAM disponibile min14498,64 MiB, cgroup RAM max3385,22 MiB, disco host W max56,67 MiB/s, cgroup W58,52 MiB/s, sampler10,52ms (0,055% wall). Lo RSS PGID25,98 MiB è sottostimato, non usarlo come picco compilatore; prossima v2 segue albero PPID anche per figli separati. La fase corta resta non sufficiente per valutare numericamente un RAM disk; non modificato il parallelismo.

## Campagna 8 — integrazione preparata, non avviata
- Tutti i 15 gate precedenti, job host, cache, workflow e marker conservati. Aggiunto `game-allocator` (16 XEX) da [484e0d4](https://github.com/ulustario/galaxy-360/commit/484e0d4558b3fe92cf281ddc3fede4c01aa67cba), vero archivio PPC32 e remap nove operatori, stage privato degli otto file raw pinned; test host e rifiuto ABI host nel percorso produzione già verificati. Build e target guest ancora da provare.
- [Sampler v2](https://github.com/ulustario/galaxy-360/commit/60a91e4fdd5388835ebc70c39cc5cbcda38d29e3) rileva tree RSS via PPID, conserva separatamente PGID e cgroup lifetime peak/anon/file, non legge cmdline e non cambia parallelismo o cache. Test detached/cancel host PASS; stesso wrapper Linux esistente, TSV separato anche su failure.
- Prossimo traguardo: chiusura build reale Petari e host attach statico, non più soltanto prove isolate. Vedere piano [game closure](ports/xbox360/material_bridge/SITE_WALK_INTEGRATION.md): utilizzare le vere entry di gioco e la tabella NebulaHostServices; primo rendering reale da Frame::end/TypedDraw, registry con lifetime esplicito, poi mesh/TEV/pass. Nessun bene di gioco, nessuna nuova GHA avviata in questo ramo.
