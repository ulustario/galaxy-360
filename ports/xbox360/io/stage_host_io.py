#!/usr/bin/env python3
"""Stage mirato dell'host_main Nebula per i servizi I/O Xbox 360.
Non modifica desktop e non sostituisce servizi gioco/renderer."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(old)!=1:
        raise RuntimeError(f"Nebula host I/O anchor changed: {old!r}, count={text.count(old)}")
    return text.replace(old,new,1)

def transform(text):
    text=one(text,'#include "galaxy/native_audio.h"', '''#include "galaxy/native_audio.h"
#if defined(NEBULA_XBOX360)
#include "xam_host_bridge.hpp"
#include "host_io_exit.hpp"
#endif''')
    text=one(text,'bool gSuspended = false;  // guarded by gSuspendLock', '''bool gSuspended = false;  // guarded by gSuspendLock
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
galaxy::host::x360io::HostExitGate gHostExit;
thread_local bool gOnGameThread=false;
// Il thread gioco si ferma solo in un punto sicuro o in app_exit.
// Il processo esce dal thread host, dopo il join della callback audio.
[[noreturn]] void park_game_for_host_exit() {
    gHostExit.game_quiescent();
    for(;;) std::this_thread::sleep_for(std::chrono::milliseconds(10));
}
void check_game_exit() {
    if(gOnGameThread && gHostExit.requested())park_game_for_host_exit();
}
#endif''')
    for sig in ('void svc_frame_wait(void*) {','void svc_test_frame_step(void*) {'):
        text=one(text,sig,sig+'''
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    check_game_exit();
#endif''')
    # Also check after returning from suspend/display wait, before supplying a frame.
    text=one(text,'        if (wait_while_suspended()) {\n            next = Clock::now() + period;',
             '''#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
        check_game_exit();
#endif
        if (wait_while_suspended()) {
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
            check_game_exit();
#endif
            next = Clock::now() + period;''')
    text=one(text,'''    std::array<galaxy::input::ControllerInfo, galaxy::input::kMaxControllers> connected{};
    const bool controller = galaxy::host::connected_controllers(connected) != 0u;''',
             '''#if defined(NEBULA_XBOX360)
    const bool controller=galaxy::host::x360io::connected_mask()!=0;
#else
    std::array<galaxy::input::ControllerInfo, galaxy::input::kMaxControllers> connected{};
    const bool controller = galaxy::host::connected_controllers(connected) != 0u;
#endif''')
    text=one(text,'''    missing = !own_controls && galaxy::input_missing(galaxy::get_runtime_input_mode_state().mode, controller, wii_remote,
                                                     galaxy::host::keyboard_or_mouse_attached());''',
             '''#if defined(NEBULA_XBOX360)
    missing = !own_controls && galaxy::input_missing(galaxy::get_runtime_input_mode_state().mode, controller, false, false);
#else
    missing = !own_controls && galaxy::input_missing(galaxy::get_runtime_input_mode_state().mode, controller, wii_remote,
                                                     galaxy::host::keyboard_or_mouse_attached());
#endif''')
    text=one(text,'galaxy::input::PlayerInput controls_input() {','''galaxy::input::PlayerInput controls_input() {
#if defined(NEBULA_XBOX360)
    const int32_t mode=gStarPointerMode.load(std::memory_order_relaxed);
    auto input=galaxy::host::x360io::game_input(gGameFrames.load(std::memory_order_relaxed),
        mode,static_cast<uint8_t>(gTiltSection.load(std::memory_order_relaxed)),true);
    galaxy::host::x360io::game_rumble(gMotor.load(std::memory_order_relaxed),mode,
        galaxy::render::native_settings_overlay_visible() || galaxy::render::home_menu_visible());
    return input;
#else''')
    text=one(text,'''    return galaxy::host::native_game_input(frame, mode, static_cast<uint8_t>(gTiltSection.load(std::memory_order_relaxed)));
}''','''    return galaxy::host::native_game_input(frame, mode, static_cast<uint8_t>(gTiltSection.load(std::memory_order_relaxed)));
#endif
}''')
    text=one(text,'''            if (galaxy::host::native_game_co_star(&co_star)) {''','''#if defined(NEBULA_XBOX360)
            if (galaxy::host::x360io::co_star_input(&co_star)) {
#else
            if (galaxy::host::native_game_co_star(&co_star)) {
#endif''')
    text=one(text,'''        gInputConnected.store(missing ? 0u : 1u, std::memory_order_relaxed);
    } else {''','''        gInputConnected.store(missing ? 0u : 1u, std::memory_order_relaxed);
#if defined(NEBULA_XBOX360)
        if(device!=nullptr)device->connected=missing?0u:1u;
#endif
    } else {''')
    text=one(text,'''#elif defined(NEBULA_HOST_RENDERER)
    galaxy::host::native_game_rumble(static_cast<uint8_t>(value), gStarPointerMode.load(std::memory_order_relaxed));''',
             '''#elif defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    galaxy::host::x360io::game_rumble(static_cast<uint8_t>(value),gStarPointerMode.load(std::memory_order_relaxed),
        galaxy::render::native_settings_overlay_visible() || galaxy::render::home_menu_visible());
#elif defined(NEBULA_HOST_RENDERER)
    galaxy::host::native_game_rumble(static_cast<uint8_t>(value), gStarPointerMode.load(std::memory_order_relaxed));''')
    # The target does not create desktop mouse/keyboard providers, but keeps native settings overlay hooks.
    text=one(text,'''    gAudio = new galaxy::host::NativeGameAudio();  // lives as long as the process (the audio clock is detached)
    // The live controls' links to the window''',
             '''    gAudio = new galaxy::host::NativeGameAudio();
#if defined(NEBULA_XBOX360)
    if(!galaxy::host::x360io::start_input())log_line("host:", "XAM rumble worker unavailable");
    galaxy::host::x360io::install_settings_hooks(
        []() noexcept { return galaxy::render::native_settings_overlay_visible() || galaxy::render::home_menu_visible(); },
        [](std::uintptr_t key) noexcept { galaxy::render::native_settings_post_key(key); });
#else
    // The live controls' links to the window''')
    text=one(text,'''        [](std::uintptr_t key) noexcept { galaxy::render::native_settings_post_key(key); });
#endif
    if (gModule.attach''',
             '''        [](std::uintptr_t key) noexcept { galaxy::render::native_settings_post_key(key); });
#endif // NEBULA_XBOX360
#endif
    if (gModule.attach''')
    text=one(text,'''int main(int argc, char** argv) {
    read_launch_args(argc, argv);''','''int main(int argc, char** argv) {
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    gHostExit.set_owner();
#endif
    read_launch_args(argc, argv);''')
    text=one(text,'''    std::thread game([] {
        name_thread(L"Nebula Game");''','''#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    if(gHostExit.requested())finish_and_exit(gHostExit.restart());
    gHostExit.begin_game();
#endif
    std::thread game([] {
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
        gOnGameThread=true;
#endif
        name_thread(L"Nebula Game");''')
    text=one(text,'''        gModule.run();
    });''','''        gModule.run();
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
        gHostExit.game_quiescent();
        gHostExit.request(false);
#endif
    });''')
    text=one(text,'''    while (Clock::now() < end && !gTourDone.load(std::memory_order_relaxed)) {
#if defined(NEBULA_HOST_RENDERER)''','''    while (Clock::now() < end && !gTourDone.load(std::memory_order_relaxed)) {
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
        if(gHostExit.requested())break;
#endif
#if defined(NEBULA_HOST_RENDERER)''')
    text=one(text,'''[[noreturn]] void finish_and_exit(bool restart) {
#if defined(_WIN32)''','''[[noreturn]] void finish_and_exit(bool restart) {
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    gHostExit.request(restart);
    if(!gHostExit.is_owner()){
        if(gOnGameThread)park_game_for_host_exit();
        // I worker non proprietari (es. cooker) non chiudono l'audio.
        for(;;)std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    {
        std::lock_guard<std::mutex> lock(gSuspendLock);
        gSuspended=false;
    }
    gSuspendWake.notify_all();
    if(!gHostExit.await_game(std::chrono::milliseconds(3000))){
        // Nessuna distruzione del device/State mentre il gioco puo' usarlo.
        galaxy::host::x360io::shutdown_input();
        log_line("host:", "Xbox360: timeout attesa punto sicuro gioco; teardown interrotto");
        std::fflush(stdout);
        std::_Exit(4);
    }
    galaxy::host::x360io::shutdown_input();
    if(gAudio)gAudio->shutdown();
    restart=gHostExit.restart();
#endif
#if defined(_WIN32)''')
    for name,value in [('exit','false'),('restart','true')]:
        text=one(text,f'''void svc_app_{name}(void*) {{
    finish_and_exit({value});
}}''',f'''void svc_app_{name}(void*) {{
#if defined(NEBULA_XBOX360) && defined(NEBULA_HOST_RENDERER)
    if(gHostExit.is_owner())finish_and_exit({value});
    gHostExit.request({value});
    if(gOnGameThread)park_game_for_host_exit();
    // Una chiamata dalla callback audio deve poter ritornare: il main fara' join.
#else
    finish_and_exit({value});
#endif
}}''')
    return text

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree",type=Path)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    file=args.tree/"native/host/host_main.cpp"
    changed=transform(file.read_text(encoding="utf-8"))
    if not args.check:file.write_text(changed,encoding="utf-8")
    print("GALAXY360_HOST_IO_STAGING_PASS")

if __name__=="__main__":
    main()
