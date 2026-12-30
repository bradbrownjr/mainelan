// Sysop jobs on the BBS. sysop.sh and ops/bbs_watch.py run this with jsexec.
load("sbbsdefs.js");

var boards = {};
Object.keys(msg_area.sub).forEach(function (code) { boards[code.replace(/^LOCAL-/i, "").toLowerCase()] = code; });

function each_member(act) {
	for (var n = 1; n <= system.lastuser; n++) {
		var u = new User(n);
		if (!(u.settings & USER_DELETED)) act(u);
	}
}

// act(header, base, board) for each post after the given number.
function each_post(after, act) {
	Object.keys(boards).forEach(function (board) {
		var base = new MsgBase(boards[board]);
		if (!base.open()) throw new Error("Couldn't open " + board);
		for (var n = Math.max(base.first_msg, (after[board] || 0) + 1); n <= base.last_msg; n++) {
			var h = base.get_msg_header(false, n);
			if (h && !(h.attr & MSG_DELETE)) act(h, base, board);
		}
		base.close();
	});
}

// The files members have shared that wait for a yes, oldest first
function shared(act) {
	var base = new FileBase("WAITING");
	if (!base.open()) throw new Error("Couldn't open the waiting files");
	try {
		return act(base, base.get_list(FileBase.DETAIL.EXTENDED).sort(function (a, b) { return a.added - b.added; }));
	} finally {
		base.close();
	}
}

// Members type these, so drop anything that could steer the sysop's terminal.
function safe(text) { return String(text || "").replace(/[^\x20-\x7e]+/g, " "); }

function find_shared(files, name) {
	for (var i = 0; i < files.length; i++) if (files[i].name.toLowerCase() == String(name).toLowerCase()) return files[i];
	throw new Error("No file named " + name + " is waiting");
}

function day(when) { return when ? strftime("%Y-%m-%d", when) : "never"; }

function find_member(alias) {
	var n = alias ? system.matchuser(alias) : 0;
	if (!n) throw new Error("No member named " + alias);
	if (n == 1 || alias.toLowerCase() == "guest") throw new Error("Not removing " + alias);
	return n;
}

var jobs = {
	members: function () {
		var rows = [];
		each_member(function (u) {
			rows.unshift(format("%-26s joined %s  last on %s  calls %-4u posts %u", safe(u.alias),
				day(u.stats.firston_date), day(u.stats.laston_date), u.stats.total_logons, u.stats.total_posts));
		});
		rows.forEach(function (row) { print(row); });
	},
	posts: function () {
		var rows = [];
		each_post({}, function (h, base, board) {
			rows.push([h.when_imported_time, format("%-9s %4u  %s  %-20.20s %s", board, h.number, day(h.when_imported_time), safe(h.from), safe(h.subject))]);
		});
		rows.sort(function (a, b) { return b[0] - a[0]; });
		rows.slice(0, 30).forEach(function (row) { print(row[1]); });
		if (!rows.length) print("No posts yet.");
	},
	"delete-post": function (board, number) {
		if (!boards[board]) throw new Error("Boards: " + Object.keys(boards).join(", "));
		var base = new MsgBase(boards[board]), done = false;
		if (!base.open()) throw new Error("Couldn't open " + board);
		var h = base.get_msg_header(false, Number(number));
		if (h && !(h.attr & MSG_DELETE)) done = base.remove_msg(false, h.number);
		base.close();
		if (!done) throw new Error("No post " + number + " on " + board);
		print("Deleted \"" + h.subject + "\" by " + h.from);
	},
	"delete-member": function (alias, option) {
		var n = find_member(alias), name = new User(n).alias, count = 0, letters = 0;
		if (option && option != "--posts") throw new Error("Unknown option " + option);
		if (option) each_post({}, function (h, base) {
			if (String(h.from_ext) == String(n) && base.remove_msg(false, h.number)) count++;
		});
		if (option) {
			var mail = new MsgBase("mail");
			if (!mail.open()) throw new Error("Couldn't open the mail");
			for (var m = mail.first_msg; m <= mail.last_msg; m++) {
				var h = mail.get_msg_header(false, m);
				if (h && !(h.attr & MSG_DELETE) && String(h.from_ext) == String(n) && mail.remove_msg(false, m)) letters++;
			}
			mail.close();
		}
		if (!system.del_user(n)) throw new Error("Couldn't delete " + name);
		file_remove(format("%suser/%04u.web", system.data_dir, n)); // Ends their web login.
		print("Deleted " + name + (option ? ". Posts removed: " + count + ". Private mail removed: " + letters + "." : ""));
	},
	// For the watcher: who and what is new since the last join time and post numbers it saved.
	uploads: function () {
		shared(function (base, files) {
			files.forEach(function (f) {
				print(format("%s  %s bytes  from %s  %s", safe(f.name), String(f.size), safe(f.from), day(f.added)));
				if (f.desc) print("    " + safe(f.desc));
				if (f.extdesc) f.extdesc.split(/\r?\n/).slice(0, 12).forEach(function (line) { print("    | " + safe(line)); });
				if (f.sha1) print("    https://www.virustotal.com/gui/file/" + f.sha1);
			});
			if (!files.length) print("Nothing is waiting.");
		});
	},
	approve: function (name) {
		shared(function (base, files) {
			var f = find_shared(files, name), to = new FileBase("MEMBERS");
			if (!to.open()) throw new Error("Couldn't open From Members");
			try {
				var from_path = base.get_path(f.name), to_path = file_area.dir[Object.keys(file_area.dir).filter(function (code) {
					return code.toUpperCase() == "MEMBERS"; })[0]].path + f.name;
				if (to.get(f.name) || file_exists(to_path)) throw new Error("From Members already has " + f.name);
				if (!file_rename(from_path, to_path)) throw new Error("Couldn't move " + f.name);
				if (!to.add({ name: f.name, desc: f.desc, extdesc: f.extdesc, from: f.from, cost: f.size })) {
					file_rename(to_path, from_path);
					throw new Error("Couldn't list " + f.name + ". It's still waiting.");
				}
			} finally {
				to.close();
			}
			if (!base.remove(f.name)) throw new Error("Shared " + f.name + ", but couldn't take it off the waiting list");
			print("Shared " + f.name + " from " + safe(f.from));
		});
	},
	reject: function (name) {
		shared(function (base, files) {
			var f = find_shared(files, name);
			if (!base.remove(f.name, true)) throw new Error("Couldn't delete " + f.name);
			print("Deleted " + f.name + " from " + safe(f.from));
		});
	},
	// Leaves out the sysop. Goes by join time because Synchronet reuses the numbers of deleted members.
	news: function (member, seen) {
		var out = { member: Number(member), boards: {}, members: 0, posts: 0, waiting: 0, shared: 0 }, after = JSON.parse(seen);
		each_member(function (u) {
			if (u.stats.firston_date <= Number(member)) return;
			out.members++;
			out.member = Math.max(out.member, u.stats.firston_date);
		});
		Object.keys(boards).forEach(function (board) {
			var base = new MsgBase(boards[board]);
			if (!base.open()) throw new Error("Couldn't open " + board);
			out.boards[board] = base.last_msg;
			base.close();
		});
		each_post(after, function (h) { if (String(h.from_ext) != "1") out.posts++; });
		shared(function (base, files) {
			out.waiting = files.length;
			out.shared = files.length ? files[files.length - 1].added : 0; // When the newest came in
		});
		print(JSON.stringify(out));
	}
};

try {
	if (!jobs[argv[0]]) throw new Error("Unknown job " + argv[0]);
	jobs[argv[0]].apply(null, argv.slice(1));
} catch (e) {
	print("Error: " + e.message);
	exit(1);
}
