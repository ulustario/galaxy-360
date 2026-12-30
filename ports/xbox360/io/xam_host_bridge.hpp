// SPDX-License-Identifier: GPL-3.0-only
// Seam esplicito per l'host nativo Galaxy: dentro svc_input_read si conserva
// input_sample()/ControlsMotion originali; questo produce solo PlayerInput.
#pragma once
#include "xam_provider.hpp"

namespace galaxy::host::x360io {
using OverlayVisible=bool (*)() noexcept;
using OverlayKeySink=void (*)(std::uintptr_t) noexcept;
void install_settings_hooks(OverlayVisible visible,OverlayKeySink sink) noexcept;
bool start_input();
galaxy::input::PlayerInput game_input(std::uint64_t frame,std::int32_t pointer_mode,
                                    std::uint8_t tilt_mode,bool active);
bool co_star_input(galaxy::input::PlayerInput* out) noexcept;
unsigned connected_mask() noexcept;
void game_rumble(std::uint8_t strength,std::int32_t pointer_mode,bool overlay_visible) noexcept;
void shutdown_input() noexcept;
}
