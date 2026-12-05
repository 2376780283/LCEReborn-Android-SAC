#!/usr/bin/env python3
"""Generate an isolated SDL3 source tree and matching SourceApp Java bridge.

Configure LCE with -DFETCHCONTENT_SOURCE_DIR_SDL3=<output>/native.
The original SDL vendor tree and SourceApp SDL2 files are never modified.
"""
import argparse
import shutil
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sdl', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--sourceapp', type=Path, required=True)
args = parser.parse_args()
source = args.sdl.resolve()
target = args.output.resolve() / 'native'
if target == source or source in target.parents:
    parser.error('output must be outside the original SDL tree')
shutil.copytree(source, target, dirs_exist_ok=True, copy_function=shutil.copy2)
for relative in ('src/core/android/SDL_android.c', 'src/hidapi/android/hid.cpp'):
    path = target / relative
    text = path.read_text().replace('org_libsdl_app', 'org_lcereborn_sdl_app').replace('org/libsdl/app', 'org/lcereborn/sdl/app')
    path.write_text(text)
java_source = source / 'android-project/app/src/main/java/org/libsdl/app'
java_target = args.sourceapp / 'SourceLauncher/src/main/java/org/lcereborn/sdl/app'
java_target.mkdir(parents=True, exist_ok=True)
for path in java_source.glob('*.java'):
    text = path.read_text().replace('org.libsdl.app', 'org.lcereborn.sdl.app')
    if path.name == 'SDLActivity.java':
        text = text.replace('extends Activity implements', 'extends androidx.activity.ComponentActivity implements')
        text = text.replace('public static boolean setSystemCursor(int cursorID) {', '''public static void onLceMouseCaptureChanged(boolean captured) {
        if (mSingleton != null) mSingleton.runOnUiThread(() ->
            zzh.source.launcher.domain.control.GameControlHelper.INSTANCE.onMouseVisibilityChanged(!captured));
    }

    public static boolean setSystemCursor(int cursorID) {
        if (mSingleton != null) mSingleton.runOnUiThread(() ->
            zzh.source.launcher.domain.control.GameControlHelper.INSTANCE.onCursorShapeChanged(cursorID));''')
    if path.name == 'SDLSurface.java':
        text = text.replace('    // Touch events', '''    private static boolean touchForwardingEnabled = true;
    public static void setTouchForwardingEnabled(boolean enabled) {
        touchForwardingEnabled = enabled;
    }

    // Touch events''')
        text = text.replace('public boolean onTouch(View v, MotionEvent event) {', '''public boolean onTouch(View v, MotionEvent event) {
        if (!touchForwardingEnabled && event.getSource() == android.view.InputDevice.SOURCE_TOUCHSCREEN) return true;''')
    # Keep generated bridge sources reproducible and clean under git diff --check.
    text = '\n'.join(line.rstrip() for line in text.splitlines()).rstrip() + '\n'
    (java_target / path.name).write_text(text)
print(f'Isolated native SDL3: {target}')
print(f'Matching Java bridge: {java_target}')
