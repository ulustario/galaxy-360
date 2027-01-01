# Costruzione originale del menu impostazioni e preparazione, ancora nascosti

Le due nuove varianti diagnostiche estendono, distintamente, `GameSystem::initAfterSystemArchiveLoaded` dopo il confine SysInfoWindow già verificato. Non alterano il percorso originale dei costruttori. Il codice diagnostico osserva e chiude le istanze statiche solo al termine della prova; la proprietà normale resta invariata. Il menu non viene aperto, non riceve input, non esegue movement o draw. La preparazione non simula avanzamento, resta `PhaseNone` e non avvia il titolo.

## SettingsScreen

Host originale 1600 membri d'archivio, tre TU sostituite (GameSystem, NebulaSettingsMenu, NebulaPaneKit). Esito: `GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0`.

Sono 2126 pane reali: 96 righe, ciascuna con vere finestre/materiali distinti e testi reali con font preso in prestito; 8 schede, 48 chip delle righe, 6 pulsanti mod, footer e tre scelte. I quattro kit sintetici (SysInfoWindow, InformationWindow, SysInfoWindowMini, BackButton) vengono clonati nel vero arena della Layout destinazione, non sostituiti nel ResourceHolder. Nessun aggiornamento dello stato host; actor morto e menu chiuso. I buffer di crescita della schermata vengono liberati nella chiusura diagnostica, la vera Ui::Layout possiede/distrugge pane e materiali. Verifica esatta dei raw e degli archivi TPL, nessun fallback non limitato. Audio diagnostico senza note, STOP/join74 e arena stock con exit 0.

Host log SHA-256 `5586b49af0dbff9c342b3e5e30ce71dddbad1addc1a2e408bf1d5774069ff48a`; archivio isolato `13fe376820e53b404ab718cfa00d9ce6411076d121bf729c64124a18c59f18d9`.

## PrepareScreen

Host originale stesso archivio con due TU aggiunte (GameSystem e NebulaPrepare), tre kit già esistenti, nessun nuovo dato del gioco. Esito: `GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0`. 13 pane originali di base sintetica + 8 costruiti dalla vera schermata; quattro finestre distinte, due TextBox, font preso in prestito, nessuna percentuale visualizzata, `mFrame=0`, `mWaited=0`, `mShown=0`, `mDoneFrame=-1`. Nessuna apertura, aggiornamento o progresso forzato. Chiusura originale audio STOP/join73, nessuna coda, distruzione stock della scena e arena, exit 0. Tutti i prefissi precedenti, incluso Settings2126, passano.

Host log SHA-256 `a0b8881aee703c7476de53079f930e3c5294e3b898e0784bd965138dbae50a81`; archivio isolato `37e3944390a72775b3f7487f450f8c95f4505a06df3c748aa554c85e04116735`, CRT17/422 riferimenti, allocator9/2550, membri1600. Le sei varianti precedenti Home, Battery, Wipe, Icons, SysInfo e Settings sono state ricollegate contro questo archivio e tutte hanno restituito zero. Il collaudo PPC/Xenia delle due nuove varianti resta da confermare; nessuna affermazione di gioco/archivio completo o di resa grafica di queste schermate.
