#pragma once
#include <cstddef>
#include <cstdint>

namespace galaxy360::arena {
// Cinque arene principali osservate nel pin: root, permanent, game,
// sceneFiles e scene. La riserva e' virtuale, il commit e' condiviso.
// Budget iniziale provvisorio: 128 MiB commit (non misura hardware).
constexpr std::uint64_t span_bytes=128ull*1024*1024;
constexpr std::uint64_t committed_limit=128ull*1024*1024;
constexpr std::uint32_t page_bytes=4096;
constexpr std::uint32_t game_page_bytes=64*1024;
// Il gioco committa a passi da 1 MiB: una riserva arena puo' usare la
// seconda fascia virtuale nativa (pagine 64 KiB), distinta dall'heap CRT.
void* reserve_game_span();
void* reserve(std::uint64_t bytes);
bool commit(void* start,std::uint64_t bytes);
bool decommit(void* start,std::uint64_t bytes);
bool release(void* start,std::uint64_t bytes);
struct Stats {std::uint64_t reserved=0,committed=0,peak_committed=0;unsigned regions=0,failures=0;};
Stats stats();
}
