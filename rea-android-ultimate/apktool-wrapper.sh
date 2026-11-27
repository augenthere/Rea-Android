#!/data/local/tmp/androidharness/com.androidharness.app/linux/bin/bash
# Wrapper: REA builds "java -jar <apktool.jar>" as a single string,
# but OwnedCommand treats the whole string as an executable path → ENOENT.
# This script execs java with the real jar, resolving both java and the jar
# from the extraction or the scratch copy created by setup.sh.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Resolve java
JAVA=""
for j in \
  "$SCRIPT_DIR/.harness/lib/jvm/java-21-openjdk/bin/java" \
  "/data/local/tmp/androidharness-scratch/rea_port/.harness/lib/jvm/java-21-openjdk/bin/java" \
  "${JAVA_HOME:-}/bin/java"; do
  [ -x "$j" ] && { JAVA="$j"; break; }
done
[ -z "$JAVA" ] && { echo "java not found" >&2; exit 1; }

# Resolve apktool jar
JAR=""
for a in \
  "$SCRIPT_DIR/.harness/apktool.jar" \
  "/data/local/tmp/androidharness-scratch/rea_port/.harness/apktool.jar" \
  "${REA_TOOLS:-}/apktool.jar" \
  "${REA_HOME:-}/.harness/apktool.jar"; do
  [ -f "$a" ] && { JAR="$a"; break; }
done
[ -z "$JAR" ] && { echo "apktool.jar not found" >&2; exit 1; }

exec "$JAVA" -jar "$JAR" "$@"
