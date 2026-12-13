#!/bin/bash
# Build Life Up for iPhone and open it in Xcode, ready to press ▶.
#   ./tools/build_iphone.sh
# Why: `flet build ipa` regenerates the Xcode project each time. This script then
#  - turns off Xcode's "User Script Sandboxing" (it blocks Flutter's copy step), and
#  - makes ▶ build in Release, so the app also opens from its icon without Xcode
#    (iOS only lets debug Flutter apps start from Xcode) and runs faster.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run flet build ipa "$@"

project=build/flutter/ios/Runner.xcodeproj/project.pbxproj
# Drop any existing sandboxing line, then add "NO" to each build config (Debug, Release, Profile).
perl -ni -e 'print unless /ENABLE_USER_SCRIPT_SANDBOXING/' "$project"
perl -pi -e 's/^(\s*)(ENABLE_STRICT_OBJC_MSGSEND = YES;)$/$1$2\n$1ENABLE_USER_SCRIPT_SANDBOXING = NO;/' "$project"
echo "User Script Sandboxing: off ($(grep -c 'ENABLE_USER_SCRIPT_SANDBOXING = NO' "$project") configs)"

scheme=build/flutter/ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme
perl -0pi -e 's/(<LaunchAction\s+buildConfiguration\s*=\s*")Debug"/$1Release"/' "$scheme"
grep -A1 '<LaunchAction' "$scheme" | grep -q 'Release' && echo "Run (▶) builds: Release" || echo "Warning: could not switch Run to Release"

open build/flutter/ios/Runner.xcworkspace
echo "Xcode is opening. Pick your iPhone at the top and press ▶ (⇧⌘K first if it acts up)."
