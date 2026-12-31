# NFNT bounded native font boundary

Source pin: Nebula `4f40d958b58e6d96e5063c68abd56e605c601869`. The importer (`crates/nebula-import/src/cook/native_data.rs`, `formats.rs`, `distance.rs`, `texture.rs`) writes canonical little-endian NFNT v1 and nested NbTextur v3. `ResFontBase` requires CPU-native scalar tables, and `RenderTexture` requires a CPU-native record header. Only those scalar fields are converted. Byte metrics (including signed left, baseline and advance), texture data, magic and padding are preserved. No original font assets included.

`nfnt.hpp` validates authoritative file length, table ranges/ordering, counts and page references, glyph cell access, per-sheet offsets and texture payload sizes before copy. It handles disaligned source, rejects overlapping output, preserves alternate-glyph fallback semantics. Explicit BE-output host test compares scalar order and raw texels; target uses CPU native order automatically. Current supported sheets are color (RGBA8/L8/LA8), or importer intensity distance-field (L8/LA8, doubled dimensions, range 8). Unknown formats fail closed.

`scripts/stage_nfnt_x360.py SOURCE` is an opt-in strict target staging transform, not a desktop change. Call after upstream checkout and other native source staging before compiling game archive. It replaces three real SetResource call sites (embedded holder, normal holder, TextBox), obtains `AssetFolder::getResSize` or ResourceAccessor size, owns separate 32-aligned font buffer in same NebulaArena as ResFont. RemoveResource clears original table pointers, invalidates texture handles over that buffer, and releases owner allocation; destructor cleans if still owned. This avoids shared asset mutation and stale texture keys. The unsized target SetResource rejects; all pinned call sites use the sized API. Required malformed embedded/normal font stops with actual panic, not fake font success.

Fixture uses two invented geometric glyphs, no copyrighted image or font; `?`/space→0, `A`/Omega→1, dimensions 16x8, red opaque 4x4 and cyan alpha128 4x4, all other pixels transparent. 2208 bytes. `generate_nfnt_fixture.py --out .../MessageFont26.brfnt` (under mounted `/LayoutData/EmbeddedFont` in ErrorMessageArchive for actual holder). Host test:

```
python3 ports/xbox360/nfnt/generate_nfnt_fixture.py --out /tmp/MessageFont26.brfnt
g++ -std=c++17 -fsanitize=address,undefined -g ports/xbox360/nfnt/test_nfnt.cpp -o /tmp/nfnt_test
ASAN_OPTIONS=detect_leaks=0 /tmp/nfnt_test /tmp/MessageFont26.brfnt
```

Verified locally ASan/UBSan `NFNT_BOUNDED_ENDIAN PASS`, and original staged ResFont.cpp, TextBox.cpp, GameSystemFontHolder.cpp, LayoutHolder.cpp host GCC C++17 syntax PASS using actual pinned headers, NEBULA_XBOX360 flags. Not yet linked into actual holder XEX or run on Xenia/physical console. Next gate: real holder loads embedded synthetic font, asserts metrics and code mapping, nested sheet native record and raw pixel dimensions, loads two independent instances to verify source unchanged, RemoveResource/arena destruction, reject truncated/malformed data. GPU rendering separate; no claim real game's fonts validated.
