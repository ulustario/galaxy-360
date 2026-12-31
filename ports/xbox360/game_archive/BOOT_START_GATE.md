# BootScene originale: avvio e primo tick in attesa

Il gate native-game-boot-start è distinto da BootScene Ready. Dopo il
vero controller Ready, due ulteriori chiamate al vero spine di GameSystem
eseguono GameSequenceProgress Booting→Boot, poi l'originale exeBoot che
avvia la scena e richiede il SystemArchive. Il vero GameSystem passa a
LoadSystemArchive step zero; l'arena corrente è permanente e
NameObjRegister punta al proprio holder originale.
Il controller stock effettua il passaggio a Normal e il suo updateScene
esegue il primo tick di BootScene WaitReadDoneSystemArchive, step1.
Il test non invoca il successivo tick di GameSystem: la richiesta
dell'archivio è attiva ma il corpo di caricamento non è ancora eseguito.

Marker GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0.
Teardown stock e audio STOP/join restano verificati. Non è un titolo,
non è un caricamento completo dell'archivio, non è un frame GPU.
