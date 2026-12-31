# Primo prefisso ParticleResourceHolder originale

NPTC è il formato cooked da crates/nebula-import/src/cook/particles.rs.
Il profilo qui supportato e verificato è volutamente **vuoto**: header
canonico di 32 byte, otto word 0x4354504e,1,0,0,32,32,0,0. Due tabelle
NTBL di 64 byte seguono il writer TableIr per una colonna name /
GroupName, zero righe, stringa vuota e padding. Sono fixture inventate
e non riproducono effetti del gioco.

Il lettore limitato accetta solo questo profilo, converte numericamente
tutte le word in copia di pari dimensione con byte order esplicito, non
modifica la sorgente; 292 casi negativi di troncamento, bit mutation,
capienza, ordine errato o alias sono respinti prima di scrivere. Prova
pure separata particle-empty su host sanitizzato e PPC.

Nel gate native-game-system-particle il vero GameSystem
initAfterSystemArchiveLoaded entra dopo la richiesta originale, carica
le cinque font già provate, poi invoca il vero
GameSystemObjHolder::initAfterSystemArchiveLoaded. Quest'ultimo crea il
vero ParticleResourceHolder utilizzando il vero AssetFolder
/ParticleData/Effect. Il costruttore diagnostico convalida i byte alle
dimensioni autorevoli del folder, converte NPTC empty e NTBL in copie
dell'arena proprietaria, e chiama le vere ParticleResources e
Table::attach. I nomi e i gruppi non hanno righe; si verifica la query
originale di chiave inesistente, gli indici vuoti, la copia distinta e
il payload LE originale. La prova termina prima di initGameData,
StarPointer e tutte le altre istruzioni di archivio. I figli noti
sono rilasciati in ordine inverso e le arene finali tornano al baseline.

Marker GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0.
La guardia e la conversione di questo profilo sono solo diagnostiche:
non è un parser NPTC generale né un test di rendering particelle.
