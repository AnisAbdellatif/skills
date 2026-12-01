# `avdslim enable` / `disable` targets
Source: github.com/kdbhalala/avdslim `docs/FEATURES.md` (v1.0.17). Run `avdslim profiles` for the live list.

```sh
avdslim enable <feature|alias|package> [device|avd] [--all]
avdslim disable <host-feature> [avd]
```
Device = index (`1`), serial (`emulator-5554`) or AVD name. `--all` applies a guest target to every running emulator.

## Host features (enable and disable; no running emulator; cold boot needed)
Written to `~/.android/avd/<name>.avd/config.ini` as an `avdslim.<feature>=yes` marker plus `hw.*` keys. `start`, `bake`, `tune-avd` and the Studio shim honor the marker.
| Feature | Aliases | enable does | stops injecting |
|---|---|---|---|
| `audio` | sound, mic, microphone, speaker | `hw.audioInput/Output=yes` | `-no-audio` |
| `camera` | cam, webcam | `hw.camera.back/front=emulated` (+ guest camera apps if running) | `-camera-back none -camera-front none` |
| `dpad` | d-pad | `hw.dPad=yes` | n/a |
| `bootanim` | boot-anim, bootanimation | marker only | `-no-boot-anim` |

After a change: `avdslim restart <avd>`, then `avdslim bake <avd>` if a snapshot exists.
Other host knobs are flags: `--ram= --heap= --gpu=` (`tune-avd start bake`), `--no-lowram --cold --headless` (`start`).

## Guest features (enable only; running emulator; immediate)
| Feature | Aliases | enable restores | `--skip` group |
|---|---|---|---|
| `bluetooth` | bt | `bluetooth_on=1`, `bluetooth_manager enable`, BT packages | bluetooth |
| `animations` | anim | window/transition/animator scales to 1 | animations |
| `sync` | | `auto_sync=1` | sync |
| `location` | gps | `location_mode=3` | location |
| `bglimit` | | clears `background_process_limit` and `activity_manager_constants` | bglimit |

`--skip=setup` leaves `user_setup_complete` / `device_provisioned` alone; there is no `enable setup`.

## App aliases (enable only)
maps `com.google.android.apps.maps` · photos `…apps.photos` · chrome `com.android.chrome` · camera `com.android.camera2`, `cameraextensions`, `DeviceAsWebcam` · store/playstore/vending `com.android.vending` · youtube `com.google.android.youtube`, `…youtube.music` · music · sms/messaging · dialer/phone · contacts · docs/drive `com.google.android.apps.docs` · printing/print · search/assistant `com.google.android.googlequicksearchbox` · wellbeing · clock · calculator · calendar · voiceaccess · markup · safety · multidisplay · bluetooth/bt.

Fallbacks: any full package id (contains a dot), or the last segment of a known bloat package (`avdslim enable tts`). To keep a package from being disabled in the first place: `avdslim on --keep=<package>`.
