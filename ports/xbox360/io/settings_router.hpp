// SPDX-License-Identifier: GPL-3.0-only
// Riusa il router overlay Nebula per i pacchetti XAM, senza tasti inventati.
#pragma once
#include "xam_provider.hpp"
#include "galaxy/native_settings_pad.h"

namespace galaxy::host::x360io {
class SettingsRouter {
public:
    galaxy::input::NativeSettingsPadStep route(InputDevices& devices,
        bool overlay,std::uint64_t now_ms) noexcept {
        if(devices.guide_active) {state_={};return {};}
        std::uint16_t all=0;
        float x=0,y=0;
        for(const auto& packet:devices.packets)if(packet.connected) {
            all=static_cast<std::uint16_t>(all|packet.buttons);
            const auto v=sample(packet);
            if(std::fabs(v.axes[0])>std::fabs(x))x=v.axes[0];
            if(std::fabs(v.axes[1])>std::fabs(y))y=v.axes[1];
        }
        auto step=galaxy::input::native_settings_pad_step(state_,all,x,y,overlay,now_ms);
        for(auto& packet:devices.packets)if(packet.connected) {
            if(step.game_neutral){
                packet.buttons=0;packet.lt=packet.rt=0;
                packet.lx=packet.ly=packet.rx=packet.ry=0;
            }else packet.buttons=static_cast<std::uint16_t>(packet.buttons&step.game_buttons);
        }
        return step;
    }
private:
    galaxy::input::NativeSettingsPadState state_{};
};
}
