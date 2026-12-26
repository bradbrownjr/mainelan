// Draw a sixel picture on a menu. art.py puts the code that runs this in the screens, for terminals that
// say they can show sixel. The argument is the picture's name, column and row: mail,42,2
"use strict";

load("cterm_lib.js");

(function () {
	var where = argv[0].split(",");
	var file = new File(system.mods_dir + "text/sixel/" + where[0] + ".six");
	// The pictures are drawn for characters at least 16 dots tall. On smaller ones they would cover the menu.
	if (charheight() < 16 || !file.open("rb")) {
		if (where[0] == "login")
			console.putmsg("\x01h\x01wMaineLAN\x01n");
		return;
	}
	var data = file.read();
	file.close();
	console.gotoxy(Number(where[1]), Number(where[2]));
	for (var at = 0; at < data.length && bbs.online && !js.terminated;) {
		var part = data.substr(at, 4096);
		if (console.output_buffer_space < part.length) {
			mswait(5);
			continue;
		}
		console.write(part);
		at += part.length;
	}
	console.attributes = LIGHTGRAY;
})();
