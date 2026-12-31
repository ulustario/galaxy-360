#!/usr/bin/env python3
"""Stage joinable diagnostic worker using the original host clock and audio callback."""
from pathlib import Path
import argparse
MARK='extern "C" int GalaxyHostStartAudioClockProbe()'
OLD='int main(int argc, char** argv) {'
NEW=r'''#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
namespace {
    // Solo il test terminale: stesso lock/rate/running del clock host
    // originale e stessa callback gModule.audio_tick. Nessun mixer finto.
    std::thread sGalaxyAudioProbeThread;
    std::condition_variable sGalaxyAudioProbeProgress;
    bool sGalaxyAudioProbeAbort=false,sGalaxyAudioProbeStart=false,sGalaxyAudioProbeStop=false;
    uint32_t sGalaxyAudioProbeTicks=0,sGalaxyAudioProbeBlocks=0,sGalaxyAudioProbeRate=0;
}
extern "C" int GalaxyHostStartAudioClockProbe() {
    std::lock_guard<std::mutex> guard(gSoundClockLock);
    if(sGalaxyAudioProbeThread.joinable()||gSoundClockRunning||gSoundTicksPerSecond!=0)return 1;
    sGalaxyAudioProbeAbort=sGalaxyAudioProbeStart=sGalaxyAudioProbeStop=false;
    sGalaxyAudioProbeTicks=0;sGalaxyAudioProbeRate=0;
    sGalaxyAudioProbeBlocks=gSoundBlocks.load(std::memory_order_relaxed);
    sGalaxyAudioProbeThread=std::thread([]{
        name_thread(L"Nebula Host Audio Probe");
        std::unique_lock<std::mutex> lock(gSoundClockLock);
        if(!gSoundClockWake.wait_for(lock,std::chrono::seconds(3),[]{
            return sGalaxyAudioProbeAbort||(gSoundClockRunning&&gSoundTicksPerSecond!=0);
        })||sGalaxyAudioProbeAbort){sGalaxyAudioProbeAbort=true;sGalaxyAudioProbeProgress.notify_all();return;}
        sGalaxyAudioProbeStart=true;sGalaxyAudioProbeRate=gSoundTicksPerSecond;
        if(sGalaxyAudioProbeRate!=400){sGalaxyAudioProbeAbort=true;sGalaxyAudioProbeProgress.notify_all();return;}
        auto next=std::chrono::steady_clock::now();
        while(gSoundClockRunning&&!sGalaxyAudioProbeAbort){
            lock.unlock();
            gSoundBlocks.fetch_add(1,std::memory_order_relaxed);
            gModule.audio_tick(); // identica callback del clock originale
            lock.lock();
            ++sGalaxyAudioProbeTicks;
            sGalaxyAudioProbeProgress.notify_all();
            if(!gSoundClockRunning)break;
            if(gSoundTicksPerSecond!=sGalaxyAudioProbeRate){sGalaxyAudioProbeAbort=true;break;}
            next+=std::chrono::nanoseconds(1000000000ull/sGalaxyAudioProbeRate);
            gSoundClockWake.wait_until(lock,next,[]{return sGalaxyAudioProbeAbort||!gSoundClockRunning;});
        }
        // STOP deve provenire dalla callback effettiva del motore durante reset.
        sGalaxyAudioProbeStop=sGalaxyAudioProbeStart&&!gSoundClockRunning&&!sGalaxyAudioProbeAbort;
        sGalaxyAudioProbeProgress.notify_all();
    });
    return 0;
}
extern "C" int GalaxyHostWaitAudioClockProgress(uint32_t before,uint32_t* ticks) {
    if(!ticks)return 1;
    std::unique_lock<std::mutex> lock(gSoundClockLock);
    const bool ready=sGalaxyAudioProbeProgress.wait_for(lock,std::chrono::milliseconds(250),[&]{
        return sGalaxyAudioProbeAbort||sGalaxyAudioProbeStop||sGalaxyAudioProbeTicks>before;
    });
    *ticks=sGalaxyAudioProbeTicks;
    return ready&&!sGalaxyAudioProbeAbort&&(*ticks>before||sGalaxyAudioProbeStop)?0:1;
}
extern "C" int GalaxyHostJoinAudioClockProbe(int requireStop,uint32_t* ticks) {
    if(!ticks||!sGalaxyAudioProbeThread.joinable())return 1;
    bool normal=false;
    {
        std::unique_lock<std::mutex> lock(gSoundClockLock);
        if(requireStop)sGalaxyAudioProbeProgress.wait_for(lock,std::chrono::seconds(3),[]{
            return sGalaxyAudioProbeStop||sGalaxyAudioProbeAbort;
        });
        normal=requireStop&&sGalaxyAudioProbeStart&&sGalaxyAudioProbeStop&&!sGalaxyAudioProbeAbort&&!gSoundClockRunning;
        if(!normal){sGalaxyAudioProbeAbort=true;gSoundClockWake.notify_all();}
    }
    sGalaxyAudioProbeThread.join(); // sempre prima di qualsiasi arena audio
    {
        std::lock_guard<std::mutex> guard(gSoundClockLock);
        *ticks=sGalaxyAudioProbeTicks;
        normal=normal&&sGalaxyAudioProbeRate==400&&*ticks>=70&&gSoundBlocks.load(std::memory_order_relaxed)-sGalaxyAudioProbeBlocks==*ticks;
    }
    if(!normal){svc_audio_control(nullptr,NEBULA_AUDIO_STOP,0);return 1;}
    const auto joined=gSoundBlocks.load(std::memory_order_relaxed);
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
    if(gSoundBlocks.load(std::memory_order_relaxed)!=joined||sGalaxyAudioProbeThread.joinable())return 1;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1 ticks=%u",*ticks);
#else
    std::printf("GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1 ticks=%u\n",*ticks);
#endif
    return 0;
}
#endif
'''+OLD
def stage(s):
    if MARK in s:
        if s.count(MARK)!=1:raise ValueError('Duplicate audio clock probe')
        return s
    if s.count(OLD)!=1 or 'gSoundClockWake' not in s or 'GalaxyGameEntryComplete' not in s:
        raise ValueError('Original staged host clock boundary mismatch')
    return s.replace(OLD,NEW,1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',required=True,type=Path);a=p.parse_args()
    f=a.tree/'native/host/host_main.cpp';s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError('Non-idempotent clock stage')
    if new!=s:f.write_text(new)
    print('GALAXY_HOST_AUDIO_CLOCK_STAGE PASS')
