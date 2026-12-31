# SystemArchive: prima istruzione originale, cinque font reali

Il gate native-game-system-fonts parte dalla vera richiesta LoadSystemArchive
e richiama solo il prefisso originale di initAfterSystemArchiveLoaded:
createFontFromFile. Una guardia weak dedicata alla prova termina subito
dopo tale istruzione; non esegue il nerve stock di completamento, non
dichiara l'archivio caricato e non modifica il normale percorso runtime.

Il vero AssetStore monta cinque NFNT sintetiche distinte a
/LayoutData/Font, tutte 2208 byte, con avanzamento del carattere inventato
A rispettivamente 2..6 e identificativi texture distinti. Il loader
originale crea cinque veri ResFont e le loro copie native permanenti,
verifica il carattere alternativo, sostituisce la font embedded e
rimuove la relativa risorsa. Il blocco dati embedded ritirato viene
riottenuto dal vero allocatore, prova del rilascio. Il puntatore
embedded-folder rimasto obsoleto nel codice originale viene azzerato
solo per il teardown terminale di questa prova, evitando un secondo
delete. Le altre cinque copie vengono rilasciate prima di distruggere
le arene.

Marker GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0.
Non prova le font originali, layout di titolo, il resto del SystemArchive
o l'uscita video.
