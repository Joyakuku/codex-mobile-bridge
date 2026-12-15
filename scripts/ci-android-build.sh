#!/usr/bin/env bash
# Ephemeral CI only: adapt preinstalled Linux tools to the existing APK builder.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "$(uname -s)" = Linux
tools=.tmp/mobile-tools
test ! -e "$tools"
"$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" "platforms;android-35" "build-tools;35.0.0" "ndk;27.2.12479018"
mkdir -p "$tools/jdk/ci/Contents" "$tools/sdk/platforms" "$tools/sdk/build-tools"
ln -s "$JAVA_HOME" "$tools/jdk/ci/Contents/Home"
ln -s "$ANDROID_HOME/platforms/android-35" "$tools/sdk/platforms/android-35"
ln -s "$ANDROID_HOME/build-tools/35.0.0" "$tools/sdk/build-tools/35.0.0"
curl --fail --location --silent --show-error --retry 4 --retry-delay 15 --retry-max-time 120 --max-time 60 \
  "$(python3 scripts/build_dependencies.py url android-zxing)" \
  --output "$tools/zxing-core-3.5.3.jar"
python3 scripts/build_dependencies.py verify android-zxing "$tools/zxing-core-3.5.3.jar"
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/27.2.12479018"
cp scripts/android-webkit.gradle "$tools/build.gradle"
touch "$tools/settings.gradle"
gradle --no-daemon --project-dir "$tools" webkitJar
export CMB_ANDROID_STORE_PASSWORD=ci-fixture-only
"$JAVA_HOME/bin/keytool" -genkeypair -keystore "$tools/ci-fixture.p12" \
  -storepass:env CMB_ANDROID_STORE_PASSWORD -keypass:env CMB_ANDROID_STORE_PASSWORD \
  -alias fixture -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=CI Fixture'
python3 scripts/build-mobile-android.py --keystore "$tools/ci-fixture.p12" --isolated-preview \
  --webkit-jar "$tools/build/webkit.jar" --work-dir .tmp/native-ci/android-build --output-dir .tmp/native-ci/android
python3 scripts/check-artifact-privacy.py .tmp/native-ci/android --report .tmp/native-ci/privacy.json
