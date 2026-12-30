#!/usr/bin/env python3
"""Stage solo API/lifetime audio Nebula, sul checkout di lavoro target."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1:
        raise RuntimeError(f"Nebula audio anchor changed: {a!r}, count={s.count(a)}")
    return s.replace(a,b,1)

def transform(path,text):
    if path=="runtime/include/galaxy/audio_device.h":
        return one(text,"    virtual ~AudioDevice() = default;","""    virtual ~AudioDevice() = default;
#if defined(NEBULA_XBOX360)
    // Owner-thread only: return after every device callback has stopped.
    virtual void shutdown() noexcept = 0;
#endif""")
    if path=="runtime/include/galaxy/native_audio.h":
        return one(text,"    void stop();","""    void stop();
#if defined(NEBULA_XBOX360)
    // Fine titolo, dal thread proprietario; non cambiare NEBULA_AUDIO_STOP.
    void shutdown() noexcept;
#endif""")
    if path!="runtime/src/native_audio.cpp":
        raise RuntimeError("Unexpected audio path "+path)
    text=one(text,"    explicit NullAudioDevice(std::uint32_t rate) : rate_(rate) {}",
             """    explicit NullAudioDevice(std::uint32_t rate) : rate_(rate) {}
#if defined(NEBULA_XBOX360)
    ~NullAudioDevice() override { shutdown(); }
    void shutdown() noexcept override {
        stopped_.store(true,std::memory_order_release);
        if(worker_.joinable())worker_.join();
    }
#endif""")
    text=one(text,"        std::thread([this, render = std::move(render)] {",
             """#if defined(NEBULA_XBOX360)
        if(worker_.joinable())return;
        stopped_.store(false,std::memory_order_release);
        worker_=std::thread([this, render = std::move(render)] {
#else
        std::thread([this, render = std::move(render)] {
#endif""")
    text=one(text,"            for (;;) {\n                if (steps_each != 0u",
             """#if defined(NEBULA_XBOX360)
            while(!stopped_.load(std::memory_order_acquire)) {
#else
            for (;;) {
#endif
                if (steps_each != 0u""")
    text=one(text,"                std::this_thread::sleep_until(next);",
             """                std::this_thread::sleep_until(next);
#if defined(NEBULA_XBOX360)
                if(stopped_.load(std::memory_order_acquire))break;
#endif""")
    text=one(text,"        }).detach();",
             """#if defined(NEBULA_XBOX360)
        });
#else
        }).detach();
#endif""")
    text=one(text,"    std::atomic<std::uint32_t> rate_;",
             """#if defined(NEBULA_XBOX360)
    std::atomic<bool> stopped_{false};
    std::thread worker_;
#endif
    std::atomic<std::uint32_t> rate_;""")
    text=one(text,"NativeGameAudio::~NativeGameAudio() = default;",
             """#if defined(NEBULA_XBOX360)
NativeGameAudio::~NativeGameAudio(){shutdown();}
void NativeGameAudio::shutdown() noexcept {
    State& s=*state_;
    s.running.store(false,std::memory_order_release);
    // Il puntatore resta valido mentre il device attende l'ultimo render.
    // unique_ptr::reset prima del join lascerebbe State::render senza device.
    if(s.device){s.device->shutdown();s.device.reset();}
    s.tick={};s.started=false;
}
#else
NativeGameAudio::~NativeGameAudio() = default;
#endif""")
    text=one(text,"        s.device = ::galaxy::run_option_flag(::galaxy::run_options().audio_wav_dump_only, false) ? open_null_audio_device(rate) : open_audio_device();",
             """#if defined(NEBULA_XBOX360)
        // Setup ripetuto dalla callback di gioco: riusa il device invece
        // di distruggerlo sul proprio thread (solo owner puo' fare join).
        if(!s.device)
#endif
        s.device = ::galaxy::run_option_flag(::galaxy::run_options().audio_wav_dump_only, false) ? open_null_audio_device(rate) : open_audio_device();""")
    return text

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree",type=Path,help="checkout target separato, non l'upstream in uso")
    parser.add_argument("--check",action="store_true",help="valida gli anchor senza scrivere")
    a=parser.parse_args()
    paths=["runtime/include/galaxy/audio_device.h","runtime/include/galaxy/native_audio.h","runtime/src/native_audio.cpp"]
    changed={p:transform(p,(a.tree/p).read_text(encoding="utf-8")) for p in paths}
    if not a.check:
        for p,s in changed.items():(a.tree/p).write_text(s,encoding="utf-8")
    print("GALAXY360_AUDIO_LIFECYCLE_STAGING_PASS")

if __name__=="__main__":
    main()
