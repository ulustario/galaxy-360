# BootScene originale: costruzione, Ready e teardown

Gate indipendente `native-game-boot-scene`; il gate precedente sui due
nerve Audio+Boot conserva il suo limite (richiesta Boot, nessuna scena).
In questo ingresso il controller originale riceve quella richiesta e
`checkRequestAndChangeScene` percorre le fasi stock WaitDrawDone,
ChoosePlayerVoices, initializeScene, InvalidateSystemWipe e Ready, senza
intervenire sui suoi stati né montare il SystemArchive.

Le due arene scena e file sono distinte e realmente create da Arenas. Il
controller ha corrente Boot, next None, nessuna richiesta pendente, Ready
e inizializzazione End. La vera BootScene è ancora prima del titolo e
il suo spine è a step zero. SceneNameObjListExecutor, SceneObjHolder e
Spine appartengono all'arena scena, così come i cinque oggetti creati
dal codice originale (NameObjExecuteHolder, StopSceneController,
SceneNameObjMovementController, CameraContext, NameObjGroup). Il test
verifica la membership di ciascun oggetto, non un oggetto sostitutivo.

Il controller esegue poi il proprio `destroyScene` originale; l'host
controlla esattamente due regioni in più durante la scena e il ritorno alla
quantità precedente dopo la distruzione. Nessuna scena o arena files resta,
il motore audio ancora vivo effettua il proprio STOP e join reale, la
terminazione finale rilascia tutti i proprietari e ripristina le
statistiche delle arene. Marker:
`GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0`.

Prova host indipendente verde. Il gate PPC verifica i simboli originali e
i marker effettivi e l'uscita Xenia zero, ma l'esecuzione target va confermata
in CI. Non è il titolo, non è un primo frame video, non è un caricamento
dell'archivio sistema, non è gameplay e non richiede asset originali.
