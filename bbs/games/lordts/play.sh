#!/usr/bin/env bash
# Start LORD.ts for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
umask 077
export LORD_RUNTIME_DIR=/sbbs/data/lordts LORD_SYSTEM_NAME=MaineLAN LORD_TIMEZONE=America/New_York
export LORD_CLEAN_MODE=true  # Children play here.
export NODE_ENV=production PATH=/opt/lordts/node/bin:/usr/bin:/bin
here=$(cd "$(dirname "$0")" && pwd)
stty raw -echo  # Without this the game gets nothing until the caller presses Enter.
cd /opt/lordts/game || exit 1
exec node --import tsx --import "$here/cp437.mjs" door.ts -d "$1" 2>>$LORD_RUNTIME_DIR/door.log
