import json

cells = []
def md(src): cells.append(("markdown", src))
def code(src): cells.append(("code", src))

md(r"""# EIGRP Troubleshooting — pyATS notebook

An interactive companion to the `eigrp-troubleshoot` skill. Same tools, same
diagnostic order, but you drive it cell by cell and keep the parsed tables
around to poke at.

**Everything here is read-only.** Every call is a GET against the pyATS API
server. Nothing in this notebook can change a device's configuration — if the
diagnosis points at a fix, someone still has to apply it by hand.

**Two modes**, set in the next cell:

- `MODE = "fixture"` (default) — reads canned JSON from `evals/fixtures/`. No
  server needed, so you can run the whole notebook top to bottom right now.
- `MODE = "live"` — calls the real server. Needs `PYATS_API_SERVER` set and the
  `pyats_client` package importable.

Both modes shell out to `scripts/pyats_cli.py`, the same entry point the skill
uses, so the notebook and the skill can't drift apart.

## Diagnostic order

1. Is EIGRP even configured here? (interfaces + AS number)
2. Who are the neighbors, and which expected ones are missing?
3. For a missing neighbor — is it an L1/L2 problem or an EIGRP problem?
4. What does the DUAL topology table say? (successors, feasible successors, SIA)
5. What do the events say happened, and when?

Section 7 runs all of that in one shot and prints a verdict.""")

md("""## 0. Setup

`SKILL_ROOT` is found by walking up from the notebook looking for
`scripts/pyats_cli.py`. Set it explicitly if you moved the notebook somewhere
else.""")

code(r"""import json
import os
import subprocess
import sys
from pathlib import Path

# --- what to look at -------------------------------------------------------
MODE   = "fixture"      # "fixture" or "live"
DEVICE = "cat8000v-0"   # exact name as the pyATS server knows it -- there is no resolver tool

# --- where things are ------------------------------------------------------
def find_skill_root(start=None):
    start = Path(start or os.getcwd()).resolve()
    for candidate in [start, *start.parents]:
        if (candidate / "scripts" / "pyats_cli.py").is_file():
            return candidate
    raise FileNotFoundError(
        "Could not locate the skill root (a folder containing scripts/pyats_cli.py). "
        "Set SKILL_ROOT by hand below."
    )

SKILL_ROOT  = Path(os.environ.get("EIGRP_SKILL_ROOT") or find_skill_root())
CLI         = SKILL_ROOT / "scripts" / "pyats_cli.py"
FIXTURE_DIR = SKILL_ROOT / "evals" / "fixtures"

print("skill root :", SKILL_ROOT)
print("cli        :", CLI, "(found)" if CLI.is_file() else "(MISSING)")
print("mode       :", MODE)
if MODE == "fixture":
    n = len(list(FIXTURE_DIR.glob("*.json"))) if FIXTURE_DIR.is_dir() else 0
    print("fixtures   :", FIXTURE_DIR, f"({n} files)")
    if n == 0:
        print("  !! No fixtures found. Note that packaging a .skill strips evals/,")
        print("     so an installed copy of the skill has no fixtures -- point")
        print("     FIXTURE_DIR at the original source folder, or use MODE='live'.")
else:
    print("server     :", os.environ.get("PYATS_API_SERVER") or "!! PYATS_API_SERVER not set")
print("device     :", DEVICE)""")

md("""### The call helper

`call()` runs one tool and hands back the parsed `result`. A failed call returns
`None` and prints why, rather than raising — a failure is usually itself the
finding (most often: the device name isn't what the server calls it).""")

code(r"""class ToolError(Exception):
    pass


def call(function_name, device=None, interface=None, interfaces=None, quiet=False, raise_on_error=False):
    # Returns the tool's `result` payload, or None if the call failed.
    cmd = [sys.executable, str(CLI), function_name, "--device", device or DEVICE]
    if interface:
        cmd += ["--interface", interface]
    if interfaces:
        cmd += ["--interfaces", *interfaces]
    if MODE == "fixture":
        cmd += ["--fixture-dir", str(FIXTURE_DIR)]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        msg = (proc.stderr or proc.stdout or "no output").strip()
        if raise_on_error:
            raise ToolError(msg)
        if not quiet:
            print(f"[{function_name}] could not parse CLI output: {msg[:400]}")
        return None

    if not payload.get("ok"):
        msg = f'{payload.get("error_type", "Error")}: {payload.get("error")}'
        if raise_on_error:
            raise ToolError(msg)
        if not quiet:
            print(f"[{function_name}] failed -- {msg}")
        return None

    return payload["result"]


# Interface shorthand -> the full name the API expects. Guessing a name burns a
# call and returns ERROR_INTERFACE_NOT_FOUND, so expand deliberately.
IFACE_PREFIXES = [
    ("tengigabitethernet", "TenGigabitEthernet"), ("gigabitethernet", "GigabitEthernet"),
    ("fastethernet", "FastEthernet"), ("port-channel", "Port-channel"),
    ("ethernet", "Ethernet"), ("loopback", "Loopback"),
    ("tengig", "TenGigabitEthernet"), ("ten", "TenGigabitEthernet"), ("te", "TenGigabitEthernet"),
    ("gig", "GigabitEthernet"), ("gi", "GigabitEthernet"), ("fa", "FastEthernet"),
    ("eth", "Ethernet"), ("lo", "Loopback"), ("po", "Port-channel"),
]


def expand_ifname(name):
    s = str(name).strip()
    low = s.lower()
    for short, full in IFACE_PREFIXES:
        if low.startswith(short):
            rest = s[len(short):].lstrip(" -")
            return f"{full}{rest}"
    return s


def show(rows, columns=None, title=None):
    # Renders a list of dicts as a table -- pandas if available, plain text if not.
    if title:
        print(title)
    if not rows:
        print("  (no rows)")
        return None
    columns = columns or list(rows[0].keys())
    try:
        import pandas as pd
        from IPython.display import display
        df = pd.DataFrame(rows, columns=columns)
        display(df)
        return df
    except Exception:
        widths = {c: max(len(str(c)), *(len(str(r.get(c, ""))) for r in rows)) for c in columns}
        print("  " + "  ".join(str(c).ljust(widths[c]) for c in columns))
        print("  " + "  ".join("-" * widths[c] for c in columns))
        for r in rows:
            print("  " + "  ".join(str(r.get(c, "")).ljust(widths[c]) for c in columns))
        return None


print("helpers ready. expand_ifname('Gi0/2') ->", expand_ifname("Gi0/2"))""")

md("""### Parsers

The pyATS/genie EIGRP payloads nest as
`eigrp_instance -> <AS> -> vrf -> <vrf> -> address_family -> <af> -> ...`.
These walk that structure and flatten it into rows.

If your server returns a different shape these are the four functions to adjust
— everything downstream works off their flat output.""")

code(r"""def _iter_af(payload):
    # Yields (as_number, vrf, address_family, af_body) for each instance.
    for as_number, inst in (payload or {}).get("eigrp_instance", {}).items():
        for vrf, vrf_body in (inst or {}).get("vrf", {}).items():
            for af, af_body in (vrf_body or {}).get("address_family", {}).items():
                yield as_number, vrf, af, af_body or {}


def parse_eigrp_interfaces(payload):
    rows = []
    for as_number, vrf, af, body in _iter_af(payload):
        for ifname, i in (body.get("eigrp_interface") or {}).items():
            rows.append({
                "as": as_number, "vrf": vrf, "af": af, "interface": ifname,
                "peers": i.get("peers"), "passive": i.get("passive"),
                "hello": i.get("hello_interval"), "hold": i.get("hold_timer"),
                "pending_routes": i.get("pending_routes"),
            })
    return rows


def parse_neighbors(payload):
    rows = []
    for as_number, vrf, af, body in _iter_af(payload):
        for ifname, i in (body.get("eigrp_interface") or {}).items():
            for peer, n in (i.get("eigrp_nbr") or {}).items():
                rows.append({
                    "as": as_number, "vrf": vrf, "interface": ifname, "peer": peer,
                    "uptime": n.get("uptime"), "hold": n.get("hold"),
                    "srtt": n.get("srtt"), "rto": n.get("rto"), "q_cnt": n.get("q_cnt"),
                })
    return rows


def parse_topology(payload):
    rows = []
    for as_number, vrf, af, body in _iter_af(payload):
        for prefix, r in (body.get("routes") or {}).items():
            successors, feasible = [], []
            for ifname, nh in ((r.get("nexthop") or {}).get("outgoing_interface") or {}).items():
                entry = f'{nh.get("next_hop")} via {ifname} (FD {nh.get("feasible_distance")})'
                (feasible if nh.get("feasible_successor") else successors).append(entry)
            rows.append({
                "as": as_number, "prefix": prefix,
                "code": r.get("code"), "active": bool(r.get("active")),
                "fd": r.get("feasible_distance"), "known_via": r.get("known_via"),
                "successors": "; ".join(successors) or "(none)",
                "feasible_successors": "; ".join(feasible) or "(none)",
                "active_time": r.get("active_time"), "sia_status": r.get("sia_status"),
            })
    return rows


def parse_events(payload, source=""):
    events = (payload or {}).get("events") or []
    return [{
        "timestamp": e.get("timestamp"), "source": source,
        "facility": f'{e.get("facility", "")}-{e.get("mnemonic", "")}'.strip("-"),
        "message": e.get("message"),
    } for e in events]


print("parsers ready")""")

md("""## 1. Is EIGRP configured here?

Start here, not at the neighbor table. If the interface the user cares about
isn't running EIGRP at all, that's the answer and nothing below matters.

Two things to read off this table:

- **The AS number.** Peers only adjacency-up inside the same autonomous system.
  If two devices are involved, compare their AS here — a mismatch produces a
  "neighbor never forms but everything looks fine" symptom that no interface
  state will hint at.
- **`peers: 0` on a non-passive interface.** That's an EIGRP-enabled link with
  nobody on the other end. Those become the suspects in section 3.""")

code(r"""eigrp_ifaces_raw = call("get_eigrp_interface_information")
eigrp_ifaces = parse_eigrp_interfaces(eigrp_ifaces_raw)

show(eigrp_ifaces,
     ["as", "interface", "peers", "passive", "hello", "hold", "pending_routes"],
     title=f"EIGRP interfaces on {DEVICE}")

as_numbers = sorted({r["as"] for r in eigrp_ifaces})
print("\nautonomous system(s):", ", ".join(as_numbers) if as_numbers else "none -- EIGRP not configured here")""")

md("""## 2. Neighbor table

This is the live table. **A neighbor that went down is simply absent** — it is
not listed with a "down" state. So an interface you expect a peer on but don't
see is itself the signal; don't read it as "no data available."

Worth a look while you're here:

- **Uptime** far shorter than you'd expect → the adjacency recently reset; the
  events in section 6 will say why.
- **Q Cnt persistently above 0** → unacknowledged EIGRP updates backing up
  toward that peer. That's a lossy or congested link, not a config problem.""")

code(r"""neighbors_raw = call("get_eigrp_neighbors")
neighbors = parse_neighbors(neighbors_raw)

show(neighbors, ["as", "interface", "peer", "uptime", "hold", "srtt", "rto", "q_cnt"],
     title=f"EIGRP neighbors currently up on {DEVICE}")

busy = [n for n in neighbors if (n.get("q_cnt") or 0) > 0]
if busy:
    print("\nnon-zero queue count -- unacked updates backing up toward:",
          ", ".join(f'{n["peer"]} ({n["interface"]})' for n in busy))""")

md("""## 3. Which expected peers are missing?

Cross-reference the two tables: an EIGRP-enabled, non-passive interface with no
entry in the neighbor table is where the problem is. Passive interfaces are
excluded — they're *supposed* to have zero peers.""")

code(r"""iface_with_nbr = {n["interface"] for n in neighbors}

suspects = [
    r["interface"] for r in eigrp_ifaces
    if not r.get("passive") and r["interface"] not in iface_with_nbr
]

if suspects:
    print("EIGRP-enabled interfaces with no neighbor:")
    for s in suspects:
        print("  -", s)
    print("\n-> section 4 works out whether that's L1/L2 or EIGRP.")
else:
    print("Every non-passive EIGRP interface has at least one neighbor.")
    print("If a peer is still missing, check the far-end device -- and compare AS numbers.")""")

md("""## 4. Rule out L1/L2 before blaming EIGRP

A missing adjacency is far more often a down link than a protocol fault.
`verify_interface_state_up` is the cheap yes/no; if it comes back `False` the
answer is L1/L2 and there's no point reading EIGRP data that can't tell you
anything new.

When it *is* down, `admin_state` decides who you go talk to:
`administratively down` means someone typed `shutdown`, while `down/down` points
at a cable, an optic, or the far end.

`bandwidth` and `delay` matter here too — they're EIGRP metric inputs, so a
bandwidth statement that doesn't match reality is a classic cause of *path
selection* complaints (as opposed to adjacency complaints).""")

code(r"""def triage_interface(ifname, device=None):
    ifname = expand_ifname(ifname)
    up = call("verify_interface_state_up", device=device, interface=ifname, quiet=True)
    detail = call("get_interface_detailed_status", device=device, interface=ifname, quiet=True)

    body = {}
    if isinstance(detail, dict):
        body = detail.get(ifname) or (next(iter(detail.values()), {}) if len(detail) == 1 else {})
    if detail == "ERROR_INTERFACE_NOT_FOUND" or body == "ERROR_INTERFACE_NOT_FOUND":
        print(f"{ifname}: ERROR_INTERFACE_NOT_FOUND -- name is probably in the wrong format")
        return None

    row = {
        "interface": ifname, "up": up,
        "admin_state": body.get("admin_state"), "oper_status": body.get("oper_status"),
        "line_protocol": body.get("line_protocol"), "description": body.get("description"),
        "bandwidth": body.get("bandwidth"), "delay": body.get("delay"),
        "ipv4": ", ".join((body.get("ipv4") or {}).keys()) or None,
    }
    verdict = (
        "L1/L2 problem -- EIGRP is not at fault" if up is False else
        "interface is up: a missing peer here is an EIGRP-layer issue "
        "(AS mismatch, authentication, K-values, subnet mismatch, or the far end)"
        if up is True else "state unknown"
    )
    return row, verdict


rows = []
for s in (suspects or [r["interface"] for r in eigrp_ifaces if not r.get("passive")]):
    out = triage_interface(s)
    if out:
        row, verdict = out
        rows.append(row)
        print(f'{row["interface"]}: {verdict}')

show(rows, ["interface", "up", "admin_state", "oper_status", "line_protocol",
            "description", "bandwidth", "delay", "ipv4"],
     title="\nInterface state")""")

md("""When an interface is down, the running config settles whether it was a
deliberate `shutdown` or something physical.""")

code(r"""down_ifaces = [r["interface"] for r in rows if r.get("up") is False]

for ifname in down_ifaces or []:
    cfg = call("get_interface_running_config", interface=ifname, quiet=True)
    body = cfg.get(ifname) if isinstance(cfg, dict) else cfg
    text = body.get("running_config") if isinstance(body, dict) else body
    print(f"--- {ifname} ---")
    print(text or "(no config returned)")
    if isinstance(text, str) and "shutdown" in text:
        print(">> explicit 'shutdown' in the config: this was a deliberate admin action\n")

if not down_ifaces:
    print("No down interfaces to pull config for.")""")

md("""## 5. DUAL topology table

This is the EIGRP-specific surface — IS-IS and OSPF have no equivalent, and a
large share of real EIGRP problems live here rather than in the neighbor table.

- **P / passive** is normal and converged.
- **A / active** means DUAL is querying peers for a replacement path. Brief is
  fine; sustained is **stuck-in-active (SIA)**, and after roughly three minutes
  the adjacency to whichever peer didn't reply gets torn down. SIA usually means
  a peer is unreachable or overloaded, or the query scope is too wide
  (insufficient summarization / no stub config) — not that this device is
  misconfigured.
- **No feasible successor** isn't a fault on its own, but it's why a failure
  becomes a query (and therefore an SIA risk) instead of an instant local
  switchover. Worth raising whenever the complaint is slow convergence.
- **A prefix you expected but don't see** isn't being learned or advertised at
  all — go look at the neighbor that should be sourcing it.""")

code(r"""topology_raw = call("get_eigrp_topology_information")
topology = parse_topology(topology_raw)

show(topology, ["as", "prefix", "code", "active", "fd", "known_via",
                "successors", "feasible_successors"],
     title=f"EIGRP topology table on {DEVICE}")

active = [r for r in topology if r["active"]]
if active:
    print("\n!! ACTIVE / possibly stuck-in-active:")
    for r in active:
        print(f'   {r["prefix"]}  active for {r.get("active_time")}  {r.get("sia_status") or ""}')
        if r["successors"] == "(none)":
            print("     no successor installed -> traffic to this prefix is being dropped")

no_fs = [r for r in topology if not r["active"] and r["feasible_successors"] == "(none)"
         and r["known_via"] == "eigrp"]
if no_fs:
    print("\nLearned prefixes with no feasible successor (a failure here means a query, not a")
    print("local switchover -- this is where SIA exposure comes from):")
    for r in no_fs:
        print("  -", r["prefix"])""")

md("""## 6. Event timeline

Events are what turn "the neighbor is down" into "the neighbor went down at
09:42, because of this." The reason string on a neighbor-down event
(`interface down`, `retry limit exceeded`, `stuck in active`, `K-value
mismatch`) usually names the root cause outright — read it before theorising.

`get_interface_events` takes one interface per call, so this pulls the EIGRP
events for the device plus the per-interface events for each suspect, and merges
them into one timeline.""")

code(r"""timeline = parse_events(call("get_eigrp_interface_events", quiet=True), source="eigrp")

for ifname in (down_ifaces or suspects or []):
    timeline += parse_events(
        call("get_interface_events", interface=expand_ifname(ifname), quiet=True),
        source=ifname,
    )

timeline.sort(key=lambda e: e.get("timestamp") or "")
show(timeline, ["timestamp", "source", "facility", "message"],
     title=f"Merged event timeline for {DEVICE} (oldest first)")""")

md("""## 7. One-shot triage

Everything above, wrapped up. Point it at a device and it prints findings in
diagnostic order — handy for a second device (say, the far end of a link you
just found shut) without re-running every cell.

It deliberately stops early on two conditions: a first call that fails (the
device name is probably wrong) and an interface that's down (L1/L2 answered it,
so EIGRP data adds nothing).""")

code(r"""def triage(device=DEVICE, verbose=True):
    findings = []

    def note(text):
        findings.append(text)
        if verbose:
            print(text)

    ifaces_raw = call("get_eigrp_interface_information", device=device, quiet=True)
    if ifaces_raw is None:
        note(f"Could not retrieve EIGRP data for '{device}'.")
        note("The device name may not match what the pyATS server knows it as. There is no")
        note("device-resolver tool, so confirm the exact name rather than guessing variations.")
        return findings

    ifaces = parse_eigrp_interfaces(ifaces_raw)
    if not ifaces:
        note(f"EIGRP is not configured on any interface of {device}.")
        return findings

    note(f"EIGRP running in AS {', '.join(sorted({i['as'] for i in ifaces}))} "
         f"on {len([i for i in ifaces if not i.get('passive')])} active "
         f"+ {len([i for i in ifaces if i.get('passive')])} passive interface(s).")

    nbrs = parse_neighbors(call("get_eigrp_neighbors", device=device, quiet=True))
    note(f"{len(nbrs)} neighbor(s) up: " +
         (", ".join(f'{n["peer"]} on {n["interface"]}' for n in nbrs) or "none"))

    have = {n["interface"] for n in nbrs}
    missing = [i["interface"] for i in ifaces if not i.get("passive") and i["interface"] not in have]

    for ifname in missing:
        out = triage_interface(ifname, device=device)
        if not out:
            note(f"{ifname}: interface lookup failed -- check the name format.")
            continue
        row, _ = out
        if row["up"] is False:
            note(f'{ifname}: no neighbor, and the interface is {row["admin_state"] or "down"} '
                 f'-> root cause is L1/L2, not EIGRP.')
            cfg = call("get_interface_running_config", device=device, interface=ifname, quiet=True)
            body = cfg.get(ifname) if isinstance(cfg, dict) else cfg
            text = body.get("running_config") if isinstance(body, dict) else body
            if isinstance(text, str) and "shutdown" in text:
                note(f"{ifname}: running config contains an explicit 'shutdown' -- deliberate admin action.")
        else:
            note(f"{ifname}: no neighbor although the interface is up -> EIGRP-layer issue. "
                 f"Compare AS numbers, authentication, K-values and subnet masks with the far end.")

    for r in parse_topology(call("get_eigrp_topology_information", device=device, quiet=True)):
        if r["active"]:
            note(f'{r["prefix"]}: ACTIVE for {r.get("active_time")} -- {r.get("sia_status") or "stuck-in-active risk"}'
                 + ("; no successor installed, traffic is being dropped" if r["successors"] == "(none)" else ""))

    downs = [e for e in parse_events(call("get_eigrp_interface_events", device=device, quiet=True))
             if "is down" in (e.get("message") or "") or "SIA" in (e.get("facility") or "")]
    for e in sorted(downs, key=lambda e: e.get("timestamp") or "")[-5:]:
        note(f'event {e["timestamp"]}: {e["message"]}')

    if len(findings) <= 2:
        note("Nothing anomalous found -- neighbors up, no active routes, no down events.")
    return findings


_ = triage(DEVICE)""")

md("""## 8. Scenarios, and things to watch out for

### Fixture scenarios

| `DEVICE` | What it exercises |
|---|---|
| `cat8000v-0` | Gi0/2 shut, peer 10.0.13.3 gone, `192.168.30.0/24` stuck-in-active with no successor |
| `cat8000v-1` | Healthy: two peers up, all routes passive, one prefix with a feasible successor |
| `cat8000v-99` | Unknown device — every call fails, which is what a wrong device name looks like |

Change `DEVICE` in section 0 and re-run, or just call `triage("cat8000v-1")`.

### Caveats

**The EIGRP tool functions are stubs.** `scripts/eigrp_tools.py` infers its
`DefaultApi` method names from the IS-IS module's shape; they have not been
confirmed against a real pyATS server. Fixture mode never imports that file, so
a clean run here says nothing about whether live calls work. Verify the method
names before trusting `MODE = "live"`.

**The parsers assume the genie-style nesting** shown in the fixtures. A
different server shape means adjusting the four `parse_*` functions; everything
downstream reads their flat output.

**There is no device-resolver tool.** Use device names exactly as given. If a
call fails, say the name may be wrong — don't try variations, since a
plausible-but-wrong name can return another device's data and send you down the
wrong path entirely.

**Known fixture wrinkle:** peer `10.0.13.3` sits on `10.0.13.0/30`, where `.3`
is the broadcast address — that adjacency couldn't exist on real gear. It's an
artifact of the mock data, not a real-world pattern.""")

nb = {
    "cells": [
        {"cell_type": t, "metadata": {}, "source": s.split("\n")}
        if t == "markdown" else
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.split("\n")}
        for t, s in cells
    ],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
# nbformat wants newline-terminated lines except the last
for c in nb["cells"]:
    c["source"] = [l + "\n" for l in c["source"][:-1]] + [c["source"][-1]]

out = "/sessions/wizardly-cool-ptolemy/mnt/outputs/eigrp-troubleshoot/notebooks/eigrp_troubleshooting.ipynb"
with open(out, "w") as f:
    json.dump(nb, f, indent=1)
print("wrote", out, "-", len(nb["cells"]), "cells")
