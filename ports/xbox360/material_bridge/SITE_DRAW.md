# Site draw bridge: first actual frame-list contract

Actual public upstream Nebula pin: **4f40d958b58e6d96e5063c68abd56e605c601869**. The first two proved Xenos materials, FlatColour/TexModulate, are native written site shaders, not general GX/TEV programs.

Source anchors (same pin):
- `native/petari/src/Game/Render/TypedDraw.cpp`: `setMaterial` uses vertex_rows=0 and pixel_rows=N, `begin` produces an item in the ring with stride in mesh, ring_at byte offset, ring_count vertex count and first/count; triangle fans/quads/strips use locally indexed triangle lists.
- `native/petari/include/Game/Render/TypedDraw.hpp`: VertexP/VertexPCT, Rgba8 explicit bytes in RGBA order, NebulaLayoutInput stream 0 with offsets/stride/formats.
- `native/petari/src/Game/Render/FrameList.cpp`: sitePipeline encodes `NEBULA_PROGRAM_SITE | (shader << 1)`, wide vertex variant has low bit 1. IDs FLAT_COLOR=4 and TEX_MODULATE=10 in native/include/nebula_game_api.h.
- `runtime/src/render/core/draw_walker.cpp`: prepare_walk resolves single eye index (absolute row base plus item.matrix*6) and walk_view composes projection. walk_draw_items resolves pipeline, material and texture registry before binding. Actual native format is not the modern storage-buffer shader ABI we replace.
- `native/petari/src/Game/MapObj/AstroDomeOrbit.cpp`, `native/petari/src/Game/Map/Flag.cpp`, `native/petari/src/Game/Ride/SpaceCocoon.cpp`: real callers of the two written shaders.

The adapter validates the actual NebulaFrameList/pass/item and registered pipeline/layout, accepts only the native non-wide rigid ring subset, rejects matrix attributes and unsupported flags, validates span arithmetic, local 32-bit indices and dynamic one-row constants, and resolves a caller-supplied singleton texture table entry. The caller must pass the matching pipeline registration and already composed projection/eye rows from the walker; not a new reconstruction of these. It retains the original canonical state and expands triangle vertices into the 48-byte GPU stream. Scalars in FrameRing are native CPU words; colour is four bytes, not a byte-swapped integer. It never reads cooked model file bytes. Optional indexed GPU submission remains a separate hardware path.

Host regression uses synthetic actual ABI records (not direct TypedDraw execution, not game assets), tests unaligned site data, local index bounds, shape/program rejection, RGBA and UV conversion, matrix once, dynamic material and nonindexed flat vertices. GCC14 UBSan real upstream headers PASS; no actual guest result yet. CMake target galaxy_site_draw, optional host flag GALAXY_MATERIAL_HOST, native marker GALAXY_SITE_DRAW PASS. No existing manifest/workflow edited.

## Integration still open

The actual renderer registries maintain GPU addresses and model placements; the site adapter must be called from a future CPU-visible registry/draw walker provider, preserving original item order. The current adapter does **not** link the real render_core or run any actual Petari draw. Registered site meshes (site_stride), cooked model multi-stream geometry, multi-matrix/lighting, generic generated TEV shaders, wide lines/points, particles, motion/aux, scene/target passes, and physical display remain open. The canonical state must be mapped by the Xenos provider: reversed depth, clockwise front face as upstream Vulkan shader path, scene destination alpha treated as one and target alpha write rules, blend factors/subtract and stencil. Until then this is a CPU geometry/material plan, not a renderer with correct state for any full-game draw.

Verified prior material render: run 52793835917 artifact 18258108548, actual Xenia guest alignment=256, four matched shader bundle entries, checked4096/errors0/ppm1/runtime_compiled0/runtime_read0/exit0. Independent PPM 64x64 SHA256 bc8ae6324dd6ac18fcd5cf095f2004d14abc55db08a41ea46a0979d93980d997. That gate remains intact; this new contract extends its input boundary only.
