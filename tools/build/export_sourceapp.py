#!/usr/bin/env python3
"""Export a linked, isolated LCE library to SourceApp without changing SDL2."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--library', type=Path, required=True)
parser.add_argument('--sourceapp', type=Path, required=True)
parser.add_argument('--strip', default='llvm-strip')
parser.add_argument('--cxx-runtime', type=Path, required=True,
                    help='Single libc++_shared.so selected for the SourceApp APK')
args = parser.parse_args()
symbols = subprocess.check_output(['llvm-nm', '-D', str(args.library)], text=True)
if 'Java_org_lcereborn_sdl_app_' not in symbols or 'Java_org_libsdl_app_' in symbols:
    parser.error('library must use the isolated SDL3 JNI namespace')
if ' T SDL_main' not in symbols:
    parser.error('library does not export SDL_main')
dest = args.sourceapp / 'SourceLauncher/src/main/jniLibs/arm64-v8a'
dest.mkdir(parents=True, exist_ok=True)
subprocess.run([args.strip, '--strip-unneeded', '-o', str(dest / 'liblce_main.so'), str(args.library)], check=True)
shutil.copy2(args.cxx_runtime, dest / 'libc++_shared.so')
manifest = {
    'sdl': '3.4.16', 'javaPackage': 'org.lcereborn.sdl.app',
    'abi': 'arm64-v8a',
    'sha256': {name: hashlib.sha256((dest / name).read_bytes()).hexdigest()
               for name in ('liblce_main.so', 'libc++_shared.so')},
}
path = args.sourceapp / 'SourceLauncher/src/main/assets/lce-runtime.json'
path.write_text(json.dumps(manifest, indent=2) + '\n')
print(path)
