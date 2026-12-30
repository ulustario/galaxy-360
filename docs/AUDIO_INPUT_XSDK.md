# Galaxy360: audit audio/controller e primo confine nativo
Data: 30 dicembre 2026. Base Galaxy360 694f56bc17719e394df6258f1c5adbdf793ac13c
e [Nebula 4f40d958b58e6d96e5063c68abd56e605c601869](https://github.com/keepvaibin/nebula/tree/4f40d958b58e6d96e5063c68abd56e605c601869).
GPL-3.0-only. Nessun asset del gioco, audio musicale, ISO, XDK o binario proprietario acquisito.
Non ancora collegato al gioco né verificato su PowerPC/Xenia/console.

## Input reale e punti mancanti

- `native/host/host_main.cpp` a 2590–2735: `controls_input()` chiama
  `native_game_input(frame,mode,tilt_section)`; `svc_input_read` pubblica un
  `NebulaInputSample` del vero servizio (anche tilt/spin). 
  La via renderer gestisce player 1 e co-star player 2. La via headless restituisce riposo:
  non è un sostituto per gameplay.
- `runtime/src/input/host_input.cpp` usa le Win32 Raw Input/keyboard,
  XInput e HID anche fuori dalla sola lettura pad. L'attuale
  `patches/0002-xbox360-platform.patch` aggiunge XInput soltanto nel
  `host_window_xbox360.cpp::poll_exit_chord` per uscire, non il pad della
  partita o la mappatura WPAD.
- `runtime/include/galaxy/input_bindings.h` / `runtime/src/input_bindings.cpp`
  già distinguono XInput button bits e mapping semantico (A/B, shake,
  puntatore, Z, jump/back). Non reimplementare i pulsanti del Wii.
- `runtime/src/input/live_controls_engine.cpp` / `LivePad` accettano
  `PadSample` e metadati di slot/sensori; il right stick è puntatore se
  gyro/touch assenti. `runtime/src/tilt.cpp` già traduce lo stick sinistro
  senza IMU nei vettori gravitazionali Star Ball e surf Ray.
  `wiimote_motion.cpp` è per un vero sensore: non simulare pacchetti fisici.
- `runtime/src/native_input.cpp` e `runtime/src/pointer_control.cpp` espongono
  deadzone per asse sinistro e radiale destra, come il desktop. Il candidato
  `console_io.hpp::sample` usa queste funzioni reali, mantiene Y positivo
  verso l'alto fino al livello logico, normalizza trigger, maschera bit
  XInput riservati, azzera disconnessione. `io_gate.cpp` verifica il mapping
  con `default_binding_table` e `evaluate_pad_bindings` originali, e 
  tilt Star Ball/Ray con stick.

Passo di integrazione: wrapper hardware XAM/4 slot via xsdk a `PadPacket`,
pubblica `LivePad` senza IMU/gyro/touch, preserva `LiveControlsEngine`,
gating settings/exit chord, `native_game_rumble` su XAM, hotplug e controller
roster, separa provider Win32/HID non applicabili. Porta anche il mapping
co-star (puntatore e pulsanti del secondo pad senza movimento Mario),
nessun player fittiziamente connesso. Test sintetici per disconnect,
deadzone, cardinali/diagonali, shake edge/repeat, pointer recenter e tilt,
poi Xenia e pad fisico.

## Audio effettivo

`runtime/include/galaxy/audio_device.h` è l'ABI piattaforma; `NativeGameAudio`
in `runtime/src/native_audio.cpp` usa `AudioMixer`, che riceve le voci dal gioco
a 400 tick/s. Il materiale Wii ha filtri e delay a 32 kHz; il mixer sa
interpolare al rate uscita (48 kHz) **quando necessario**. Non ricampionare
nuovamente F32 48 kHz a un secondo clock. Il filmato se presente ha una
via `movie_audio` e clock di compensazione del buffer; non è il filmato
a dover essere sostituito con una pausa fittizia.

`patches/0002-xbox360-platform.patch::audio_device_xbox360.cpp` propone XAudio2
48k stereo con quattro blocchi da 512. Problemi verificati per sorgente,
non runtime:
1. dipende dall'XDK proprietario non disponibile nel percorso xsdk;
2. quando fallisce la voice non esiste un clock no-device: `start()`
   richiama una sola volta il render e poi ritorna; non basta chiamarlo
   fallback (Nebula ha già `open_null_audio_device(rate)`);
3. count playing incrementato dopo SubmitSourceBuffer, mentre il callback
   può sottrarre, e stato running/voice richiede sincronizzazione reale
   nella chiusura;
4. `NativeGameAudio::State` (anche patch Linux) ha `device` come primo
   membro e distruttore default: l'ordine inverso C++ distrugge per primo
   mixer, pending e tick, **device ultimo**, mentre la callback cattura
   State per riferimento. Correggere il destructor con stop/running false
   e `device.reset()` esplicito all'inizio, prima di liberare il mixer,
   e gestire setup ripetuto. Non aspetta solo l'uscita del processo.

Percorso consigliato: `platform/sdl/audio_device_sdl.cpp` già implementa
l'ABI corretto. Adattatore xsdk/SDL-xenon con source F32 nativo 48k stereo,
validazione reale device F32BE/48k/6 canali, callback con buffer fisso e
fallback null **pacing reale**. `AudioPull` in questo checkpoint fornisce
solo il confine numerico per il callback: chunk <=512 frame, nessuna
riallocazione, errore byte non allineati/sink failure, nessun secondo
resampling. `queued_frames()` va misurato e coordinato col clock movie;
SDL queue è quantità in ingresso, non latenza hardware completa. La
modalità 5.1 propria di Nebula richiede un ulteriore gate canali/mapping;
il primo target è stereo stabile. Chiudere/join del device prima del
distruttore State e niente callback dopo il release.

## Gate

Da checkout Nebula **pulito e già autorizzato** del pin sopra (senza dati):
`bash ports/xbox360/io/test_host.sh /path/nebula`.
Compila e collega soltanto native_input, input_bindings, pointer_control e
tilt originali con i test sintetici. Il gate audio usa dati numerici non
musicali; controlla ordine L/R, rate, chunk e rifiuto sink.
Sintassi C++20 della nuova unità verificata con gli header esatti pin in
memoria. Esecuzione host link completo, backend SDL nativo e Xenia
rimangono da eseguire; nessun GHA avviato.
