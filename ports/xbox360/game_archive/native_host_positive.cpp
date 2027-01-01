// Real host positive attach fixture: original synthetic NBSTORE v18 only.
// No copyrighted game assets, no game main, no mocked service functions.
#include "arena_memory_x360.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
#include "sysinfo_fixture.hpp"
#include "sysinfo_window_fixture.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
#include "settings_kits_fixture.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
#include "scenario_fixture.hpp"
#endif
#endif
#ifndef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
#error "SysInfo requires original icons checkpoint"
#endif
#endif
#include <nebula_module.h>
#include <nebula_game_api.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <string>
#include <thread>
#include <utility>
#include <vector>
#if defined(GALAXY_NATIVE_GAME_FONT_HOST_TEST)
#include "galaxy_nfnt_fixture.hpp"
#endif
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
#include "cooked_fixture.hpp"
#endif
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
#include "synthetic_nlyt.hpp"
#endif
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
#include "nsnd_fixture.hpp"
#endif
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
#include "pointer_fixture.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
#include "battery_fixture.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
#include "wipe_fixture.hpp"
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
#include "icons_fixture.hpp"
#endif
#endif
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
#include "audio_meta_fixture.hpp"
#endif
#ifdef __XSDK__
#include <xsdk/log.h>
#endif

int galaxy_native_host_main(int argc,char** argv);
namespace {
using U8=std::uint8_t;using U32=std::uint32_t;using U64=std::uint64_t;
namespace fs=std::filesystem;
constexpr unsigned payload_size=128;
constexpr U64 data_pos=128;
constexpr char root[]="game:/__galaxy_host_positive_probe__";
constexpr char pak[]="game:/__galaxy_host_positive_probe__/fixture.pak";
constexpr char saves[]="game:/__galaxy_host_positive_probe__/save";
constexpr char save_name[]="probe-save.bin";
#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
galaxy360::arena::Stats entry_before{};
bool entry_checkpoint_seen=false;
#if defined(GALAXY_NATIVE_GAME_SEQUENCE_HOST_TEST)
bool sequence_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_SCENE_HOST_TEST)
bool scene_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
bool message_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_CONTROLS_HOST_TEST)
bool controls_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
bool error_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
bool sound_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST)
bool meta_checkpoint_seen=false;
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
bool audio_init_checkpoint_seen=false;
#ifdef GALAXY_NATIVE_GAME_AUDIO_NERVE_HOST_TEST
bool audio_nerve_checkpoint_seen=false;
#ifdef GALAXY_NATIVE_GAME_BOOT_SCENE_HOST_TEST
bool boot_scene_loaded=false,boot_scene_released=false;
#ifdef GALAXY_NATIVE_GAME_BOOT_START_HOST_TEST
bool boot_start_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
bool system_fonts_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
bool system_particle_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
bool system_message_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
bool system_pointer_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_HOME_HOST_TEST
bool system_home_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
bool system_battery_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
bool system_wipe_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
bool system_icons_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
bool system_sysinfo_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
bool system_settings_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST_TEST
bool system_prepare_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
bool system_scenario_seen=false;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_HOST_TEST
bool system_select_seen=false;
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
unsigned init_event_count=0;bool init_events_valid=true;
#endif
constexpr U8 payload(unsigned n){return U8(n^0x5a);}
void p32(U8* p,U32 x){for(unsigned i=0;i<4;i++){p[i]=U8(x);x>>=8;}}
void p64(U8* p,U64 x){for(unsigned i=0;i<8;i++){p[i]=U8(x);x>>=8;}}
U64 hash(const char* s){U64 h=0xcbf29ce484222325ull;for(;*s;s++){unsigned char c=*s;if(c>='A'&&c<='Z')c+='a'-'A';h=(h^c)*0x100000001b3ull;}return h;}
void node(U8* p,U64 pos,U64 size,U32 name,U32 parent,U32 flags,U32 first,U32 children){
    p64(p,pos);p64(p+8,size);p32(p+16,name);p32(p+20,parent);p32(p+24,flags);p32(p+28,first);p32(p+32,children);
}
int fail(const char* reason,int code=1){
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_HOST_POSITIVE FAIL: %s",reason);
#else
    std::printf("GALAXY_NATIVE_HOST_POSITIVE FAIL: %s\n",reason);
#endif
    return code;
}
bool make_pack(){
#if defined(GALAXY_NATIVE_GAME_ARCHIVE_HOST_TEST)
    // Invented payloads only: retain prior Dir/probe.dat and a tiny
    // structurally valid folder archive with one invented marker.
    struct N{const char* name;const char* path;U64 pos,size;U32 parent,flags,first,children;};
    constexpr U64 archive_pos=data_pos+payload_size;
#if defined(GALAXY_NATIVE_GAME_FONT_HOST_TEST)
    constexpr U64 font_pos=archive_pos+32;
    constexpr U64 font_size=sizeof(galaxy_nfnt_fixture);
    static_assert(font_size==2208);
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
    constexpr U64 layout_pos=font_pos+font_size;
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
    constexpr U64 nlyt_pos=layout_pos+16,layout_size=16+sizeof(synthetic_nlyt);
    static_assert(sizeof(synthetic_nlyt)==632);
#else
    constexpr U64 layout_size=16;
#endif
    constexpr U64 message_pos=layout_pos+layout_size;
    constexpr U64 message_size=galaxy::x360::cooked::fixture::message_size;
    constexpr U64 table_pos=message_pos+message_size;
    constexpr U64 table_size=galaxy::x360::cooked::fixture::table_size;
    constexpr U64 archive_size=32+font_size+layout_size+message_size+table_size;
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    namespace sf=galaxy::x360::scenario_fixture;
    constexpr U64 info_pos=archive_pos+archive_size,info_size=sizeof(sf::GalaxyInfoTable),sound_pos=info_pos+info_size;
#else
    constexpr U64 sound_pos=archive_pos+archive_size;
#endif
    constexpr U64 sound_size=galaxy::x360::nsnd::fixture::size;
    static_assert(sound_size==312);
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    constexpr U64 chord_pos=sound_pos+sound_size,chord_size=16;
    constexpr U64 me_seq_pos=chord_pos+chord_size,me_seq_size=16;
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    constexpr U64 me_table_pos=me_seq_pos+me_seq_size,me_table_size=12;
    constexpr U64 spk_table_pos=me_table_pos+me_table_size,spk_table_size=12;
    constexpr U64 spk_wave_pos=spk_table_pos+spk_table_size,spk_wave_size=8;
#else
    constexpr U64 me_table_pos=me_seq_pos+me_seq_size,me_table_size=32+sizeof(galaxy::x360::audio_meta::fixture::me_names);
    constexpr U64 spk_table_pos=me_table_pos+me_table_size,spk_table_size=32+sizeof(galaxy::x360::audio_meta::fixture::speaker_names);
    constexpr U64 spk_wave_pos=spk_table_pos+spk_table_size,spk_wave_size=56;
#endif
    constexpr U64 meta_end=spk_wave_pos+spk_wave_size,meta_size=meta_end-chord_pos;
#endif
#endif
    N nodes[]={
        {"","",data_pos,payload_size+archive_size,0,1,1,2},
        {"Dir","Dir",data_pos,payload_size,0,1,3,1},
        {"NebulaData","NebulaData",archive_pos,archive_size,0,1,4,1},
        {"probe.dat","Dir/probe.dat",data_pos,payload_size,1,0,0,0},
        {"ErrorMessageArchive","NebulaData/ErrorMessageArchive",archive_pos,archive_size,2,3,5,3},
        {"marker.bin","NebulaData/ErrorMessageArchive/marker.bin",archive_pos,32,4,0,0,0},
        {"LayoutData","NebulaData/ErrorMessageArchive/LayoutData",font_pos,font_size+layout_size,4,1,8,2},
        {"UsEnglish","NebulaData/ErrorMessageArchive/UsEnglish",message_pos,message_size+table_size,4,1,10,1},
        {"EmbeddedFont","NebulaData/ErrorMessageArchive/LayoutData/EmbeddedFont",font_pos,font_size,6,1,11,1},
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
        {"ErrorMessageWindow","NebulaData/ErrorMessageArchive/LayoutData/ErrorMessageWindow",layout_pos,layout_size,6,1,12,2},
#else
        {"ErrorMessageWindow","NebulaData/ErrorMessageArchive/LayoutData/ErrorMessageWindow",layout_pos,layout_size,6,1,12,1},
#endif
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
        {"MessageData","NebulaData/ErrorMessageArchive/UsEnglish/MessageData",message_pos,message_size+table_size,7,1,14,1},
#else
        {"MessageData","NebulaData/ErrorMessageArchive/UsEnglish/MessageData",message_pos,message_size+table_size,7,1,13,1},
#endif
        {"MessageFont26.brfnt","NebulaData/ErrorMessageArchive/LayoutData/EmbeddedFont/MessageFont26.brfnt",font_pos,font_size,8,0,0,0},
        {"probe.bin","NebulaData/ErrorMessageArchive/LayoutData/ErrorMessageWindow/probe.bin",layout_pos,16,9,0,0,0},
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
        {"ErrorMessageWindow.brlyt","NebulaData/ErrorMessageArchive/LayoutData/ErrorMessageWindow/ErrorMessageWindow.brlyt",nlyt_pos,sizeof(synthetic_nlyt),9,NEBULA_ASSET_KIND_LAYOUT<<8,0,0},
        {"System","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System",message_pos,message_size+table_size,10,1,15,2},
        {"Message.bmg","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System/Message.bmg",message_pos,message_size,14,0,0,0},
        {"MessageId.tbl","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System/MessageId.tbl",table_pos,table_size,14,0,0,0}
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
        ,{},{}
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
        ,{},{},{},{},{},{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
        ,{},{},{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
        ,{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
        ,{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
        ,{},{},{},{},{},{},{},{},{},{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
        ,{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
        ,{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
        ,{},{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
        ,{},{},{},{},{},{},{},{},{}
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
        ,{},{},{},{},{},{},{},{},{},{},{},{}
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#else
        {"System","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System",message_pos,message_size+table_size,10,1,14,2},
        {"Message.bmg","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System/Message.bmg",message_pos,message_size,13,0,0,0},
        {"MessageId.tbl","NebulaData/ErrorMessageArchive/UsEnglish/MessageData/System/MessageId.tbl",table_pos,table_size,13,0,0,0}
#endif
    };
#else
    constexpr U64 archive_size=32+font_size;
    const N nodes[]={
        {"","",data_pos,payload_size+archive_size,0,1,1,2},
        {"Dir","Dir",data_pos,payload_size,0,1,3,1},
        {"NebulaData","NebulaData",archive_pos,archive_size,0,1,4,1},
        {"probe.dat","Dir/probe.dat",data_pos,payload_size,1,0,0,0},
        {"ErrorMessageArchive","NebulaData/ErrorMessageArchive",archive_pos,archive_size,2,3,5,2},
        {"marker.bin","NebulaData/ErrorMessageArchive/marker.bin",archive_pos,32,4,0,0,0},
        {"LayoutData","NebulaData/ErrorMessageArchive/LayoutData",font_pos,font_size,4,1,7,1},
        {"EmbeddedFont","NebulaData/ErrorMessageArchive/LayoutData/EmbeddedFont",font_pos,font_size,6,1,8,1},
        {"MessageFont26.brfnt","NebulaData/ErrorMessageArchive/LayoutData/EmbeddedFont/MessageFont26.brfnt",font_pos,font_size,7,0,0,0}
    };
#endif
#else
    constexpr U64 archive_size=32;
    const N nodes[]={
        {"","",data_pos,payload_size+32,0,1,1,2},
        {"Dir","Dir",data_pos,payload_size,0,1,3,1},
        {"NebulaData","NebulaData",archive_pos,32,0,1,4,1},
        {"probe.dat","Dir/probe.dat",data_pos,payload_size,1,0,0,0},
        {"ErrorMessageArchive","NebulaData/ErrorMessageArchive",archive_pos,32,2,3,5,1},
        {"marker.bin","NebulaData/ErrorMessageArchive/marker.bin",archive_pos,32,4,0,0,0}
    };
#endif
    constexpr unsigned count=sizeof(nodes)/sizeof(nodes[0]);
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    #ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
    #ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    static_assert(count==92);
#else
    static_assert(count==80);
#endif
#else
    static_assert(count==71);
#endif
#else
    static_assert(count==65);
#endif
#else
    static_assert(count==63);
#endif
#else
    static_assert(count==59);
#endif
#else
    static_assert(count==45);
#endif
#else
    static_assert(count==41);
#endif
#else
    static_assert(count==36);
#endif
#else
    static_assert(count==29);
#endif
#else
    static_assert(count==19);
#endif
    // Inserire AudioRes fra i tre figli contigui della radice e
    // traslare gli indici degli altri record, mantenendo i subtree reali.
    // Il vero indice NBSTORE è breadth-first: il figlio di AudioRes
    // segue immediatamente i figli di Dir e NebulaData, non il loro subtree.
    for(unsigned i=18;i>=7;--i)nodes[i]=nodes[i-2];
    nodes[5]=nodes[4];nodes[4]=nodes[3];
    auto shifted=[](U32 index){return index>=5?index+2:index>=3?index+1:index;};
    for(unsigned i=0;i<19;++i){if(i==3||i==6)continue;
        nodes[i].parent=shifted(nodes[i].parent);
        nodes[i].first=shifted(nodes[i].first);
    }
    nodes[0].children=3;nodes[0].size+=sound_size;
    nodes[3]={"AudioRes","AudioRes",sound_pos,sound_size,0,1,6,1};
    nodes[6]={"SMR","AudioRes/SMR",sound_pos,sound_size,3,0,0,0};
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    nodes[0].size+=meta_size;nodes[3].size+=meta_size;
    nodes[19]={"Info","AudioRes/Info",chord_pos,chord_size+me_seq_size+me_table_size,0,1,0,0};
    nodes[20]={"SpkRes","AudioRes/SpkRes",spk_table_pos,spk_table_size+spk_wave_size,0,1,0,0};
    nodes[21]={"JaiChord","AudioRes/Info/JaiChord",chord_pos,chord_size,0,3,0,0};
    nodes[22]={"JaiMe","AudioRes/Info/JaiMe",me_seq_pos,me_seq_size+me_table_size,0,3,0,0};
    nodes[23]={"SpkRes","AudioRes/SpkRes/SpkRes",spk_table_pos,spk_table_size+spk_wave_size,0,3,0,0};
    nodes[24]={"probe.cit","AudioRes/Info/JaiChord/probe.cit",chord_pos,chord_size,0,0,0,0};
    nodes[25]={"probe.bme","AudioRes/Info/JaiMe/probe.bme",me_seq_pos,me_seq_size,0,0,0,0};
    nodes[26]={"probe.bmt","AudioRes/Info/JaiMe/probe.bmt",me_table_pos,me_table_size,0,0,0,0};
    nodes[27]={"probe.bct","AudioRes/SpkRes/SpkRes/probe.bct",spk_table_pos,spk_table_size,0,0,0,0};
    nodes[28]={"probe.csw","AudioRes/SpkRes/SpkRes/probe.csw",spk_wave_pos,spk_wave_size,0,0,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
    constexpr U64 system_fonts_pos=meta_end;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
    constexpr U64 picture_size=sizeof(galaxy::x360::icons_fixture::PictureFont),system_fonts_size=4*font_size+picture_size;
#else
    constexpr U64 picture_size=font_size,system_fonts_size=5*font_size;
#endif
    const auto systemFontOffset=[&](unsigned i){return system_fonts_pos+i*font_size+(i>1?picture_size-font_size:0);};
    nodes[0].size+=system_fonts_size;
    nodes[29]={"LayoutData","LayoutData",system_fonts_pos,system_fonts_size,0,1,0,0};
    nodes[30]={"Font","LayoutData/Font",system_fonts_pos,system_fonts_size,0,3,0,0};
    const char* fontNames[]={"MessageFont26.brfnt","PictureFont.brfnt","MenuFont64.brfnt","NumberFont.brfnt","CinemaFont26.brfnt"};
    const char* fontPaths[]={"LayoutData/Font/MessageFont26.brfnt","LayoutData/Font/PictureFont.brfnt","LayoutData/Font/MenuFont64.brfnt","LayoutData/Font/NumberFont.brfnt","LayoutData/Font/CinemaFont26.brfnt"};
    for(unsigned i=0;i<5;++i)nodes[31+i]={fontNames[i],fontPaths[i],systemFontOffset(i),i==1?picture_size:font_size,0,0,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    namespace pf=galaxy::x360::pointer_fixture;
    constexpr U64 pointer_layouts_pos=system_fonts_pos+system_fonts_size;
    constexpr U64 dpd_pos=pointer_layouts_pos,dpd_sub_pos=dpd_pos+sizeof(pf::DPDPointer),
        command_pos=dpd_sub_pos+sizeof(pf::DPDPointerSub),number_pos=command_pos+sizeof(pf::CommandStream),
        position_pos=number_pos+sizeof(pf::DPDPointerNumber),guidance_pos=position_pos+sizeof(pf::Position),
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
        battery_pos=guidance_pos+sizeof(pf::PointerGuidance),
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
        wipe_pos=battery_pos+sizeof(galaxy::x360::battery_fixture::BatteryInfo),
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
        sysinfo_pos=wipe_pos+sizeof(galaxy::x360::wipe_fixture::WipeRing),
        sysinfo_tpl_pos=sysinfo_pos+sizeof(galaxy::x360::sysinfo_window_fixture::SysInfoWindow),
        icon_pos=sysinfo_tpl_pos+sizeof(galaxy::x360::sysinfo_window_fixture::ColorTpl),
        icon_anim_pos=icon_pos+sizeof(galaxy::x360::sysinfo_fixture::IconAButton),
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
        settings_info_pos=icon_anim_pos+sizeof(galaxy::x360::sysinfo_fixture::Appear),
        settings_info_tpl=settings_info_pos+sizeof(galaxy::x360::settings_kits_fixture::InformationWindow),
        settings_mini_pos=settings_info_tpl+sizeof(galaxy::x360::sysinfo_window_fixture::ColorTpl),
        settings_mini_tpl=settings_mini_pos+sizeof(galaxy::x360::settings_kits_fixture::SysInfoWindowMini),
        settings_back_pos=settings_mini_tpl+sizeof(galaxy::x360::sysinfo_window_fixture::ColorTpl),
        settings_back_tpl=settings_back_pos+sizeof(galaxy::x360::settings_kits_fixture::BackButton),
        pointer_layouts_end=settings_back_tpl+sizeof(galaxy::x360::sysinfo_window_fixture::ColorTpl),
#else
        pointer_layouts_end=icon_anim_pos+sizeof(galaxy::x360::sysinfo_fixture::Appear),
#endif
#else
        pointer_layouts_end=wipe_pos+sizeof(galaxy::x360::wipe_fixture::WipeRing),
#endif
#else
        pointer_layouts_end=battery_pos+sizeof(galaxy::x360::battery_fixture::BatteryInfo),
#endif
#else
        pointer_layouts_end=guidance_pos+sizeof(pf::PointerGuidance),
#endif
        pointer_layouts_size=pointer_layouts_end-pointer_layouts_pos;
    constexpr U64 particle_pos=pointer_layouts_end,particle_size=32,particle_table_size=64;
#else
    constexpr U64 particle_pos=system_fonts_pos+system_fonts_size,particle_size=32,particle_table_size=64;
#endif
    constexpr U64 particle_names_pos=particle_pos+particle_size,particle_effects_pos=particle_names_pos+particle_table_size;
    constexpr U64 particle_total=particle_size+2*particle_table_size;
    nodes[0].size+=particle_total;
    nodes[36]={"ParticleData","ParticleData",particle_pos,particle_total,0,1,0,0};
    nodes[37]={"Effect","ParticleData/Effect",particle_pos,particle_total,0,3,0,0};
    nodes[38]={"Particles.jpc","ParticleData/Effect/Particles.jpc",particle_pos,particle_size,0,0,0,0};
    nodes[39]={"ParticleNames.bcsv","ParticleData/Effect/ParticleNames.bcsv",particle_names_pos,particle_table_size,0,0,0,0};
    nodes[40]={"AutoEffectList.bcsv","ParticleData/Effect/AutoEffectList.bcsv",particle_effects_pos,particle_table_size,0,0,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    constexpr U64 game_message_size=sizeof(galaxy::x360::sysinfo_fixture::GameMessage),game_table_size=sizeof(galaxy::x360::sysinfo_fixture::GameMessageId);
#else
    constexpr U64 game_message_size=message_size,game_table_size=table_size;
#endif
    constexpr U64 game_msg_pos=particle_pos+particle_total,game_table_pos=game_msg_pos+game_message_size,game_msg_total=game_message_size+game_table_size;
    nodes[0].size+=game_msg_total;
    nodes[41]={"MessageData","MessageData",game_msg_pos,game_msg_total,0,1,0,0};
    nodes[42]={"Message","MessageData/Message",game_msg_pos,game_msg_total,0,3,0,0};
    nodes[43]={"Message.bmg","MessageData/Message/Message.bmg",game_msg_pos,game_message_size,0,0,0,0};
    nodes[44]={"MessageId.tbl","MessageData/Message/MessageId.tbl",game_table_pos,game_table_size,0,0,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    constexpr U64 blur_pos=game_msg_pos+game_msg_total,blur_size=sizeof(pf::Blur);
    nodes[0].size+=pointer_layouts_size+blur_size;
    nodes[29].size+=pointer_layouts_size; // contiguous LayoutData root: fonts then pointer layouts
    nodes[45]={"DPDPointer","LayoutData/DPDPointer",dpd_pos,sizeof(pf::DPDPointer),0,3,0,0};
    nodes[46]={"DPDPointerSub","LayoutData/DPDPointerSub",dpd_sub_pos,sizeof(pf::DPDPointerSub),0,3,0,0};
    nodes[47]={"CommandStream","LayoutData/CommandStream",command_pos,sizeof(pf::CommandStream),0,3,0,0};
    nodes[48]={"DPDPointerNumber","LayoutData/DPDPointerNumber",number_pos,sizeof(pf::DPDPointerNumber)+sizeof(pf::Position),0,3,0,0};
    nodes[49]={"PointerGuidance","LayoutData/PointerGuidance",guidance_pos,sizeof(pf::PointerGuidance),0,3,0,0};
    nodes[50]={"DPDPointer.brlyt","LayoutData/DPDPointer/DPDPointer.brlyt",dpd_pos,sizeof(pf::DPDPointer),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[51]={"DPDPointerSub.brlyt","LayoutData/DPDPointerSub/DPDPointerSub.brlyt",dpd_sub_pos,sizeof(pf::DPDPointerSub),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[52]={"CommandStream.brlyt","LayoutData/CommandStream/CommandStream.brlyt",command_pos,sizeof(pf::CommandStream),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[53]={"DPDPointerNumber.brlyt","LayoutData/DPDPointerNumber/DPDPointerNumber.brlyt",number_pos,sizeof(pf::DPDPointerNumber),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[54]={"Position.brlan","LayoutData/DPDPointerNumber/Position.brlan",position_pos,sizeof(pf::Position),0,NEBULA_ASSET_KIND_LAYOUT_ANIMATION<<8,0,0};
    nodes[55]={"PointerGuidance.brlyt","LayoutData/PointerGuidance/PointerGuidance.brlyt",guidance_pos,sizeof(pf::PointerGuidance),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[56]={"ObjectData","ObjectData",blur_pos,blur_size,0,1,0,0};
    nodes[57]={"StarPointerBlur","ObjectData/StarPointerBlur",blur_pos,blur_size,0,3,0,0};
    nodes[58]={"Blur.bti","ObjectData/StarPointerBlur/Blur.bti",blur_pos,blur_size,0,NEBULA_ASSET_KIND_TEXTURE<<8,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
    constexpr U64 warning_pos=blur_pos+blur_size,warning_size=blur_size,battery_size=sizeof(galaxy::x360::battery_fixture::BatteryInfo);
    nodes[0].size+=warning_size;
    nodes[56].size+=warning_size;
    nodes[59]={"BatteryInfo","LayoutData/BatteryInfo",battery_pos,battery_size,0,3,0,0};
    nodes[60]={"BatteryInfo.brlyt","LayoutData/BatteryInfo/BatteryInfo.brlyt",battery_pos,battery_size,0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[61]={"ErrorMessageImage","ObjectData/ErrorMessageImage",warning_pos,warning_size,0,3,0,0};
    nodes[62]={"FreeStyleUnplagged.bti","ObjectData/ErrorMessageImage/FreeStyleUnplagged.bti",warning_pos,warning_size,0,NEBULA_ASSET_KIND_TEXTURE<<8,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
    constexpr U64 wipe_size=sizeof(galaxy::x360::wipe_fixture::WipeRing);
    nodes[63]={"WipeRing","LayoutData/WipeRing",wipe_pos,wipe_size,0,3,0,0};
    nodes[64]={"WipeRing.brlyt","LayoutData/WipeRing/WipeRing.brlyt",wipe_pos,wipe_size,0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    namespace sw=galaxy::x360::sysinfo_window_fixture;namespace si=galaxy::x360::sysinfo_fixture;
    nodes[65]={"SysInfoWindow","LayoutData/SysInfoWindow",sysinfo_pos,sizeof(sw::SysInfoWindow)+sizeof(sw::ColorTpl),0,3,0,0};
    nodes[66]={"SysInfoWindow.brlyt","LayoutData/SysInfoWindow/SysInfoWindow.brlyt",sysinfo_pos,sizeof(sw::SysInfoWindow),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[67]={"Color.tpl","LayoutData/SysInfoWindow/Color.tpl",sysinfo_tpl_pos,sizeof(sw::ColorTpl),0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[68]={"IconAButton","LayoutData/IconAButton",icon_pos,sizeof(si::IconAButton)+sizeof(si::Appear),0,3,0,0};
    nodes[69]={"IconAButton.brlyt","LayoutData/IconAButton/IconAButton.brlyt",icon_pos,sizeof(si::IconAButton),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[70]={"Appear.brlan","LayoutData/IconAButton/Appear.brlan",icon_anim_pos,sizeof(si::Appear),0,NEBULA_ASSET_KIND_LAYOUT_ANIMATION<<8,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
    namespace sk=galaxy::x360::settings_kits_fixture;
    nodes[71]={"InformationWindow","LayoutData/InformationWindow",settings_info_pos,sizeof(sk::InformationWindow)+sizeof(sw::ColorTpl),0,3,0,0};
    nodes[72]={"InformationWindow.brlyt","LayoutData/InformationWindow/InformationWindow.brlyt",settings_info_pos,sizeof(sk::InformationWindow),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[73]={"Color.tpl","LayoutData/InformationWindow/Color.tpl",settings_info_tpl,sizeof(sw::ColorTpl),0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[74]={"SysInfoWindowMini","LayoutData/SysInfoWindowMini",settings_mini_pos,sizeof(sk::SysInfoWindowMini)+sizeof(sw::ColorTpl),0,3,0,0};
    nodes[75]={"SysInfoWindowMini.brlyt","LayoutData/SysInfoWindowMini/SysInfoWindowMini.brlyt",settings_mini_pos,sizeof(sk::SysInfoWindowMini),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[76]={"Color.tpl","LayoutData/SysInfoWindowMini/Color.tpl",settings_mini_tpl,sizeof(sw::ColorTpl),0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[77]={"BackButton","LayoutData/BackButton",settings_back_pos,sizeof(sk::BackButton)+sizeof(sw::ColorTpl),0,3,0,0};
    nodes[78]={"BackButton.brlyt","LayoutData/BackButton/BackButton.brlyt",settings_back_pos,sizeof(sk::BackButton),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[79]={"Color.tpl","LayoutData/BackButton/Color.tpl",settings_back_tpl,sizeof(sw::ColorTpl),0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    constexpr U64 stage_pos=warning_pos+warning_size,scenario_size=192,zone_size=96,stage_stride=scenario_size+zone_size,noise_size=16,stage_total=3*stage_stride+noise_size;
    nodes[0].size+=info_size+stage_total;nodes[2].size+=info_size;
    nodes[80]={"GalaxyInfoTable.bcsv","NebulaData/GalaxyInfoTable.bcsv",info_pos,info_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[81]={"StageData","StageData",stage_pos,stage_total,0,1,0,0};
    nodes[82]={"DiagnosticAlphaScenario","StageData/DiagnosticAlphaScenario",stage_pos,stage_stride,0,3,0,0};
    nodes[83]={"DiagnosticBetaScenario","StageData/DiagnosticBetaScenario",stage_pos+stage_stride,stage_stride,0,3,0,0};
    nodes[84]={"DiagnosticGammaScenario","StageData/DiagnosticGammaScenario",stage_pos+2*stage_stride,stage_stride,0,3,0,0};
    nodes[85]={"ScenarioData.bcsv","StageData/DiagnosticAlphaScenario/ScenarioData.bcsv",stage_pos,scenario_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[86]={"ZoneList.bcsv","StageData/DiagnosticAlphaScenario/ZoneList.bcsv",stage_pos+scenario_size,zone_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[87]={"ScenarioData.bcsv","StageData/DiagnosticBetaScenario/ScenarioData.bcsv",stage_pos+stage_stride,scenario_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[88]={"ZoneList.bcsv","StageData/DiagnosticBetaScenario/ZoneList.bcsv",stage_pos+stage_stride+scenario_size,zone_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[89]={"ScenarioData.bcsv","StageData/DiagnosticGammaScenario/ScenarioData.bcsv",stage_pos+2*stage_stride,scenario_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[90]={"ZoneList.bcsv","StageData/DiagnosticGammaScenario/ZoneList.bcsv",stage_pos+2*stage_stride+scenario_size,zone_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
    nodes[91]={"DiagnosticNote.bin","StageData/DiagnosticNote.bin",stage_pos+3*stage_stride,noise_size,0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
    // Ricostruzione breadth-first esatta dei record del vero NBSTORE.
    std::array<N,count> ordered{};std::array<bool,count> used{};
    ordered[0]=nodes[0];used[0]=true;unsigned next=1;
    auto parentPath=[](const char* path){std::string value(path);auto slash=value.rfind('/');return slash==std::string::npos?std::string():value.substr(0,slash);};
    for(unsigned i=0;i<next;++i){
        ordered[i].children=0;ordered[i].first=0;
        for(unsigned j=1;j<count;++j)if(!used[j]&&parentPath(nodes[j].path)==ordered[i].path){
            if(!(ordered[i].flags&1)||next>=count)return false;
            if(ordered[i].children++==0)ordered[i].first=next;
            ordered[next]=nodes[j];ordered[next].parent=i;used[j]=true;++next;
        }
    }
    if(next!=count)return false;
    std::copy(ordered.begin(),ordered.end(),nodes);
#endif
#endif
    std::string names;std::array<U32,count> offsets{};
    std::array<std::pair<U64,U32>,count> keys{};
    for(unsigned i=0;i<count;++i){offsets[i]=U32(names.size());names+=nodes[i].name;names+='\0';keys[i]={hash(nodes[i].path),i};}
    std::sort(keys.begin(),keys.end());
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    #ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    const U64 ix=stage_pos+stage_total;
#else
    const U64 ix=warning_pos+warning_size;
#endif
#else
    const U64 ix=blur_pos+blur_size;
#endif
#else
    const U64 ix=meta_end+system_fonts_size+particle_total+game_msg_total;
#endif
#else
    const U64 ix=meta_end+system_fonts_size+particle_total;
#endif
#else
    const U64 ix=meta_end+system_fonts_size;
#endif
#else
    const U64 ix=meta_end;
#endif
#else
    const U64 ix=sound_pos+sound_size;
#endif
#else
    const U64 ix=archive_pos+archive_size;
#endif
    std::vector<U8> bytes(ix+count*56+names.size());
    auto* h=bytes.data();std::memcpy(h,"NBSTORE\0",8);p32(h+8,18);p32(h+12,count);
    p64(h+16,ix);p64(h+24,ix+count*40);p64(h+32,ix+count*56);p64(h+40,names.size());
    std::memcpy(h+48,"RMGE01",6);h[55]=1;
    auto* idx=h+ix;
    for(unsigned i=0;i<count;++i){
        const auto& n=nodes[i];node(idx+i*40,n.pos,n.size,offsets[i],n.parent,n.flags,n.first,n.children);
        p64(idx+count*40+i*16,keys[i].first);p32(idx+count*40+i*16+8,keys[i].second);
    }
    std::memcpy(idx+count*56,names.data(),names.size());
    for(unsigned i=0;i<payload_size;++i)bytes[data_pos+i]=payload(i);
    for(unsigned i=0;i<32;++i)bytes[archive_pos+i]=U8(i^0xa7);
#if defined(GALAXY_NATIVE_GAME_FONT_HOST_TEST)
    std::memcpy(bytes.data()+font_pos,galaxy_nfnt_fixture,font_size);
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
    for(unsigned i=0;i<16;++i)bytes[layout_pos+i]=U8(i^0x3c);
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
    std::memcpy(bytes.data()+nlyt_pos,synthetic_nlyt,sizeof synthetic_nlyt);
#endif
    using namespace galaxy::x360::cooked;
    const auto message=fixture::messages(Order::Little);const auto table=fixture::table(Order::Little);
    std::memcpy(bytes.data()+message_pos,message.data(),message.size());
    std::memcpy(bytes.data()+table_pos,table.data(),table.size());
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
    const auto sound=galaxy::x360::nsnd::fixture::make(galaxy::x360::nsnd::Order::Little);
    std::memcpy(bytes.data()+sound_pos,sound.data(),sound.size());
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST) || defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    const auto chord=galaxy::x360::audio_meta::fixture::empty_chord(galaxy::x360::audio_meta::Order::Little);
    const auto meSeq=galaxy::x360::audio_meta::fixture::empty_me(galaxy::x360::audio_meta::Order::Little);
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    // Tabelle vuote con offset canonici, nessun nome ME o speaker e nessuna wave.
    std::array<U8,12> meTable{},spkTable{};std::array<U8,8> spkWave{};
    p32(meTable.data()+4,12);p32(meTable.data()+8,12);
    p32(spkTable.data()+4,12);p32(spkTable.data()+8,12);
    p32(spkWave.data(),8);
#else
    const auto meTable=galaxy::x360::audio_meta::fixture::table<galaxy::x360::audio_meta::Kind::Me>(galaxy::x360::audio_meta::Order::Little);
    const auto spkTable=galaxy::x360::audio_meta::fixture::table<galaxy::x360::audio_meta::Kind::Speaker>(galaxy::x360::audio_meta::Order::Little);
    const auto spkWave=galaxy::x360::audio_meta::fixture::waves(galaxy::x360::audio_meta::Order::Little);
#endif
    std::memcpy(bytes.data()+chord_pos,chord.data(),chord.size());
    std::memcpy(bytes.data()+me_seq_pos,meSeq.data(),meSeq.size());
    std::memcpy(bytes.data()+me_table_pos,meTable.data(),meTable.size());
    std::memcpy(bytes.data()+spk_table_pos,spkTable.data(),spkTable.size());
    std::memcpy(bytes.data()+spk_wave_pos,spkWave.data(),spkWave.size());
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
    // Cinque piccole font sintetiche distinte, derivate dalla fixture originale inventata.
    auto le32=[](const U8* b){return U32(b[0])|(U32(b[1])<<8)|(U32(b[2])<<16)|(U32(b[3])<<24);};
    for(unsigned i=0;i<5;++i){
        auto* raw=bytes.data()+systemFontOffset(i);
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
        if(i==1){std::memcpy(raw,galaxy::x360::icons_fixture::PictureFont,picture_size);continue;}
#endif
        std::memcpy(raw,galaxy_nfnt_fixture,font_size);
        const auto glyphs=le32(raw+56),sheets=le32(raw+60);
        raw[glyphs+18]=U8(2+i); // advance di A originale ma diverso per ogni font
        p64(raw+sheets+32,0x1020304050607080ull+i+1);
        p64(raw+sheets+40,0x8877665544332211ull+i+1);
    }
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
    // Canonical empty ParticleIr writer and two empty one-column TableIr.
    auto* nptc=bytes.data()+particle_pos;p32(nptc,0x4354504eU);p32(nptc+4,1);p32(nptc+16,32);p32(nptc+20,32);
    auto tableEmpty=[&](U64 at,const char* name){
        auto* raw=bytes.data()+at;std::memcpy(raw,"NTBL",4);p32(raw+8,1);p32(raw+12,44);p32(raw+16,44);p32(raw+20,1);
        U32 h=0;for(;*name;++name)h=h*31+U8(*name);
        p32(raw+32,h);p32(raw+36,0xffffffffU);raw[40]=3;raw[41]=32;
    };
    tableEmpty(particle_names_pos,"name");tableEmpty(particle_effects_pos,"GroupName");
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
    // Separate invented game messages: same checked format, distinct ids/text/metadata.
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    std::memcpy(bytes.data()+game_msg_pos,si::GameMessage,sizeof(si::GameMessage));
    std::memcpy(bytes.data()+game_table_pos,si::GameMessageId,sizeof(si::GameMessageId));
#else
    auto gameMsg=galaxy::x360::cooked::fixture::messages(galaxy::x360::cooked::Order::Little);
    auto gameTable=galaxy::x360::cooked::fixture::table(galaxy::x360::cooked::Order::Little);
    std::memcpy(gameTable.data()+153,"Gamma",5);std::memcpy(gameTable.data()+159,"Zeta",4);
    gameMsg[72]='G';gameMsg[88]='Z';gameMsg[52]=0x21;gameMsg[53]=0x43;gameMsg[64]=0x34;gameMsg[65]=0x12;
    std::memcpy(bytes.data()+game_msg_pos,gameMsg.data(),gameMsg.size());
    std::memcpy(bytes.data()+game_table_pos,gameTable.data(),gameTable.size());
#endif
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    std::memcpy(bytes.data()+dpd_pos,pf::DPDPointer,sizeof(pf::DPDPointer));
    std::memcpy(bytes.data()+dpd_sub_pos,pf::DPDPointerSub,sizeof(pf::DPDPointerSub));
    std::memcpy(bytes.data()+command_pos,pf::CommandStream,sizeof(pf::CommandStream));
    std::memcpy(bytes.data()+number_pos,pf::DPDPointerNumber,sizeof(pf::DPDPointerNumber));
    std::memcpy(bytes.data()+position_pos,pf::Position,sizeof(pf::Position));
    std::memcpy(bytes.data()+guidance_pos,pf::PointerGuidance,sizeof(pf::PointerGuidance));
    std::memcpy(bytes.data()+blur_pos,pf::Blur,sizeof(pf::Blur));
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
    std::memcpy(bytes.data()+battery_pos,galaxy::x360::battery_fixture::BatteryInfo,battery_size);
    std::memcpy(bytes.data()+warning_pos,pf::Blur,sizeof(pf::Blur));
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
    std::memcpy(bytes.data()+wipe_pos,galaxy::x360::wipe_fixture::WipeRing,wipe_size);
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    std::memcpy(bytes.data()+sysinfo_pos,sw::SysInfoWindow,sizeof(sw::SysInfoWindow));
    std::memcpy(bytes.data()+sysinfo_tpl_pos,sw::ColorTpl,sizeof(sw::ColorTpl));
    std::memcpy(bytes.data()+icon_pos,si::IconAButton,sizeof(si::IconAButton));
    std::memcpy(bytes.data()+icon_anim_pos,si::Appear,sizeof(si::Appear));
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
    std::memcpy(bytes.data()+settings_info_pos,sk::InformationWindow,sizeof(sk::InformationWindow));
    std::memcpy(bytes.data()+settings_info_tpl,sw::ColorTpl,sizeof(sw::ColorTpl));
    std::memcpy(bytes.data()+settings_mini_pos,sk::SysInfoWindowMini,sizeof(sk::SysInfoWindowMini));
    std::memcpy(bytes.data()+settings_mini_tpl,sw::ColorTpl,sizeof(sw::ColorTpl));
    std::memcpy(bytes.data()+settings_back_pos,sk::BackButton,sizeof(sk::BackButton));
    std::memcpy(bytes.data()+settings_back_tpl,sw::ColorTpl,sizeof(sw::ColorTpl));
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    std::memcpy(bytes.data()+info_pos,sf::GalaxyInfoTable,sizeof(sf::GalaxyInfoTable));
    const U8* stages[]={sf::DiagnosticAlphaScenario,sf::DiagnosticBetaScenario,sf::DiagnosticGammaScenario};
    const U8* zones[]={sf::DiagnosticAlphaZoneList,sf::DiagnosticBetaZoneList,sf::DiagnosticGammaZoneList};
    for(int i=0;i<3;++i){std::memcpy(bytes.data()+stage_pos+i*stage_stride,stages[i],scenario_size);std::memcpy(bytes.data()+stage_pos+i*stage_stride+scenario_size,zones[i],zone_size);}
    std::memset(bytes.data()+stage_pos+3*stage_stride,0x5a,noise_size);
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#else
    const std::string names=std::string("\0Dir\0",5)+"probe.dat"+'\0';
    const U64 ix=data_pos+payload_size;
    std::vector<U8> bytes(ix+3*40+3*16+names.size());
    auto* h=bytes.data();std::memcpy(h,"NBSTORE\0",8);p32(h+8,18);p32(h+12,3);
    p64(h+16,ix);p64(h+24,ix+120);p64(h+32,ix+168);p64(h+40,names.size());
    // Regione formale richiesta dal vero open_pak. Il payload e' inventato.
    std::memcpy(h+48,"RMGE01",6);h[55]=1;
    auto* idx=h+ix;node(idx,data_pos,payload_size,0,0,1,1,1);
    node(idx+40,data_pos,payload_size,1,0,1,2,1);
    node(idx+80,data_pos,payload_size,5,1,0,0,0);
    std::array<std::pair<U64,U32>,3> keys{{{hash(""),0},{hash("Dir"),1},{hash("Dir/probe.dat"),2}}};
    std::sort(keys.begin(),keys.end());
    for(unsigned n=0;n<3;n++){p64(idx+120+n*16,keys[n].first);p32(idx+128+n*16,keys[n].second);}
    std::memcpy(idx+168,names.data(),names.size());
    for(unsigned n=0;n<payload_size;n++)bytes[data_pos+n]=payload(n);
#endif
    std::ofstream out(pak,std::ios::binary|std::ios::trunc);
    out.write(reinterpret_cast<const char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()));
    out.close();return bool(out);
}
bool all_payload(const U8* p){if(!p)return false;for(unsigned n=0;n<payload_size;n++)if(p[n]!=payload(n))return false;return true;}
struct VmGuard {
    const NebulaHostServices* s;void* p;
    ~VmGuard(){if(p)s->memory_release(s->user,p,8192);}
};
struct PrivateGuard {
    const NebulaHostServices* s;void* p;
    ~PrivateGuard(){if(p)s->asset_unmap(s->user,p,payload_size);}
};
int save_op(const NebulaHostServices* s,U32 op,const char* name,void* data,U32 size,U32* length=nullptr){
    int32_t status=NEBULA_SAVE_PENDING;
    const NebulaSaveRequest request{op,name,data,size,length,&status};
    s->save_request(s->user,&request);
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
    int32_t result;
    while((result=__atomic_load_n(&status,__ATOMIC_ACQUIRE))==NEBULA_SAVE_PENDING){
        if(std::chrono::steady_clock::now()>=deadline){
            // Non lasciare scope/request mentre il vero worker puo' usarli.
            fail("real asynchronous save deadline",91);std::fflush(stdout);std::_Exit(91);
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    return result;
}
bool clean_fixture(){
    // Rimuovere solo questi nomi nel contenitore che il wrapper ha creato.
    std::error_code e;bool ok=true;
    for(const auto& path:{fs::path(saves)/"RMGE"/"probe-save.bin",fs::path(saves)/"RMGE"/"probe-save.bin.1",
                         fs::path(saves)/"RMGE"/"probe-save.bin.2",fs::path(saves)/"RMGE",
                         fs::path(saves),fs::path(pak),fs::path(root)}){
        fs::remove(path,e);if(e)ok=false;e.clear();
    }
    return ok&&!fs::exists(root,e)&&!e;
}
}

extern "C" int GalaxyVerifyNativeHostServices(const NebulaHostServices* s){
    if(!s||nebula_host()!=s||s->version!=NEBULA_GAME_API_VERSION||s->size!=sizeof(*s))
        return fail("real module attach identity",2);
    if(!s->game_id||std::strcmp(s->game_id(s->user),"RMGE01")!=0||s->test_frame_step!=nullptr)
        return fail("synthetic pack region, clock mode",3);
    if(!s->asset_find||!s->asset_find_game||!s->asset_entry||!s->asset_child||!s->asset_read||
       !s->asset_map||!s->asset_map_private||!s->asset_unmap)return fail("real asset callbacks",4);
    NebulaAssetEntry dir{},entry{},other{};
    if(!s->asset_find(s->user,"/Dir",&dir)||!dir.folder||dir.children!=1||
       !s->asset_find(s->user,"/DIR/./probe.dat",&entry)||entry.folder||entry.length!=payload_size||
       entry.position!=data_pos||std::strcmp(entry.name,"probe.dat")!=0||
       !s->asset_find_game(s->user,"Dir/probe.dat",&other)||other.index!=entry.index||
       !s->asset_entry(s->user,entry.index,&other)||other.index!=entry.index||
       !s->asset_child(s->user,dir.index,0,&other)||other.index!=entry.index||
       s->asset_find(s->user,"Dir/missing",&other)||s->asset_child(s->user,dir.index,1,&other))
       return fail("real asset index/child lookup",5);
    std::array<U8,payload_size> read{};
    if(s->asset_read(s->user,entry.index,0,read.size(),read.data())!=int32_t(read.size())||
       !all_payload(read.data())||s->asset_read(s->user,entry.index,payload_size-1,2,read.data())!=-1)
        return fail("bounded actual asset read",6);
    auto* ro=static_cast<const U8*>(s->asset_map(s->user,entry.index));
    {
        PrivateGuard copy{s,s->asset_map_private(s->user,entry.index)};
        if(!all_payload(ro)||!copy.p||copy.p==ro||!all_payload(static_cast<U8*>(copy.p)))
            return fail("real readonly/private maps",7);
        static_cast<U8*>(copy.p)[0]=0xff;
        if(!all_payload(ro))return fail("private map modified source",8);
    }
    if(!s->memory_reserve||!s->memory_commit||!s->memory_decommit||!s->memory_release||
       !s->heap_alloc||!s->heap_realloc||!s->heap_free)return fail("real memory callbacks",9);
    const auto before=galaxy360::arena::stats();
    {
        VmGuard vm{s,s->memory_reserve(s->user,8192)};
        if(!vm.p||!s->memory_commit(s->user,vm.p,4096))return fail("real VM reserve/commit",10);
        auto* p=static_cast<U8*>(vm.p);
        if(std::any_of(p,p+4096,[](U8 x){return x!=0;}))return fail("VM new page not zero",11);
        p[0]=0x42;
        if(!s->memory_commit(s->user,p,8192)||p[0]!=0x42||p[4096]!=0)return fail("VM overlapping commit",12);
        p[4096]=0x65;s->memory_decommit(s->user,p+4096,4096);
        if(!s->memory_commit(s->user,p+4096,4096)||p[4096]!=0||p[0]!=0x42)
            return fail("VM decommit/recommit",13);
    }
    const auto after=galaxy360::arena::stats();
    if(after.reserved!=before.reserved||after.committed!=before.committed||after.regions!=before.regions||
       after.failures!=before.failures)return fail("VM ownership baseline",14);
    auto* heap=static_cast<U8*>(s->heap_alloc(s->user,16));
    if(!heap)return fail("host heap alloc",15);
    heap[0]=0xa6;auto* grown=static_cast<U8*>(s->heap_realloc(s->user,heap,64));
    if(!grown){s->heap_free(s->user,heap);return fail("host heap realloc",16);}
    const bool preserved=grown[0]==0xa6;s->heap_free(s->user,grown);
    if(!preserved)return fail("host heap content",17);
    if(!s->clock_ns||!s->calendar_ns||!s->save_request)return fail("real clock/save callbacks",18);
    const auto clock0=s->clock_ns(s->user);std::this_thread::sleep_for(std::chrono::milliseconds(5));
    const auto clock1=s->clock_ns(s->user);const auto calendar=s->calendar_ns(s->user);
    const int64_t unix_local=calendar/1000000000ll+946684800ll;
    const int64_t unix_now=static_cast<int64_t>(std::time(nullptr));
    if(!clock0||clock1<=clock0||unix_local<unix_now-86400||unix_local>unix_now+86400)
        return fail("real monotonic and local calendar clocks",19);
    U32 length=0;
    auto expect_save=[&](const char* label,int expected,U32 op,const char* name,void* data,U32 size,U32* out_length=nullptr){
        const int actual=save_op(s,op,name,data,size,out_length);
#ifdef __XSDK__
        xsdk_log_write("GALAXY_NATIVE_HOST_SAVE %s status=%d expected=%d",label,actual,expected);
#else
        std::printf("GALAXY_NATIVE_HOST_SAVE %s status=%d expected=%d\n",label,actual,expected);
#endif
        return actual==expected;
    };
    if(!expect_save("initial-missing",NEBULA_SAVE_NO_FILE,NEBULA_SAVE_READ,save_name,read.data(),read.size(),&length))
        return fail("save initial missing",20);
    if(!expect_save("create",NEBULA_SAVE_DONE,NEBULA_SAVE_WRITE,save_name,read.data(),read.size()))
        return fail("save create",21);
    read.fill(0);
    if(!expect_save("too-small",NEBULA_SAVE_TOO_LARGE,NEBULA_SAVE_READ,save_name,read.data(),1,&length)||length!=payload_size)
        return fail("save size",22);
    if(!expect_save("read",NEBULA_SAVE_DONE,NEBULA_SAVE_READ,save_name,read.data(),read.size(),&length)||
       length!=payload_size||!all_payload(read.data()))return fail("save read data",23);
    read[0]=0x81;
    if(!expect_save("replace",NEBULA_SAVE_DONE,NEBULA_SAVE_WRITE,save_name,read.data(),read.size()))
        return fail("save replace",24);
    if(!expect_save("read-new",NEBULA_SAVE_DONE,NEBULA_SAVE_READ,save_name,read.data(),read.size(),&length)||
       length!=payload_size||read[0]!=0x81)return fail("save replaced data",25);
    if(!expect_save("read-backup",NEBULA_SAVE_DONE,NEBULA_SAVE_READ,"probe-save.bin.1",read.data(),read.size(),&length)||
       length!=payload_size||!all_payload(read.data()))return fail("save backup data",26);
    if(!expect_save("reject-path",NEBULA_SAVE_FAILED,NEBULA_SAVE_WRITE,"../outside.bin",read.data(),read.size()))
        return fail("save path reject",27);
    if(!expect_save("delete",NEBULA_SAVE_DONE,NEBULA_SAVE_DELETE,save_name,nullptr,0))
        return fail("save delete",28);
    if(!expect_save("after-delete",NEBULA_SAVE_NO_FILE,NEBULA_SAVE_READ,save_name,read.data(),read.size(),&length))
        return fail("save read after delete",29);
#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
    entry_before=galaxy360::arena::stats();
#endif
    return 0;
}

#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
extern "C" int GalaxyGameEntryCheckpoint(int status,const void* root,const void* permanent,
    const void* game,const void* r,const void* p,const void* g){
    if(status||entry_checkpoint_seen||!root||!permanent||!game||!r||!p||!g)
        return fail("actual game boot arena identity",30);
    entry_checkpoint_seen=true;
    auto bytes=[](const void* at,unsigned count,U8 expected){
        const auto* ptr=static_cast<const U8*>(at);
        return std::all_of(ptr,ptr+count,[&](U8 x){return x==expected;});
    };
    const auto now=galaxy360::arena::stats();
    if(now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+3*1024*1024||
       now.failures!=entry_before.failures||!bytes(r,64,0x31)||!bytes(p,96,0x52)||!bytes(g,128,0x73))
        return fail("actual game boot arena VM/content",31);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_ENTRY_ARENAS regions=%u reserved_delta=%llu committed_delta=%llu owner_valid=1",
        now.regions-entry_before.regions,static_cast<unsigned long long>(now.reserved-entry_before.reserved),
        static_cast<unsigned long long>(now.committed-entry_before.committed));
#else
    std::printf("GALAXY_GAME_ENTRY_ARENAS regions=%u reserved_delta=%llu committed_delta=%llu owner_valid=1\n",
        now.regions-entry_before.regions,static_cast<unsigned long long>(now.reserved-entry_before.reserved),
        static_cast<unsigned long long>(now.committed-entry_before.committed));
#endif
    return 0;
}
#if defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
extern "C" void GalaxyGameInitHostEvent(unsigned event,int result){
    // mods_start senza mod, poi lookup reale del file opzionale mancante.
    // Nessuna callback sostituita e nessuna pipeline finta.
    init_events_valid=init_events_valid&&event==init_event_count&&((event==0&&result==1)||(event==1&&result==0));
    ++init_event_count;
}
extern "C" int GalaxyGameInitCheckpoint(int status,const void* instance,const void* root,
    const void* permanent,const void* game){
    if(status||entry_checkpoint_seen||!instance||!root||!permanent||!game||
       !init_events_valid||init_event_count!=2)return fail("GameSystem actual prefix",34);
    entry_checkpoint_seen=true;
    const auto now=galaxy360::arena::stats();
    if(now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem singleton arena baseline",35);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_INIT_PREFIX singleton_root=1 mods_empty=1 pipeline_missing=1 regions=3 committed_delta=1048576");
#else
    std::puts("GALAXY_GAME_INIT_PREFIX singleton_root=1 mods_empty=1 pipeline_missing=1 regions=3 committed_delta=1048576");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_ARCHIVE_HOST_TEST)
extern "C" int GalaxyGameArchiveCheckpoint(int status,const void* instance,const void* root,
    const void* permanent,const void* holder,const void* archive,const void* payload){
    if(status||entry_checkpoint_seen||!instance||!root||!permanent||!holder||!archive||!payload||
       !init_events_valid||init_event_count!=2)return fail("GameSystem actual archive/holder",36);
    entry_checkpoint_seen=true;
    const auto now=galaxy360::arena::stats();
    const auto* data=static_cast<const U8*>(payload);
    for(unsigned i=0;i<32;++i)if(data[i]!=U8(i^0xa7))return fail("actual archive marker bytes",37);
    if(now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem archive arena baseline",38);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_ARCHIVE_HOLDER register=1 rename=1 archive=1 marker_bytes=32 regions=3 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_ARCHIVE_HOLDER register=1 rename=1 archive=1 marker_bytes=32 regions=3 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_FONT_HOST_TEST)
extern "C" int GalaxyGameFontCheckpoint(int status,const void* instance,const void* raw,const void* native,U32 size){
    if(status||entry_checkpoint_seen||!instance||!raw||!native||raw==native||
       !init_events_valid||init_event_count!=2||size!=sizeof(galaxy_nfnt_fixture)||
       std::memcmp(raw,galaxy_nfnt_fixture,size))return fail("actual NFNT holder/font bytes",39);
    entry_checkpoint_seen=true;
    const auto now=galaxy360::arena::stats();
    if(now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem font arena baseline",40);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SEQUENCE_HOST_TEST)
extern "C" int GalaxyGameSequenceCheckpoint(int status,const void* instance,const void* director,U32 ownedCount){
    const auto now=galaxy360::arena::stats();
    if(status||!entry_checkpoint_seen||sequence_checkpoint_seen||!instance||!director||ownedCount!=33||
       now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem actual sequence graph",41);
    sequence_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SCENE_HOST_TEST)
extern "C" int GalaxyGameSceneCheckpoint(int status,const void* instance,const void* controller,U32 ownedCount){
    const auto now=galaxy360::arena::stats();
    if(status||!entry_checkpoint_seen||!sequence_checkpoint_seen||scene_checkpoint_seen||!instance||!controller||ownedCount!=7||
       now.regions!=entry_before.regions+3||
       now.reserved!=entry_before.reserved+3*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem actual scene controller graph",43);
    scene_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
extern "C" int GalaxyGameMessageCheckpoint(int status,const void* instance,const void* rawMessage,const void* rawTable,U32 messageSize,U32 tableSize){
    using namespace galaxy::x360::cooked;
    const auto message=fixture::messages(Order::Little);const auto table=fixture::table(Order::Little);
    const auto now=galaxy360::arena::stats();
    if(status||!entry_checkpoint_seen||!sequence_checkpoint_seen||!scene_checkpoint_seen||message_checkpoint_seen||
       !instance||!rawMessage||!rawTable||messageSize!=message.size()||tableSize!=table.size()||
       std::memcmp(rawMessage,message.data(),message.size())||std::memcmp(rawTable,table.data(),table.size())||
       now.regions!=entry_before.regions+4||
       now.reserved!=entry_before.reserved+4*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem actual message resources",45);
    message_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_CONTROLS_HOST_TEST)
extern "C" int GalaxyGameControlsCheckpoint(int status,const void* instance,U32 ownedCount){
    const auto now=galaxy360::arena::stats();
    if(status||!entry_checkpoint_seen||!sequence_checkpoint_seen||!scene_checkpoint_seen||!message_checkpoint_seen||
       controls_checkpoint_seen||!instance||ownedCount!=34||
       now.regions!=entry_before.regions+4||
       now.reserved!=entry_before.reserved+4*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem actual controls and display",47);
    controls_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
extern "C" int GalaxyGameErrorWatcherCheckpoint(int status,const void* instance,const void* raw,U32 size){
    const auto now=galaxy360::arena::stats();
    if(status||!entry_checkpoint_seen||!sequence_checkpoint_seen||!scene_checkpoint_seen||!message_checkpoint_seen||!controls_checkpoint_seen||
       error_checkpoint_seen||!instance||!raw||size!=sizeof synthetic_nlyt||std::memcmp(raw,synthetic_nlyt,size)||
       now.regions!=entry_before.regions+4||now.reserved!=entry_before.reserved+4*galaxy360::arena::game_span_bytes||
       now.committed!=entry_before.committed+2*1024*1024||now.failures!=entry_before.failures)
        return fail("GameSystem original final init and ErrorWatcher",49);
    error_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152");
#else
    std::puts("GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
extern "C" int GalaxyGameSoundTableCheckpoint(int status,const void* instance,const void* raw,U32 size){
    const auto now=galaxy360::arena::stats();
    const auto expected=galaxy::x360::nsnd::fixture::make(galaxy::x360::nsnd::Order::Little);
    if(status||!entry_checkpoint_seen||!sequence_checkpoint_seen||!scene_checkpoint_seen||!message_checkpoint_seen||
       !controls_checkpoint_seen||!error_checkpoint_seen||sound_checkpoint_seen||!instance||!raw||size!=expected.size()||
       std::memcmp(raw,expected.data(),expected.size())||now.regions!=entry_before.regions+5||
       now.reserved!=entry_before.reserved+5*galaxy360::arena::game_span_bytes||now.committed<=entry_before.committed+2*1024*1024||
       now.failures!=entry_before.failures)return fail("GameSystem actual SoundArchive pre-clock metadata",51);
    sound_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1");
#else
    std::puts("GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST)
extern "C" int GalaxyGameAudioMetaCheckpoint(int status,const void* instance,const void* const* raw,const U32* sizes){
    namespace m=galaxy::x360::audio_meta;
    const auto now=galaxy360::arena::stats();
    const auto bct=m::fixture::table<m::Kind::Speaker>(m::Order::Little);
    const auto csw=m::fixture::waves(m::Order::Little);
    const auto bmt=m::fixture::table<m::Kind::Me>(m::Order::Little);
    const auto nmes=m::fixture::empty_me(m::Order::Little);
    const auto cit=m::fixture::empty_chord(m::Order::Little);
    const void* expected[]={bct.data(),csw.data(),bmt.data(),nmes.data(),cit.data()};
    const U32 expectedSizes[]={U32(bct.size()),U32(csw.size()),U32(bmt.size()),U32(nmes.size()),U32(cit.size())};
    bool valid=!status&&instance&&raw&&sizes&&sound_checkpoint_seen&&!meta_checkpoint_seen&&
        now.regions==entry_before.regions+4&&now.reserved==entry_before.reserved+4*galaxy360::arena::game_span_bytes&&
        now.committed>entry_before.committed+2*1024*1024&&now.failures==entry_before.failures;
    for(unsigned i=0;valid&&i<5;++i)valid=raw[i]&&sizes[i]==expectedSizes[i]&&!std::memcmp(raw[i],expected[i],sizes[i]);
    if(!valid)return fail("GameSystem actual speaker/ME/chord archive metadata",53);
    meta_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_AUDIO_META archives=3 bct=2 csw=2 silence=1 bmt=2 nmes_entries=0 cit_empty=1 native_copy=1 raw_unchanged=1 clock=0");
#else
    std::puts("GALAXY_GAME_AUDIO_META archives=3 bct=2 csw=2 silence=1 bmt=2 nmes_entries=0 cit_empty=1 native_copy=1 raw_unchanged=1 clock=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_NERVE_HOST_TEST)
extern "C" int GalaxyGameAudioNerveCheckpoint(int status,const void* instance){
    if(status||!instance||audio_nerve_checkpoint_seen||!sound_checkpoint_seen)
        return fail("Original GameSystem InitializeAudio and Boot request nerves",57);
    audio_nerve_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0");
#else
    std::puts("GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_BOOT_SCENE_HOST_TEST)
extern "C" int GalaxyGameBootSceneCheckpoint(int status,const void* instance,U32 phase,U32 count){
    const auto now=galaxy360::arena::stats();
    const auto expected=entry_before.regions+(phase?5:7);
    if(status||!instance||count!=5||phase>1||!audio_nerve_checkpoint_seen||
       now.regions!=expected||now.reserved!=entry_before.reserved+(phase?5:7)*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures||(!phase&&(boot_scene_loaded||boot_scene_released))||
       (phase&&(!boot_scene_loaded||boot_scene_released)))
        return fail("Original BootScene ready/scene arena release",59);
    if(!phase){boot_scene_loaded=true;return 0;}
    boot_scene_released=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0");
#else
    std::puts("GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_BOOT_START_HOST_TEST)
extern "C" int GalaxyGameBootStartCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||boot_start_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)
        return fail("Original Boot start and waiting tick (archive pending)",61);
    boot_start_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0");
#else
    std::puts("GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST)
extern "C" int GalaxyGameSystemFontsCheckpoint(int status,const void* instance,U32 count){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||count!=5||system_fonts_seen||!boot_start_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)
        return fail("Original SystemArchive font-only prefix",63);
    system_fonts_seen=true;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0");
#endif
#else
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0");
#endif
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST)
extern "C" int GalaxyGameSystemParticleCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_particle_seen||!system_fonts_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)
        return fail("Original ParticleResourceHolder prefix",65);
    system_particle_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST)
extern "C" int GalaxyGameSystemMessageCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_message_seen||!system_particle_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)
        return fail("Original Game/Layout message initialization",67);
    system_message_seen=true;
#ifdef __XSDK__
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    xsdk_log_write("GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0");
#else
    xsdk_log_write("GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0");
#endif
#else
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    std::puts("GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0");
#endif
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST)
extern "C" int GalaxyGameSystemPointerCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_pointer_seen||!system_message_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)return fail("Original StarPointerDirector layout graph",69);
    system_pointer_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_HOME_HOST_TEST)
extern "C" int GalaxyGameSystemHomeCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_home_seen||!system_pointer_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)return fail("Original HomeButton pre-title initialization",71);
    system_home_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST)
extern "C" int GalaxyGameSystemBatteryCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_battery_seen||!system_home_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)return fail("Original ErrorWatcher resource initialization",73);
    system_battery_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST)
extern "C" int GalaxyGameSystemWipeCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_wipe_seen||!system_battery_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)return fail("Original SystemWipeHolder constructor and selection",75);
    system_wipe_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST)
extern "C" int GalaxyGameSystemIconsCheckpoint(int status,const void* instance,U32 sheets,U32 glyphs,U32 keys){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_icons_seen||!system_wipe_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures||sheets!=22||glyphs!=352||keys!=126)return fail("Original Icon font expansion",77);
    system_icons_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST)
extern "C" int GalaxyGameSystemSysInfoCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_sysinfo_seen||!system_icons_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||
       now.failures!=entry_before.failures)return fail("Original cutscene SysInfoWindow constructor",79);
    system_sysinfo_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST)
extern "C" int GalaxyGameSystemSettingsCheckpoint(int status,const void* instance,U32 panes,U32 rows,U32 tabs,U32 rowChips,U32 buttons){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_settings_seen||!system_sysinfo_seen||!boot_scene_loaded||boot_scene_released||panes!=2126||rows!=96||tabs!=8||rowChips!=48||buttons!=6||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||now.failures!=entry_before.failures)
        return fail("Original hidden SettingsScreen full build",81);
    system_settings_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST_TEST)
extern "C" int GalaxyGameSystemPrepareCheckpoint(int status,const void* instance,U32 panes){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_prepare_seen||!system_settings_seen||!boot_scene_loaded||boot_scene_released||panes!=21||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||now.failures!=entry_before.failures)
        return fail("Original hidden preparation screen",83);
    system_prepare_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST)
extern "C" int GalaxyGameSystemScenarioCheckpoint(int status,const void* instance){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_scenario_seen||!system_prepare_seen||!boot_scene_loaded||boot_scene_released||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||now.failures!=entry_before.failures)
        return fail("Original ScenarioDataParser and sorted native tables",85);
    system_scenario_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_SCENARIO init=1 galaxies=3 scenario_records=9 zones=6 raw_exact=7 native_exact=7 sorted=1 lookup=1 selection_deferred=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_SCENARIO init=1 galaxies=3 scenario_records=9 zones=6 raw_exact=7 native_exact=7 sorted=1 lookup=1 selection_deferred=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_HOST_TEST)
extern "C" int GalaxyGameSystemSelectPrefixCheckpoint(int status,const void* instance,U32 count){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||system_select_seen||!system_scenario_seen||!boot_scene_loaded||boot_scene_released||count!=32||
       now.regions!=entry_before.regions+7||now.reserved!=entry_before.reserved+7*galaxy360::arena::game_span_bytes||now.failures!=entry_before.failures)
        return fail("Original ScenarioSelect draw buffers particle pool camera",87);
    system_select_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_SYSTEM_SELECT_PREFIX init=1 buffers=2 emitters_free=32 groups=9 resource_mgr=1 camera=1 adapters=0 no_layout=1 teardown=1 archive_complete=0");
#else
    std::puts("GALAXY_GAME_SYSTEM_SELECT_PREFIX init=1 buffers=2 emitters_free=32 groups=9 resource_mgr=1 camera=1 adapters=0 no_layout=1 teardown=1 archive_complete=0");
#endif
    return 0;
}
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
extern "C" int GalaxyGameAudioInitCheckpoint(int status,const void* instance,U32 ticks){
    const auto now=galaxy360::arena::stats();
    if(status||!instance||ticks<70||audio_init_checkpoint_seen||!entry_checkpoint_seen||!sequence_checkpoint_seen||
       !scene_checkpoint_seen||!message_checkpoint_seen||!controls_checkpoint_seen||!error_checkpoint_seen||!sound_checkpoint_seen||
       now.regions!=entry_before.regions+5||now.reserved!=entry_before.reserved+5*galaxy360::arena::game_span_bytes||
       now.committed<=entry_before.committed+2*1024*1024||now.failures!=entry_before.failures)
        return fail("GameSystem actual AudSystem create/reset and joined clock",55);
    audio_init_checkpoint_seen=true;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1");
#else
    std::puts("GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1");
#endif
    return 0;
}
#endif
extern "C" void GalaxyFinishGameEntryHost(int status,int host_clean) __attribute__((noreturn));
extern "C" void GalaxyFinishGameEntryHost(int status,int host_clean){
    const auto after=galaxy360::arena::stats();
    const bool clean=clean_fixture();
#if defined(GALAXY_NATIVE_GAME_SEQUENCE_HOST_TEST)
    if(!sequence_checkpoint_seen)status=42;
#endif
#if defined(GALAXY_NATIVE_GAME_SCENE_HOST_TEST)
    if(!scene_checkpoint_seen)status=44;
#endif
#if defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
    if(!message_checkpoint_seen)status=46;
#endif
#if defined(GALAXY_NATIVE_GAME_CONTROLS_HOST_TEST)
    if(!controls_checkpoint_seen)status=48;
#endif
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
    if(!error_checkpoint_seen)status=50;
#endif
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
    if(!sound_checkpoint_seen)status=52;
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST)
    if(!meta_checkpoint_seen)status=54;
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
    if(!audio_init_checkpoint_seen)status=56;
#ifdef GALAXY_NATIVE_GAME_AUDIO_NERVE_HOST_TEST
    if(!audio_nerve_checkpoint_seen)status=58;
#ifdef GALAXY_NATIVE_GAME_BOOT_SCENE_HOST_TEST
    if(!boot_scene_loaded||!boot_scene_released)status=60;
#ifdef GALAXY_NATIVE_GAME_BOOT_START_HOST_TEST
    if(!boot_start_seen)status=62;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST
    if(!system_fonts_seen)status=64;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
    if(!system_particle_seen)status=66;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST
    if(!system_message_seen)status=68;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST
    if(!system_pointer_seen)status=70;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_HOME_HOST_TEST
    if(!system_home_seen)status=72;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST
    if(!system_battery_seen)status=74;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST
    if(!system_wipe_seen)status=76;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST
    if(!system_icons_seen)status=78;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST
    if(!system_sysinfo_seen)status=80;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST
    if(!system_settings_seen)status=82;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST_TEST
    if(!system_prepare_seen)status=84;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST
    if(!system_scenario_seen)status=86;
#ifdef GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_HOST_TEST
    if(!system_select_seen)status=88;
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
    if(status||!host_clean||!entry_checkpoint_seen||!clean||
       after.regions!=entry_before.regions||after.reserved!=entry_before.reserved||
       after.committed!=entry_before.committed||after.failures!=entry_before.failures){
        fail("game entry reverse arena/host fixture cleanup",32);
        std::fflush(stdout);std::_Exit(32);
    }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX PASS: original selection scene buffers particle pool and camera no model/layout/title");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_HOST PASS: original selection scene buffers particle pool and camera no model/layout/title");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_SCENARIO PASS: original scenario parser sorted tables no scenario select or title");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_HOST PASS: original scenario parser sorted tables no scenario select or title");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_PREPARE PASS: original hidden preparation screen no progress tick or title");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST PASS: original hidden preparation screen no progress tick or title");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_SETTINGS PASS: original hidden SettingsScreen full build no menu tick or title");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_HOST PASS: original hidden SettingsScreen full build no menu tick or title");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS: original hidden cutscene SysInfoWindow no prompt or title");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_HOST PASS: original hidden cutscene SysInfoWindow no prompt or title");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS: original icon font table expansion, actual keyCode, no draw");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST PASS: original icon font table expansion, actual keyCode, no draw");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS: original wipe holder and selection, no visual wipe or capture");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_WIPE_HOST PASS: original wipe holder and selection, no visual wipe or capture");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS: original ErrorWatcher resource constructor, hidden battery panes, no warning update");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_BATTERY_HOST PASS: original ErrorWatcher resource constructor, hidden battery panes, no warning update");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_HOME_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_HOME PASS: original HomeButton init and pre-title deactive tick, no menu opening");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_HOME_HOST PASS: original HomeButton init and pre-title deactive tick, no menu opening");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS: original constructor graph, exact synthetic resource copies, reverse cleanup; no draw or input");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_POINTER_HOST PASS: original constructor graph, exact synthetic resource copies, reverse cleanup; no draw or input");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS: actual separate Game/Layout message archive, partial SystemArchive");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_MESSAGE_HOST PASS: actual separate Game/Layout message archive, partial SystemArchive");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS: original particle holder with empty cooked data and two native tables, partial archive");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST PASS: original particle holder with empty cooked data and two native tables, partial archive");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS: actual first Archive initialization instruction only, no completed archive");
#else
    std::puts("GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST PASS: actual first Archive initialization instruction only, no completed archive");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_BOOT_START_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_BOOT_START PASS: original scene start and waiting tick, archive requested not loaded");
#else
    std::puts("GALAXY_NATIVE_GAME_BOOT_START_HOST PASS: original scene start and waiting tick, archive requested not loaded");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_BOOT_SCENE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_BOOT_SCENE PASS: original scene ready, ownership and teardown, no system archive or title");
#else
    std::puts("GALAXY_NATIVE_GAME_BOOT_SCENE_HOST PASS: original scene ready, ownership and teardown, no system archive or title");
#endif
#elif defined(GALAXY_NATIVE_GAME_AUDIO_NERVE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_AUDIO_NERVE PASS: original Audio and Boot request nerves, actual joined clock, no scene loaded");
#else
    std::puts("GALAXY_NATIVE_GAME_AUDIO_NERVE_HOST PASS: original Audio and Boot request nerves, actual joined clock, no scene loaded");
#endif
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_AUDIO_INIT PASS: original AudSystem graph, real diagnostic clock, original reset and joined thread, no notes, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_AUDIO_INIT_HOST PASS: original AudSystem graph, real diagnostic clock, original reset and joined thread, no notes, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_AUDIO_META_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_AUDIO_META PASS: original AudioWrapper archive mounts, actual SpkData/Me metadata, silent waves and empty program, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_AUDIO_META_HOST PASS: original AudioWrapper archive mounts, actual SpkData/Me metadata, silent waves and empty program, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_SOUND_TABLE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SOUND_TABLE PASS: original pre-clock SoundSystem and SoundArchive metadata, bounded native tables, real lookups, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_SOUND_TABLE_HOST PASS: original pre-clock SoundSystem and SoundArchive metadata, bounded native tables, real lookups, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_ERROR_WATCHER PASS: complete original GameSystem init, actual sized LayoutManager, ErrorWatcher, restart and deferred HomeButton, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_ERROR_WATCHER_HOST PASS: complete original GameSystem init, actual sized LayoutManager, ErrorWatcher, restart and deferred HomeButton, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_CONTROLS_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_CONTROLS PASS: actual complete object-holder init, neutral headless pad state, capture metadata and timing, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_CONTROLS_HOST PASS: actual complete object-holder init, neutral headless pad state, capture metadata and timing, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_MESSAGE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_MESSAGE PASS: actual GameSystem object holder audio wrapper, resources and message init, bounded native tables, real tag/flow readers, reverse cleanup");
#else
    std::puts("GALAXY_NATIVE_GAME_MESSAGE_HOST PASS: actual GameSystem object holder audio wrapper, resources and message init, bounded native tables, real tag/flow readers, reverse cleanup");
#endif
#elif defined(GALAXY_NATIVE_GAME_SCENE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SCENE PASS: original Frame defaults, scene controller graph, first nerve, request guard, reverse cleanup; before messages");
#else
    std::puts("GALAXY_NATIVE_GAME_SCENE_HOST PASS: original Frame defaults, scene controller graph, first nerve, request guard, reverse cleanup; before messages");
#endif
#elif defined(GALAXY_NATIVE_GAME_SEQUENCE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_SEQUENCE PASS: original spine/sequence constructors, 33 owned allocations, real save/story nerve steps, temporary state, reverse cleanup; before frame/scene/audio");
#else
    std::puts("GALAXY_NATIVE_GAME_SEQUENCE_HOST PASS: original spine/sequence constructors, 33 owned allocations, real save/story nerve steps, temporary state, reverse cleanup; before frame/scene/audio");
#endif
#elif defined(GALAXY_NATIVE_GAME_FONT_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_NFNT_HOLDER PASS: actual embedded font holder, bounded native NFNT and texture metadata, independent copies, reverse cleanup; no glyph rendering");
#else
    std::puts("GALAXY_NATIVE_GAME_NFNT_HOLDER_HOST PASS: actual embedded font holder, bounded native NFNT and texture metadata, independent copies, reverse cleanup; no glyph rendering");
#endif
#elif defined(GALAXY_NATIVE_GAME_ARCHIVE_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_ARCHIVE_HOLDER PASS: actual GameSystemObjHolder constructor, registry, archive and bytes, reverse cleanup; before font");
#else
    std::puts("GALAXY_NATIVE_GAME_ARCHIVE_HOLDER_HOST PASS: actual GameSystemObjHolder constructor, registry, archive and bytes, reverse cleanup; before font");
#endif
#elif defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_GAME_INIT_PREFIX PASS: actual GameSystem::init, mods_start, optional pipeline missing, singleton destructor, arenas/host cleanup; before mandatory archive");
#else
    std::puts("GALAXY_NATIVE_GAME_INIT_PREFIX_HOST PASS: actual GameSystem::init, mods_start, optional pipeline missing, singleton destructor, arenas/host cleanup; before mandatory archive");
#endif
#elif defined(__XSDK__)
    xsdk_log_write("GALAXY_NATIVE_GAME_ENTRY PASS: actual nebula_game_run/game_main, root/permanent/game arenas, owned allocation, reverse release, host cleanup; no GameSystem::init/title");
#else
    std::puts("GALAXY_NATIVE_GAME_ENTRY_HOST PASS: actual nebula_game_run/game_main, root/permanent/game arenas, owned allocation, reverse release, host cleanup; no GameSystem::init/title");
#endif
    std::fflush(stdout);std::_Exit(0);
}
#endif

int main(){
    std::error_code e;
    if(nebula_host()!=nullptr||!fs::create_directory(root,e)||e)return fail("isolated fixture root already exists or unavailable",1);
    if(!make_pack()){clean_fixture();return fail("synthetic NBSTORE write",1);}
    char app[]="galaxy_native_host_positive",flag1[]="--pak",flag2[]="--saves";
    char pak_arg[sizeof(pak)],saves_arg[sizeof(saves)];
    std::memcpy(pak_arg,pak,sizeof(pak));std::memcpy(saves_arg,saves,sizeof(saves));
    char* argv[]={app,flag1,pak_arg,flag2,saves_arg,nullptr};
    const int rc=galaxy_native_host_main(5,argv);
    const bool clean=clean_fixture();
    if(rc||!nebula_host()||!clean)return fail("actual host positive return or owned fixture cleanup",rc?rc:23);
#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
    return fail("actual game entry returned without preasset checkpoint",33);
#endif
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_HOST_POSITIVE PASS: real open_pak/static attach, asset IO/maps, VM/heap, clock, async save, clean teardown; no game main");
#else
    std::puts("GALAXY_NATIVE_HOST_POSITIVE_HOST PASS: real open_pak/static attach, asset IO/maps, VM/heap, clock, async save, clean teardown; no game main");
#endif
    return 0;
}
