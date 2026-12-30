// Show a picture after login on holidays, and nothing on other days. configure.py puts the code that runs
// this in the menu Synchronet picks for its random login picture. The pictures are in text/holidays.
// Days are the holiday itself, not the day off work.
"use strict";

require("sbbsdefs.js", "P_NONE");
require("userdefs.js", "USER_ANSI");

function holidays(now) {
	var year = now.getFullYear(), month = now.getMonth() + 1, day = now.getDate();
	var found = [];

	function on(m, d) {
		return month == m && day == d;
	}
	function show(when, name, greeting) {
		if (when)
			found.push({ name: name, greeting: greeting });
	}

	show(on(1, 1), "newyear", "Happy New Year! Welcome to " + year + ".");
	show(on(4, 26), "birthday", "Happy Birthday, Roen and Agent Sniffles!");
	show(on(12, 31), "newyearseve", "Happy New Year's Eve! See you in " + (year + 1) + ".");
	return found;
}

(function () {
	var today = holidays(new Date());
	var pictures = console.term_supports(USER_ANSI) && console.term_supports(USER_COLOR) && console.screen_columns >= 80;
	for (var i = 0; i < today.length && bbs.online && !js.terminated; i++) {
		console.clear(LIGHTGRAY, false);
		if (pictures)
			console.printfile(system.mods_dir + "text/holidays/" + today[i].name + ".msg");
		console.crlf();
		console.center("\x01h\x01w" + today[i].greeting + "\x01n");
		console.crlf();
		console.pause();
		console.aborted = false;
	}
	// With nothing on the screen to read, Synchronet clears it without asking for a key.
	console.line_counter = 0;
})();
