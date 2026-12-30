// SPDX-License-Identifier: GPL-3.0-only
// Provider Galaxy360: XAM -> PadSample -> LiveControlsEngine originale.
#pragma once
#include "console_io.hpp"
#include "galaxy/input/live_controls_engine.h"
#include <memory>

namespace galaxy::host::x360io {
struct InputDevices {
    std::array<PadPacket,4> packets{};
    bool guide_active=false;
};
InputDevices poll_xam() noexcept;
bool set_xam_motor(unsigned slot,std::uint16_t left,std::uint16_t right) noexcept;

struct InputRead {
    galaxy::input::PlayerInput player{};
    galaxy::input::PlayerInput co_star{};
    galaxy::host::controls::RumbleSelection rumble{};
    unsigned connected_mask=0;
    bool co_star_connected=false;
};

// Engine reale: nessun wrapper che inventa WPAD, IMU o sensori.
class InputRouter {
public:
    InputRead read(const InputDevices& devices,const galaxy::input::ControlsConfig& config,
        std::uint64_t frame,std::uint64_t now_us,std::int32_t pointer_mode,
        std::uint8_t tilt_mode,bool active,bool co_star);
private:
    galaxy::host::controls::LiveControlsEngine engine_;
    std::uint64_t last_us_=0;
    float co_x_=0,co_y_=0;
    unsigned co_slot_=4;
};

// Il worker rumble usa il watchdog Nebula anche quando il gioco si ferma.
class MotorWatchdog {
public:
    MotorWatchdog();
    ~MotorWatchdog();
    MotorWatchdog(const MotorWatchdog&)=delete;
    MotorWatchdog& operator=(const MotorWatchdog&)=delete;
    bool start();
    void publish(const galaxy::host::controls::RumbleSelection& selection,
                 std::uint8_t strength,bool paused) noexcept;
    void shutdown() noexcept;
private:
    struct State;
    std::unique_ptr<State> state_;
};
}
