/* SPDX-License-Identifier: GPL-3.0-only */
#include "boot_frame.hpp"
#include <Game/System/GameFrame.hpp>
#include <Game/System/GameSystemSceneController.hpp>
#include <nebula_module.h>
#include <cstdio>
using namespace galaxy::x360::material;
#if defined(GALAXY_BOOT_FRAME_GPU)
#include <xsdk/log.h>
extern bool galaxy_boot_render(const BootFrame::Verified&);
#endif
namespace {
struct Capture {
    FrameSiteRegistry registry{};BootFrame::Verified decoded{};
    unsigned submissions=0;bool ok=true,complete=false;
    static Capture* active;
    static uint32_t pipeline_callback(void*,const NebulaPipelineDesc* d,const NebulaLayoutInput* l){auto& a=*active;const auto id=a.registry.register_pipeline(d,l);a.ok=a.ok&&id==1;return id;}
    static void frame_callback(void*,NebulaFrameList* list){
        auto& a=*active;VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits l{};
        a.ok=a.ok&&list&&++a.submissions==1&&BootFrame::decode(*list,a.registry,f,l,a.decoded);
        if(a.ok){
            // Negativi indipendenti, senza mutare l'originale ricevuto.
            NebulaFramePass bad[4];std::memcpy(bad,list->passes,sizeof bad);NebulaFrameList altered=*list;altered.passes=bad;BootFrame::Verified rejected{};
            bad[2].clear_channels=NEBULA_CLEAR_COLOR;a.ok=!BootFrame::decode(altered,a.registry,f,l,rejected);bad[2]=list->passes[2];
            auto wrong=a.registry;wrong.pipelines[0].desc.vertex^=2;a.ok=a.ok&&!BootFrame::decode(*list,wrong,f,l,rejected);
            NebulaFrameItem wrongItem=list->items[0];wrongItem.matrix=1;altered.items=&wrongItem;a.ok=a.ok&&!BootFrame::decode(altered,a.registry,f,l,rejected);
#if defined(GALAXY_BOOT_FRAME_GPU)
            if(a.ok)a.ok=galaxy_boot_render(a.decoded);
#endif
        }
        if(list)list->released=1; // solo dopo la fine del sink (fence sul target).
        a.complete=a.ok;
    }
};Capture* Capture::active=nullptr;
}
extern "C" int GalaxyGameBootFrameCheckpoint(void* pointer){
    if(!pointer||Capture::active)return 1;
    // Il provider di test è una struttura mutabile del vero host; si
    // sostituiscono temporaneamente soltanto due callback grafiche.
    // Nessuna sostituzione del puntatore host, thread/servizi audio intatti.
    auto* services=const_cast<NebulaHostServices*>(nebula_host());if(!services)return 1;
    const auto oldpipe=services->pipeline_register;const auto oldframe=services->submit_frame;
    Capture capture;Capture::active=&capture;
    services->pipeline_register=Capture::pipeline_callback;services->submit_frame=Capture::frame_callback;
    GameFrame::begin();static_cast<GameSystemSceneController*>(pointer)->drawScene();GameFrame::end();
    services->pipeline_register=oldpipe;services->submit_frame=oldframe;Capture::active=nullptr;
    if(!capture.complete||!capture.ok||capture.submissions!=1||capture.registry.pipeline_count!=1)return 1;
#if defined(GALAXY_BOOT_FRAME_GPU)
    xsdk_log_write("GALAXY_BOOT_FRAME_GPU PASS original BootScene frame clear-draw-depth-show vertices=6 negative=3 fence_before_release=1");
#else
    std::puts("GALAXY_BOOT_FRAME_HOST PASS original BootScene frame clear-draw-depth-show vertices=6 negative=3");
#endif
    return 0;
}
#if defined(GALAXY_BOOT_FRAME_WRAP)
#include <Game/System/GameSystem.hpp>
extern "C" int __real_GalaxyGameBootStartCheckpoint(int,const void*);
// GNU ld wraps only the unresolved call in the real original GameSystem
// object. Preserve the proven CPU checkpoint and add a frame only on success.
extern "C" int __wrap_GalaxyGameBootStartCheckpoint(int status,const void* instance){
    const int original=__real_GalaxyGameBootStartCheckpoint(status,instance);
    if(original)return original;
    if(!instance)return 1;
    return GalaxyGameBootFrameCheckpoint(static_cast<const GameSystem*>(instance)->mSceneController);
}
#endif
