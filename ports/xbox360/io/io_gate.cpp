// SPDX-License-Identifier: GPL-3.0-only
// Gate host numerico, compilato contro i provider reali Nebula.
#include "console_io.hpp"
#include "galaxy/tilt.h"
#include <cmath>
#include <cstdio>
using namespace galaxy;
using namespace galaxy::input;
using namespace galaxy::host::x360io;

static int check_input() {
    PadPacket packet{};
    packet.buttons=0xffff;packet.lx=-32768;packet.rt=255;
    auto off=sample(packet);
    if(off.connected || off.buttons || off.axes[0]!=0 || off.axes[5]!=0)return 1;
    packet.connected=true;
    packet.buttons=pad::bit(pad::kSouthBit)|pad::bit(pad::kLeftShoulderBit)|
        pad::bit(pad::kWestBit)|pad::bit(pad::kRightStickBit)|
        pad::bit(pad::kHomeBit)|pad::bit(pad::kCaptureBit);
    packet.ly=32767; packet.rx=32767;packet.ry=32767;packet.lt=255;
    auto on=sample(packet);
    if(!on.connected || on.scheme!=ControlScheme::Xbox || on.axes[0]!=-1 || on.axes[1]!=1 ||
        on.axes[4]!=1 || on.axes[5]!=1 || (on.buttons&0x0c00))return 2;
    const float r=std::hypot(on.axes[2],on.axes[3]);
    if(std::fabs(r-1)>0.0001f || on.axes[2]<=0 || on.axes[3]<=0)return 3;
    auto logical=evaluate_pad_bindings(default_binding_table(ControlScheme::Xbox),on,96.0f/255.0f);
    if(!logical.held(GameInput::A) || !logical.held(GameInput::B) ||
       !logical.held(GameInput::Shake) || !logical.held(GameInput::Z) ||
       !logical.held(GameInput::PointerRecenter))return 4;
    packet.lx=7849;packet.ly=-7849;packet.rx=100;packet.ry=100;
    auto dead=sample(packet);
    if(dead.axes[0]!=0 || dead.axes[1]!=0 || dead.axes[2]!=0 || dead.axes[3]!=0)return 5;
    // Host reale usa il fallback stick→gravità Wii (niente IMU inventata).
    tilt::Tilt movement{};
    auto neutral=movement.update(tilt::Section::StarBall,nullptr,0,0,false);
    auto ball=movement.update(tilt::Section::StarBall,nullptr,1,0,false);
    auto ray=movement.update(tilt::Section::Ray,nullptr,-1,0,false);
    auto rest=movement.update(tilt::Section::None,nullptr,0,0,false);
    auto unit=[](const tilt::Vec3& v) {
        return std::fabs(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]-1.0f)<0.001f;
    };
    if(!neutral.active||!ball.active||!ray.active||rest.active||
       !neutral.from_stick||!ball.from_stick||!ray.from_stick||
       !unit(neutral.game)||!unit(ball.game)||!unit(ray.game)||
       ball.game==neutral.game)return 6;
    return 0;
}
static int check_audio() {
    AudioPull pull;
    unsigned generated=0,consumed=0,calls=0;
    bool valid=true;
    auto render=[&](float* out,unsigned n,unsigned rate) {
        valid&=rate==48000 && n<=512;
        for(unsigned i=0;i<n;++i) {
            // Valori diagnostici PCM, non musica.
            out[2*i]=float((generated+i)%7)/64.0f;
            out[2*i+1]=-out[2*i];
        }
        generated+=n;
    };
    auto sink=[&](const float* in,unsigned bytes) {
        ++calls;
        if(bytes%kFrameBytes!=0)return false;
        const unsigned n=bytes/kFrameBytes;
        for(unsigned i=0;i<n;++i)
            valid&=in[2*i]==float((consumed+i)%7)/64.0f && in[2*i+1]==-in[2*i];
        consumed+=n;
        return true;
    };
    auto passed=pull.feed(1025*kFrameBytes,render,sink);
    if(!passed.complete||passed.accepted_frames!=1025||!valid||calls!=3||generated!=consumed)return 7;
    auto rejected=pull.feed(7,render,sink);
    if(rejected.complete||rejected.accepted_frames!=0||calls!=3)return 8;
    unsigned submissions=0;
    auto partial=pull.feed(1025*kFrameBytes,render,[&](const float*,unsigned) {return ++submissions==1;});
    if(partial.complete||partial.accepted_frames!=512||submissions!=2)return 9;
    return 0;
}
int main() {
    const int input=check_input(),audio=check_audio();
    std::printf("GALAXY360_IO_%s input=%d audio=%d rate=%u\n",input||audio?"FAIL":"PASS",input,audio,kRate);
    return input?input:audio;
}
