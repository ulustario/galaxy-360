// SPDX-License-Identifier: GPL-3.0-only
// Prova reale SDL-xenon/XSDK su PowerPC: nessun hardware mock, nessuna musica.
#include "galaxy/audio_device.h"
#define SDL_MAIN_HANDLED
#include <SDL3/SDL.h>
#include <xsdk/log.h>
#include <atomic>
#include <chrono>
#include <cstring>
#include <thread>

using namespace std::chrono_literals;
namespace {
std::atomic<unsigned> renders{0},frames{0};
std::atomic<bool> invalid{false};
bool wait_after(unsigned before,unsigned n) {
    for(unsigned i=0;i<200;++i) {
        if(renders.load(std::memory_order_acquire)-before>=n)return true;
        std::this_thread::sleep_for(10ms);
    }
    return false;
}
bool actual_xsdk_audio() {
    // Il fallback NullAudioDevice non mantiene SDL_INIT_AUDIO né driver xsdk.
    const char* driver=SDL_GetCurrentAudioDriver();
    return (SDL_WasInit(SDL_INIT_AUDIO)&SDL_INIT_AUDIO)!=0 && driver && std::strcmp(driver,"xsdk")==0;
}
int run() {
    auto device=galaxy::host::open_audio_device();
    if(!device||device->rate()!=48000||device->speakers().size()!=2)return 1;
    auto end=[&](int rc) {
        device->shutdown();
        const auto finished=renders.load(std::memory_order_acquire);
        device->shutdown();
        std::this_thread::sleep_for(150ms);
        if(!rc && (renders.load(std::memory_order_acquire)!=finished ||
                   (SDL_WasInit(SDL_INIT_AUDIO)&SDL_INIT_AUDIO)!=0))return 7;
        return rc;
    };
    device->start([](float* out,std::uint32_t n,std::uint32_t rate){
        if(!out||n==0||n>512||rate!=48000){invalid.store(true);return;}
        // Silenzio e un impulso numerico isolato, nessun materiale musicale.
        for(unsigned i=0;i<n*2;++i)out[i]=0.0f;
        const auto cycle=renders.load(std::memory_order_relaxed);
        if(cycle==2){out[0]=0.125f;out[1]=-0.125f;}
        frames.fetch_add(n,std::memory_order_relaxed);
        renders.fetch_add(1,std::memory_order_release);
    });
    if(!actual_xsdk_audio())return end(2); // non far passare il clock nullo come output
    if(!wait_after(0,4)||invalid.load()||frames.load()==0)return end(3);
    const auto first=renders.load(std::memory_order_acquire);
    xsdk_log_write("GALAXY360_AUDIO_XSDK_ACTIVE rate=%u render=%u frames=%u",device->rate(),first,frames.load());
    device->set_paused(true);
    std::this_thread::sleep_for(150ms);
    const auto paused=renders.load(std::memory_order_acquire);
    std::this_thread::sleep_for(150ms);
    if(renders.load(std::memory_order_acquire)!=paused)return end(4);
    device->set_paused(false);
    if(!actual_xsdk_audio()||!wait_after(paused,4)||invalid.load())return end(5);
    xsdk_log_write("GALAXY360_AUDIO_XSDK_RESUME paused=%u now=%u",paused,renders.load());
    return end(0);
}
}
int main() {
    xsdk_log_set_dbgprint(true);
    const int rc=run();
    xsdk_log_write("GALAXY360_AUDIO_PROVIDER_XEX %s rc=%d rate=48000 renders=%u frames=%u",
        rc?"FAIL":"PASS",rc,renders.load(),frames.load());
    return rc;
}
