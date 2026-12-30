# Galaxy360: proseguimento audio e controller nativi

Base Nebula 4f40d958b58e6d96e5063c68abd56e605c601869; XSDK 6fc921789543ca47eb869419dfef9fac35912999; SDL-xenon adb87a744ae056f1849718770cf198fa6c4899f9.

## Input
Il provider chiama XamInputGetState per ciascuna porta 0..3 e XamInputSetState per vibrazione. XamIsUIActive sopprime input quando la Guide è attiva. Riusa LiveControlsEngine e rumble originali per movimento, puntamento, StarBall/SurfRay, co-star, eventuali deadzone impostate dall'utente. Xbox 360 non offre sensori Wii: non fabbrichiamo IMU/IR. Il watchdog disattiva motori a disconnect/Guide/scadenza/fine. Il bridge xam_host_bridge.hpp espone start_input, game_input, co_star_input, connected_mask, game_rumble e shutdown_input. Il futuro host_main.cpp deve collegare questi hook alle richieste svc_input_read/controller effettive conservando input_sample e ControlsMotion originali; questo commit non sostituisce host_input desktop né implementa un menu.

## Audio
Provider AudioDevice nativo SDL-xenon a 48000 F32 stereo sorgente, dispositivo fisico F32BE 6ch/256 frames. Nessun ricampionamento supplementare dei dati già 48k; il mixer originale può convertire i dati Wii 32k necessari. SDL gestisce layout fisico. Prima baseline stereo (5.1 effettivo non validato). queued_frames misura byte in ingresso SDL, non latenza hardware totale. Se mancano device/rate richiesti, log e fallback NullAudioDevice già originale e regolato nel tempo.
stage_audio_lifecycle.py applica guardie target alla copia di lavoro: worker NullAudioDevice cancellabile/joinable; NativeGameAudio esegue shutdown prima di distruggere State e riusa device nei setup ripetuti. Il backend rimuove la callback sotto lock SDL dopo aver messo in pausa e poi distrugge lo stream, senza lasciare callback sullo State distrutto. Integratore deve chiamare gAudio->shutdown() nel thread proprietario PRIMA del teardown servizi/gioco, non nel comando NEBULA_AUDIO_STOP (potrebbe essere callback), e shutdown_input() allo shutdown. Non riusare host XAudio2 desktop in target.
native_io.cmake crea l'archivio adapter, non le unità originali Nebula: il chiamante collega native_audio.cpp, native_input.cpp, input_bindings.cpp, pointer_control.cpp, tilt.cpp, rumble.cpp, input/live_controls_engine.cpp, input/controls_engine.cpp e settings effettivi. Staging audio prima di configurare, SDL3::SDL3-static nativo.

## Test
Il precedente gate sintetico puro è già stato linkato su host: input=0 audio=0 48000. Nuove unità verificate in sintassi con header reali (provider/bridge XAM e backend audio); stage_audio_lifecycle.py --check ha superato gli anchor originali. I nuovi gate test_xam_host.sh e test_audio_host.sh usano implementazioni logiche reali, simulando soltanto i confini hardware e silenzio. Eseguiti realmente su host Linux, con codice Nebula sparso (185 file), header xsdk e SDL-xenon ai pin sopra, entrambi exit 0:

- `GALAXY360_XAM_PROVIDER_PASS` (`HOST_XAM_EXIT=0`)
- `GALAXY360_AUDIO_LIFECYCLE_STAGING_PASS`
- `GALAXY360_AUDIO_CALLBACK_SHUTDOWN_PASS renders=1 submitted=1 rate=48000` (`HOST_AUDIO_EXIT=0`). Il render era deliberatamente bloccato su un thread: shutdown ha atteso il rilascio, ha eliminato callback e device, senza render ulteriori.

La variante host prova mappatura reale Nebula e sincronizzazione callback, ma simula le chiamate XAM/SDL al confine hardware. Il prossimo gate deve collegare ed eseguire il provider sul target XEX/Xenia e poi verificare audio fisico su console; non è ancora una prova del loop di gioco completo. Nessun asset del gioco, chiave, firmware o musica. Nessuna dichiarazione audio fisico o gioco avviabile.


## Gate host riproducibile

`bash ports/xbox360/io/ci_host.sh` (Ubuntu con Git, g++, Python 3 e accesso ai tre repository pubblici): crea tre checkout temporanei e sparsi, blocca gli SHA esatti, chiama entrambi i test, rimuove i checkout al termine. Non importa ROM, pacchetti gioco, video, audio o asset. Non compila il gioco e non produce un XEX. Il wrapper stampa `GALAXY360_NATIVE_IO_HOST_CI_PASS` solo se passano i due test. La sintassi del wrapper è verificata; le due invocazioni sottostanti hanno già passato la prova sopra. L'integrazione nel workflow coordinato è separata.
