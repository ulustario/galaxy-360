// Data-free link/boot fixture: actual original game archive, no provider stubs.
// Does not enter nebula_game_run() or load game data.
#include <nebula_game_api.h>
#include <nebula_module.h>
#include <nebula_mod_api.h>
#include <cstdio>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
namespace {
NebulaHostServices services{}; // retains lifetime through static destructors
int fail(const char* reason,int code){
#ifdef __XSDK__
    xsdk_log_write("GALAXY_FULL_GAME_ATTACH FAIL: %s",reason);
#else
    std::printf("GALAXY_FULL_GAME_ATTACH FAIL: %s\n",reason);
#endif
    return code;
}
// Volatile function pointers force the real six ABI symbols into the link.
decltype(&nebula_game_run) volatile run_entry=&nebula_game_run;
decltype(&nebula_game_sound_frame) volatile audio_entry=&nebula_game_sound_frame;
decltype(&nebula_game_mii_valid) volatile valid_entry=&nebula_game_mii_valid;
decltype(&nebula_game_mii_changed) volatile changed_entry=&nebula_game_mii_changed;
}
int main(){
    if(!run_entry||!audio_entry||!valid_entry||!changed_entry)return fail("real exports",1);
    if(nebula_game_attach(nullptr)!=0||nebula_host()!=nullptr)return fail("null ABI rejection",2);
    services.version=NEBULA_GAME_API_VERSION;services.size=sizeof(services)-1;
    if(nebula_game_attach(&services)!=0||nebula_host()!=nullptr)return fail("truncated ABI rejection",3);
    services.size=sizeof(services);services.version=NEBULA_GAME_API_VERSION-1;
    if(nebula_game_attach(&services)!=0||nebula_host()!=nullptr)return fail("old ABI rejection",4);
    services.version=NEBULA_GAME_API_VERSION;
    if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return fail("actual attach",5);
    const auto* api=nebula_game_mod_api();
    if(!api||api->size!=sizeof(NebulaModApi)||!api->add_text)return fail("actual mod ABI",6);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_FULL_GAME_ATTACH_PPC PASS: original game archive, real six exports, static startup and attach ABI, no game main");
#else
    std::puts("GALAXY_FULL_GAME_ATTACH_HOST PASS: original game archive, real six exports, static startup and attach ABI, no game main");
#endif
    return 0;
}
