#!/bin/bash
# Build Life Up for iPhone and open it in Xcode, ready to press ▶.
#   ./tools/build_iphone.sh
# Why: `flet build ipa` regenerates the Xcode project each time, and Xcode's
# "User Script Sandboxing" blocks Flutter's copy step. This turns it off for you.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run flet build ipa "$@"

project=build/flutter/ios/Runner.xcodeproj/project.pbxproj
# Drop any existing sandboxing line, then add "NO" to each build config (Debug, Release, Profile).
perl -ni -e 'print unless /ENABLE_USER_SCRIPT_SANDBOXING/' "$project"
perl -pi -e 's/^(\s*)(ENABLE_STRICT_OBJC_MSGSEND = YES;)$/$1$2\n$1ENABLE_USER_SCRIPT_SANDBOXING = NO;/' "$project"
echo "User Script Sandboxing: off ($(grep -c 'ENABLE_USER_SCRIPT_SANDBOXING = NO' "$project") configs)"

open build/flutter/ios/Runner.xcworkspace
echo "Xcode is opening. Pick your iPhone at the top and press ▶ (⇧⌘K first if it acts up)."
