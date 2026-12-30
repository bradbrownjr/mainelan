// Show a screen after login on holidays, and nothing on other days. configure.py puts the code that runs
// this in the menu Synchronet picks for its random login picture. holidays.py makes the screens and calendar.
"use strict";

require("sbbsdefs.js", "P_NONE");
require("userdefs.js", "USER_ANSI");

(function () {
	var folder = system.mods_dir + "text/holidays/";
	var file = new File(folder + "calendar.json");
	var now = new Date();
	var year = now.getFullYear();
	var today = [];
	if (file.open("r")) {
		today = JSON.parse(file.read())[[year, now.getMonth() + 1, now.getDate()].join("-")] || [];
		file.close();
	}
	// The screens fill these in where they have @JS:year@.
	var scope = { year: year, next: year + 1, age: (year - 2026) + (year == 2027 ? " year" : " years") };
	var pictures = console.term_supports(USER_ANSI) && console.term_supports(USER_COLOR) && console.screen_columns >= 80;
	for (var i = 0; i < today.length && bbs.online && !js.terminated; i++) {
		var screen = folder + today[i] + (pictures ? ".msg" : ".asc");
		if (console.term_supports(USER_RIP) && file_exists(folder + today[i] + ".rip"))
			screen = folder + today[i] + ".rip";
		console.clear(LIGHTGRAY, false);
		console.printfile(screen, P_NONE, 0, scope);
		console.pause();
		console.aborted = false;
	}
	// With nothing on the screen to read, Synchronet clears it without asking for a key.
	console.line_counter = 0;
})();
