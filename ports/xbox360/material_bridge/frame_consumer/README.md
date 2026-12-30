# Genuine game-produced frame boundary

The previous site/UBO and material-pixel fixtures supplied hand-written ABI records. This gate compiles the consumer against pinned Nebula headers and links the **actual complete isolated original game archive**. It calls real `nebula_game_attach`, `SiteMaterial::init`, `TypedDraw::vertices<VertexP/VertexPCT>`, `Frame::begin` and `Frame::end`. No original scene/texture/media is loaded.

Host verification: GNU host full archive (all original 1596 source units plus four provider objects), actual whole-archive link, exact target header macros, UBSan on the harness/consumer, three genuine frame submissions completed. Original ring produced 27 expanded vertices, two registered pipelines reused, three copied singleton texture tables. The CPU sink validated eye-space matrices, reverse-Z stock t=1 projection, native RGBA/UV, actual state and UBOs, rejected copied bad/released frame metadata. It retained two unreleased stores, then returned the first and verified original store reuse without altering the second. Host archive itself was compiled without UBSan; no claim that the full game was instrumented.

Scope: one full screen DRAW pass, already-eye-space single rigid joint, FlatColour/TexModulate, no world/camera composition, lights/multi-matrix, auxiliary targets, viewport changes or advanced render features. Unsupported is explicit. Registry's eight entries and synchronous ownership are fixture scope; no GPU texture ID allocator, hardware display, frame compositing or real title rendering is claimed. Texture ID42 is a fixture registry handle, not a loaded asset. The output is native GPU-ready UBO/state/expanded vertex data; it is **not** an image test. Existing separate actual GPU pixel oracles remain regressions. Next, connect this exact sink to the already verified Vulkan4Xenon draw path and a synthetic uploaded texture, release after a real fence and assert pixels.

## PPC gate (pending, no new archive compilation)

After full-game isolated target has been declared in `ports/xbox360/game_archive/CMakeLists.txt`:

```cmake
include("${repo}/ports/xbox360/material_bridge/frame_consumer/frame_consumer.cmake")
galaxy_add_real_frame_site_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}")
```

Build target `galaxy_real_frame_site_test` in the same full archive build directory, reusing `galaxy_full_game_attach_test.game.isolated.a`. It links all actual objects and requires the pinned Vulkan4Xenon header checkout, no GPU calls. Only CPU Xenia runner with exact marker `GALAXY_REAL_FRAME_SITE PASS` and guest exit0 establishes target evidence. No duplicate build, no separate workflow.

For direct host regression, after the full isolated archive exists, compile `probe.cpp` with C++17, pinned native/math/include, native/petari/include, native/include, Vulkan headers, force-include nebula_prelude.h, target macros NEBULA_XBOX360=1 NEBULA_RELEASE=1 VERSION=1 RMGJ01=0 RMGE01=1 RMGP01=2 RMGK01=3, -UNDEBUG -fsanitize=undefined, and link it with `-Wl,--whole-archive <game.isolated.a> -Wl,--no-whole-archive -pthread -lm`. No original assets or game_run invocation.
