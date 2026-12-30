# Galaxy 360 — registro vivo

Aggiornato 30 dicembre 2026. Fork pubblico di [fakerdoeslinux/galaxy-360](https://github.com/fakerdoeslinux/galaxy-360), baseline `c9dc30e013e77d4971080b0459600c11b1bda0f4`. Ramo di sviluppo separato; main invariato. Priorità del programma generale: Jet2 rimane prioritario.

## Stato verificato
- Fork pubblico creato; upstream GPL-3.0, licenza e attribuzioni da conservare. Nessuna build o esecuzione Xbox 360 ancora dimostrata.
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
