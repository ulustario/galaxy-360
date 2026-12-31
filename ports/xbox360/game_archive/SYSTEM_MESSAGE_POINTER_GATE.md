# Inizializzazione parziale SystemArchive: messaggi e puntatori

## Confine verificato

Questi due checkpoint indipendenti proseguono l'istruzione originale
`GameSystemObjHolder::initAfterSystemArchiveLoaded()` dopo il
`ParticleResourceHolder`: prima `MessageHolder::initGameData()`, poi
`MR::createStarPointerLayout()`. Non eseguono il nerve di completamento
dell'archivio. I dati sono piccoli fixture sintetici, non asset del gioco.

- Messaggi: `/MessageData/Message` contiene NMSG160 e NTBL192 con due
  record inventati Gamma/Zeta, distinti dai messaggi di sistema Alpha.
  Il vero `MessageHolder`, `MessageData` e `MessageSystem` conservano i
  buffer originali little-endian e possiedono copie native separate.
  Verificati lookup game/layout, metadati camera, nodo, assenza di
  lookup incrociato e messaggi scena ancora non inizializzati.
- Puntatori: il vero `StarPointerDirector::createLayout` costruisce
  due `StarPointerLayout`, due `StarPointerCommandStream`,
  due `StarPointerNumber` e una `StarPointerGuidance`.
  I cinque layout e una animazione provengono dal cooker Nebula
  fissato, con sorgenti geometrici semplici e inventati; il solo
  texture Blur è una I8 4×4 sintetica. Nessun movimento, interazione o
  disegno dei puntatori viene eseguito. Il layout guida non contiene
  un vero TextBox e il test non dichiara che il testo sia mostrato.
- Si verifica l'identità delle cache dei veri LayoutHolder e
  ResourceHolder, ma le due copie delle scene Layout e dell'animazione
  Position restano indipendenti. Verifiche integrali byte-per-byte
  delle sette risorse montate e delle tre copie native (Position×2,
  NBTI). L'animazione originale appena inizializzata ha frame 0/10,
  rate zero. La texture non viene registrata/disegnata da questo
  checkpoint; il gate NBTI separato verifica la registrazione e il rilascio.
- Registro NameObj svuotato prima della distruzione esplicita inversa
  di nodi, controlli, player, gruppi, link, layout, buffer Blur e spine.
  Cache dei file possedute dall'arena permanente; rilascio dell'arena
  con verifica integrale dei contatori prima/dopo. Restano tutti i
  controlli precedenti del BootScene e il clock audio diagnostico
  con STOP/join; nessun output audio o controllo fisico.
- Gli stage modificano soltanto la copia temporanea dei sorgenti
  originali in CI. Il profilo Pointer ha dimensioni e nomi esatti,
  rifiuta input fuori insieme senza usare un fallback non limitato.
  SHA pre/post e fixture sono fissati; la macro del solo checkpoint
  non attiva alcuna strada di produzione. Profilo arena 64 MiB limitato
  al collaudo; limite produzione 128 MiB non modificato.

## Criteri e risultati

Host su archivio originale completo, 1600 membri e isolamento CRT/
allocator: passano tutti i 19 checkpoint preesistenti e la costruzione
dei puntatori con chiusura pulita. La pipeline PPC/Xenia deve verificare
questi due nuovi checkpoint, i simboli delle funzioni originali e tutte
le regressioni; prima del risultato target non si dichiara il passaggio
del guest.

Marker attesi:
```
GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0
GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0
```

Per riprodurre le copie esatte del cooker vedere
`../pointer_profiles/POINTER_PROFILES_AUDIT.md` e
`../nbti/NBTI_AUDIT.md`. Nessun asset originale, musica o codice
proprietario aggiuntivo viene scaricato.
