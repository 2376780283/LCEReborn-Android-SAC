# SourceApp Android host

LCE uses NDK r28c / LLVM 19, arm64-v8a, API 26 and `c++_shared`. SourceApp keeps its existing SDL2 host; LCE runs in `:LCEProcess` with SDL3 Java/JNI under `org.lcereborn.sdl.app`.

## Build and export

Prepare the regular LCE dependencies first (see `android/README.md`). From the LCE repository, set `SOURCEAPP`, `NDK28` and `CXX_RUNTIME` to the SourceApp checkout, NDK r28c and the single libc++_shared.so selected for the APK. The tested APK uses SourceApp's NDK29 runtime.

```sh
python tools/build/sourceapp_sdl3.py \
  --sdl build/vendor/SDL3-3.4.16 \
  --output build/sourceapp-sdl3 --sourceapp "$SOURCEAPP"
cmake -S . -B build/sourceapp-android -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$NDK28/build/cmake/android.toolchain.cmake" \
  -DCMAKE_BUILD_TYPE=Release -DANDROID_ABI=arm64-v8a \
  -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_shared \
  -DLCE_BUILD_LAUNCHER=OFF -DLCE_ANDROID_LIBRARY_NAME=lce_main \
  -DFETCHCONTENT_SOURCE_DIR_SDL3="$PWD/build/sourceapp-sdl3/native"
cmake --build build/sourceapp-android --target LCEReborn
python tools/build/export_sourceapp.py \
  --library build/sourceapp-android/liblce_main.so \
  --sourceapp "$SOURCEAPP" --cxx-runtime "$CXX_RUNTIME"
```

The export requires `llvm-nm` and `llvm-strip` on PATH. It validates the JNI namespace and SDL_main, strips the library into SourceApp's ignored `SourceLauncher/src/main/jniLibs/arm64-v8a/`, and updates `assets/lce-runtime.json`. Keep the unstripped library matching every distributed APK for crash symbolization. No native binaries are committed; export before building SourceApp on another machine.

SourceApp must set `android:allowNativeHeapPointerTagging="false"` on its application, as the standalone LCE host already does. Sparse light/data storage packs counts into the upper pointer bits and is incompatible with tagged heap pointers. This manifest setting applies to all application processes.

The SDL3 generator copies the original vendor tree before changing JNI names. It also adapts the Java host to ComponentActivity and adds cursor/capture callbacks and touchscreen forwarding control. Do not edit generated native caches by hand or replace SourceApp's SDL2 sources/libraries.

## Data and validation

The selected Minecraft directory contains `meta/` (prepared game assets) and `usr/` (saves, logs and packs). Custom path arguments resolve relative to this directory. Verify prepared assets with `python tools/bundled_assets.py --assets assets`; deploy through a verified staging directory and retain the previous meta directory as a backup. Never overwrite usr when replacing game assets.

The host retains SDL3's original Surface layout and adds Compose as a transparent overlay. Logical mouse capture comes from CInput; the launcher must not force Source's mouse mode through SDL2 JNI. Source command bindings require LCE key mappings in the shared control editor.

Validation performed: NDK28 compilation/link, SourceApp Debug build, launch-argument unit tests, APK JNI/hash/manifest checks. Device reports demonstrate world entry after disabling heap tagging. Older inventory archives with only 27 effect nodes are accepted; missing slots are skipped. Back/background transitions, full virtual-control behavior and an existing Source game still require device regression testing. Android crash reports include module-relative PCs for offline symbolization; crash reporting remains best-effort and is not async-signal-safe.
