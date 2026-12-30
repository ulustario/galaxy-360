// SPDX-License-Identifier: GPL-3.0-only
#include "xam_host_bridge.hpp"
#include "settings_router.hpp"
#include "galaxy/runtime_settings.h"
#include <atomic>
#include <chrono>
#include <mutex>

namespace galaxy::host::x360io {
namespace {
InputRouter router;
SettingsRouter settings_router;
std::atomic<OverlayVisible> overlay_visible{nullptr};
std::atomic<OverlayKeySink> overlay_key{nullptr};
std::atomic<bool> missing_shown{false};
MotorWatchdog motor;
std::mutex state_lock;
InputRead last{};
std::atomic<unsigned> mask{0};
std::atomic<bool> rumble_ready{false};
std::uint64_t clock_us() noexcept {
    return static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::microseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count());
}
}
void install_settings_hooks(OverlayVisible visible,OverlayKeySink sink) noexcept {
    overlay_visible.store(visible,std::memory_order_release);overlay_key.store(sink,std::memory_order_release);
}
bool start_input() {
    const bool ready=motor.start();
    rumble_ready.store(ready,std::memory_order_release);
    return ready;
}
galaxy::input::PlayerInput game_input(std::uint64_t frame,std::int32_t pointer_mode,
                                    std::uint8_t tilt_mode,bool active) {
    const auto config=galaxy::input::get_controls_config();
    const auto settings=galaxy::get_runtime_settings();
    const auto mode=galaxy::get_runtime_input_mode_state().mode;
    const bool allow_overlay=active;
    active=active&&(mode==galaxy::RuntimeInputMode::Auto||mode==galaxy::RuntimeInputMode::Controller);
    auto devices=poll_xam();
    const auto now=clock_us();
    // Riusa la navigazione originale: chord, repeat, pulsanti nascosti fino al rilascio.
    const auto visible=overlay_visible.load(std::memory_order_acquire);
    const auto sink=overlay_key.load(std::memory_order_acquire);
    if(allow_overlay && visible && sink) {
        const auto step=settings_router.route(devices,visible(),now/1000);
        for(std::size_t n=0;n<step.key_count;++n)sink(step.keys[n]);
        active=active&&!step.game_neutral;
    }
    auto next=router.read(devices,config,frame,now,pointer_mode,tilt_mode,active,settings.co_star);
    const auto result=next.player;
    {std::lock_guard<std::mutex> guard(state_lock);last=next;}
    mask.store(next.connected_mask,std::memory_order_release);
    return result;
}
bool co_star_input(galaxy::input::PlayerInput* out) noexcept {
    if(!out)return false;
    std::lock_guard<std::mutex> guard(state_lock);
    *out=last.co_star;
    return last.co_star_connected;
}
unsigned connected_mask() noexcept {return mask.load(std::memory_order_acquire);}
void game_rumble(std::uint8_t strength,std::int32_t mode,bool overlay) noexcept {
    if(!rumble_ready.load(std::memory_order_acquire))return;
    galaxy::host::controls::RumbleSelection selection{};
    {std::lock_guard<std::mutex> guard(state_lock);selection=last.rumble;}
    motor.publish(selection,strength,overlay||mode==0||mode==2||mode==7);
}
void shutdown_input() noexcept {
    rumble_ready.store(false,std::memory_order_release);
    motor.shutdown();
    {std::lock_guard<std::mutex> guard(state_lock);last={};}
    mask.store(0,std::memory_order_release);
}
}

namespace galaxy::host {
// Stato reale pubblicato da svc_input_read; il renderer lo legge per il messaggio.
void set_input_missing_shown(bool shown) noexcept {x360io::missing_shown.store(shown,std::memory_order_relaxed);}
bool input_missing_shown() noexcept {return x360io::missing_shown.load(std::memory_order_relaxed);}
}
