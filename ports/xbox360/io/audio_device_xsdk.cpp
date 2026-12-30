// SPDX-License-Identifier: GPL-3.0-only
// Implementazione reale dell'ABI AudioDevice di Nebula su SDL-xenon/xsdk.
#include "console_io.hpp"
#include "galaxy/audio_device.h"
#define SDL_MAIN_HANDLED
#include <SDL3/SDL_main.h>
#include <SDL3/SDL.h>
#include <xsdk/thread.h>
#include <atomic>
#include <cstdio>
#include <cstring>

namespace galaxy::host {
namespace {
class XsdkAudioDevice final:public AudioDevice {
public:
    ~XsdkAudioDevice() override { shutdown(); }
    [[nodiscard]] std::uint32_t rate()const override{return x360io::kRate;}
    [[nodiscard]] std::uint32_t queued_frames()const override{
        // Stima delle sole frame in ingresso SDL; non include pipeline DAC.
        return queued_.load(std::memory_order_relaxed);
    }
    void start(Render render) override {
        if(started_||closing_.load(std::memory_order_acquire))return;
        started_=true;render_=std::move(render);
        SDL_SetMainReady();
        const bool hint=SDL_SetHintWithPriority(SDL_HINT_AUDIO_DRIVER,"xsdk",SDL_HINT_OVERRIDE);
        if(hint){
#ifdef SDL_HINT_AUDIO_XSDK_HARDWARE_THREAD
            SDL_SetHint(SDL_HINT_AUDIO_XSDK_HARDWARE_THREAD,"3");
#endif
            initialized_=SDL_InitSubSystem(SDL_INIT_AUDIO);
        }
        if(initialized_){
            const char* driver=SDL_GetCurrentAudioDriver();
            if(driver&&std::strcmp(driver,"xsdk")==0){
                SDL_AudioSpec src{SDL_AUDIO_F32,2,static_cast<int>(rate())};
                stream_=SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,&src,pull,this);
                if(stream_){
                    SDL_AudioSpec physical{};int frames=0;
                    const auto id=SDL_GetAudioStreamDevice(stream_);
                    if(id&&SDL_GetAudioDeviceFormat(id,&physical,&frames)&&
                        physical.freq==48000&&physical.format==SDL_AUDIO_F32BE&&
                        physical.channels==6&&frames==256&&SDL_ResumeAudioStreamDevice(stream_)){
                        std::fprintf(stderr,"[audio] xsdk F32BE 48000 stereo -> 6ch; native clock\n");
                        return;
                    }
                    SDL_DestroyAudioStream(stream_);stream_=nullptr;
                }
            }
        }
        if(initialized_){SDL_QuitSubSystem(SDL_INIT_AUDIO);initialized_=false;}
        std::fprintf(stderr,"[audio] xsdk output unavailable; paced null device: %s\n",SDL_GetError());
        // Il vero clock nullo di Nebula; non fingere un dispositivo audio.
        fallback_=open_null_audio_device(rate());
        if(fallback_)fallback_->start(render_);
    }
    void set_paused(bool paused)override{
        if(stream_) {
            if(!(paused?SDL_PauseAudioStreamDevice(stream_):SDL_ResumeAudioStreamDevice(stream_)))
                std::fprintf(stderr,"[audio] xsdk pause/resume failed: %s\n",SDL_GetError());
        }
        if(fallback_)fallback_->set_paused(paused);
    }
    void shutdown() noexcept override {
        if(closing_.exchange(true,std::memory_order_acq_rel))return;
        if(stream_){
            // SDL mantiene il mutex stream dentro la callback. Disarmarla
            // attende ogni render ancora in esecuzione prima di distruggere
            // il device e prima che il proprietario elimini il mixer.
            SDL_PauseAudioStreamDevice(stream_);
            SDL_SetAudioStreamGetCallback(stream_,nullptr,nullptr);
            SDL_DestroyAudioStream(stream_);stream_=nullptr;
        }
        if(fallback_){fallback_->shutdown();fallback_.reset();}
        if(initialized_){SDL_QuitSubSystem(SDL_INIT_AUDIO);initialized_=false;}
        queued_.store(0,std::memory_order_relaxed);
        render_={};
    }
private:
    static void SDLCALL pull(void* context,SDL_AudioStream* stream,int additional,int) {
        auto& self=*static_cast<XsdkAudioDevice*>(context);
        if(self.closing_.load(std::memory_order_acquire)||!self.render_||self.error_)return;
        const auto result=self.pull_.feed(additional,
            [&](float* out,unsigned frames,unsigned rate){
                const int queued=SDL_GetAudioStreamQueued(stream);
                self.queued_.store(queued<0?0:unsigned(queued)/x360io::kFrameBytes,
                                    std::memory_order_relaxed);
                self.render_(out,frames,rate);
            },
            [&](const float* bytes,unsigned size) {return SDL_PutAudioStreamData(stream,bytes,int(size));});
        if(!result.complete){
            self.error_=true; // callback unica, owner legge solo dopo disarm
            std::fprintf(stderr,"[audio] xsdk pull failed: %s\n",SDL_GetError());
        }
    }
    SDL_AudioStream* stream_=nullptr;
    std::unique_ptr<AudioDevice> fallback_;
    Render render_;
    x360io::AudioPull pull_{};
    std::atomic<bool> closing_{false};
    std::atomic<std::uint32_t> queued_{0};
    bool initialized_=false,started_=false,error_=false;
};
}
std::unique_ptr<AudioDevice> open_audio_device(){return std::make_unique<XsdkAudioDevice>();}
void set_audio_thread_name() {
    // Solo il worker null clock chiama questo; il feeder SDL ha già l'hint.
    if(xsdk_thread_move(3)<0)std::fprintf(stderr,"[audio] xsdk audio thread pin failed\n");
}
}
