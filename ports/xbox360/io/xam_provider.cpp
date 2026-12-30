// SPDX-License-Identifier: GPL-3.0-only
#include "xam_provider.hpp"
#include "galaxy/rumble.h"
#include <xsdk/kernel.h>
#include <chrono>
#include <condition_variable>
#include <mutex>
#include <thread>

namespace galaxy::host::x360io {
InputDevices poll_xam() noexcept {
    InputDevices d{};
    d.guide_active=XamIsUIActive()!=0;
    for(unsigned i=0;i<d.packets.size();++i) {
        INPUT_STATE state{};
        if(XamInputGetState(i,0,&state)!=0)continue;
        const auto& g=state.gamepad;
        d.packets[i]={true,g.buttons,g.left_trigger,g.right_trigger,
                      g.thumb_lx,g.thumb_ly,g.thumb_rx,g.thumb_ry};
    }
    return d;
}
bool set_xam_motor(unsigned slot,std::uint16_t left,std::uint16_t right) noexcept {
    if(slot>=4)return false;
    const INPUT_VIBRATION vibration{left,right};
    return XamInputSetState(slot,0,&vibration)==0;
}
namespace {
using namespace galaxy::host::controls;
using namespace galaxy::input;
class ConsoleHost final : public LiveControlsHost {
public:
    explicit ConsoleHost(std::uint64_t us):us_(us){}
    std::uint64_t now_ms() override{return us_/1000;}
    std::uint64_t now_us() override{return us_;}
    bool injected(bool) override{return false;}
    PointerSample pointer(bool,bool) override{return {};}
    NativeMousePointerProjection cursor() override{return {};}
private: std::uint64_t us_;
};
std::uint64_t mono_us() noexcept {
    return static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::microseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count());
}
}
InputRead InputRouter::read(const InputDevices& d,const galaxy::input::ControlsConfig& config,
    std::uint64_t frame,std::uint64_t now_us,std::int32_t pointer_mode,
    std::uint8_t tilt_mode,bool active,bool co_star) {
    InputRead out{};
    std::array<LivePad,4> pads{};
    const auto& tune=config.tune(ControlScheme::Xbox);
    unsigned count=0,last=4;
    for(unsigned slot=0;slot<pads.size();++slot) {
        pads[slot].sample=x360io::sample(d.packets[slot],tune.stick_deadzone,tune.pointer_deadzone);
        pads[slot].device_slot=slot;
        if(pads[slot].sample.connected) {out.connected_mask|=1u<<slot;++count;last=slot;}
    }
    const bool focused=active&&!d.guide_active;
    const float dt=last_us_ && now_us>=last_us_ ? float(std::min(now_us-last_us_,std::uint64_t{100000}))/1000000.0f : 0.0f;
    last_us_=now_us;
    if(focused && co_star && count>=2 && last<4) {
        if(co_slot_!=last){co_x_=co_y_=0;co_slot_=last;}
        const auto logic=evaluate_pad_bindings(config.table(ControlScheme::Xbox),pads[last].sample,0.5f);
        co_x_=std::clamp(co_x_+logic.pointer_x*dt*1.5f,-1.0f,1.0f);
        co_y_=std::clamp(co_y_-logic.pointer_y*dt*1.5f,-1.0f,1.0f);
        set_pointer(out.co_star,co_x_,co_y_,true);
        auto& b=out.co_star.buttons;
        b.a=logic.held(GameInput::A);b.b=logic.held(GameInput::B);
        b.one=logic.held(GameInput::One);b.two=logic.held(GameInput::Two);
        b.plus=logic.held(GameInput::Plus);b.minus=logic.held(GameInput::Minus);
        b.up=logic.held(GameInput::DpadUp);b.down=logic.held(GameInput::DpadDown);
        b.left=logic.held(GameInput::DpadLeft);b.right=logic.held(GameInput::DpadRight);
        out.co_star_connected=true;
        pads[last]={}; // non muovere Mario con il pad co-star
    } else co_slot_=4;
    LiveControlsFrame f{config,pads};
    f.game_frame=frame;f.window_focused=focused;f.use_pads=focused&&count!=0;
    f.context=pointer_mode>=0&&unsigned(pointer_mode)<kStarPointerModeCount ?
        play_context_from_star_pointer_mode(unsigned(pointer_mode)):PlayContext::Play;
    f.tilt_section=tilt_mode==1?tilt::Section::StarBall:tilt_mode==2?tilt::Section::Ray:tilt::Section::None;
    ConsoleHost host(now_us);
    auto result=engine_.sample(f,host);
    // Il motore mantiene il proprio storico di input; quando non attivo,
    // il gioco non riceve pulsanti o puntatore latenti.
    if(focused&&count!=0){out.player=result.input;out.rumble=result.rumble;}
    return out;
}

struct MotorWatchdog::State {
    std::mutex lock;
    std::condition_variable wake;
    std::thread worker;
    bool quit=false;
    galaxy::host::controls::RumbleSelection selection{};
    std::uint8_t strength=0;
    bool paused=true;
    std::uint64_t published=0;
    unsigned last_slot=4;
    std::uint16_t last_motor=0;
    void apply() noexcept {
        using namespace galaxy::input::rumble;
        const auto slot=selection.device && selection.device->scheme==ControlScheme::Xbox ?
            selection.device->slot:4;
        GateInputs gate{strength!=0,mono_us(),published,selection.focused,paused||XamIsUIActive()!=0,selection.strength};
        const auto level=quantize_level(float(strength)/255.0f);
        auto motor=slot<4 && motor_should_run(gate)?xinput_motor_speeds(level,selection.strength):XInputMotors{};
        unsigned target=motor.right||motor.left?slot:4;
        if(last_slot<4 && last_slot!=target){
            set_xam_motor(last_slot,0,0);last_slot=4;last_motor=0;
        }
        if(target<4 && (target!=last_slot || motor.right!=last_motor)) {
            if(set_xam_motor(target,motor.left,motor.right)){last_slot=target;last_motor=motor.right;}
        }
        // Una disconnessione o un'interruzione del titolo non deve lasciare
        // uno stato "attivo" memorizzato per il prossimo controller.
        if(last_slot<4){INPUT_STATE state{};if(XamInputGetState(last_slot,0,&state)!=0){last_slot=4;last_motor=0;}}
    }
    void run() noexcept {
        std::unique_lock<std::mutex> guard(lock);
        while(!quit){apply();wake.wait_for(guard,std::chrono::milliseconds(10));}
        if(last_slot<4)set_xam_motor(last_slot,0,0);
        last_slot=4;last_motor=0;
    }
};
MotorWatchdog::MotorWatchdog():state_(std::make_unique<State>()){}
MotorWatchdog::~MotorWatchdog(){shutdown();}
bool MotorWatchdog::start(){
    std::lock_guard<std::mutex> guard(state_->lock);
    if(state_->quit)return false;
    if(state_->worker.joinable())return true;
    try{state_->worker=std::thread([s=state_.get()]{s->run();});}
    catch(...){return false;}
    return true;
}
void MotorWatchdog::publish(const RumbleSelection& selection,std::uint8_t strength,bool paused) noexcept {
    std::lock_guard<std::mutex> guard(state_->lock);
    if(state_->quit)return;
    state_->selection=selection;state_->strength=strength;state_->paused=paused;state_->published=mono_us();
    state_->wake.notify_one();
}
void MotorWatchdog::shutdown() noexcept {
    {std::lock_guard<std::mutex> guard(state_->lock);state_->quit=true;state_->wake.notify_one();}
    if(state_->worker.joinable())state_->worker.join();
}
}
