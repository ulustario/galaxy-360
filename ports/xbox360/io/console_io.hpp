// SPDX-License-Identifier: GPL-3.0-only
// Confine piattaforma Galaxy360: valori XInput/XAM nativi, non pacchetti Wii.
// Il mapping semantico resta quello della Nebula 4f40d95.
#pragma once
#include "galaxy/input_bindings.h"
#include "galaxy/native_input.h"
#include "galaxy/pointer_control.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace galaxy::host::x360io {
struct PadPacket {
    bool connected=false;
    std::uint16_t buttons=0;
    std::uint8_t lt=0,rt=0;
    std::int16_t lx=0,ly=0,rx=0,ry=0;
};
constexpr float kLeftDeadzone=7849.0f/32767.0f;
constexpr float kRightDeadzone=8689.0f/32767.0f;

inline galaxy::input::PadSample sample(const PadPacket& p,
        float left_deadzone=kLeftDeadzone,float right_deadzone=kRightDeadzone) noexcept {
    using namespace galaxy::input;
    PadSample result{};
    result.connected=p.connected;
    if(!p.connected)return result; // nessun input residuo dopo hot-unplug
    result.scheme=ControlScheme::Xbox;
    result.buttons=p.buttons & scheme_button_mask(result.scheme);
    // Stesso contratto del desktop: sinistro per asse, destro radial.
    if(!std::isfinite(left_deadzone))left_deadzone=kLeftDeadzone;
    if(!std::isfinite(right_deadzone))right_deadzone=kRightDeadzone;
    const auto left=static_cast<std::int16_t>(
        std::lround(std::clamp(left_deadzone,0.0f,0.9f)*32767.0f));
    result.axes[0]=normalize_xinput_axis(p.lx,left);
    result.axes[1]=normalize_xinput_axis(p.ly,left);
    const auto right=apply_radial_deadzone(
        normalize_xinput_axis(p.rx,0),normalize_xinput_axis(p.ry,0),right_deadzone);
    result.axes[2]=right.x; result.axes[3]=right.y;
    result.axes[4]=float(p.lt)/255.0f; result.axes[5]=float(p.rt)/255.0f;
    return result;
}

// Il source stereo float della Nebula esce alla frequenza nativa di 48k.
// SDL-xenon accetta F32BE e mappa stereo a sei canali, senza ricampionare.
// Ciascun callback usa un buffer fisso. Non rappresenta l'hardware DMA.
constexpr unsigned kRate=48000, kChannels=2, kBlockFrames=512;
constexpr unsigned kFrameBytes=kChannels*sizeof(float);
struct PullResult { unsigned accepted_frames=0; bool complete=false; };
class AudioPull {
public:
    template<class Render,class Sink>
    PullResult feed(int bytes,Render&& render,Sink&& sink) {
        PullResult result{};
        if(bytes<0 || unsigned(bytes)%kFrameBytes!=0)return result;
        unsigned remaining=unsigned(bytes)/kFrameBytes;
        // Richiesta anomala non deve trattenere il worker all'infinito.
        if(remaining>kRate)return result;
        while(remaining) {
            unsigned n=std::min(remaining,kBlockFrames);
            render(block_.data(),n,kRate);
            if(!sink(block_.data(),n*kFrameBytes))return result;
            result.accepted_frames+=n;
            remaining-=n;
        }
        result.complete=true;
        return result;
    }
private:
    std::array<float,kBlockFrames*kChannels> block_{};
};
static_assert(sizeof(float)==4);
}
