// Take a file from a member and hold it for the sysop. Synchronet shows the "upload" menu when a caller presses U
// under Files, and configure.py puts the code that runs this there. The folder is closed to everyone but the sysop,
// so nobody can list or take the file until bbs/sysop.sh approves it.
"use strict";

require("sbbsdefs.js", "K_TRIM");
require("userdefs.js", "UFLAG_U");

(function () {
	console.line_counter = 0; // Nothing on the screen needs reading, so don't ask for a key before clearing it.
	bbs.menu("share");
	if (user.security.restrictions & UFLAG_U) { // Guests
		console.print("\r\n\x01n\x01h\x01w  You need an account to share files.\x01n To join, log off and type \x01h\x01wNew\x01n at the login prompt.\r\n\r\n");
	} else {
		bbs.replace_text(bbs.text.UploadToCurDirQ, "\r\nShare %s");
		bbs.replace_text(bbs.text.DirFull, "\r\n  The shelf is full until the sysop looks through it. Please try again in a day or two.\r\n");
		console.print("\r\n\x01n\x01h\x01w  File name, or Enter to go back: \x01n");
		var name = console.getstr(file_area.max_filename_length, K_TRIM);
		// Synchronet checks who can upload here, how many are waiting, the name and any copies of it.
		if (name && bbs.upload_file("WAITING", name))
			console.print("\r\n\x01n\x01h\x01g  Thank you!\x01n The sysop will look at it soon.\r\n");
		bbs.revert_text(bbs.text.UploadToCurDirQ);
		bbs.revert_text(bbs.text.DirFull);
		if (!name) {
			console.ungetstr("\r");
			return;
		}
	}
	console.aborted = false;
	console.pause();
	console.aborted = false;
	console.ungetstr("\r"); // Synchronet asks for a file name next. This answers with nothing, which goes back.
})();
