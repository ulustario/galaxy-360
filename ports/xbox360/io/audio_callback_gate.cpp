// SPDX-License-Identifier: GPL-3.0-only
// Test host della callback reale XsdkAudioDevice. SDL/xsdk hardware mock soltanto;
// nessun fallback/dati del gioco. La callback gira davvero su un thread.
#include "galaxy/audio_device.h"
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#include <xsdk/thread.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>

struct SDL_AudioStream {
    std::recursive_mutex lock;
    SDL_AudioStreamCallback callback=nullptr;
    void* context=nullptr;
    std::atomic<bool> stop{false},paused{true};
    std::thread worker;
};
static std::atomic<unsigned> submitted{0},renders{0},quit_count{0};
static std::atomic<bool> entered{false},release_render{false},joined{false};
extern "C" {
void SDL_SetMainReady(void){}
bool SDL_SetHintWithPriority(const char*,const char*,SDL_HintPriority){return true;}
bool SDL_SetHint(const char*,const char*){return true;}
bool SDL_InitSubSystem(SDL_InitFlags){return true;}
const char* SDL_GetCurrentAudioDriver(void){return "xsdk";}
void SDL_QuitSubSystem(SDL_InitFlags){++quit_count;}
const char* SDL_GetError(void){return "synthetic boundary";}
SDL_AudioStream* SDL_OpenAudioDeviceStream(SDL_AudioDeviceID,const SDL_AudioSpec* spec,
        SDL_AudioStreamCallback callback,void* context) {
    if(spec->freq!=48000||spec->channels!=2||spec->format!=SDL_AUDIO_F32)return nullptr;
    auto* stream=new SDL_AudioStream;stream->callback=callback;stream->context=context;return stream;
}
SDL_AudioDeviceID SDL_GetAudioStreamDevice(SDL_AudioStream*){return 1;}
bool SDL_GetAudioDeviceFormat(SDL_AudioDeviceID,SDL_AudioSpec* spec,int* frames){
    *spec={SDL_AUDIO_F32BE,6,48000};*frames=256;return true;
}
bool SDL_ResumeAudioStreamDevice(SDL_AudioStream* s){
    s->paused.store(false);
    if(!s->worker.joinable())s->worker=std::thread([s]{
        while(!s->stop.load()){
            if(!s->paused.load()){
                std::lock_guard<std::recursive_mutex> guard(s->lock);
                if(s->callback)s->callback(s->context,s,4096,4096);
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(2));
        }
    });
    return true;
}
bool SDL_PauseAudioStreamDevice(SDL_AudioStream* s){s->paused.store(true);return true;}
bool SDL_SetAudioStreamGetCallback(SDL_AudioStream* s,SDL_AudioStreamCallback cb,void* ctx){
    std::lock_guard<std::recursive_mutex> guard(s->lock);
    s->callback=cb;s->context=ctx;return true;
}
void SDL_DestroyAudioStream(SDL_AudioStream* s){
    s->stop.store(true);if(s->worker.joinable())s->worker.join();delete s;
}
int SDL_GetAudioStreamQueued(SDL_AudioStream*){return 0;}
bool SDL_PutAudioStreamData(SDL_AudioStream*,const void* input,int size){
    if(size!=4096)return false;
    const auto* samples=static_cast<const float*>(input);
    for(int i=0;i<1024;++i)if(samples[i]!=0.0f)return false;
    ++submitted;return true;
}
NTSTATUS xsdk_thread_move(uint32_t){return 0;}
}
namespace galaxy::host {
std::unique_ptr<AudioDevice> open_null_audio_device(std::uint32_t) {
    std::abort(); // non deve essere invocato nel gate SDL riuscito
}
}
static bool wait(std::atomic<bool>& flag){
    for(int i=0;i<200;++i){
        if(flag.load())return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
    return false;
}
int main(){
    auto device=galaxy::host::open_audio_device();
    if(device->rate()!=48000)return 1;
    device->start([](float* out,std::uint32_t frames,std::uint32_t rate){
        if(frames!=512||rate!=48000)std::abort();
        for(unsigned i=0;i<frames*2;++i)out[i]=0.0f;
        ++renders;entered.store(true);
        while(!release_render.load())std::this_thread::sleep_for(std::chrono::milliseconds(1));
    });
    if(!wait(entered)){release_render.store(true);device->shutdown();return 2;}
    std::thread closer([&]{device->shutdown();joined.store(true);});
    std::this_thread::sleep_for(std::chrono::milliseconds(30));
    bool premature=joined.load();
    release_render.store(true);closer.join();
    unsigned finished=renders.load();
    device->shutdown();std::this_thread::sleep_for(std::chrono::milliseconds(25));
    if(premature||!joined.load()||finished!=renders.load()||!submitted.load()||quit_count.load()!=1)return 3;
    std::printf("GALAXY360_AUDIO_CALLBACK_SHUTDOWN_PASS renders=%u submitted=%u rate=%u\n",finished,submitted.load(),device->rate());
    return 0;
}
