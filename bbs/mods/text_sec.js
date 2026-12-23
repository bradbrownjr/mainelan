// MaineLAN's reader for the public pages. Replaces Synchronet's text file section.
"use strict";

require("sbbsdefs.js", "P_NOATCODES");
require("nodedefs.js", "NODE_RTXT");

var folder = system.mods_dir + "text/pages/";
var count = directory(folder + "*.msg").length;
bbs.node_action = NODE_RTXT;
while (bbs.online && !js.terminated) {
	console.aborted = false;
	bbs.menu("pages");
	bbs.nodesync();
	console.print("\x01n\x01h\x01wPick a page, or Q to go back: \x01n");
	var choice = console.getnum(count);
	if (choice < 1)
		break;
	console.clear();
	console.printfile(folder + choice + ".msg", P_NOATCODES);
	if (!console.aborted)
		console.pause();
}
console.aborted = false;
