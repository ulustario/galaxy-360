/* SPDX-License-Identifier: GPL-3.0-only */
#include "pass_input.hpp"
using namespace galaxy::x360::material;
static bool inspect(void*,const NebulaFrameList& list){
    // Verifica anche il rifiuto di una lista alterata: non muta l'originale.
    NebulaFramePass bad[6];std::memcpy(bad,list.passes,sizeof bad);
    NebulaFrameList copy=list;copy.passes=bad;
    bad[3].target=1;
    if(PassInput::valid(copy))return false;
    bad[3]=list.passes[3];bad[4].clear_channels=NEBULA_CLEAR_COLOR;
    return !PassInput::valid(copy);
}
int main(){
    static PassInput input;
    if(!input.run(inspect,nullptr))return 1;
    std::puts("GALAXY_GAME_FRAME_HOST PASS defaults=1 clear=3 copy=2 show=1 targets=2 freed=2 (no GPU)");
    return 0;
}
