// MaineLAN's reader for the public pages. Replaces Synchronet's text file section.
"use strict";

require("sbbsdefs.js", "P_NOATCODES");
require("userdefs.js", "USER_PAUSE");
require("nodedefs.js", "NODE_RTXT");

var folder = system.mods_dir + "text/pages/";
var count = directory(folder + "*.msg").length;
bbs.node_action = NODE_RTXT;
// The viewer's own prompt gives the file's name, which here is only a number.
bbs.replace_text(bbs.text.SeekPrompt, "\x01+\x01n\x01h\x01w%3d%%\x01n  Space for more, / to search, ? for keys, Q when done \x01>\x01-");
while (bbs.online && !js.terminated) {
	console.aborted = false;
	bbs.menu("pages");
	bbs.nodesync();
	console.print("\x01n\x01h\x01wPick a page, or Q to go back: \x01n");
	var choice = console.getnum(count);
	if (choice < 1)
		break;
	console.clear();
	console.printfile(folder + choice + ".msg", P_NOATCODES | P_SEEK);
	// Paging ends at its own prompt. A caller with screen pauses off gets the whole page at once.
	if (!console.aborted && !(user.settings & USER_PAUSE))
		console.pause();
}
console.aborted = false;
bbs.revert_text(bbs.text.SeekPrompt);
