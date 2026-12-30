// SPDX-License-Identifier: GPL-3.0-only
// Coordinamento del teardown: il game thread dichiara un punto sicuro;
// soltanto il thread proprietario chiude audio/input. Nessun detach tardivo.
#pragma once
#include <atomic>
#include <chrono>
#include <thread>

namespace galaxy::host::x360io {
class HostExitGate {
public:
    void set_owner() noexcept { owner_=std::this_thread::get_id(); }
    bool is_owner() const noexcept { return owner_==std::this_thread::get_id(); }
    void begin_game() noexcept { active_.store(true,std::memory_order_release); }
    void game_quiescent() noexcept { active_.store(false,std::memory_order_release); }
    void request(bool restart) noexcept {
        flags_.fetch_or(restart?3u:1u,std::memory_order_acq_rel);
    }
    bool requested() const noexcept {return flags_.load(std::memory_order_acquire)!=0;}
    bool restart() const noexcept {return (flags_.load(std::memory_order_acquire)&2u)!=0;}
    bool game_idle() const noexcept {return !active_.load(std::memory_order_acquire);}
    bool await_game(std::chrono::milliseconds timeout) const {
        const auto limit=std::chrono::steady_clock::now()+timeout;
        while(!game_idle()&&std::chrono::steady_clock::now()<limit)
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        return game_idle();
    }
private:
    // Impostato dal thread main prima di creare worker.
    std::thread::id owner_{};
    std::atomic<unsigned> flags_{0};
    std::atomic<bool> active_{false};
};
}
