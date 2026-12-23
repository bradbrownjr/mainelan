"""Runs inside the gateway's container. Uses the NODES page's own checks to add a listing."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
import sys

APP = "/opt/rns-apps/"
sys.path.insert(0, APP + "lib")
import bbs
import rnsapps as ra

loader = SourceFileLoader("nodes", APP + "pages/nodes.mu")
nodes = module_from_spec(spec_from_loader("nodes", loader))
loader.exec_module(nodes)

request = json.load(sys.stdin)
conn = bbs.connect()
if request["action"] == "categories":
    print(json.dumps([[row["id"], row["name"]] for row in bbs.node_categories(conn)]))
else:
    sysop = next((i for i in ra.config().get("sysops") or [] if bbs.can_write(conn, i)[0]), None)
    if sysop is None:
        print(json.dumps([False, "Register a handle for your sysop identity on the gateway first."]))
    else:
        done, note, _ = nodes.add_entry(conn, sysop, request["categories"], request["address"], "",
                                        request["name"], request["about"])
        print(json.dumps([done, note]))
