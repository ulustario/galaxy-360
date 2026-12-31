# Profili sintetici StarPointer: solo costruttori

Le cinque RLYT e una RLAN vengono generate da `generate_profiles.py`, tutti dati sintetici, senza asset del gioco. `galaxy_synthetic_pointer.rs` chiama il vero `read_layout/write_layout` e `read_animation/write_animation` del cooker upstream `4f40d958b58e6d96e5063c68abd56e605c601869`. I sei `.hex` sono esattamente il risultato LE. Nomi usati per le chiamate originali, non un'asserzione sulla gerarchia o sull'arte reale.

| Profilo | Pane | Gruppi | Byte LE | SHA256 LE |
|---|---:|---:|---:|---|
| DPDPointer |7|1|804|0b86a6dc5974eb9a62d402c095bafa3ad753ebba450dda8a2ea507ed4e53d24b|
| DPDPointerSub |5|1|640|6371ab5c07abbc3ea67475be54cb44df5dbffc38f598e9e8929e13f65c1315f1|
| CommandStream |5|0|612|b5ee756f3cac18f7123ee220ee74ec1f186ab6d03dfe18cac724af22b76f98da|
| DPDPointerNumber |2|0|308|cb45ce7b03570a62b6bce64a2be397bf071fbd4c3ee8cadfd86f87d365b9a8bc|
| PointerGuidance |6|0|692|6c71e6966628a097acacefa95890359bd26671bc972e2d04ebf7c71b2069bd65|
| Position (NLAN) |1 target|—|128|6f037c5d57716621c058ef62aaface5f7d3bbfbcce567b6f44fff72ae5d534c7|

Tutti i layout includono il contenitore gruppi, anche quando vuoto (l'originale `initGroupCtrlList` lo dereferenzia). I due pointer hanno GroupRing con StarFrame/Star; CommandStream contiene PicRibbon, Arrow, PicArrow; NumberRoot è radice unica con curve RLPA translation X ai frame 0/10/20, frame size20, non loop, valori sintetici 0/10/20. PointerGuidance Guide1/Guide2 sono pane semplici, non TextBox; niente testo visualizzato. La texture Blur usa l'output sintetico NBTI separato del cooker, SHA78b2a74f6d4e79c97dd5ffab74d7a43c7c39d3535f795024410c4f720033baf8.

`oracle.py` verifica nomi, parent, gruppo/indici, contatori/byte, chiavi Position indipendentemente dal loader; emette header `pointer_fixture.hpp` con array originali LE e oracoli BE separati. Test puro ASan/UBSan: cinque `normalize` NLYT e un `clone` NLAN confrontati con le conversioni Python BE byte per byte, PASS. Lo stage `stage_layout_manager_pointer_x360.py` agisce soltanto dopo lo stage ErrorWatcher esatto, con macro diagnostica `GALAXY_NATIVE_GAME_SYSTEM_POINTER_TEST`: nomi noti, size reale da `AssetFolder`, mData/mResource/mSize/name esatti, gruppi/contatori, `BuildPlainSized`, nessun fallback. Solo Number accetta una Position128B, vero `CreatePlainAnimSized`, frame20/nonloop, clone privato dell'arena del Layout e raw immutato. Stage originale idempotente e compilato host. Non è reader generale, né grafica, né vera guida testuale, né prova di movimento o primo Wait animation. Il costruttore originale StarPointerDirector::createLayout è stato verificato su host nel reale GameSystem: due pointer, due CommandStream, due Number con Position (frame iniziale 0/10), una guidance, una texture Blur condivisa, 7 raw record confrontati byte per byte, 3 clone nativi (Position×2 e NBTI), stessi cache holder e rilascio inverso. Marker host `GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0`. La prova PPC e l’archivio completo restano da verificare.
