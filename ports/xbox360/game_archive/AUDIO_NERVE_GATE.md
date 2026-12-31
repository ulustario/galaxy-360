# GameSystem Audio e richiesta Boot originali

Il gate `native-game-audio-nerve` è distinto dal precedente
`native-game-audio-init` e usa lo stesso archivio completo e la stessa
fixture zero-note. La precedente verifica di guardia scena genera una richiesta
diagnostica None; per questo ingresso il test ripristina esattamente lo stato
e il puntatore catturati prima della guardia. Prima del nuovo confine sono
quindi provati scene corrente/next None, nessuna richiesta pendente, nessuna
istanza e nessuna arena scena.

L'ultimo `setNerve` di finishInit lascia InitializeAudio pendente (step -1).
Il primo vero `NerveExecutor::updateNerve` chiama il codice originale
`GameSystem::exeInitializeAudio`, che crea il motore via l'holder, esegue
`updateSceneController` e passa a InitializeBootScene step 0. Si verifica
l'incremento di uno dei due spine reali SaveDataHandleSequence e
GameSequenceProgress. Il secondo vero tick invoca
`GameSystem::exeInitializeBootScene` e tramite `MR::requestChangeScene`
registra la richiesta Boot nello stock GameSystemSceneController.
I due spine di sequenza avanzano due volte; lo spine controller non è ancora
eseguito e la scena non è stata allocata. Il nuovo marker richiede questi
fatti, non soltanto un valore impostato artificialmente:

`GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0`

Segue lo stesso reset reale del motore, callback STOP, join a 400 Hz e
nessun tick dopo join del gate audio, poi la liberazione inversa delle arene.
Nessuna musica, nota, campione originale, uscita audio o scena costruita.
Verifica locale dell'archivio completo: tutti i quindici ingressi host
separati superati; target PPC/Xenia da confermare in CI.
