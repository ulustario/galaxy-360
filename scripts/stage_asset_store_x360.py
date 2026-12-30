#!/usr/bin/env python3
"""Installa l'AssetStore nativo in un checkout Nebula pin 4f40d958, dopo le patch 0001/0002."""
from pathlib import Path
import argparse
import shutil


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"Sorgente Nebula inattesa: {old[:80]!r}")
    return s.replace(old, new, 1)


def stage(tree, repo, header_only=False):
    include=tree/'runtime/include/galaxy'
    source=tree/'runtime/src'
    h=include/'asset_store.h'
    old=h.read_text()
    marker='// GALAXY360_NATIVE_ASSET_STORE'
    if marker not in old:
        edited=replace_once(old,'    AssetStore() = default;', '''#if defined(NEBULA_XBOX360)
    AssetStore();
#else
    AssetStore() = default;
#endif''')
        edited=replace_once(edited,'private:\n    struct Node {', '''private:
#if defined(NEBULA_XBOX360)
    // GALAXY360_NATIVE_ASSET_STORE
    struct NativeBudget;
    struct NativeState;
    void close();
    bool open_impl(const std::filesystem::path&,std::shared_ptr<NativeBudget>);
    [[nodiscard]] std::optional<Entry> find_own(std::string_view path) const;
    static constexpr std::uint64_t kOverlayPosition=std::uint64_t{1}<<50u;
    std::unique_ptr<AssetStore> overlay_;
    std::unique_ptr<NativeState> native_;
    std::uint32_t count_=0;
    std::string game_id_;
    unsigned revision_=0;
#else
    struct Node {''')
        edited=replace_once(edited,'    unsigned revision_ = 0;\n};','    unsigned revision_ = 0;\n#endif\n};')
    else:
        edited=old
    cmake=tree/'platform/xbox360/CMakeLists.txt'
    if not header_only:
        original=cmake.read_text()
        if '${rt}/asset_store_x360.cpp' not in original:
            new=replace_once(original,'${rt}/asset_store.cpp','${rt}/asset_store_x360.cpp')
        else:
            new=original
    origin=repo/'ports/xbox360'
    for path in (origin/'asset_store_le.hpp',origin/'asset_store_x360.cpp'):
        if not path.is_file():raise ValueError(f"File port mancante: {path.name}")
    h.write_text(edited)
    shutil.copyfile(origin/'asset_store_le.hpp',include/'asset_store_le.hpp')
    shutil.copyfile(origin/'asset_store_x360.cpp',source/'asset_store_x360.cpp')
    if not header_only:cmake.write_text(new)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--header-only',action='store_true',help='Test host: non richiede CMake ufficiale')
    a=p.parse_args();stage(a.tree,a.repo,a.header_only)
    print('Galaxy AssetStore native staging PASS')
