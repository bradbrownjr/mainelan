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
			rows.unshift(format("%-26s joined %s  last on %s  calls %-4u posts %u", u.alias,
				day(u.stats.firston_date), day(u.stats.laston_date), u.stats.total_logons, u.stats.total_posts));
		});
		rows.forEach(function (row) { print(row); });
	},
	posts: function () {
		var rows = [];
		each_post({}, function (h, base, board) {
			rows.push([h.when_imported_time, format("%-9s %4u  %s  %-20.20s %s", board, h.number, day(h.when_imported_time), h.from, h.subject)]);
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
	// Leaves out the sysop. Goes by join time because Synchronet reuses the numbers of deleted members.
	news: function (member, seen) {
		var out = { member: Number(member), boards: {}, members: 0, posts: 0 }, after = JSON.parse(seen);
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
