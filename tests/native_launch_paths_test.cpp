// Test path puro: nessun percorso viene aperto o creato.
#include "galaxy/platform_paths.h"
#include <cassert>
#include <cstdio>
namespace fs=std::filesystem;
int main(){
#if defined(NEBULA_XBOX360)
    using namespace galaxy;
    assert(program_directory().generic_string()=="game:/");
    assert(nebula_data_directory().generic_string()=="hdd:/Nebula");
    fs::path pak,saves;console_launch_paths(pak,saves);
    assert(pak.generic_string()=="game:/data/game.pak");
    assert(saves.generic_string()=="hdd:/Nebula/save");
    g_launch_args.data="usb:/MyStore";
    pak.clear();saves.clear();console_launch_paths(pak,saves);
    assert(pak.generic_string()=="game:/data/game.pak");
    assert(saves.generic_string()=="usb:/MyStore/save");
    pak="usb:/MyGame/game.pak";saves="hdd:/ExistingSaves";
    console_launch_paths(pak,saves);
    assert(pak.generic_string()=="usb:/MyGame/game.pak"&&saves.generic_string()=="hdd:/ExistingSaves");
    g_launch_args.data.clear();
    pak="game:/custom.pak";saves.clear();console_launch_paths(pak,saves);
    assert(pak.generic_string()=="game:/custom.pak"&&saves.generic_string()=="hdd:/Nebula/save");
    std::puts("GALAXY_XSDK_LAUNCH_PATHS PASS: packaged game, writable HDD, explicit data/pak/saves preserved");
#else
    // Desktop non entra mai nella branch console.
    galaxy::g_launch_args.data="/tmp/explicit-galaxy-test";
    assert(galaxy::nebula_data_directory()==fs::path("/tmp/explicit-galaxy-test"));
    std::puts("GALAXY_DESKTOP_PATHS PASS: explicit data unchanged");
#endif
}
