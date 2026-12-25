#!/bin/zsh
# Start, stop or restart a separate Krita for tests. It never touches the user's Krita.
# usage: tools/test_krita.sh start|stop|restart [name]
set -e
ROOT=${KRITA_CORE_WORK:-$HOME/programming/krita-mcp.work}
CMD=$1; NAME=${2:-a}; H=$ROOT/home-$NAME; PIDFILE=$ROOT/logs/krita-$NAME.pid
REPO=${0:A:h:h}; RES="$H/Library/Application Support/krita"
stop() {
  [[ -f $PIDFILE ]] || return 0
  local p=$(<$PIDFILE)
  if ps -o args= -p $p 2>/dev/null | grep -qF -- "$RES"; then kill $p; for i in {1..50}; do kill -0 $p 2>/dev/null || break; sleep .1; done; kill -9 $p 2>/dev/null || true; fi
  rm -f $PIDFILE
}
start() {
  mkdir -p "$H/Library/Preferences" "$RES/pykrita" "$RES/actions" "$H/Library/Caches" $ROOT/logs $ROOT/drawings-$NAME
  ln -sfn "$REPO/plugin/krita_core" "$RES/pykrita/krita_core"
  ln -sfn "$REPO/plugin/krita_core.desktop" "$RES/pykrita/krita_core.desktop"
  ln -sfn "$REPO/plugin/krita_core.action" "$RES/actions/krita_core.action"
  ln -sfn "$REPO/tests/krita/krita_core_dev" "$RES/pykrita/krita_core_dev"
  ln -sfn "$REPO/tests/krita/krita_core_dev.desktop" "$RES/pykrita/krita_core_dev.desktop"
  local rc=$H/Library/Preferences/kritarc
  touch $rc; grep -q "enable_krita_core=true" $rc || printf '\n[python]\nenable_krita_core=true\nenable_krita_core_dev=true\n' >> $rc
  grep -q "enable_krita_core_dev=true" $rc || sed -i '' 's/^enable_krita_core=true$/enable_krita_core=true\nenable_krita_core_dev=true/' $rc
  rm -f /tmp/krita-core-$NAME.sock /tmp/krita-core-$NAME.sock.guard /tmp/krita-core-dev-$NAME.sock
  open -n -g -a /Applications/krita.app --env HOME=$H --env CFFIXED_USER_HOME=$H --env KRITA_CORE_SOCKET=/tmp/krita-core-$NAME.sock --env KRITA_CORE_DEV_SOCKET=/tmp/krita-core-dev-$NAME.sock \
    --env KRITA_CORE_DRAWINGS=$ROOT/drawings-$NAME \
    --stdout $ROOT/logs/krita-$NAME.out --stderr $ROOT/logs/krita-$NAME.err --args --nosplash --resource-location "$RES"
  for i in {1..600}; do [[ -S /tmp/krita-core-$NAME.sock && -S /tmp/krita-core-dev-$NAME.sock ]] && break; sleep .1; done
  pgrep -f -- "--resource-location $RES" | head -1 > $PIDFILE
  [[ -S /tmp/krita-core-$NAME.sock ]] && echo "test Krita $NAME is ready (pid $(<$PIDFILE))" || { echo "no socket after 60 s"; tail -20 $ROOT/logs/krita-$NAME.err; exit 1; }
}
case $CMD in start) start;; stop) stop;; restart) stop; start;; *) echo "usage: $0 start|stop|restart [name]"; exit 2;; esac
