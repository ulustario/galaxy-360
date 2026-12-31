#pragma once
#include <cstddef>
#include <cstdint>

namespace galaxy360::arena {
// Arene principali + speaker + sound: sette simultanee nel BootScene.
// La riserva e' virtuale, il commit e' condiviso; non sono equivalenti.
// Budget iniziale provvisorio: 128 MiB commit (non misura hardware).
constexpr std::uint64_t span_bytes=128ull*1024*1024; // max riserva generica, invariato
constexpr std::uint64_t boot_diagnostic_span_bytes=64ull*1024*1024;
#if defined(GALAXY_X360_BOOT_DIAGNOSTIC_ARENA)
constexpr std::uint64_t game_span_bytes=boot_diagnostic_span_bytes;
#else
// Profilo per il futuro runtime, non ancora collaudato con sette arene.
constexpr std::uint64_t game_span_bytes=span_bytes;
#endif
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
