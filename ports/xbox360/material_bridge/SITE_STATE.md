# Native site pipeline fixed-function state

This CPU-only mapper takes the canonical state passed by actual Nebula `Frame::sitePipeline` to `pipeline_register`, after `Frame::finishState`. Source pin **4f40d958b58e6d96e5063c68abd56e605c601869**:

- `native/petari/src/Game/Render/TypedDraw.cpp`: SiteMaterial::init, PassState::word.
- `native/petari/src/Game/Render/FrameList.cpp`: finishState resolves pass alpha and stencil ownership.
- `runtime/src/render/core/pipelines_vk.cpp`: upstream Vulkan state translation, reversed depth, clockwise front, colour/alpha masks, blend and stencil semantics.
- `native/petari/src/Game/MapObj/AstroDomeOrbit.cpp`: additive ONE/ONE, LEQUAL/no write, back cull.
- `native/petari/src/Game/Map/Flag.cpp`: SRC_ALPHA/inverse SRC_ALPHA, LEQUAL, depth write only fully opaque, no cull.
- `native/petari/src/Game/Ride/SpaceCocoon.cpp`: overwrite, LEQUAL/write, back cull.

The result exposes independent real Vulkan 1.0 raster, depth/stencil, multisample and colour attachment state. Reversed-Z maps every game comparison exactly; disabled depth ignores write just like upstream. CULL_ALL returns Skip (V4X cannot cull both); unsupported/reserved/malformed states return explicit status. RGB writes follow the game; alpha writes only when the pass target actually stores alpha. The ordinary scene reads destination alpha as one; the texture target preserves actual alpha. Alpha blend factors follow upstream conversion of colour factors. Subtract is destination minus source. Stencil comparison/op/masks are mapped with reference 0 only when real caller proves D24S8 and continuity; V4X tiled store/reload does not restore stencil, so this proof cannot be assumed from allocation alone. One-sample normalized BGRA8/RGBA8 single output only; no float blending, auxiliary targets, MSAA, depth-clamp or modern temporal paths. PIXEL_SHADING needs no sample-frequency flag at one sample.

Host regression on actual pinned headers, GCC14 -Wall -Wextra -Werror + UBSan **PASS**: all 8 depth compares, 100 src/dst blend combinations, 12 stencil combinations when continuity is proven, real three site-state presets, alpha masks, invalid and unsupported inputs. Standalone CMake `site_state_probe`, target `galaxy_site_state`, marker `GALAXY_SITE_STATE PASS`. CMake structure mirrors existing site/UBO gates, local CMake executable unavailable; native PPC build and actual graphics state test remain pending. No manifest change. Next step apply state blocks to an independent Vulkan draw fixture that uses actual site_draw records and previously verified material-pack shaders. This is not yet a full real game renderer provider.
