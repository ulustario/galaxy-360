# Inizializzazione audio originale: clock, reset e teardown

Gate diagnostico terminale indipendente `native-game-audio-init`. Si parte dallo
stesso archivio sorgente Game1596 e dai checkpoint realmente eseguiti da
GameSystem. Dopo il precedente NSND pre-clock si rilascia quella istanza; si
avvia il nuovo grafo attraverso `AudSystemWrapper::createAudioSystem` e
`AudNewAudSystem`, non mediante un sostituto del motore.

La fixture NBSTORE usa soli metadati sintetici: BCT, CSW, BMT, NMES e CIT vuoti
canonici. Nessuna nota, nessun campione audio, nessuna traccia proprietaria.
Il gate precedente `native-game-audio-meta` continua a usare le due tabelle e i
campioni zero separatamente. La copia BMT/NMES viene convalidata dalla
dimensione autorevole AssetFolder e allocata nell'arena proprietaria
permanente prima del parser originale. L'ingresso diagnostico è sotto macro:
non cambia il percorso normale in configurazioni non diagnostiche.

L'host headless usa il lock, stato e callback `gModule.audio_tick` originali
mediante un vero thread joinable, controllando START a 400 Hz, movimento,
seriali dei comandi realmente applicati, zero voci attive, `prepareReset` e
`requestReset(true)`. STOP deve provenire dal reset originale; il gate esige
almeno 70 tick, contatore esatto, join effettivo e assenza di tick successivi.
Il numero preciso di tick è dipendente dalla schedulazione (72 nella prova
host locale), non hardcoded. Dopo il join si raccolgono le risorse e si
distrugge l'arena audio mentre i singleton originali sono ancora validi per
i distruttori ArenaOwned; quindi si scollegano i singleton e si rilasciano
i proprietari root dei nomi e tutte le altre arene diagnostiche.

Marker richiesti:
`GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1`,
`GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1`,
`GALAXY_NATIVE_GAME_AUDIO_INIT PASS` più tutti i checkpoint precedenti
fino al SoundTable e uscita Xenia zero. Il gate controlla anche i simboli
originali PPC nel disassemblato. La prova host locale dei 14 ingressi
originali (negativo e positivi) è verde; il risultato PPC compare solo
dopo l'esecuzione CI.

Non è un test di musica, output audio, mixer fisico, scene di gioco,
BootScene o prestazioni della console. L'obiettivo successivo è il passaggio
originale `GameSystem::exeInitializeAudio` verso il boot, senza introdurre
asset originali nel repository.
