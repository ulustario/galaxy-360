// SPDX-License-Identifier: GPL-3.0-only
// Host gate: SOLO le chiamate XAM hardware sono mock; LiveControlsEngine e rumble sono originali.
#include "xam_provider.hpp"
#include "settings_router.hpp"
#include "host_io_exit.hpp"
#include <xsdk/kernel.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <thread>
using namespace galaxy::host::x360io;
using namespace galaxy::input;
static std::array<INPUT_STATE,4> reports{};
static std::atomic<unsigned> present{0},guide{0};
static std::array<std::atomic<unsigned>,4> motor{};
extern "C" uint32_t XamInputGetState(uint32_t slot,uint32_t,INPUT_STATE *state) {
    if(slot>=4||!(present.load()&(1u<<slot)))return 1167;
    *state=reports[slot];return 0;
}
extern "C" uint32_t XamInputSetState(uint32_t slot,uint32_t,const INPUT_VIBRATION *v) {
    if(slot>=4||!(present.load()&(1u<<slot)))return 1167;
    motor[slot].store(v->right_motor_speed);
    return 0;
}
extern "C" uint32_t XamIsUIActive(){return guide.load();}
static bool wait_motor(unsigned slot,bool running){
    for(int i=0;i<100;++i){
        if((motor[slot].load()!=0)==running)return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
    return false;
}
int main(){
    const auto config=default_controls_config();
    InputRouter router;
    reports[1].gamepad.buttons=INPUT_GAMEPAD_A;
    reports[1].gamepad.thumb_lx=20000;
    reports[3].gamepad.buttons=INPUT_GAMEPAD_LEFT_SHOULDER;
    reports[3].gamepad.thumb_ry=20000;
    present.store(0xa);
    auto devices=poll_xam();
    if(!devices.packets[1].connected||devices.packets[0].connected||
       devices.packets[1].lx!=20000||!devices.packets[3].connected)return 1;
    auto first=router.read(devices,config,1,100000,-1,0,true,true);
    auto result=router.read(devices,config,2,116667,-1,1,true,true);
    if(first.connected_mask!=0xa||!result.co_star_connected||!result.player.buttons.a||
       result.player.buttons.b||!result.co_star.buttons.b||result.co_star.stick_y!=0||
       result.player.stick_x<=0||!result.co_star.pointer_on)return 2;
    guide.store(1);
    auto blocked=router.read(poll_xam(),config,3,133334,-1,0,true,true);
    if(blocked.player.buttons.a||blocked.co_star_connected||blocked.player.pointer_on)return 3;
    guide.store(0);present.store(0);
    auto gone=router.read(poll_xam(),config,4,150001,-1,0,true,true);
    if(gone.connected_mask||gone.player.buttons.a||gone.player.pointer_on)return 4;
    present.store(2);
    MotorWatchdog watch;
    if(!watch.start())return 5;
    galaxy::host::controls::RumbleSelection sel{};
    sel.device=DeviceKey{ControlScheme::Xbox,1};sel.strength=100;sel.focused=true;
    watch.publish(sel,255,false);
    if(!wait_motor(1,true))return 6;
    // Un gioco fermo non lascia il motore acceso.
    std::this_thread::sleep_for(std::chrono::milliseconds(130));
    if(!wait_motor(1,false))return 7;
    watch.publish(sel,255,false);
    if(!wait_motor(1,true))return 8;
    guide.store(1);
    if(!wait_motor(1,false))return 9;
    guide.store(0);watch.publish(sel,255,false);
    if(!wait_motor(1,true))return 10;
    watch.shutdown();watch.shutdown();
    if(motor[1].load()!=0)return 11;
    // Stesso helper overlay ora chiamato dal bridge host_main.
    SettingsRouter settings;
    InputDevices ui{};
    ui.packets[1].connected=true;
    ui.packets[1].buttons=settings_pad::kChord;
    auto chord=settings.route(ui,false,10);
    if(chord.key_count!=1||chord.keys[0]!=settings_pad::kKeyToggle||
       !chord.game_neutral||ui.packets[1].buttons!=0||!ui.packets[1].connected)return 12;
    ui.packets[1].buttons=settings_pad::kA;
    auto accept=settings.route(ui,true,20);
    if(accept.key_count!=1||accept.keys[0]!=settings_pad::kKeyAccept||!accept.game_neutral)return 13;
    ui.packets[1].buttons=settings_pad::kA;
    auto hidden=settings.route(ui,false,21);
    if(hidden.game_buttons||ui.packets[1].buttons)return 14;
    ui.packets[1].buttons=0;(void)settings.route(ui,false,22);
    ui.packets[1].buttons=settings_pad::kA;
    auto released=settings.route(ui,false,23);
    if(released.game_buttons!=settings_pad::kA||ui.packets[1].buttons!=settings_pad::kA)return 15;
    // Quiescenza: un worker richiede uscita, il main NON termina finche'
    // manca il punto sicuro. Il bit restart non va perso da richiesta successiva.
    HostExitGate exit;exit.set_owner();exit.begin_game();
    std::atomic<bool> worker_owner{true};
    std::thread request([&]{worker_owner.store(exit.is_owner());exit.request(true);});
    request.join();exit.request(false);
    if(!exit.is_owner()||worker_owner.load()||!exit.requested()||!exit.restart()||
        exit.await_game(std::chrono::milliseconds(2)))return 16;
    std::thread game([&]{exit.game_quiescent();});game.join();
    if(!exit.await_game(std::chrono::milliseconds(30)))return 17;
    std::puts("GALAXY360_HOST_IO_EXIT_OVERLAY_PASS");
    std::puts("GALAXY360_XAM_PROVIDER_PASS");
    return 0;
}
