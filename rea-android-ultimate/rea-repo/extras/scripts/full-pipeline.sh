#!/usr/bin/env bash
# Unified REA pipeline: run full analysis suite and generate a comprehensive HTML report
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <apk> [out_dir]"; exit 1; fi
APK="$1"; OUT="${2:-./pipeline_out}"; mkdir -p "$OUT"
NAME=$(basename "$APK" .apk)
echo "=== REA Full Pipeline: $NAME ==="

# 1. Analyze
echo "[1/6] Analyzing APK..."
./rea analyze "$APK" > "$OUT/$NAME.analyze.txt" 2>&1 || true
./rea inspect-android-package "$APK" > "$OUT/$NAME.package.txt" 2>&1 || true

# 2. Security scan
echo "[2/6] Security scan..."
./rea-scan "$APK" > "$OUT/$NAME.scan.txt" 2>&1 || true

# 3. Secrets
echo "[3/6] Secrets scan..."
./rea-secrets "$APK" > "$OUT/$NAME.secrets.txt" 2>&1 || true

# 4. Hardening
echo "[4/6] Hardening check..."
./rea-hardening "$APK" > "$OUT/$NAME.hardening.txt" 2>&1 || true

# 5. Native
echo "[5/6] Native analysis..."
./rea-native "$APK" > "$OUT/$NAME.native.txt" 2>&1 || true

# 6. Malware deep triage
echo "[6/6] Malware triage..."
python3 "$(dirname "$0")/malware-deep.py" "$APK" --json "$OUT/$NAME.malware.json" --html "$OUT/$NAME.malware.html" 2>&1 | tail -3 || true

# Generate summary
{
  echo "# REA Full Pipeline Report: $NAME"
  echo ""
  echo "## Files"
  ls -1 "$OUT"
} > "$OUT/$NAME.summary.md"

# Combine into single dashboard
python3 "$(dirname "$0")/combine-report.py" "$OUT" "$OUT/$NAME.dashboard.html" 2>/dev/null || true
echo "=== Pipeline complete: $OUT ==="
