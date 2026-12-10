#!/bin/sh
# Syntax: must parse as ECMAScript 5. APIs: none of the ES6+/post-iOS-10 globals or methods.
set -e
cd "$(dirname "$0")/.."
for f in js/*.js; do npx --yes acorn@8 --ecma5 --silent "$f"; done
if grep -nE '\b(let|const|class|import|export|async|await|fetch|Promise|Symbol|Map|Set|WeakMap|Proxy|Reflect)\b|=>|`|\.(includes|padStart|padEnd|assign|entries|values|find|findIndex|startsWith|endsWith|repeat|from|closest|matches|append|prepend|remove|replaceAll|flat|flatMap)\(|classList|dataset|URLSearchParams|IntersectionObserver|serviceWorker' js/*.js; then
  echo "ES6+ construct found"; exit 1
fi
if grep -nE 'var\(--|display: *grid|\bgap:|inset:|aspect-ratio|clamp\(|min\(|max\(|env\(|:is\(|:where\(|@supports|position: *sticky' css/style.css; then
  echo "CSS unsupported on iOS 10 found"; exit 1
fi
echo "ES5/CSS checks passed"
