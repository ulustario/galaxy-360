#!/usr/bin/env python3
"""Compile the complete pinned game archive once, then independent data-free XEX gates."""
import argparse
import pathlib
import re
import subprocess
import sys
import json
import os
import shutil
import hashlib
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[3]
PIN = "4f40d958b58e6d96e5063c68abd56e605c601869"
PREFIXES = ("native/petari/src/Game/", "native/petari/include/",
            "native/include/", "native/math/include/")
EXTRAS = {"native/math/src/nebula_libc.c", "native/math/src/nebula_libm.c", "native/math/src/nebula_math.c",
          "runtime/src/render/materials/nebula_limits.hlsli"}

def run(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, **kw)

def output(*args):
    return run(*args, capture_output=True, text=True).stdout

HOST_PREFIXES=("runtime/include/","tools/test_driver/")
HOST_EXTRAS={"native/host/host_main.cpp","runtime/src/crash_text_table.inc",
             "runtime/src/texture_object_kinds.inc"} | {
    f"runtime/src/{name}.cpp" for name in ("mod_plugins","luma","mods","texture_categories",
      "dolphin_pack","mod_xml","atomic_file","save_files","crash_report","discord_presence",
      "mii_import","mii_formats","pointer_control")}

def select(metadata, native_host=False):
    prefixes=PREFIXES+(HOST_PREFIXES if native_host else ())
    extras=EXTRAS | (HOST_EXTRAS if native_host else set())
    selected = set()
    for line in metadata.splitlines():
        details, name = line.split("\t", 1)
        mode, kind, _ = details.split()
        if name.startswith(prefixes) or name in extras:
            if (kind != "blob" or mode not in {"100644", "100755"}
                or pathlib.PurePosixPath(name).suffix not in {".c", ".cpp", ".h", ".hpp", ".inc", ".hlsli"}
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                or ".." in pathlib.PurePosixPath(name).parts):
                raise ValueError(f"Unexpected non-source entry: {name}")
            selected.add(name)
    if len(selected) != (3442 if native_host else 3254) or not extras <= selected:
        raise ValueError(f"Pinned Game1596 sparse tree inventory changed: {len(selected)}")
    if sum(p.startswith(PREFIXES[0]) and p.endswith((".c",".cpp")) for p in selected) != 1596:
        raise ValueError("Pinned Game source count changed")
    return selected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--xsdk", type=pathlib.Path, required=True)
    parser.add_argument("--toolchain", type=pathlib.Path, required=True)
    parser.add_argument("--v4x", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--native-host", action="store_true", help="Also try actual common native host missing-data gate")
    parser.add_argument("--native-host-positive", action="store_true", help="Also try genuine host attach and services with synthetic NBSTORE")
    parser.add_argument("--native-game-entry", action="store_true", help="Actual original game_main preasset arena checkpoint")
    parser.add_argument("--native-game-init", action="store_true", help="Actual GameSystem init prefix before mandatory archive")
    parser.add_argument("--native-game-archive", action="store_true", help="Actual mandatory archive mount and object holder before font")
    parser.add_argument("--native-game-font", action="store_true", help="Actual embedded NFNT holder with invented font fixture")
    parser.add_argument("--native-game-sequence", action="store_true", help="Actual GameSystem nerve and sequence constructors after font")
    parser.add_argument("--native-game-scene", action="store_true", help="Actual Frame defaults and GameSystemSceneController constructor")
    parser.add_argument("--native-game-message", action="store_true", help="Actual object-holder message initialization with bounded cooked data")
    parser.add_argument("--native-game-controls", action="store_true", help="Actual complete object-holder control/display initialization")
    parser.add_argument("--native-layout-plain", action="store_true", help="Actual sized NLYT plain-pane/group layout with independent endian oracle")
    parser.add_argument("--native-tpl-plain", action="store_true", help="Actual TexMap and RenderTexture on bounded cooked TPL records")
    parser.add_argument("--native-game-sound-table", action="store_true", help="Actual pre-clock original SoundArchive table-only NSND")
    parser.add_argument("--boot-frame-xenia-viz-diagnostic", action="store_true", help="Pinned Xenia CPU visibility register unsupported; exact poisoned replay still required")
    parser.add_argument("--native-boot-frame-gpu",action="store_true",help="Actual started BootScene frame and native Vulkan visibility/readback")
    parser.add_argument("--native-game-boot-start",action="store_true",help="original Boot start and waiting tick")
    parser.add_argument("--native-game-system-fonts",action="store_true",help="original first Archive font instruction")
    parser.add_argument("--native-game-system-particle",action="store_true",help="original ParticleResourceHolder prefix")
    parser.add_argument("--native-game-system-message",action="store_true",help="original separate game message archive prefix")
    parser.add_argument("--native-game-system-pointer",action="store_true",help="original StarPointer constructor graph")
    parser.add_argument("--native-game-system-home",action="store_true",help="original HomeButton pre-title init")
    parser.add_argument("--native-game-system-battery",action="store_true",help="original ErrorWatcher resource constructor")
    parser.add_argument("--native-game-system-wipe",action="store_true",help="original SystemWipeHolder constructor and selection")
    parser.add_argument("--native-game-system-settings",action="store_true",help="original hidden SettingsScreen full build")
    parser.add_argument("--native-game-system-select-prefix",action="store_true",help="original ScenarioSelect buffers camera and empty emitter pool")
    parser.add_argument("--native-game-system-scenario",action="store_true",help="original ScenarioDataParser sorted native tables")
    parser.add_argument("--native-game-system-prepare",action="store_true",help="original hidden preparation screen")
    parser.add_argument("--native-prepare-frame",action="store_true",help="actual option-driven Prepare frame CPU capture")
    parser.add_argument("--native-game-system-sysinfo",action="store_true",help="original hidden cutscene SysInfoWindow constructor")
    parser.add_argument("--native-game-system-icons",action="store_true",help="original NebulaIcons expanded picture font")
    parser.add_argument("--native-game-boot-scene",action="store_true",help="Original BootScene ready owner graph and stock teardown")
    parser.add_argument("--native-game-audio-nerve",action="store_true",help="Original InitializeAudio and InitializeBootScene nerves without scene load")
    parser.add_argument("--native-game-audio-init",action="store_true",help="Original complete audio graph, silent clock/reset/join diagnostic")
    parser.add_argument("--native-game-audio-meta", action="store_true", help="Original speaker and ME/chord audio archive metadata without clock")
    parser.add_argument("--native-nbti-plain", action="store_true", help="Actual standalone ResourceHolder NBTI texture ownership")
    parser.add_argument("--pointer-profiles-pure", action="store_true", help="Independent bounded pointer layout animation endian profiles")
    parser.add_argument("--native-tpl-holder", action="store_true", help="Actual AssetStore LayoutHolder and Material bounded texture ownership")
    parser.add_argument("--native-text-window-draw", action="store_true", help="Actual stock TextBox and Window native geometry capture; CPU only")
    parser.add_argument("--native-ui-gpu", action="store_true", help="Actual TextBox/Window source-frame GPU readback with separate bundles")
    parser.add_argument("--native-nlan-plain", action="store_true", help="Actual cooker-generated bounded pane NLAN animation")
    parser.add_argument("--native-nlyt-picture", action="store_true", help="Actual cooker-generated bounded Picture layout and material metadata")
    parser.add_argument("--nlyt-draw-pack", type=pathlib.Path, help="Actual cooker Picture draw with verified native singleton shader bundle")
    parser.add_argument("--native-game-error-watcher", action="store_true", help="Actual complete GameSystem init with strict ErrorWatcher sized layout")
    parser.add_argument("--material-pack", type=pathlib.Path, help="Try real Frame GPU gate with verified native pack")
    parser.add_argument("--glyph-pack", type=pathlib.Path, help="Try actual CharWriter glyph GPU gate with verified native pack")
    parser.add_argument("--picture-pack", type=pathlib.Path, help="Try original J2D sampled capture GPU with verified native pack")
    parser.add_argument("--compiler-launcher", default="", help="Optional verified local C/C++ cache launcher; empty means direct compiler")
    a = parser.parse_args()
    if a.native_nbti_plain and not a.native_tpl_holder:
        parser.error("--native-nbti-plain requires --native-tpl-holder")
    if a.pointer_profiles_pure and (not a.native_nbti_plain or not a.native_nlan_plain):
        parser.error("--pointer-profiles-pure requires --native-nbti-plain and --native-nlan-plain")
    if a.native_ui_gpu and not (a.native_text_window_draw and a.glyph_pack and a.nlyt_draw_pack):
        parser.error("--native-ui-gpu requires original TextWindow gate and both verified shader packs")
    if a.native_text_window_draw and (not a.native_nlan_plain or not a.native_game_system_fonts):
        parser.error("--native-text-window-draw requires --native-nlan-plain and --native-game-system-fonts")
    if a.native_nlan_plain and not a.native_nlyt_picture:
        parser.error("--native-nlan-plain requires --native-nlyt-picture")
    if a.nlyt_draw_pack and not a.native_nlyt_picture:
        parser.error("--nlyt-draw-pack requires --native-nlyt-picture")
    if a.native_nlyt_picture and (not a.native_layout_plain or not a.native_tpl_holder):
        parser.error("--native-nlyt-picture requires --native-layout-plain and --native-tpl-holder")
    if a.native_tpl_holder and (not a.native_host or not a.native_tpl_plain):
        parser.error("--native-tpl-holder requires --native-host and --native-tpl-plain")
    if a.native_host_positive and not a.native_host:
        parser.error("--native-host-positive requires --native-host")
    if a.native_game_entry and not a.native_host_positive:
        parser.error("--native-game-entry requires --native-host-positive")
    if a.native_game_init and not a.native_game_entry:
        parser.error("--native-game-init requires --native-game-entry")
    if a.native_game_archive and not a.native_game_init:
        parser.error("--native-game-archive requires --native-game-init")
    if a.native_game_font and not a.native_game_archive:
        parser.error("--native-game-font requires --native-game-archive")
    if a.native_game_sequence and not a.native_game_font:
        parser.error("--native-game-sequence requires --native-game-font")
    if a.native_game_scene and not a.native_game_sequence:
        parser.error("--native-game-scene requires --native-game-sequence")
    if a.native_game_message and not a.native_game_scene:
        parser.error("--native-game-message requires --native-game-scene")
    if a.native_game_controls and not a.native_game_message:
        parser.error("--native-game-controls requires --native-game-message")
    if a.native_game_error_watcher and (not a.native_game_controls or not a.native_layout_plain):
        parser.error("--native-game-error-watcher requires --native-game-controls and --native-layout-plain")
    if a.native_game_sound_table and not a.native_game_error_watcher:
        parser.error("--native-game-sound-table requires --native-game-error-watcher")
    if a.boot_frame_xenia_viz_diagnostic and not a.native_boot_frame_gpu:
        parser.error("--boot-frame-xenia-viz-diagnostic requires --native-boot-frame-gpu")
    if a.native_boot_frame_gpu and (not a.native_game_boot_start or not a.material_pack):
        parser.error("--native-boot-frame-gpu requires --native-game-boot-start and --material-pack")
    if a.native_game_boot_start and not a.native_game_boot_scene:
        parser.error("--native-game-boot-start requires --native-game-boot-scene")
    if a.native_game_system_fonts and not a.native_game_boot_start:
        parser.error("--native-game-system-fonts requires --native-game-boot-start")
    if a.native_game_system_particle and not a.native_game_system_fonts:
        parser.error("--native-game-system-particle requires --native-game-system-fonts")
    if a.native_game_system_message and not a.native_game_system_particle:
        parser.error("--native-game-system-message requires --native-game-system-particle")
    if a.native_game_system_settings and not a.native_game_system_sysinfo:
        parser.error("--native-game-system-settings requires --native-game-system-sysinfo")
    if a.native_game_system_select_prefix and not a.native_game_system_scenario:
        parser.error("--native-game-system-select-prefix requires --native-game-system-scenario")
    if a.native_game_system_scenario and not a.native_game_system_prepare:
        parser.error("--native-game-system-scenario requires --native-game-system-prepare")
    if a.native_game_system_prepare and not a.native_game_system_settings:
        parser.error("--native-game-system-prepare requires --native-game-system-settings")
    if a.native_prepare_frame and not a.native_game_system_prepare:
        parser.error("--native-prepare-frame requires --native-game-system-prepare")
    if a.native_game_system_sysinfo and not (a.native_game_system_icons and a.native_text_window_draw):
        parser.error("--native-game-system-sysinfo requires --native-game-system-icons and --native-text-window-draw")
    if a.native_game_system_icons and not a.native_game_system_wipe:
        parser.error("--native-game-system-icons requires --native-game-system-wipe")
    if a.native_game_system_wipe and not a.native_game_system_battery:
        parser.error("--native-game-system-wipe requires --native-game-system-battery")
    if a.native_game_system_battery and not a.native_game_system_home:
        parser.error("--native-game-system-battery requires --native-game-system-home")
    if a.native_game_system_home and not a.native_game_system_pointer:
        parser.error("--native-game-system-home requires --native-game-system-pointer")
    if a.native_game_system_pointer and not(a.native_game_system_message and a.pointer_profiles_pure):
        parser.error("--native-game-system-pointer requires game messages and independently validated pointer profiles")
    if a.native_game_boot_scene and not a.native_game_audio_nerve:
        parser.error("--native-game-boot-scene requires --native-game-audio-nerve")
    if a.native_game_audio_nerve and not a.native_game_audio_init:
        parser.error("--native-game-audio-nerve requires --native-game-audio-init")
    if a.native_game_audio_init and not a.native_game_audio_meta:
        parser.error("--native-game-audio-init requires --native-game-audio-meta")
    if a.native_game_audio_meta and not a.native_game_sound_table:
        parser.error("--native-game-audio-meta requires --native-game-sound-table")
    if a.glyph_pack and not a.native_game_font:
        parser.error("--glyph-pack requires --native-game-font shared synthetic NFNT")
    if a.compiler_launcher:
        launcher=pathlib.Path(a.compiler_launcher)
        if not launcher.is_absolute() or not launcher.is_file() or not os.access(launcher,os.X_OK):
            raise ValueError('Compiler launcher not a verified executable path')
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    source = work / "source"
    build = work / "build"
    run("git", "clone", "--filter=blob:none", "--no-checkout", "--depth=1",
        "https://github.com/keepvaibin/nebula.git", source)
    run("git", "-C", source, "fetch", "--depth=1", "--filter=blob:none", "origin", PIN)
    prefixes=PREFIXES+(HOST_PREFIXES if a.native_host else ())
    extras=EXTRAS | (HOST_EXTRAS if a.native_host else set())
    selected = select(output("git", "-C", source, "ls-tree", "-r", PIN,
        *[p.rstrip("/") for p in prefixes], *sorted(extras)),a.native_host)
    run("git", "-C", source, "config", "core.sparseCheckout", "true")
    run("git", "-C", source, "config", "core.sparseCheckoutCone", "false")
    (source / ".git/info/sparse-checkout").write_text("".join("/"+p+"\n" for p in sorted(selected)))
    run("git", "-C", source, "checkout", "--detach", PIN)
    if output("git", "-C", source, "rev-parse", "HEAD").strip() != PIN:
        raise ValueError("Unexpected source revision")
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*")
              if p.is_file() and ".git" not in p.relative_to(source).parts}
    if actual != selected or any((source / p).is_symlink() for p in selected):
        raise ValueError(f"Sparse code checkout differs: {actual ^ selected}")
    print(f"GALAXY_FULL_SPARSE PASS: {len(actual)} exact pinned code-only files", flush=True)
    # Host CRT test before private target stage; no host result is PPC evidence.
    run(sys.executable, ROOT/"scripts/test_game_crt_isolation.py", "--tree", source)
    run(sys.executable, ROOT/"scripts/stage_arena_memory_x360.py", "--tree", source, "--arena-only")
    tunable = source/"native/petari/include/Game/Util/Tunable.hpp"
    run(sys.executable, ROOT/"ports/xbox360/native_tunable/stage_tunable.py", tunable, tunable)
    run(sys.executable, ROOT/"scripts/stage_sound_command_x360.py", "--stage", source)
    run(sys.executable, ROOT/"scripts/stage_game_audio_gcc_x360.py", "--stage", source)
    run(sys.executable, ROOT/"scripts/stage_game_gcc_x360.py", "--tree", source)
    # Real target source normalization; no resource download and no desktop tree touched.
    run(sys.executable, ROOT/"scripts/stage_nfnt_x360.py", source)
    if a.native_game_font:
        build.mkdir(exist_ok=True)
        fixture=build/"synthetic-nfnt"/"MessageFont26.brfnt"
        run(sys.executable, ROOT/"ports/xbox360/nfnt/generate_nfnt_fixture.py","--out",fixture)
        raw=fixture.read_bytes()
        if len(raw)!=2208 or raw[:4]!=b"NFNT" or hashlib.sha256(raw).hexdigest()!="1aa00d332776fe88f3711c74353f30d6669703123419338d7121be7233baaafe":
            raise ValueError("Unexpected synthetic NFNT fixture shape")
        header="#pragma once\ninline constexpr unsigned char galaxy_nfnt_fixture[]={\n"+",".join(str(x) for x in raw)+"};\n"
        (build/"galaxy_nfnt_fixture.hpp").write_text(header)
        host_test=build/"nfnt-host-test"
        run("g++","-std=c++17","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            ROOT/"ports/xbox360/nfnt/test_nfnt.cpp","-o",host_test)
        run(host_test,fixture,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_entry:
        run(sys.executable, ROOT/"scripts/stage_game_entry_probe_x360.py", "--tree", source)
    if a.native_game_sequence:
        run(sys.executable, ROOT/"scripts/stage_game_sequence_probe_x360.py", "--tree", source)
    if a.native_game_scene:
        run(sys.executable, ROOT/"scripts/stage_game_scene_probe_x360.py", "--tree", source)
    if a.native_game_message:
        cooked=ROOT/"ports/xbox360/cooked_data"
        run(sys.executable, ROOT/"scripts/stage_message_data_x360.py", "--tree",source,"--reader",cooked/"cooked_data.hpp")
        run(sys.executable, ROOT/"scripts/stage_game_message_probe_x360.py", "--tree", source)
        host_test=build/"cooked-data-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Wpedantic","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            cooked/"test_cooked_data.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_controls:
        run(sys.executable, ROOT/"scripts/stage_game_controls_probe_x360.py", "--tree", source)
    if a.native_layout_plain:
        nlyt=ROOT/"ports/xbox360/nlyt"
        build.mkdir(exist_ok=True)
        run(sys.executable, ROOT/"scripts/stage_nlyt_plain_x360.py", "--tree",source,"--header",nlyt/"nlyt_plain.hpp")
        fixture=build/"synthetic.nlyt"
        run(sys.executable,nlyt/"generate_nlyt_fixture.py","--out",fixture,"--header",build/"synthetic_nlyt.hpp","--selftest")
        raw=fixture.read_bytes()
        if len(raw)!=632 or raw[:4]!=b"NLYT" or hashlib.sha256(raw).hexdigest()!="3808b8ff5c04f64b9dd39f8d98c8435da1d23b4537760255bd10e085f52e0bbf":
            raise ValueError("Unexpected synthetic NLYT fixture shape")
    if a.native_game_error_watcher:
        run(sys.executable, ROOT/"scripts/stage_layout_manager_plain_x360.py", "--tree",source)
        run(sys.executable, ROOT/"scripts/stage_game_error_watcher_probe_x360.py", "--tree",source)
    if a.native_game_sound_table:
        sound=ROOT/"ports/xbox360/sound_table"
        run(sys.executable, ROOT/"scripts/stage_sound_table_x360.py", "--tree",source,"--header",sound/"nsnd_table.hpp")
        run(sys.executable, ROOT/"scripts/stage_game_sound_table_probe_x360.py", "--tree",source)
    if a.native_tpl_holder:
        run(sys.executable, ROOT/"scripts/stage_layout_holder_tpl_x360.py", "--tree",source,
            "--header",ROOT/"ports/xbox360/tpl/tpl_plain.hpp")
    if a.native_game_audio_meta:
        meta=ROOT/"ports/xbox360/audio_meta"
        run(sys.executable, ROOT/"scripts/stage_audio_meta_x360.py","--tree",source,"--header",meta/"audio_meta.hpp",
            "--nsnd",ROOT/"ports/xbox360/sound_table/nsnd_table.hpp")
        run(sys.executable, ROOT/"scripts/stage_game_audio_meta_probe_x360.py","--tree",source)
    if a.native_game_audio_init:
        run(sys.executable, ROOT/"scripts/stage_audsystem_empty_me_x360.py","--tree",source)
        run(sys.executable, ROOT/"scripts/stage_game_audio_init_probe_x360.py","--tree",source)
    if a.native_game_audio_nerve:
        run(sys.executable, ROOT/"scripts/stage_game_audio_nerve_probe_x360.py","--tree",source)
    if a.native_game_boot_scene:
        run(sys.executable, ROOT/"scripts/stage_game_boot_scene_probe_x360.py","--tree",source)
    if a.native_game_boot_start:
        run(sys.executable, ROOT/"scripts/stage_game_boot_start_probe_x360.py","--tree",source)
    if a.native_game_system_fonts:
        run(sys.executable, ROOT/"scripts/stage_game_system_fonts_probe_x360.py","--tree",source)
    if a.native_game_system_particle:
        run(sys.executable, ROOT/"scripts/stage_game_system_particle_probe_x360.py","--tree",source,"--header",ROOT/"ports/xbox360/particle_data/particle_empty.hpp")
    if a.native_game_system_message:
        run(sys.executable, ROOT/"scripts/stage_game_system_message_probe_x360.py","--tree",source)
    if a.native_nlyt_picture:
        run(sys.executable, ROOT/"scripts/stage_nlyt_picture_x360.py", "--tree",source,
            "--header",ROOT/"ports/xbox360/nlyt_picture/nlyt_picture.hpp")
    if a.native_nlan_plain:
        run(sys.executable, ROOT/"scripts/stage_nlan_plain_x360.py", "--tree",source,
            "--header",ROOT/"ports/xbox360/nlan/nlan_plain.hpp")
    if a.native_text_window_draw:
        tw=ROOT/"ports/xbox360/nlyt_text_window"
        run(sys.executable,ROOT/"scripts/stage_nlyt_text_window_x360.py","--tree",source,"--header",tw/"nlyt_text_window.hpp")
        run(sys.executable,tw/"generate.py","--out-dir",build)
        run(sys.executable,tw/"oracle.py","--out-dir",build)
        run(sys.executable,ROOT/"ports/xbox360/tpl/generate_tpl.py","--out-dir",build)
        run(sys.executable,tw/"stage_ui_fixture.py","--input",ROOT/"ports/xbox360/game_archive/native_host_positive.cpp","--output",build/"native_host_text_window.cpp")
    if a.native_nbti_plain:
        nbti=ROOT/"ports/xbox360/nbti"
        run(sys.executable,ROOT/"scripts/stage_resource_holder_nbti_x360.py","--tree",source,"--header",nbti/"nbti_plain.hpp")
        run(sys.executable,nbti/"oracle.py","--fixture",nbti/"fixture.hex","--out-dir",build)
        run(sys.executable,nbti/"generate_store.py","--nbti",build/"synthetic.nbti","--out-dir",build)
    if a.pointer_profiles_pure:
        pointers=ROOT/"ports/xbox360/pointer_profiles"
        run(sys.executable,pointers/"oracle.py","--fixture-dir",pointers,"--blur",build/"synthetic.nbti","--out-dir",build)
    if a.native_game_system_pointer:
        run(sys.executable,ROOT/"scripts/stage_layout_manager_pointer_x360.py","--tree",source)
        run(sys.executable,ROOT/"scripts/stage_game_system_pointer_probe_x360.py","--tree",source,"--fixture-header",build/"pointer_fixture.hpp")
    if a.native_game_system_home:
        run(sys.executable,ROOT/"scripts/stage_game_system_home_probe_x360.py","--tree",source)
    if a.native_game_system_battery:
        profiles=ROOT/"ports/xbox360/system_profiles"
        run(sys.executable,profiles/"oracle.py","--fixture-dir",profiles,"--out-dir",build)
        run(sys.executable,ROOT/"scripts/stage_game_system_battery_probe_x360.py","--tree",source,"--fixture-header",build/"battery_fixture.hpp")
        host_test=build/"battery-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",ROOT/"ports/xbox360/nlyt",profiles/"test_battery.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_wipe:
        profiles=ROOT/"ports/xbox360/system_profiles"
        run(sys.executable,ROOT/"scripts/stage_game_system_wipe_probe_x360.py","--tree",source,"--fixture-header",build/"wipe_fixture.hpp")
        host_test=build/"wipe-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",ROOT/"ports/xbox360/nlyt",profiles/"test_wipe.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_icons:
        profiles=ROOT/"ports/xbox360/system_profiles"
        run(sys.executable,profiles/"generate_icons_nfnt.py","--out-dir",build)
        run(sys.executable,ROOT/"scripts/stage_game_system_icons_probe_x360.py","--tree",source,"--fixture-header",build/"icons_fixture.hpp")
        host_test=build/"icons-nfnt-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-Wno-misleading-indentation","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",ROOT/"ports/xbox360/nfnt",profiles/"test_icons_nfnt.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_sysinfo:
        deps=ROOT/"ports/xbox360/sysinfo_deps";win=ROOT/"ports/xbox360/sysinfo_window"
        run(sys.executable,deps/"oracle.py","--fixture-dir",deps,"--out-dir",build)
        run(sys.executable,win/"sysinfo_window_oracle.py","--fixture",win/"SysInfoWindow.hex","--tpl",build/"synthetic.tpl","--tpl-be",build/"synthetic.be.tpl","--out-dir",build)
        run(sys.executable,ROOT/"scripts/stage_game_system_sysinfo_icon_x360.py","--tree",source)
        run(sys.executable,ROOT/"scripts/stage_sysinfo_window_x360.py","--tree",source,"--header",win/"sysinfo_window_profile.hpp")
        run(sys.executable,ROOT/"scripts/stage_game_system_sysinfo_probe_x360.py","--tree",source,"--deps-header",build/"sysinfo_fixture.hpp","--window-header",build/"sysinfo_window_fixture.hpp")
        host_test=build/"sysinfo-deps-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",ROOT/"ports/xbox360/nlyt","-I",ROOT/"ports/xbox360/nlan","-I",ROOT/"ports/xbox360/cooked_data",deps/"test.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
        host_test=build/"sysinfo-mixed-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",source/"native/petari/include",win/"test_sysinfo.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_settings:
        kits=ROOT/"ports/xbox360/settings_kits"
        run(sys.executable,kits/"settings_kits_oracle.py","--fixture-dir",kits,"--out-dir",build)
        run(sys.executable,ROOT/"scripts/stage_settings_kits_x360.py","--tree",source,"--header",kits/"settings_kits_profile.hpp")
        run(sys.executable,ROOT/"scripts/stage_game_system_settings_screen_x360.py","--tree",source)
        run(sys.executable,ROOT/"scripts/stage_game_system_settings_probe_x360.py","--tree",source,"--fixture-header",build/"settings_kits_fixture.hpp")
        host_test=build/"settings-kits-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",source/"native/petari/include",kits/"test_settings_kits.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_prepare:
        run(sys.executable,ROOT/"scripts/stage_game_system_prepare_probe_x360.py","--tree",source)
    if a.native_game_system_scenario:
        scenario=ROOT/"ports/xbox360/scenario_tables"
        run(sys.executable,scenario/"oracle.py","--fixture-dir",scenario,"--out-dir",build)
        run(sys.executable,ROOT/"scripts/stage_game_system_scenario_probe_x360.py","--tree",source,"--fixture-header",build/"scenario_fixture.hpp")
        host_test=build/"scenario-tables-host-test"
        run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
            "-I",build,"-I",ROOT/"ports/xbox360/cooked_data",scenario/"test.cpp","-o",host_test)
        run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
    if a.native_game_system_select_prefix:
        run(sys.executable,ROOT/"scripts/stage_game_system_select_prefix_x360.py","--tree",source)
    if a.native_game_system_fonts:
        run(sys.executable,ROOT/"scripts/stage_game_system_font_retirement_x360.py","--tree",source)
    def configure(host=False,pack="",positive=False,game_entry=False,game_init=False,game_archive=False,game_font=False,glyph_pack="",game_sequence=False,game_scene=False,frame_pass=False,game_message=False,picture_pack="",game_controls=False,layout_plain=False,game_error=False,tpl_plain=False,tpl_holder=False,game_sound=False,nsnd_pure=False,nlyt_picture=False,game_audio_meta=False,audio_meta_pure=False,game_audio_init=False,nlyt_draw_pack="",game_audio_nerve=False,game_boot_scene=False,nlan_plain=False,game_boot_start=False,game_system_fonts=False,game_system_particle=False,particle_pure=False,boot_frame_gpu=False,game_system_message=False,game_system_pointer=False,nbti_plain=False,pointer_profiles_pure=False,game_system_home=False,game_system_battery=False,game_system_wipe=False,game_system_icons=False,text_window_draw=False,ui_gpu=False,game_system_sysinfo=False,game_system_settings=False,game_system_prepare=False,prepare_frame=False,game_system_scenario=False,game_system_select_prefix=False):
        run("cmake", "-S", ROOT/"ports/xbox360/game_archive", "-B", build, "-G", "Ninja",
        f"-DGALAXY_NEBULA_TREE={source}", "-DGALAXY_GAME_GROUP=all", "-DGALAXY_X360_BOOT_DIAGNOSTIC_ARENA=ON", f"-DV4X_ROOT={a.v4x.resolve()}",
        f"-DCMAKE_TOOLCHAIN_FILE={a.xsdk.resolve()/'cmake/xsdk.cmake'}",
        f"-DCMAKE_C_COMPILER_LAUNCHER={a.compiler_launcher}",
        f"-DCMAKE_CXX_COMPILER_LAUNCHER={a.compiler_launcher}",
        f"-DXSDK_TOOLCHAIN={a.toolchain.resolve()}", "-DCMAKE_BUILD_TYPE=Release",
        f"-DCMAKE_NM={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-nm",
        f"-DCMAKE_OBJCOPY={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-objcopy",
        f"-DGALAXY_NATIVE_HOST_GATE={'ON' if host else 'OFF'}",
        f"-DGALAXY_NATIVE_HOST_POSITIVE_GATE={'ON' if positive else 'OFF'}",
        f"-DGALAXY_GAME_ENTRY_ARCHIVE_TEST={'ON' if a.native_game_entry else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_ENTRY_GATE={'ON' if game_entry else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_INIT_GATE={'ON' if game_init else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_ARCHIVE_GATE={'ON' if game_archive else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_FONT_GATE={'ON' if game_font else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SEQUENCE_GATE={'ON' if game_sequence else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SCENE_GATE={'ON' if game_scene else 'OFF'}",
        f"-DGALAXY_GAME_MESSAGE_ARCHIVE_TEST={'ON' if a.native_game_message else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_MESSAGE_GATE={'ON' if game_message else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_CONTROLS_GATE={'ON' if game_controls else 'OFF'}",
        f"-DGALAXY_MATERIAL_PACK={pack}", f"-DGALAXY_GLYPH_PACK={glyph_pack}",
        f"-DGALAXY_GAME_FRAME_PASS_GATE={'ON' if frame_pass else 'OFF'}",
        f"-DGALAXY_PICTURE_PACK={picture_pack}",
        f"-DGALAXY_NLYT_DRAW_PACK={nlyt_draw_pack}",
        f"-DGALAXY_NATIVE_LAYOUT_PLAIN_GATE={'ON' if layout_plain else 'OFF'}",
        f"-DGALAXY_NATIVE_NLAN_PLAIN_GATE={'ON' if nlan_plain else 'OFF'}",
        f"-DGALAXY_NATIVE_TPL_PLAIN_GATE={'ON' if tpl_plain else 'OFF'}",
        f"-DGALAXY_NATIVE_NBTI_PLAIN_GATE={'ON' if nbti_plain else 'OFF'}",
        f"-DGALAXY_POINTER_PROFILES_PURE_GATE={'ON' if pointer_profiles_pure else 'OFF'}",
        f"-DGALAXY_NATIVE_TPL_HOLDER_GATE={'ON' if tpl_holder else 'OFF'}",
        f"-DGALAXY_NATIVE_NLYT_PICTURE_GATE={'ON' if nlyt_picture else 'OFF'}",
        f"-DGALAXY_GAME_ERROR_WATCHER_ARCHIVE_TEST={'ON' if a.native_game_error_watcher else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_ERROR_WATCHER_GATE={'ON' if game_error else 'OFF'}",
        f"-DGALAXY_GAME_SOUND_TABLE_ARCHIVE_TEST={'ON' if a.native_game_sound_table else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SOUND_TABLE_GATE={'ON' if game_sound else 'OFF'}",
        f"-DGALAXY_NSND_PURE_GATE={'ON' if nsnd_pure else 'OFF'}",
        f"-DGALAXY_GAME_AUDIO_META_ARCHIVE_TEST={'ON' if a.native_game_audio_meta else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_AUDIO_META_GATE={'ON' if game_audio_meta else 'OFF'}",
        f"-DGALAXY_GAME_AUDIO_INIT_ARCHIVE_TEST={'ON' if a.native_game_audio_init else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_BOOT_START_GATE={'ON' if game_boot_start else 'OFF'}",
        f"-DGALAXY_BOOT_FRAME_XENIA_VIZ_DIAGNOSTIC={'ON' if boot_frame_gpu and a.boot_frame_xenia_viz_diagnostic else 'OFF'}",
        f"-DGALAXY_NATIVE_TEXT_WINDOW_GATE={'ON' if text_window_draw else 'OFF'}",
        f"-DGALAXY_UI_TEXT_GPU_PACK={a.glyph_pack.resolve() if ui_gpu else ''}",
        f"-DGALAXY_UI_WINDOW_GPU_PACK={a.nlyt_draw_pack.resolve() if ui_gpu else ''}",
        f"-DGALAXY_BOOT_FRAME_GPU_GATE={'ON' if boot_frame_gpu else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_FONTS_GATE={'ON' if game_system_fonts else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_PARTICLE_GATE={'ON' if game_system_particle else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_MESSAGE_GATE={'ON' if game_system_message else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_POINTER_GATE={'ON' if game_system_pointer else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_HOME_GATE={'ON' if game_system_home else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_BATTERY_GATE={'ON' if game_system_battery else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_WIPE_GATE={'ON' if game_system_wipe else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_ICONS_GATE={'ON' if game_system_icons else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_SETTINGS_GATE={'ON' if game_system_settings else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_SETTINGS_ARCHIVE_TEST={'ON' if a.native_game_system_settings else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_GATE={'ON' if game_system_select_prefix else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_SELECT_PREFIX_ARCHIVE_TEST={'ON' if a.native_game_system_select_prefix else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_SCENARIO_GATE={'ON' if game_system_scenario else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_SCENARIO_ARCHIVE_TEST={'ON' if a.native_game_system_scenario else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_PREPARE_GATE={'ON' if game_system_prepare else 'OFF'}",
        f"-DGALAXY_NATIVE_PREPARE_FRAME_GATE={'ON' if prepare_frame else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_PREPARE_ARCHIVE_TEST={'ON' if a.native_game_system_prepare else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_SYSTEM_SYSINFO_GATE={'ON' if game_system_sysinfo else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_SYSINFO_ARCHIVE_TEST={'ON' if a.native_game_system_sysinfo else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_ICONS_ARCHIVE_TEST={'ON' if a.native_game_system_icons else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_WIPE_ARCHIVE_TEST={'ON' if a.native_game_system_wipe else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_BATTERY_ARCHIVE_TEST={'ON' if a.native_game_system_battery else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_POINTER_ARCHIVE_TEST={'ON' if a.native_game_system_pointer else 'OFF'}",
        f"-DGALAXY_GAME_SYSTEM_PARTICLE_ARCHIVE_TEST={'ON' if a.native_game_system_particle else 'OFF'}",
        f"-DGALAXY_PARTICLE_EMPTY_PURE_GATE={'ON' if particle_pure else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_BOOT_SCENE_GATE={'ON' if game_boot_scene else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_AUDIO_NERVE_GATE={'ON' if game_audio_nerve else 'OFF'}",
        f"-DGALAXY_NATIVE_GAME_AUDIO_INIT_GATE={'ON' if game_audio_init else 'OFF'}",
        f"-DGALAXY_AUDIO_META_PURE_GATE={'ON' if audio_meta_pure else 'OFF'}")
    configure()
    run("cmake", "--build", build, "--target", "galaxy_raw_game", "--parallel", "4", "--", "-k", "0")
    archive = build/"libgalaxy_raw_game.a"
    toolbin = a.toolchain.resolve()/"bin"
    members = output(toolbin/"powerpc-xsdk-elf-ar", "t", archive).splitlines()
    inventory = json.loads((build/"game_inventory.json").read_text())
    # CMake Generic xsdk emette .obj (non .o). Non normalizzare o
    # scartare i duplicati: Material.cpp.obj compare due volte nel pin.
    (build/"game_archive_members.txt").write_text("\n".join(members)+"\n")
    expected = Counter(pathlib.PurePosixPath(p).name+".obj" for p in inventory["selected"])
    expected.update(["nebula_libc.c.obj","native_math.c.obj","native_libm.c.obj","sincos_private.cpp.obj"])
    actual = Counter(members)
    if (inventory["pin"] != PIN or inventory["selected_group"] != "all"
        or inventory["selected_count"] != 1596 or len(inventory["selected"]) != 1596
        or len(members) != 1600 or actual != expected):
        raise ValueError(f"Archive members don't match pinned Game + four providers: "
                         f"count={len(members)} missing={dict(expected-actual)} extra={dict(actual-expected)}")
    arch = output(toolbin/"powerpc-xsdk-elf-objdump", "-f", archive)
    (build/"game_archive_abi.txt").write_text(arch)
    architectures = re.findall(r"^architecture:\s*([^,]+),", arch, re.M)
    if len(architectures) != 1600 or not all(p.startswith("powerpc") for p in architectures):
        raise ValueError(f"Non-PowerPC archive members: {architectures}")
    # Reuse the production isolation check: each raw member is relocatable
    # ELF32 big-endian EM_PPC, non-LTO; not just a plausible basename.
    sys.path.insert(0,str(ROOT/"scripts"))
    from isolate_game_allocator import elf_members
    if elf_members(archive) != 1600:
        raise ValueError("PPC32 big-endian ELF member count differs")
    print(f"GALAXY_FULL_GAME_PPC_COMPILE PASS: 1596 original Game + 4 provider members, PowerPC, {archive.stat().st_size} bytes", flush=True)
    # Cache only successful compilation objects after exact member/ELF audit.
    # A later executable link may fail independently; it still fails the job.
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("archive_verified=true\n")

    finished = []
    failed = []
    isolated = build/"galaxy_full_game_attach_test.game.isolated.a"
    def identity(file):
        # Size, content and timestamp: optional gates must reuse the raw
        # and isolated archive, not silently rebuild it.
        return (file.stat().st_size, file.stat().st_mtime_ns, hashlib.sha256(file.read_bytes()).hexdigest())
    raw_identity = identity(archive)
    isolated_identity = None
    def build_gate(gate, target, markers, script="ports/xbox360/test_guest_cpu.ps1"):
        nonlocal isolated_identity
        run("cmake", "--build", build, "--target", target, "--parallel", "4")
        if identity(archive) != raw_identity:
            raise ValueError(f"{gate}: raw archive unexpectedly rebuilt")
        stamp = identity(isolated)
        if isolated_identity is None:
            isolated_identity = stamp
        elif stamp != isolated_identity:
            raise ValueError(f"{gate}: isolated archive unexpectedly rebuilt")
        xex = build/(target+".xex")
        with xex.open("rb") as stream:
            if stream.read(4) != b"XEX2" or xex.stat().st_size <= 4:
                raise ValueError(f"{target}: missing XEX2")
        # Simboli e istruzioni reali dei due ingressi per confrontare il
        # controllo debole al link PPC; non copiare il binario ELF intero.
        if gate in ("native-game-entry","native-game-init-prefix","native-game-archive-holder","native-game-nfnt-holder","native-game-sequence","native-game-scene","native-game-message","native-game-controls","native-game-error-watcher","native-game-sound-table","native-game-audio-meta","native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(4)!=b"\x7fELF":
                raise ValueError(f"{target}: missing linked ELF for entry diagnostics")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            names=("nebula_game_main","nebula_game_run","GalaxyGame","GalaxyDestroyBootProbeArenas",
                   "_ZN10GameSystem4initEv","_ZN11NebulaArena6createEPS_","_ZN6Arenas6createEv","svc_mods_start","svc_asset_find")
            (build/(gate+"-symbols.txt")).write_text("\n".join(line for line in syms.splitlines() if any(name in line for name in names))+"\n")
            sections=output(toolbin/"powerpc-xsdk-elf-objdump","-h",elf)
            text_section=re.search(r"^\s*\d+\s+\.text\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)",sections,re.M)
            if not text_section:
                raise ValueError(f"{target}: missing .text for weak hook audit")
            text_size,text_base=(int(v,16) for v in text_section.groups())
            disassembly=[]
            for symbol in ("nebula_game_run","nebula_game_main","_ZN10GameSystem4initEv","GalaxyGameInitCheckpoint","GalaxyGameArchiveCheckpoint","GalaxyGameFontCheckpoint","GalaxyGameSequenceCheckpoint","GalaxyGameSceneCheckpoint","GalaxyGameMessageCheckpoint","GalaxyGameControlsCheckpoint","GalaxyGameErrorWatcherCheckpoint","GalaxyGameSoundTableCheckpoint","GalaxyGameAudioMetaCheckpoint","GalaxyGameAudioInitCheckpoint","GalaxyGameAudioNerveCheckpoint","GalaxyGameBootSceneCheckpoint","GalaxyGameBootStartCheckpoint","GalaxyGameSystemFontsCheckpoint","GalaxyGameSystemParticleCheckpoint","GalaxyGameSystemMessageCheckpoint","GalaxyGameSystemPointerCheckpoint"):
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                disassembly.append(body)
                if symbol in ("nebula_game_main","_ZN10GameSystem4initEv"):
                    if not re.search(r"\bbctrl\b",body):
                        raise ValueError(f"{target}: missing indirect hook calls in {symbol}")
                    for address,name in re.findall(r"\bb(?:l)?\s+([0-9a-fA-F]+)\s+<([^>]+)>",body):
                        if not text_base<=int(address,16)<text_base+text_size or name.startswith("GalaxyGame"):
                            raise ValueError(f"{target}: direct weak/out-of-text call {symbol} -> {address} {name}")
            if gate in ("native-game-message","native-game-controls","native-game-error-watcher","native-game-sound-table","native-game-audio-meta","native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN19GameSystemObjHolder4initEv","_ZN19GameSystemObjHolder19initMessageResourceEv",
                               "_ZN11MessageDataC1EPKc","_ZNK23MessageEditorMessageTag12getTagLengthEv",
                               "_ZN13MessageSystem22getSystemMessageDirectEP15TalkMessageInfoPKc"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        # GCC may display only C2 as the canonical alias of C1.
                        alias="_ZN11MessageDataC2EPKc"
                        if symbol=="_ZN11MessageDataC1EPKc":
                            body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={alias}",elf)
                        if symbol!="_ZN11MessageDataC1EPKc" or f"<{alias}>:" not in body:
                            raise ValueError(f"{target}: missing original message symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-controls","native-game-error-watcher","native-game-sound-table","native-game-audio-meta","native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN12PlayerInputs6updateEv","_ZN17PlayerInputReader4readEi",
                               "_ZN11GameTexture12createTargetEff","_ZN21CaptureScreenDirector20requestCaptureTimingEPKc",
                               "_ZN15ScreenPreserver8activateEv"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original controls symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-error-watcher","native-game-sound-table","native-game-audio-meta","native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol,alias in (("_ZN22GameSystemErrorWatcherC1Ev","_ZN22GameSystemErrorWatcherC2Ev"),
                                     ("_ZN18ErrorMessageWindow4initERK9TableIter",None),
                                     ("_ZN13LayoutManager7initArcEPKcS1_",None),
                                     ("_ZN2Ui6Layout15BuildPlainSizedEPKvjPNS_16ResourceAccessorE",None),
                                     ("_ZN22GameSystemErrorWatcher8movementEv",None),
                                     ("_ZN24GameSystemRestartProcessC1Ev","_ZN24GameSystemRestartProcessC2Ev"),
                                     ("_ZN16HomeButtonLayoutC1Ev","_ZN16HomeButtonLayoutC2Ev")):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        if not alias:
                            raise ValueError(f"{target}: missing original final init symbol {symbol}")
                        body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={alias}",elf)
                        if f"<{alias}>:" not in body:
                            raise ValueError(f"{target}: missing original final init constructor {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-sound-table","native-game-audio-meta","native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN11SoundSystem6createEP11NebulaArenaf","_ZN11SoundEngine6createEP11NebulaArena",
                               "_ZN12SoundArchive4loadEPKc","_ZNK10SoundTable7getDataE7SoundID",
                               "_ZNK14SoundNameTable7getNameE7SoundID","_ZNK21AudSoundNameConverter10getSoundIDEPKc"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original sound metadata symbol {symbol}")
                    disassembly.append(body)
            if gate == "native-game-audio-meta":
                for symbol in ("_ZN16AudSystemWrapper28receiveResourceForInitializeEv","_ZN7SpkData9loadTableEt",
                               "_ZN7SpkData8loadWaveEt","_ZN8SpkTable11setResourceEPv","_ZN7SpkWave11setResourceEPv",
                               "_ZN8AudMeMgr10setMeTableEPv","_ZN8AudMeMgr8setMeSeqEPKv","_ZN12AudChordInfo4initEP11AssetFolder"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original audio metadata symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-audio-init","native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN16AudSystemWrapper17createAudioSystemEv","_Z15AudNewAudSystemP11NebulaArenaP11AssetFolderS2_S2_S2_",
                               "_ZN9AudSystem13setMeResourceEP11AssetFoldertt","_ZN16AudSystemWrapper12prepareResetEv",
                               "_ZN16AudSystemWrapper12requestResetEb","_ZN16AudSystemWrapper11isResetDoneEv","_ZN11SoundEngine9resetStepEv",
                               "GalaxyHostStartAudioClockProbe","GalaxyHostWaitAudioClockProgress","GalaxyHostJoinAudioClockProbe"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original full audio init symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-audio-nerve","native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN10GameSystem18exeInitializeAudioEv","_ZN10GameSystem22exeInitializeBootSceneEv",
                               "_ZN10GameSystem21updateSceneControllerEv","_ZN19GameSystemObjHolder17createAudioSystemEv",
                               "_ZN20GameSequenceProgress18requestChangeSceneE9SceneKind",
                               "_ZN25GameSystemSceneController18requestChangeSceneEv","GalaxyGameAudioNerveCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original boot request symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-boot-scene","native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN25GameSystemSceneController26checkRequestAndChangeSceneEv",
                               "_ZN25GameSystemSceneController15initializeSceneEv","_ZN9BootScene4initEv",
                               "_ZN5Scene23initNameObjListExecutorEv","_ZN5Scene18initSceneObjHolderEv",
                               "_ZN25GameSystemSceneController12destroySceneEv","GalaxyGameBootSceneCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original BootScene ownership symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-boot-start","native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN20GameSequenceProgress10exeBootingEv","_ZN20GameSequenceProgress7exeBootEv",
                               "_ZN10GameSystem24startToLoadSystemArchiveEv","_ZN25GameSystemSceneController10startSceneEv",
                               "_ZN9BootScene28exeWaitReadDoneSystemArchiveEv","_ZN9BootScene6updateEv","GalaxyGameBootStartCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original Boot start symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-fonts","native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN10GameSystem28initAfterSystemArchiveLoadedEv",
                               "_ZN20GameSystemFontHolder18createFontFromFileEv","GalaxyGameSystemFontsCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        raise ValueError(f"{target}: missing original SystemArchive font symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-particle","native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol,alias in (("_ZN19GameSystemObjHolder28initAfterSystemArchiveLoadedEv",None),
                                     ("_ZN22ParticleResourceHolderC1EPKc","_ZN22ParticleResourceHolderC2EPKc"),
                                     ("_ZN17ParticleResourcesC1EPKvP11NebulaArena","_ZN17ParticleResourcesC2EPKvP11NebulaArena"),
                                     ("_ZN5Table6attachEPKv",None),("GalaxyGameSystemParticleCheckpoint",None)):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:
                        if not alias:raise ValueError(f"{target}: missing original particle prefix symbol {symbol}")
                        body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={alias}",elf)
                        if f"<{alias}>:" not in body:raise ValueError(f"{target}: missing original particle constructor {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-message","native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN13MessageHolder12initGameDataEv","GalaxyGameSystemMessageCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original game message symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-pointer","native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN19StarPointerDirector12createLayoutEv","_ZN17StarPointerLayout12initWithPortEi",
                               "_ZN17StarPointerNumber17startAnimPositionEj","_ZN13LayoutManager7initArcEPKcS1_",
                               "_ZN14ResourceHolder23createAndRegisterObjectERKN11AssetFolder4ItemE","GalaxyGameSystemPointerCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original pointer symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-home","native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN16HomeButtonLayout4initERK9TableIter","_ZN16HomeButtonLayout8movementEv",
                               "_ZN16HomeButtonLayout11exeDeactiveEv","GalaxyGameSystemHomeCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original HomeButton symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-battery","native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN22GameSystemErrorWatcher23initAfterResourceLoadedEv","_ZN13BatteryLayout4initERK9TableIter",
                               "_ZN2MR15createLytTexMapEPKcS1_","GalaxyGameSystemBatteryCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Battery resource symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-wipe","native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN2MR22createSystemWipeHolderEv","_ZN16SystemWipeHolder4initERK9TableIter",
                               "_ZN14WipeHolderBase10setCurrentEPKc","GalaxyGameSystemWipeCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original WipeHolder symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-icons","native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                for symbol in ("_ZN11NebulaIcons4initEv","_ZN11NebulaIcons7keyCodeEi",
                               "GalaxyDisposeIconsProbe","GalaxyGameSystemIconsCheckpoint"):
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Icon symbol {symbol}")
                    disassembly.append(body)
            if gate in ("native-game-system-sysinfo","native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                required=("_ZN10GameSystem28initAfterSystemArchiveLoadedEv","_ZN18NebulaCutsceneSkip4initEv","_ZN2MR19createSysInfoWindowEv",
                          "_ZN13SysInfoWindow4initERK9TableIter","_ZN11IconAButton4initERK9TableIter","_ZN2Ui6Layout17BuildSysInfoSizedEPKvjP12LayoutHolder",
                          "_ZN20NameObjExecuteHolder13registerActorEP7NameObjiiii","GalaxyCutsceneWindow","GalaxyClearCutsceneWindow","GalaxyGameSystemSysInfoCheckpoint")
                bodies={}
                for symbol in required:
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original SysInfo symbol {symbol}")
                    bodies[symbol]=body;disassembly.append(body)
                for caller,callee in ((required[0],required[1]),(required[1],required[2])):
                    if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+callee+r">",bodies[caller]):raise ValueError(f"{target}: missing actual source call {callee}")
            if gate in ("native-game-system-settings","native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                required=("_ZN10GameSystem28initAfterSystemArchiveLoadedEv","_ZN18NebulaSettingsMenu4initEv","_ZN20NebulaSettingsScreen4initERK9TableIter",
                          "_ZN13NebulaPaneKit4initEP12LayoutHolderPKcPN2Ui6LayoutE","GalaxySettingsScreenProbe","GalaxyClearSettingsScreen","GalaxyGameSystemSettingsCheckpoint")
                bodies={}
                for symbol in required:
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Settings symbol {symbol}")
                    bodies[symbol]=body;disassembly.append(body)
                if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+required[1]+r">",bodies[required[0]]):raise ValueError(f"{target}: missing original Settings init call")
                if gate in ("native-game-system-prepare","native-game-system-scenario","native-game-system-select-prefix"):
                    extra=("_ZN13NebulaPrepare4initEv","_ZN19NebulaPrepareScreen4initERK9TableIter","GalaxyPrepareScreenProbe","GalaxyClearPrepareScreen","GalaxyGameSystemPrepareCheckpoint")
                    for symbol in extra:
                        body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                        if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Prepare symbol {symbol}")
                        disassembly.append(body)
                    if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+extra[0]+r">",bodies[required[0]]):raise ValueError(f"{target}: missing original Prepare init call")
            if gate in ("native-game-system-scenario","native-game-system-select-prefix"):
                required=("_ZN10GameSystem28initAfterSystemArchiveLoadedEv","_ZN25GameSystemSceneController28initAfterSystemArchiveLoadedEv","_ZN16NebulaDataTables18getGalaxyInfoTableEv",
                          "_ZNK18ScenarioDataParser15getScenarioDataEPKc","_ZNK18ScenarioDataParser15getScenarioDataEi","_ZN5Table6attachEPKv","GalaxyScenarioGalaxyInfoProof","GalaxyDisposeScenarioGalaxyInfo","GalaxyGameSystemScenarioCheckpoint")
                bodies={}
                for symbol in required:
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Scenario symbol {symbol}")
                    bodies[symbol]=body;disassembly.append(body)
                for prefix in ("_ZN18ScenarioDataParserC","_ZN12ScenarioDataC"):
                    tail="EPKc" if "Parser" in prefix else "EPKcjS1_"
                    for n in ("1","2"):
                        symbol=prefix+n+tail;body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                        if f"<{symbol}>:" in body:break
                    else:raise ValueError(f"{target}: missing original Scenario constructor {prefix}")
                    disassembly.append(body)
                if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+required[1]+r">",bodies[required[0]]):raise ValueError(f"{target}: missing original SceneController init call")
            if gate == "native-game-system-select-prefix":
                required=("_ZN25GameSystemSceneController28initAfterSystemArchiveLoadedEv","_ZN19ScenarioSelectScene4initEv","_ZN12EffectSystem5entryEP22ParticleResourceHolderj",
                          "_ZN13CameraContext10setViewMtxERK5Pos3f","GalaxyGameSystemSelectPrefixCheckpoint")
                bodies={}
                for symbol in required:
                    body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                    if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original select prefix symbol {symbol}")
                    bodies[symbol]=body;disassembly.append(body)
                for caller,callee in ((required[0],required[1]),(required[1],required[2]),(required[1],required[3])):
                    if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+callee+r">",bodies[caller]):raise ValueError(f"{target}: missing actual original select prefix call {callee}")
                for prefix,tail in (("_ZN10ItemBufferC","Ev"),("_ZN14EmitterManagerC","EjP11NebulaArenahh")):
                    for n in ("1","2"):
                        symbol=prefix+n+tail;body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                        if f"<{symbol}>:" in body:break
                    else:raise ValueError(f"{target}: missing original select prefix constructor {prefix}")
                    disassembly.append(body)
            print(f"GALAXY_ENTRY_WEAK_LINK PASS: {target}, typed indirect hooks, no direct GalaxyGame or out-of-text calls",flush=True)
            (build/(gate+"-disasm.txt")).write_text("\n".join(disassembly))
        if gate == "native-prepare-frame":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 big-endian ELF")
            required=("GalaxyGameSystemPrepareCheckpoint","__wrap_GalaxyGameSystemPrepareCheckpoint","_ZN13NebulaPrepare4initEv","_ZN13NebulaPrepare6updateEv","_ZN13NebulaPrepare4drawEv","_ZN13NebulaPrepare9isHoldingEv","_ZN9GameFrame5beginEv","_ZN9GameFrame3endEv","_ZNK11LayoutActor4drawEv","_ZNK13LayoutManager4drawEv","_ZN2Ui6Layout4DrawERKNS_8DrawInfoE")
            bodies={}
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original Prepare frame symbol {symbol}")
                bodies[symbol]=body
            # Wrapper executes the real hidden checkpoint before the option-driven diagnostic.
            for symbol in required[:1]+required[2:6]:
                if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+symbol+r">",bodies[required[1]]):
                    raise ValueError(f"{target}: missing wrapper original source call {symbol}")
            (build/(gate+"-disasm.txt")).write_text("\n".join(bodies.values()))
        if gate == "game-frame-pass":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN5Frame12initDefaultsEv","_ZN9GameFrame5beginEv","_ZN9GameFrame3endEv",
                "_ZN11GameTexture17createPixelTargetEjj","_ZN11GameTexture9copyFrameEv",
                "_ZN5Frame10clearFrameEjj","_ZN5Frame9copyFrameEPKv","_ZN5Frame4showEv",
                "_ZN5Frame3endEv","vkCmdBeginRenderPass","vkCmdEndRenderPass",
                "vkCmdCopyImage","vkCmdCopyImageToBuffer","vkWaitForFences")
            render=[name for name in defined if "PassGpu11render_list" in name]
            runner=[name for name in defined if "PassInput3run" in name]
            if any(name not in defined for name in required) or len(render)!=1 or len(runner)!=1:
                raise ValueError(f"{target}: missing actual original/V4X symbols")
            bodies=[]
            for symbol in (*required,*render,*runner):
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:
                    raise ValueError(f"{target}: missing real disassembly of {symbol}")
                bodies.append(body)
            for name in ("vkCmdBeginRenderPass","vkCmdEndRenderPass","vkCmdCopyImage","vkCmdCopyImageToBuffer","vkWaitForFences"):
                if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+name+r">",bodies[-2]):
                    raise ValueError(f"{target}: no actual consumer call {name}")
            (build/"native-game-frame-pass-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in (*required,*render,*runner))+"\n")
            (build/"native-game-frame-pass-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_GAME_FRAME_NATIVE_LINK PASS original GameFrame/GameTexture/Frame and real Vulkan clear/copy/readback calls",flush=True)
        if gate == "capture-picture":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2MR13setupScreen2DEv","_ZN2MR17drawScreenPictureERK11GameTexture",
                "_ZN11GameTexture12createTargetEff","_ZN11GameTexture9copyFrameEv",
                "_ZN9GameFrame5beginEv","_ZN9GameFrame3endEv","vkCmdCopyImage","vkCmdDraw",
                "vkCmdCopyImageToBuffer","vkWaitForFences")
            render=[name for name in defined if "CaptureGpu7execute" in name]
            if any(name not in defined for name in required) or len(render)!=1:
                raise ValueError(f"{target}: missing actual original/V4X symbols")
            bodies=[]
            for symbol in (*required,*render):
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:
                    raise ValueError(f"{target}: missing real disassembly of {symbol}")
                bodies.append(body)
            for name in ("vkCmdCopyImage","vkCmdDraw","vkCmdCopyImageToBuffer","vkWaitForFences"):
                if not re.search(r"\bbl?\s+[0-9a-fA-F]+\s+<"+name+r">",bodies[-1]):
                    raise ValueError(f"{target}: no actual consumer call {name}")
            (build/"native-game-capture-picture-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in (*required,*render))+"\n")
            (build/"native-game-capture-picture-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_CAPTURE_PICTURE_NATIVE_LINK PASS original MR picture and real Vulkan copy/draw/readback calls",flush=True)
        if gate == "native-layout-plain":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2Ui6Layout15BuildPlainSizedEPKvjPNS_16ResourceAccessorE",
                "_ZN2Ui6Layout5BuildEPKvPNS_16ResourceAccessorE","_ZN2Ui6Layout10ArenaAllocEj",
                "_ZNK2Ui6Layout8GetOrderEv","_ZNK2Ui6Layout8FindPaneEPKc","_ZN2Ui6Layout12CalculateMtxERKNS_8DrawInfoE")
            if any(name not in defined for name in required) or "_ZN2Ui6LayoutD2Ev" not in defined:
                raise ValueError(f"{target}: missing actual original Layout and owned sized build symbols")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:
                    raise ValueError(f"{target}: missing real disassembly of {symbol}")
                bodies.append(body)
            if not re.search(r"\bbctrl?\b|\bb(?:l)?\s+[0-9a-fA-F]+\s+<"+required[1]+r">",bodies[0]):
                raise ValueError(f"{target}: original Build call/virtual dispatch missing")
            (build/"native-game-layout-plain-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in (*required,"_ZN2Ui6LayoutD2Ev"))+"\n")
            (build/"native-game-layout-plain-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_NLYT_NATIVE_LINK PASS original Layout Build, owned sized entry, order and matrix",flush=True)
        if gate == "native-tpl-plain":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2Ui6TexMap12ReplaceImageEPKvj","_ZN13RenderTexture4idOfEPKv","_ZN11NebulaArena7destroyEPS_","main")
            if any(name not in defined for name in required):
                raise ValueError(f"{target}: missing actual original texture and arena symbols")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:
                    raise ValueError(f"{target}: missing actual disassembly of {symbol}")
                bodies.append(body)
            for symbol in required[:-1]:
                if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+symbol+r">",bodies[-1]):
                    raise ValueError(f"{target}: original main call to {symbol} missing")
            (build/"native-game-tpl-plain-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-tpl-plain-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_TPL_NATIVE_LINK PASS original TexMap ReplaceImage, RenderTexture idOf and arena destruction",flush=True)
        if gate == "native-tpl-holder":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN11AssetFolder5mountEPKcP11NebulaArena","_ZN12LayoutHolder15PreparePlainTplEPKc",
                "_ZN2Ui8MaterialC1EPK14UiMaterialDataRKNS_11ResBlockSetE","_ZN2Ui8MaterialC2EPK14UiMaterialDataRKNS_11ResBlockSetE",
                "_ZN2Ui6TexMap12ReplaceImageEPKvj","_ZN13RenderTexture4idOfEPKv","_ZN11NebulaArena7destroyEPS_","main")
            store_symbols=[x for x in defined if re.fullmatch(r"_ZN6galaxy6assets10AssetStore4loadEPKh[jmy]",x)]
            if any(name not in defined for name in required) or len(store_symbols)!=1:
                raise ValueError(f"{target}: missing actual asset, holder, Material and texture symbols")
            required=(*required,*store_symbols)
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body and "MaterialC1" not in symbol and "MaterialC2" not in symbol:
                    raise ValueError(f"{target}: missing actual disassembly of {symbol}")
                bodies.append(body)
            main=bodies[required.index("main")]
            for symbol in (required[0],required[1],required[4],required[5],required[6],store_symbols[0]):
                if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+symbol+r">",main):
                    raise ValueError(f"{target}: original main call to {symbol} missing")
            if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<_ZN2Ui8MaterialC[12]EPK14UiMaterialDataRKNS_11ResBlockSetE>",main) or not any("<"+symbol+">:" in body for symbol in required[2:4] for body in bodies[2:4]):
                raise ValueError(f"{target}: actual original Material constructor call missing")
            (build/"native-game-tpl-holder-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-tpl-holder-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_TPL_HOLDER_NATIVE_LINK PASS actual AssetStore AssetFolder prepared holder and original Material and TexMap",flush=True)
        if gate == "native-nbti-plain":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines() if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN11AssetFolder5mountEPKcP11NebulaArena",
                "_ZN14ResourceHolder23createAndRegisterObjectERKN11AssetFolder4ItemE",
                "_ZN11GameTexture3setEPK7ResTIMG","_ZN13RenderTexture4idOfEPKv",
                "_ZN11NebulaArena7destroyEPS_","main")
            store_symbols=[x for x in defined if re.fullmatch(r"_ZN6galaxy6assets10AssetStore4loadEPKh[jmy]",x)]
            if any(name not in defined for name in required) or len(store_symbols)!=1:
                raise ValueError(f"{target}: missing original resource, texture or store site")
            required=(*required,*store_symbols)
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:
                    raise ValueError(f"{target}: missing actual disassembly of {symbol}")
                bodies.append(body)
            main=bodies[required.index("main")]
            for symbol in (required[0],required[3],required[4],store_symbols[0]):
                if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+symbol+r">",main):
                    raise ValueError(f"{target}: original main call to {symbol} missing")
            (build/"native-game-nbti-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-nbti-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_NBTI_NATIVE_LINK PASS original ResourceHolder GameTexture RenderTexture AssetFolder and AssetStore",flush=True)
        if gate == "native-nlyt-picture":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines()
                if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2Ui6Layout17BuildPictureSizedEPKvjP12LayoutHolder","_ZN2Ui6Layout5BuildEPKvPNS_16ResourceAccessorE",
                "_ZN12LayoutHolder15PreparePlainTplEPKc","_ZN2Ui7PictureC1ERNS_6LayoutEPK10UiPaneDataRKNS_11ResBlockSetE",
                "_ZN2Ui8MaterialC1EPK14UiMaterialDataRKNS_11ResBlockSetE","_ZN13RenderTexture4idOfEPKv","main")
            if any(name not in defined for name in required):raise ValueError(f"{target}: original Layout/Picture/Material source missing")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body and "C1E" not in symbol:raise ValueError(f"{target}: actual disassembly absent {symbol}")
                bodies.append(body)
            if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+required[0]+r">",bodies[-1]) or not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+required[2]+r">",bodies[0]) or not re.search(r"\bbctrl?\b|\bb(?:l)?\s+[0-9a-fA-F]+\s+<"+required[1]+r">",bodies[0]):
                raise ValueError(f"{target}: actual sized caller/holder/Build dispatch missing")
            (build/"native-game-nlyt-picture-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-nlyt-picture-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_NLYT_PICTURE_NATIVE_LINK PASS original Layout Picture Material and cold holder prepare",flush=True)
        if gate in ("native-text-window-draw","native-ui-text-gpu","native-ui-window-gpu"):
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":
                raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines() if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("GalaxyGameSystemFontsCheckpoint","__wrap_GalaxyGameSystemFontsCheckpoint",
                "_ZN2Ui6Layout20BuildTextWindowSizedEPKvjP12LayoutHolder","_ZN2Ui6Layout4DrawERKNS_8DrawInfoE",
                "_ZN2Ui7TextBox8DrawSelfERKNS_8DrawInfoE","_ZN2Ui6Window8DrawSelfERKNS_8DrawInfoE")
            if gate != "native-text-window-draw":
                required=(*required,"vkCmdDraw","vkQueueSubmit","vkWaitForFences","vkCmdCopyImageToBuffer")
            if any(name not in defined for name in required):
                raise ValueError(f"{target}: original TextBox/Window/Font checkpoint symbol missing")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:raise ValueError(f"{target}: missing original disassembly of {symbol}")
                bodies.append(body)
            for symbol in (required[0],required[2]):
                if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<"+symbol+r">",bodies[1]):
                    raise ValueError(f"{target}: missing original wrapper call {symbol}")
            (build/f"native-game-{gate}-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/f"native-game-{gate}-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_TEXT_WINDOW_NATIVE_LINK PASS original SystemFonts, Layout, TextBox and Window",flush=True)
        if gate == "native-boot-frame-gpu":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines() if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("GalaxyGameBootStartCheckpoint","__wrap_GalaxyGameBootStartCheckpoint","GalaxyGameBootFrameCheckpoint","_ZN25GameSystemSceneController9drawSceneEv","_ZNK9BootScene4drawEv","_ZN9GameFrame5beginEv","_ZN9GameFrame3endEv","vkCmdDraw","vkCmdBeginQuery","vkCmdEndQuery","vkGetQueryPoolResults","vkCmdClearAttachments","vkCmdCopyImageToBuffer","vkQueueSubmit","vkWaitForFences")
            if any(name not in defined for name in required):raise ValueError(f"{target}: original BootScene/frame/wrapper or native Vulkan proof absent")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:raise ValueError(f"{target}: actual disassembly absent {symbol}")
                bodies.append(body)
            if not re.search(r"\bbl\s+[0-9a-fA-F]+\s+<GalaxyGameBootStartCheckpoint>",bodies[1]):raise ValueError("BootFrame wrapper did not preserve original checkpoint")
            (build/"native-game-boot-frame-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-boot-frame-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_BOOT_FRAME_NATIVE_LINK PASS original BootStart/BootScene/Frame, native Vulkan visibility/fence/readback",flush=True)
        if gate == "native-nlan-plain":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines() if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2Ui6Layout20CreatePlainAnimSizedEPKvj","_ZN2Ui6Layout7AnimateEj","_ZN2Ui6Layout13BindAnimationEPNS_13AnimTransformE","_ZN2Ui6Layout15UnbindAnimationEPNS_13AnimTransformE","_ZN2Ui6Layout18SetAnimationEnableEPNS_13AnimTransformEb","_ZN2Ui18AnimTransformBasic11SetResourceEPK17UiAnimationHeaderPNS_16ResourceAccessorE","_ZN2Ui18AnimTransformBasic4BindEPNS_4PaneEb","_ZN2Ui18AnimTransformBasic7AnimateEjPNS_4PaneE")
            if any(name not in defined for name in required):raise ValueError(f"{target}: actual original animation symbols missing")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:raise ValueError(f"{target}: actual disassembly absent {symbol}")
                bodies.append(body)
            (build/"native-game-nlan-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-nlan-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_NLAN_NATIVE_LINK PASS original Layout and AnimTransformBasic",flush=True)
        if gate == "native-nlyt-draw":
            elf=pathlib.Path((build/(target+".elf-path.txt")).read_text().strip())
            if not elf.is_file() or elf.open("rb").read(6)!=b"\x7fELF\x01\x02":raise ValueError(f"{target}: missing linked PPC32 BE ELF")
            syms=output(toolbin/"powerpc-xsdk-elf-nm","-n",elf)
            defined={line.split()[-1] for line in syms.splitlines() if re.fullmatch(r"[0-9a-fA-F]+ [tTwW] \S+",line)}
            required=("_ZN2Ui6Layout4DrawERKNS_8DrawInfoE","_ZN2Ui7Picture8DrawSelfERKNS_8DrawInfoE","_ZN2Ui8Material5SetupEbh","_ZN5Frame3endEv","_ZN9GameFrame3endEv","_Z16run_picture_drawPFbPvRKN9galaxy36012picture_draw5FrameEPKhES_","vkCmdDraw","vkQueueSubmit","vkWaitForFences","vkCmdCopyImageToBuffer")
            if any(name not in defined for name in required):raise ValueError(f"{target}: actual original Picture Draw/Material Setup/Frame and Vulkan calls absent")
            bodies=[]
            for symbol in required:
                body=output(toolbin/"powerpc-xsdk-elf-objdump","-d",f"--disassemble={symbol}",elf)
                if f"<{symbol}>:" not in body:raise ValueError(f"{target}: actual disassembly absent {symbol}")
                bodies.append(body)
            (build/"native-game-nlyt-draw-symbols.txt").write_text("\n".join(line for line in syms.splitlines() if line.split() and line.split()[-1] in required)+"\n")
            (build/"native-game-nlyt-draw-disasm.txt").write_text("\n".join(bodies))
            print("GALAXY_NLYT_DRAW_NATIVE_LINK PASS original Layout Picture Material Frame and native Vulkan draw/fence/readback",flush=True)
        dest = a.output/gate
        dest.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(xex, dest/xex.name)
        if any(marker.startswith("GALAXY_GAME_SYSTEM_FONTS") for marker in markers):
            markers=[*markers,"GALAXY_FONT_RETIREMENT_VALIDATION exact=1 fonts=5 strict=1"]
        finished.append(dict(id=gate, xex=xex.name, script=script,
            markers=markers, apu=False, timeout=180))
        print(f"{gate}: valid XEX2 {xex.stat().st_size} bytes, shared archive unchanged", flush=True)

    def attempt(gate, operation):
        try:
            operation()
        except (OSError,ValueError,subprocess.CalledProcessError) as error:
            failed.append(gate)
            print(f"{gate} failed: {error}", file=sys.stderr)

    attempt("full-game-attach",lambda:build_gate("full-game-attach","galaxy_full_game_attach_test",
        ["GALAXY_FULL_GAME_ATTACH_PPC PASS"]))
    attempt("real-frame-site",lambda:build_gate("real-frame-site","galaxy_real_frame_site_test",
        ["GALAXY_REAL_FRAME_SITE PASS"]))

    # Optional configurations come AFTER the two baseline XEX gates. A
    # missing shader, broken host stage or configure never discards their
    # valid XEX/matrix, and neither optional gate compiles a second archive.
    if a.material_pack:
        def gpu_gate():
            pack=a.material_pack.resolve()
            if not all((pack/name).is_file() for name in ("galaxy_material_bundle.c",
                        "galaxy_material_bundle.h","material_manifest.json","bundle_verified.txt")):
                raise ValueError("Verified native material pack unavailable")
            manifest=json.loads((pack/"material_manifest.json").read_text())
            if (manifest.get("spirv_only") is not False or len(manifest.get("shaders",[]))!=4
                or any(not row.get("xenos_sha256") for row in manifest["shaders"])):
                raise ValueError("Material shader pack not native/complete")
            configure(pack=pack)
            build_gate("real-frame-gpu","galaxy_real_frame_gpu_test",
                ["GALAXY_REAL_FRAME_GPU PASS","GALAXY_MATERIAL_BUNDLE entries=4 matched=4",
                 "runtime_compiled=0 runtime_read=0"],
                "ports/xbox360/material_bridge/frame_consumer/test_frame_gpu.ps1")
        attempt("real-frame-gpu",gpu_gate)
        def pass_gate():
            pack=a.material_pack.resolve()
            if not all((pack/name).is_file() for name in ("galaxy_material_bundle.c",
                        "galaxy_material_bundle.h","material_manifest.json","bundle_verified.txt")):
                raise ValueError("Verified native material pack unavailable")
            manifest=json.loads((pack/"material_manifest.json").read_text())
            if (manifest.get("spirv_only") is not False or len(manifest.get("shaders",[]))!=4
                or any(not row.get("xenos_sha256") for row in manifest["shaders"])):
                raise ValueError("Material shader pack not native/complete")
            run(sys.executable, ROOT/"ports/xbox360/material_bridge/pass_probe/verify_pass_pixels.py", "--selftest")
            configure(pack=pack,frame_pass=True)
            build_gate("game-frame-pass","galaxy_game_frame_pass_test",
                ["GALAXY_GAME_FRAME_GPU PASS defaults=1 clear=3 copy=2 show=1 targets=2 freed=2",
                 "GALAXY_MATERIAL_BUNDLE entries=4 matched=4",
                 "GALAXY_GAME_FRAME checked=12288 errors=0 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"],
                "ports/xbox360/material_bridge/pass_probe/test_pass_gpu.ps1")
        attempt("game-frame-pass",pass_gate)
    host_staged = False
    if a.native_host:
        def host_gate():
            nonlocal host_staged
            run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            host_staged = True
            run(sys.executable, ROOT/"scripts/test_native_save_read_x360.py", "--tree", source)
            # Explicitly drop GPU option: unrelated configure/link failure
            # cannot prevent the host gate from being attempted.
            configure(host=True)
            build_gate("native-host-missing-data","galaxy_native_host_missing_data_test",
                ["GALAXY_NATIVE_HOST_MISSING_DATA PASS"])
        attempt("native-host-missing-data",host_gate)
    positive_staged = False
    if a.native_host_positive:
        def host_positive_gate():
            nonlocal host_staged, positive_staged
            # The existing negative XEX was built with no test hook. The
            # positive gate shares its common providers and full archive,
            # but compiles the original host_main with a scoped probe macro.
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
                host_staged = True
            run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            positive_staged = True
            configure(host=True,positive=True)
            build_gate("native-host-positive","galaxy_native_host_positive_test",
                ["GALAXY_NATIVE_HOST_POSITIVE PASS"])
        attempt("native-host-positive",host_positive_gate)
    if a.native_game_entry:
        def game_entry_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True)
            build_gate("native-game-entry","galaxy_native_host_game_entry_test",
                ["GALAXY_GAME_ENTRY_ARENAS regions=3 reserved_delta=201326592 committed_delta=3145728 owner_valid=1",
                 "GALAXY_NATIVE_GAME_ENTRY PASS"])
        attempt("native-game-entry",game_entry_gate)
    if a.native_game_init:
        def game_init_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True)
            build_gate("native-game-init-prefix","galaxy_native_game_init_prefix_test",
                ["GALAXY_GAME_INIT_PREFIX singleton_root=1 mods_empty=1 pipeline_missing=1 regions=3 committed_delta=1048576",
                 "GALAXY_NATIVE_GAME_INIT_PREFIX PASS"])
        attempt("native-game-init-prefix",game_init_gate)
    if a.native_game_archive:
        def game_archive_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True)
            build_gate("native-game-archive-holder","galaxy_native_game_archive_holder_test",
                ["GALAXY_GAME_ARCHIVE_HOLDER register=1 rename=1 archive=1 marker_bytes=32 regions=3 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_ARCHIVE_HOLDER PASS"])
        attempt("native-game-archive-holder",game_archive_gate)
    if a.native_game_font:
        def game_font_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True)
            build_gate("native-game-nfnt-holder","galaxy_native_game_nfnt_holder_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_NFNT_HOLDER PASS"])
        attempt("native-game-nfnt-holder",game_font_gate)
    if a.native_game_sequence:
        def game_sequence_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True)
            build_gate("native-game-sequence","galaxy_native_game_sequence_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_SEQUENCE PASS"])
        attempt("native-game-sequence",game_sequence_gate)
    if a.native_game_scene:
        def game_scene_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True)
            build_gate("native-game-scene","galaxy_native_game_scene_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_SCENE PASS"])
        attempt("native-game-scene",game_scene_gate)
    if a.native_game_message:
        def game_message_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True)
            build_gate("native-game-message","galaxy_native_game_message_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_MESSAGE PASS"])
        attempt("native-game-message",game_message_gate)
    if a.native_game_controls:
        def game_controls_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True)
            build_gate("native-game-controls","galaxy_native_game_controls_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_CONTROLS PASS"])
        attempt("native-game-controls",game_controls_gate)
    if a.native_game_error_watcher:
        def game_error_watcher_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True)
            build_gate("native-game-error-watcher","galaxy_native_game_error_watcher_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_NATIVE_GAME_ERROR_WATCHER PASS"])
        attempt("native-game-error-watcher",game_error_watcher_gate)
    if a.native_game_sound_table:
        def nsnd_pure_gate():
            sound=ROOT/"ports/xbox360/sound_table";host_test=build/"nsnd-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Wpedantic","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                sound/"test_nsnd_table.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(nsnd_pure=True)
            build_gate("nsnd-table","galaxy_nsnd_table_test",
                ["GALAXY_NSND_TABLE PASS bytes=312 sections=3 groups=3 items=5 invalid=666 mutations=1248 accepted=446 native_big=1"])
        attempt("nsnd-table",nsnd_pure_gate)
        def game_sound_table_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True)
            build_gate("native-game-sound-table","galaxy_native_game_sound_table_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_NATIVE_GAME_SOUND_TABLE PASS"])
        attempt("native-game-sound-table",game_sound_table_gate)
    if a.native_game_audio_meta:
        def audio_meta_pure_gate():
            meta=ROOT/"ports/xbox360/audio_meta";host_test=build/"audio-meta-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Wpedantic","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",ROOT/"ports/xbox360/sound_table",meta/"test_audio_meta.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(audio_meta_pure=True)
            build_gate("audio-meta","galaxy_audio_meta_test",
                ["GALAXY_AUDIO_META PASS formats=5 invalid=429 mutations=856 accepted=308 silence=1 native_big=1"])
        attempt("audio-meta",audio_meta_pure_gate)
        def game_audio_meta_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_meta=True)
            build_gate("native-game-audio-meta","galaxy_native_game_audio_meta_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_GAME_AUDIO_META archives=3 bct=2 csw=2 silence=1 bmt=2 nmes_entries=0 cit_empty=1 native_copy=1 raw_unchanged=1 clock=0",
                 "GALAXY_NATIVE_GAME_AUDIO_META PASS"])
        attempt("native-game-audio-meta",game_audio_meta_gate)
    if a.native_game_audio_init:
        def game_audio_init_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True)
            build_gate("native-game-audio-init","galaxy_native_game_audio_init_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS"])
        attempt("native-game-audio-init",game_audio_init_gate)
    if a.native_game_audio_nerve:
        def game_audio_nerve_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True)
            build_gate("native-game-audio-nerve","galaxy_native_game_audio_nerve_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_NATIVE_GAME_AUDIO_NERVE PASS"])
        attempt("native-game-audio-nerve",game_audio_nerve_gate)
    if a.native_game_boot_scene:
        def game_boot_scene_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True)
            build_gate("native-game-boot-scene","galaxy_native_game_boot_scene_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS"])
        attempt("native-game-boot-scene",game_boot_scene_gate)
    if a.native_game_boot_start:
        def game_boot_start_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True)
            build_gate("native-game-boot-start","galaxy_native_game_boot_start_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS"])
        attempt("native-game-boot-start",game_boot_start_gate)
    if a.native_game_system_fonts:
        def game_system_fonts_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True)
            build_gate("native-game-system-fonts","galaxy_native_game_system_fonts_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS"])
        attempt("native-game-system-fonts",game_system_fonts_gate)
    if a.native_text_window_draw:
        def text_window_draw_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            tw=ROOT/"ports/xbox360/nlyt_text_window";host_test=build/"text-window-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,"-I",source/"native/petari/include",tw/"test.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,text_window_draw=True)
            build_gate("native-text-window-draw","galaxy_native_text_window_draw_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_TEXT_WINDOW_DRAW_NATIVE PASS original TextBox glyphs=2 Window quads=5 vertices=20 indices=30 texture_owner=1 raw_exact=3 native_exact=2"])
        attempt("native-text-window-draw",text_window_draw_gate)
    if a.native_ui_gpu:
        def ui_gpu_gate(kind):
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            tw=ROOT/"ports/xbox360/nlyt_text_window"
            run(sys.executable,tw/"ui_gpu_pixel_oracle.py","--text",build/"SyntheticText.brlyt","--window",build/"SyntheticWindow.brlyt","--nfnt",build/"synthetic-nfnt/MessageFont26.brfnt","--tpl",build/"synthetic.tpl","--header",build/"ui_pixel_expected.hpp")
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,text_window_draw=True,ui_gpu=True)
            markers=["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_TEXT_WINDOW_DRAW_NATIVE PASS original TextBox glyphs=2 Window quads=5 vertices=20 indices=30 texture_owner=1 raw_exact=3 native_exact=2"]
            if kind=="text":
                markers.extend(["GALAXY_MATERIAL_BUNDLE entries=2 matched=2","GALAXY_UI_TEXT_GPU PASS actual source frame, 2 glyphs, 12 expanded vertices, fence before original release","GALAXY_UI_GPU text checked=262144 errors=0 coverage=49 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"])
            else:
                markers.extend(["GALAXY_MATERIAL_BUNDLE entries=4 matched=4","GALAXY_UI_WINDOW_GPU PASS actual source frame, 5 ordered draws, 30 expanded vertices, fence before original release","GALAXY_UI_GPU window checked=262144 errors=0 coverage=5997 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"])
            build_gate(f"native-ui-{kind}-gpu",f"galaxy_native_ui_{kind}_gpu_test",markers,"ports/xbox360/nlyt_text_window/test_ui_gpu.ps1")
        attempt("native-ui-text-gpu",lambda:ui_gpu_gate("text"))
        attempt("native-ui-window-gpu",lambda:ui_gpu_gate("window"))

    if a.native_game_system_particle:
        def game_system_particle_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True)
            build_gate("native-game-system-particle","galaxy_native_game_system_particle_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS"])
        attempt("native-game-system-particle",game_system_particle_gate)
    if a.native_game_system_message:
        def game_system_message_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True)
            build_gate("native-game-system-message","galaxy_native_game_system_message_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS"])
        attempt("native-game-system-message",game_system_message_gate)
    if a.native_game_system_pointer:
        def game_system_pointer_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True)
            build_gate("native-game-system-pointer","galaxy_native_game_system_pointer_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS"])
        attempt("native-game-system-pointer",game_system_pointer_gate)
    if a.native_game_system_home:
        def game_system_home_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True)
            build_gate("native-game-system-home","galaxy_native_game_system_home_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS"])
        attempt("native-game-system-home",game_system_home_gate)
    if a.native_game_system_battery:
        def game_system_battery_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True)
            build_gate("native-game-system-battery","galaxy_native_game_system_battery_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS"])
        attempt("native-game-system-battery",game_system_battery_gate)
    if a.native_game_system_wipe:
        def game_system_wipe_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True)
            build_gate("native-game-system-wipe","galaxy_native_game_system_wipe_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS real=5 bytes_each=2208 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS"])
        attempt("native-game-system-wipe",game_system_wipe_gate)
    if a.native_game_system_icons:
        def game_system_icons_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True)
            build_gate("native-game-system-icons","galaxy_native_game_system_icons_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=160 ntbl=192 records=2 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS"])
        attempt("native-game-system-icons",game_system_icons_gate)
    if a.native_game_system_sysinfo:
        def game_system_sysinfo_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True,game_system_sysinfo=True)
            build_gate("native-game-system-sysinfo","galaxy_native_game_system_sysinfo_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=SysInfoWindow bytes=2468 panes=13 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=IconAButton bytes=416 panes=3 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS"])
        attempt("native-game-system-sysinfo",game_system_sysinfo_gate)
    if a.native_game_system_settings:
        def game_system_settings_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True,game_system_sysinfo=True,game_system_settings=True)
            build_gate("native-game-system-settings","galaxy_native_game_system_settings_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=SysInfoWindow bytes=2468 panes=13 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=IconAButton bytes=416 panes=3 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindow bytes=2468 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=InformationWindow bytes=1372 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindowMini bytes=868 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=BackButton bytes=2612 destination_owner=1 raw_preserved=1",
                 "GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SETTINGS PASS"])
        attempt("native-game-system-settings",game_system_settings_gate)
    if a.native_game_system_prepare:
        def game_system_prepare_gate(capture=False):
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True,game_system_sysinfo=True,game_system_settings=True,game_system_prepare=True,prepare_frame=capture)
            build_gate("native-prepare-frame" if capture else "native-game-system-prepare","galaxy_native_prepare_frame_test" if capture else "galaxy_native_game_system_prepare_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=SysInfoWindow bytes=2468 panes=13 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=IconAButton bytes=416 panes=3 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindow bytes=2468 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=InformationWindow bytes=1372 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindowMini bytes=868 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=BackButton bytes=2612 destination_owner=1 raw_preserved=1",
                 "GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SETTINGS PASS",
                 "GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PREPARE PASS"]+ (["GALAXY_PREPARE_FRAME_NATIVE PASS actual phase2 wait30 appear18 progress44 percent, 20 window quads and 21 glyphs, source textures3 freed3, phase0 outro55 no draw, no title"] if capture else []))
        attempt("native-game-system-prepare",game_system_prepare_gate)
        if a.native_prepare_frame:
            attempt("native-prepare-frame",lambda:game_system_prepare_gate(True))
    if a.native_game_system_scenario:
        def game_system_scenario_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True,game_system_sysinfo=True,game_system_settings=True,game_system_prepare=True,game_system_scenario=True)
            build_gate("native-game-system-scenario","galaxy_native_game_system_scenario_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=SysInfoWindow bytes=2468 panes=13 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=IconAButton bytes=416 panes=3 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindow bytes=2468 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=InformationWindow bytes=1372 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindowMini bytes=868 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=BackButton bytes=2612 destination_owner=1 raw_preserved=1",
                 "GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SETTINGS PASS",
                 "GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PREPARE PASS",
                 "GALAXY_GAME_SYSTEM_SCENARIO init=1 galaxies=3 scenario_records=9 zones=6 raw_exact=7 native_exact=7 sorted=1 lookup=1 selection_deferred=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SCENARIO PASS"])
        attempt("native-game-system-scenario",game_system_scenario_gate)
    if a.native_game_system_select_prefix:
        def game_system_select_prefix_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,game_system_fonts=True,game_system_particle=True,game_system_message=True,game_system_pointer=True,game_system_home=True,game_system_battery=True,game_system_wipe=True,game_system_icons=True,game_system_sysinfo=True,game_system_settings=True,game_system_prepare=True,game_system_scenario=True,game_system_select_prefix=True)
            build_gate("native-game-system-select-prefix","galaxy_native_game_system_select_prefix_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_GAME_SYSTEM_FONTS_EXPANDED regular=4 regular_bytes=2208 picture_bytes=5920 distinct=5 native_copy=1 embedded_retired=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_FONTS PASS",
                 "GALAXY_GAME_SYSTEM_PARTICLE nptc=32 resources=0 textures=0 tables=2 native_copy=1 missing_lookup=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PARTICLE PASS",
                 "GALAXY_GAME_SYSTEM_MESSAGE nmsg=192 ntbl=256 records=4 game_lookup=1 layout_lookup=1 system_separate=1 scene_deferred=1 native_copy=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_MESSAGE PASS",
                 "GALAXY_GAME_SYSTEM_POINTER construct=1 pointers=2 command=2 number=2 guidance=1 shared_blur=1 position=0_10 raw_exact=7 native_exact=3 cached=1 teardown=1 archive_complete=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointer bytes=804 panes=7 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerSub bytes=640 panes=5 groups=1 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=CommandStream bytes=612 panes=5 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=DPDPointerNumber bytes=308 panes=2 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=PointerGuidance bytes=692 panes=6 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POSITION bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_NATIVE_GAME_SYSTEM_POINTER PASS",
                 "GALAXY_GAME_SYSTEM_HOME init=1 hidden=1 off_calc=1 before_title=1 deactive_tick=1 menu_closed=1 error_deferred=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_HOME PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=BatteryInfo bytes=420 panes=3 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_BATTERY init=1 layout=420 panes=3 channels=2 hidden=2 warning_tex=144 raw_exact=2 native_exact=1 teardown=1 no_warning_tick=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_BATTERY PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=WipeRing bytes=304 panes=2 groups=0 animations=0",
                 "GALAXY_GAME_SYSTEM_WIPE init=1 count=3 fades=2 ring=304 selections=3 missing_guard=1 capture=0 no_draw=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_WIPE PASS",
                 "GALAXY_GAME_SYSTEM_ICONS init=1 picture_bytes=5920 base_glyphs=16 expanded_sheets=22 expanded_glyphs=352 keys=126 raw_exact=1 native_exact=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_ICONS PASS",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=SysInfoWindow bytes=2468 panes=13 groups=0 animations=0",
                 "GALAXY_LAYOUTMANAGER_POINTER profile=IconAButton bytes=416 panes=3 groups=0 animations=1",
                 "GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=128 frames=20 native_clone=1 owner=1",
                 "GALAXY_GAME_SYSTEM_SYSINFO init=1 window=1 buttons=2 messages=2 icon=1 appear_frame=0 stop=1 hidden=1 registration=1 raw_exact=4 native_exact=3 texture_owner=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SYSINFO PASS",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindow bytes=2468 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=InformationWindow bytes=1372 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=SysInfoWindowMini bytes=868 destination_owner=1 raw_preserved=1",
                 "GALAXY_SETTINGS_KIT_CLONE profile=BackButton bytes=2612 destination_owner=1 raw_preserved=1",
                 "GALAXY_GAME_SYSTEM_SETTINGS init=1 built=1 panes=2126 rows=96 tabs=8 row_chips=48 mod_buttons=6 kits=4 hidden=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SETTINGS PASS",
                 "GALAXY_GAME_SYSTEM_PREPARE init=1 built=1 panes=21 windows=4 texts=2 kits=3 hidden=1 phase_none=1 no_tick=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_PREPARE PASS",
                 "GALAXY_GAME_SYSTEM_SCENARIO init=1 galaxies=3 scenario_records=9 zones=6 raw_exact=7 native_exact=7 sorted=1 lookup=1 selection_deferred=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SCENARIO PASS",
                 "GALAXY_GAME_SYSTEM_SELECT_PREFIX init=1 buffers=2 emitters_free=32 groups=9 resource_mgr=1 camera=1 adapters=0 no_layout=1 teardown=1 archive_complete=0",
                 "GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX PASS"])
        attempt("native-game-system-select-prefix",game_system_select_prefix_gate)
    if a.native_game_system_particle:
        def particle_pure_gate():
            part=ROOT/"ports/xbox360/particle_data";host_test=build/"particle-empty-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Wpedantic","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                part/"test_empty.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(particle_pure=True)
            build_gate("particle-empty","galaxy_particle_empty_test",
                ["GALAXY_PARTICLE_EMPTY PASS bytes=32 resources=0 textures=0 invalid=292 native_big=1"])
        attempt("particle-empty",particle_pure_gate)
    if a.glyph_pack:
        def glyph_gpu_gate():
            pack=a.glyph_pack.resolve()
            if not all((pack/name).is_file() for name in ("galaxy_glyph_bundle.c",
                        "galaxy_glyph_bundle.h","glyph_manifest.json","bundle_verified.txt")):
                raise ValueError("Verified native glyph pack unavailable")
            manifest=json.loads((pack/"glyph_manifest.json").read_text())
            if (not isinstance(manifest,list) or len(manifest)!=2 or
                [(row.get("stage"),row.get("bindings"),row.get("offsets")) for row in manifest]!=
                [("vert",[0],list(range(0,112,16))),("frag",[1,2],[0,16,32])] or
                any(not all(re.fullmatch(r"[0-9a-f]{64}",row.get(k,"")) for k in ("spirv_sha256","xenos_sha256")) for row in manifest)):
                raise ValueError("Glyph shader pack not native/complete")
            # Keep all previous gates independent of a glyph configure/link failure.
            configure(glyph_pack=pack)
            build_gate("nfnt-gpu","galaxy_nfnt_gpu_test",
                ["GALAXY_NFNT_GPU PASS","GALAXY_MATERIAL_BUNDLE entries=2 matched=2",
                 "GALAXY_NFNT_GPU checked=4096 errors=0 ppm=1 runtime_compiled=0 runtime_read=0"],
                "ports/xbox360/material_bridge/font_probe/test_glyph_gpu.ps1")
        attempt("nfnt-gpu",glyph_gpu_gate)
    if a.picture_pack:
        def picture_gpu_gate():
            pack=a.picture_pack.resolve()
            if not all((pack/name).is_file() for name in ("galaxy_picture_bundle.c",
                        "galaxy_picture_bundle.h","picture_manifest.json","bundle_verified.txt")):
                raise ValueError("Verified native picture pack unavailable")
            manifest=json.loads((pack/"picture_manifest.json").read_text())
            if (not isinstance(manifest,list) or len(manifest)!=2 or
                [(row.get("stage"),row.get("bindings"),row.get("offsets")) for row in manifest]!=
                [("vert",[0],list(range(0,112,16))),("frag",[1,2],[0,16,32,48,64])] or
                any(not all(re.fullmatch(r"[0-9a-f]{64}",row.get(k,"")) for k in ("spirv_sha256","xenos_sha256")) for row in manifest)):
                raise ValueError("J2D picture shader pack not native/complete")
            run(sys.executable, ROOT/"ports/xbox360/material_bridge/capture_probe/verify_picture_pixels.py", "--selftest")
            configure(picture_pack=pack)
            build_gate("capture-picture","galaxy_capture_picture_test",
                ["GALAXY_CAPTURE_PICTURE_GPU PASS original MR::drawScreenPicture target=1 draw=1 vertices=6 rows=5 capture=1 show=1 freed=1",
                 "GALAXY_MATERIAL_BUNDLE entries=2 matched=2",
                 "GALAXY_CAPTURE_PICTURE checked=8192 errors=0 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"],
                "ports/xbox360/material_bridge/capture_probe/test_picture_gpu.ps1")
        attempt("capture-picture",picture_gpu_gate)
    if a.native_layout_plain:
        def layout_plain_gate():
            nlyt=ROOT/"ports/xbox360/nlyt";host_test=build/"nlyt-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,nlyt/"test_plain.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(layout_plain=True)
            build_gate("native-layout-plain","galaxy_native_layout_plain_test",
                ["GALAXY_NLYT_NATIVE PASS panes=5 groups=2 duplicate_lookup=1 tree=1 world=1 alpha=1 visibility=1 rename=1 copies=2 invalid=2 raw_unchanged=1 be_exact=1"])
        attempt("native-layout-plain",layout_plain_gate)
    if a.native_tpl_plain:
        def tpl_plain_gate():
            tpl=ROOT/"ports/xbox360/tpl";host_test=build/"tpl-host-test"
            run(sys.executable,tpl/"generate_tpl.py","--out-dir",build)
            for filename,sha in (("synthetic.tpl","3392f55ae21c9ca04b17f06040116685bd80d3e16ed9cff84c6239f9876970df"),
                                 ("synthetic.be.tpl","37911af590f0a723bfab5a4baadca6cffbf75181787a132bb9e54e41c136c1ee")):
                raw=(build/filename).read_bytes()
                if len(raw)!=448 or hashlib.sha256(raw).hexdigest()!=sha:
                    raise ValueError("Unexpected synthetic TPL fixture shape")
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,tpl/"test_tpl.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(tpl_plain=True)
            build_gate("native-tpl-plain","galaxy_native_tpl_plain_test",
                ["GALAXY_TPL_NATIVE PASS original TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 be_exact=1"])
        attempt("native-tpl-plain",tpl_plain_gate)
    if a.native_tpl_holder:
        def tpl_holder_gate():
            holder=ROOT/"ports/xbox360/tpl_holder"
            run(sys.executable,holder/"generate_store.py","--tpl",build/"synthetic.tpl","--out-dir",build)
            raw=(build/"synthetic_store.pak").read_bytes()
            if len(raw)!=1305 or hashlib.sha256(raw).hexdigest()!="32079ecfb4b11758255262566f67348fc9cb365e2e7198d7a7eaddd4842e97cc":
                raise ValueError("Unexpected synthetic TPL NBSTORE fixture shape")
            configure(tpl_holder=True)
            build_gate("native-tpl-holder","galaxy_native_tpl_holder_test",
                ["GALAXY_TPL_HOLDER_NATIVE PASS actual AssetStore AssetFolder LayoutHolder Material TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 be_exact=1"])
        attempt("native-tpl-holder",tpl_holder_gate)
    if a.native_nlyt_picture:
        def nlyt_picture_gate():
            picture=ROOT/"ports/xbox360/nlyt_picture";host_test=build/"nlyt-picture-host-test"
            run(sys.executable,picture/"oracle.py","--fixture-hex",picture/"cooked_picture_fixture.hex","--out-dir",build)
            run(sys.executable,picture/"generate_picture_store.py","--tpl",build/"synthetic.tpl","--nlyt",build/"synthetic_picture.nlyt","--out-dir",build)
            for filename,size,sha in (("synthetic_picture.be.nlyt",832,"3f0121d213b2c5cb0a7a5cab64b609cfd09e73029b95ce6cd4fca7ba06cf886e"),
                                     ("synthetic_picture_store.pak",2207,"812eb52d92d0a84ae39f47c2afe00b27f9b61711d9e9bca1b275179dfcdd6d67")):
                raw=(build/filename).read_bytes()
                if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("Unexpected actual cooker Picture fixture or NBSTORE")
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,picture/"test_picture.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(tpl_holder=True,nlyt_picture=True)
            build_gate("native-nlyt-picture","galaxy_native_nlyt_picture_test",
                ["GALAXY_NLYT_PICTURE_NATIVE PASS actual AssetStore LayoutHolder Layout Picture Material RenderTexture cooker_forms=4 copies=2 cold_prepare=1 images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 be_exact=1"])
        attempt("native-nlyt-picture",nlyt_picture_gate)
    if a.nlyt_draw_pack:
        def nlyt_draw_gate():
            draw=ROOT/"ports/xbox360/material_bridge/nlyt_draw"
            run(sys.executable,draw/"pixel_oracle.py","--nlyt",build/"synthetic_picture.nlyt","--tpl",build/"synthetic.tpl","--header",build/"expected_pixels.hpp")
            if not (a.nlyt_draw_pack/"bundle_verified.txt").is_file():raise ValueError("Verified actual cooker Picture native shader bundle unavailable")
            configure(tpl_holder=True,nlyt_draw_pack=str(a.nlyt_draw_pack.resolve()))
            build_gate("native-nlyt-draw","galaxy_native_nlyt_draw_test",
                ["GALAXY_NLYT_DRAW_GPU PASS actual Layout Picture Material Frame two forms, 12 vertices, source texture, GPU fence before release",
                 "GALAXY_MATERIAL_BUNDLE entries=4 matched=4","GALAXY_NLYT_DRAW checked=4096 errors=0 coverage=90,90 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"],
                "ports/xbox360/material_bridge/nlyt_draw/test_nlyt_draw_gpu.ps1")
        attempt("native-nlyt-draw",nlyt_draw_gate)
    if a.native_nlan_plain:
        def nlan_plain_gate():
            nlan=ROOT/"ports/xbox360/nlan";host_test=build/"nlan-host-test"
            run(sys.executable,nlan/"oracle.py","--fixture",nlan/"fixture.hex","--out-dir",build)
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,nlan/"test.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(nlan_plain=True)
            build_gate("native-nlan-plain","galaxy_native_nlan_plain_test",
                ["GALAXY_NLAN_NATIVE PASS actual Layout AnimTransformBasic pane translations=2 visibility=1 frames=8 clamp=1 duplicate_lookup=1 copies=2 disabled=1 unbound=1 invalid=2 source_destroyed=1 be_exact=1"])
        attempt("native-nlan-plain",nlan_plain_gate)
    if a.native_boot_frame_gpu:
        def boot_frame_gpu_gate():
            if not host_staged:
                run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
            if not positive_staged:
                run(sys.executable, ROOT/"scripts/stage_host_positive_probe_x360.py", "--tree", source)
            run(sys.executable, ROOT/"scripts/stage_host_audio_clock_probe_x360.py","--tree",source)
            run(sys.executable,ROOT/"ports/xbox360/material_bridge/boot_frame/pixel_oracle.py","--selftest")
            configure(host=True,positive=True,game_entry=True,game_init=True,game_archive=True,game_font=True,game_sequence=True,game_scene=True,game_message=True,game_controls=True,game_error=True,game_sound=True,game_audio_init=True,game_audio_nerve=True,game_boot_scene=True,game_boot_start=True,boot_frame_gpu=True,pack=str(a.material_pack.resolve()))
            build_gate("native-boot-frame-gpu","galaxy_native_boot_frame_gpu_test",
                ["GALAXY_GAME_NFNT_HOLDER bytes=2208 glyphs=2 pages=2 sheet=16x8 raw_unchanged=1 second_copy=1 truncated_rejected=1 committed_delta=2097152",
                 "GALAXY_GAME_SEQUENCE spine=1 director=1 owned=33 save_uninitialized=1 story_step=1 registry=2 temp_counter=1 committed_delta=2097152",
                 "GALAXY_GAME_SCENE defaults=1 owned=7 intermission_step=1 placement_copy=1 request_guard=1 committed_delta=2097152",
                 "GALAXY_GAME_MESSAGE nmsg=160 ntbl=192 records=2 tag=1 nodes=3 signed_float=1 raw_unchanged=1 second_copy=1 speaker_arena=1 layout_holder=1 committed_delta=2097152",
                 "GALAXY_GAME_CONTROLS owned=34 pads=2 neutral=1 reset=1 pointers=2 target=640x456 capture_priority=1 no_copy=1 committed_delta=2097152",
                 "GALAXY_LAYOUTMANAGER_PLAIN bytes=632 panes=5 groups=2",
                 "GALAXY_GAME_ERROR_WATCHER layout=632 panes=5 groups=2 hidden=1 no_warning_tick=1 restart_idle=1 home_deferred=1 audio_pending=1 raw_unchanged=1 committed_delta=2097152",
                 "GALAXY_GAME_SOUND_TABLE bytes=312 sections=3 groups=3 items=5 names=3 owned_copy=1 voices=4096 clock=0 raw_unchanged=1 sound_arena=1",
                 "GALAXY_AUDIO_CLOCK_JOIN PASS rate=400 start=1 stop=1 joined=1 no_tail=1",
                 "GALAXY_GAME_AUDIO_INIT create=1 clock_start=1 reset=1 clock_stop=1 join=1 voices_used=0 zero_notes=1 owned_graph=1",
                 "GALAXY_NATIVE_GAME_AUDIO_INIT PASS",
                 "GALAXY_GAME_AUDIO_NERVE init_tick=1 boot_tick=1 save_ticks=2 progress_ticks=2 request=Boot scene_created=0",
                 "GALAXY_GAME_BOOT_SCENE ready=1 objects=5 scene_arena=1 files_arena=1 teardown=1 system_archive=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_SCENE PASS",
                 "GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0",
                 "GALAXY_NATIVE_GAME_BOOT_START PASS",
                 "GALAXY_MATERIAL_BUNDLE entries=4 matched=4",
                 ("GALAXY_BOOT_FRAME checked=4096 errors=0 occlusion=0 alpha=165 raw=1 ppm=1 runtime_compiled=0 runtime_read=0" if a.boot_frame_xenia_viz_diagnostic else
                  "GALAXY_BOOT_FRAME checked=4096 errors=0 occlusion=1 alpha=165 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"),
                 *(["GALAXY_BOOT_FRAME_XENIA_VIZ_UNSUPPORTED pin=1abdb0b observed=0 coverage=draw_replay"] if a.boot_frame_xenia_viz_diagnostic else []),
                 "GALAXY_BOOT_FRAME_DRAW_REPLAY checked=4096 errors=0 raw=1 ppm=1",
                 "GALAXY_BOOT_FRAME_GPU PASS original BootScene frame clear-draw-depth-show vertices=6 negative=3 fence_before_release=1"],
                "ports/xbox360/material_bridge/boot_frame/test_boot_frame_gpu.ps1")
        attempt("native-boot-frame-gpu",boot_frame_gpu_gate)
    if a.native_nbti_plain:
        def nbti_gate():
            nbti=ROOT/"ports/xbox360/nbti";host_test=build/"nbti-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,"-I",source/"native/petari/include",nbti/"test_nbti.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(tpl_holder=True,nbti_plain=True)
            build_gate("native-nbti-plain","galaxy_native_nbti_plain_test",
                ["GALAXY_NBTI_NATIVE PASS actual AssetStore AssetFolder ResourceHolder GameTexture RenderTexture image=1 registered=1 cached=1 freed=1 targets=0 raw_unchanged=1 reads=1 be_exact=1"])
        attempt("native-nbti-plain",nbti_gate)
    if a.pointer_profiles_pure:
        def pointer_profiles_gate():
            pointer=ROOT/"ports/xbox360/pointer_profiles";host_test=build/"pointer-profiles-host-test"
            run("g++","-std=c++17","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-pie","-no-pie","-g",
                "-I",build,"-I",ROOT/"ports/xbox360/nlyt","-I",ROOT/"ports/xbox360/nlan",pointer/"test_profiles.cpp","-o",host_test)
            run(host_test,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
            configure(pointer_profiles_pure=True)
            build_gate("pointer-profiles-pure","galaxy_pointer_profiles_test",
                ["GALAXY_POINTER_PROFILES_PURE PASS layouts=5 animation=1 independent_be=6"])
        attempt("pointer-profiles-pure",pointer_profiles_gate)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("matrix="+json.dumps({"include":finished},separators=(",",":"))+"\n")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
