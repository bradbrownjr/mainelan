# MaineLAN BBS

A Synchronet v3.21e BBS in its own Debian 13 VM. It is on trial and not open to the public.

1. `install.sh` builds Synchronet and installs dosemu2 for DOS doors.
2. `configure.py` applies the boards, sign-up questions and service list. It keeps a `.stock` copy of each file it changes and can be run again.
3. `backup.sh` stops the BBS for a few seconds, then saves an encrypted copy beside the other MaineLAN recovery archives.

Doors are added in the VM with `jsexec install-xtrn.js ../xtrn/NAME -auto`. Legend of the Red Dragon, Trade Wars 2, Minesweeper and HAM Test are installed.

SSH, the website and the browser terminal are on. Mail, FTP, Telnet, news, chat and Synchronet's Gopher server are off, and no outside message network is connected.

`install.sh` collects the steps run during the trial. It has not been run start to finish on a clean VM.
