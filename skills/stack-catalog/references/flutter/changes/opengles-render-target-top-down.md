---
id: opengles-render-target-top-down
tech: flutter
kind: changed
since: 3.47
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/opengles-render-to-texture-top-down
verified_on: 2026-12-07
---
Impeller's OpenGL ES backend now stores render-to-texture targets top-down like Metal/Vulkan.
Remove `#ifdef IMPELLER_TARGET_OPENGLES` `uv.y = 1.0 - uv.y;` flips in fragment shaders / `flutter_gpu` or content renders upside down.
