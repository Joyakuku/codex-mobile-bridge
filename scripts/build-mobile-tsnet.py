"""Build the shared tsnet transport with the target platform SDK."""
import argparse
import os
from pathlib import Path
import platform
import subprocess

source = Path(__file__).resolve().parents[1] / 'mobile/harmony/tsnet'
parser = argparse.ArgumentParser()
parser.add_argument('target', choices=['android', 'iphoneos', 'iphonesimulator'])
parser.add_argument('output', type=Path)
args = parser.parse_args()
out = args.output.resolve()
out.parent.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, CGO_ENABLED='1', GOARCH='arm64', GOWORK='off')
if args.target == 'android':
    host = 'darwin' if platform.system() == 'Darwin' else 'linux'
    cc = Path(os.environ['ANDROID_NDK_HOME']) / f'toolchains/llvm/prebuilt/{host}-x86_64/bin/aarch64-linux-android26-clang'
    env.update(GOOS='android', CC=str(cc))
    mode = 'c-shared'
else:
    sdk = subprocess.check_output(['xcrun', '--sdk', args.target, '--show-sdk-path'], text=True).strip()
    flags = f'-isysroot "{sdk}" -arch arm64 -mios-version-min=17.0' if args.target == 'iphoneos' else f'-isysroot "{sdk}" -target arm64-apple-ios17.0-simulator'
    env.update(GOOS='ios', CC='clang', CGO_CFLAGS=flags, CGO_LDFLAGS=flags)
    mode = 'c-archive'
subprocess.run(['go', 'build', '-mod=readonly', '-buildvcs=false', '-tags=ts_omit_logtail,netcgo',
                '-trimpath', '-buildmode='+mode, '-o', out, '.'], cwd=source, env=env, check=True)
