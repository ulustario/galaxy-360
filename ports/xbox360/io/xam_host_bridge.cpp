// SPDX-License-Identifier: GPL-3.0-only
#include "xam_host_bridge.hpp"
#include "galaxy/runtime_settings.h"
#include <atomic>
#include <chrono>
#include <mutex>

namespace galaxy::host::x360io {
namespace {
InputRouter router;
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
    active=active&&(mode==galaxy::RuntimeInputMode::Auto||mode==galaxy::RuntimeInputMode::Controller);
    auto next=router.read(poll_xam(),config,frame,clock_us(),pointer_mode,tilt_mode,active,settings.co_star);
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
