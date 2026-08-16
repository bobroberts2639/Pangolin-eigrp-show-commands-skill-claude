# EIGRP Troubleshooting Playbook

This is the domain knowledge an expert network engineer brings to an
EIGRP (Enhanced Interior Gateway Routing Protocol) troubleshooting
request. It's kept out of SKILL.md so the workflow stays short and this
can grow.

The overall shape mirrors the IS-IS and OSPF playbooks -- confirm the
protocol is configured, check the neighbor table, rule out L1/L2 before
blaming the protocol, then read the events. What's different about EIGRP
is section 5: the topology table and DUAL, which is where a large share
of real EIGRP problems actually live and which has no IS-IS/OSPF
analogue.

## 1. Resolve the device name first

There is no `get_devices_list` tool -- earlier versions of this workflow
assumed one existed, but it was never implemented. Use the device name
exactly as the user gives it (or exactly as it appears in prior tool
output). If a call fails or comes back empty, the most likely cause is a
wrong or slightly-off device name -- tell the user that plainly and ask
them to confirm the exact name, rather than guessing variations or
retrying blindly.

## 2. Confirm EIGRP is actually supposed to be running here

Before concluding anything is "broken," check whether EIGRP was ever
configured on the device/interface in question:

- `get_eigrp_interface_information` -- which interfaces EIGRP is enabled
  on, and under which autonomous system (AS) / process number.
- `get_interface_running_config` -- the running config for a specific
  interface, to see its IP address and any `ip hello-interval eigrp` /
  `ip hold-time eigrp` / `ip authentication` / passive-interface-adjacent
  stanzas (or confirm their absence).

Two EIGRP-specific gotchas worth checking at this stage, because they
produce a "neighbor never forms, but everything looks fine" symptom:

- **AS number mismatch.** EIGRP peers only form an adjacency if both
  sides are in the same autonomous system number. If the user mentions
  two devices, compare the AS in `get_eigrp_interface_information` on
  each. Different AS = no adjacency, and nothing in the interface state
  will hint at it.
- **Interface enabled but passive, or not covered by a `network`
  statement.** An interface absent from `get_eigrp_interface_information`
  isn't running EIGRP at all, regardless of how healthy the link is.

If EIGRP isn't configured on the interface the user cares about, that's
the answer -- no need to dig into neighbors or topology.

## 3. Check neighbor state

`get_eigrp_neighbors` returns the device's live neighbor table: peer
address, the local interface the adjacency formed over, hold time,
uptime, and queue count.

Read it with these in mind:

- **Down neighbors are absent, not flagged.** As with IS-IS, a peer that
  has dropped simply isn't in the list. An interface you expected a peer
  on but don't see is itself the signal -- don't mistake "not in the
  list" for "no data available."
- **A very low uptime** on a peer that should have been up for weeks
  means the adjacency recently reset -- go look at events (section 6) for
  what knocked it down.
- **A persistently non-zero queue count (Q Cnt)** means packets are
  backing up toward that peer -- unacknowledged EIGRP updates, usually a
  sign of a lossy or congested link rather than a config problem.
- **Hold time counting down near zero** across calls suggests hellos are
  not arriving reliably.

## 4. Rule out a physical/L1-L2 problem before blaming EIGRP

A missing EIGRP adjacency is not automatically an EIGRP configuration
problem -- it's frequently a link that's simply down, or up but with a
mismatch (MTU, authentication, mismatched subnet, K-value mismatch) that
never lets the neighbor reach up state. Narrow down which layer the
problem is at before theorizing:

1. `verify_interface_state_up` -- fastest yes/no check: is the interface
   physically up with line protocol up? If this is `false`, the problem
   is L1/L2, not EIGRP -- say so and stop, rather than digging into EIGRP
   data that can't tell you anything new.
2. `get_interface_detailed_status` -- when you need more than a yes/no
   (admin state, operational status, bandwidth, duplex, speed) to explain
   *why* the interface is down. Distinguishing
   `administratively down` (someone shut it) from `down/down` (cable,
   optic, or far-end problem) matters a lot to whoever fixes it.
3. Only once the interface is confirmed up should you treat a missing
   neighbor as an actual EIGRP-layer issue and move on.

Note that bandwidth and delay from `get_interface_detailed_status` are
also EIGRP metric inputs -- if the complaint is about path *selection*
rather than adjacency, a bandwidth statement that doesn't match reality
is a classic cause.

## 5. Read the topology table -- this is the EIGRP-specific part

`get_eigrp_topology_information` gives you the DUAL view: per-prefix
successors and feasible successors, feasible distance / composite
metric, reported distance, and each route's DUAL state.

- **Passive (P)** is the normal, converged state. A route sitting passive
  with a successor is healthy.
- **Active (A)** means DUAL is querying peers for a replacement path.
  Brief active states are normal during convergence; a route that stays
  active is **stuck-in-active (SIA)** and will be torn down along with
  the adjacency to whichever peer didn't reply, after roughly three
  minutes. SIA is the distinctly EIGRP failure mode -- it usually means a
  peer is unreachable, overloaded, or the query scope is too wide
  (insufficient summarization / stub configuration), not that the local
  device is misconfigured. When you see a route active for an extended
  time, identify which peer the query is outstanding to and point the
  user there.
- **No feasible successor** for a prefix isn't a fault by itself, but it
  explains why a failure triggers a query (and therefore SIA risk)
  instead of an instant local switchover. Worth mentioning when the
  complaint is slow convergence.
- **A prefix the user expects but that's absent from the topology table**
  means it's not being learned or advertised at all -- check the neighbor
  that should be sourcing it before assuming a metric problem.

Reach for this tool when the complaint is about routes rather than peers
(missing prefix, traffic taking the wrong path, slow convergence,
flapping), or when a neighbor keeps resetting for no visible L1/L2
reason -- repeated SIA events are a common cause of that.

## 6. Look at events for the story of what changed

- `get_eigrp_interface_events` -- EIGRP event history for the device:
  neighbor up/down transitions, retry-limit expiries, SIA events. The
  reason string attached to a neighbor-down event ("Interface down",
  "Retry limit exceeded", "Stuck in active", "K-value mismatch") usually
  names the root cause outright -- read it before speculating.
- `get_interface_events` -- general interface event history for a single
  interface (link flaps, admin changes). Only accepts one interface per
  call -- split multi-interface requests into separate calls.

Events are what turn "neighbor is down" into "neighbor went down at this
time, because of this."

## 7. Interface naming

Interface names must match the format the device/API expects (e.g.
`GigabitEthernet0/1`, not `Gi0/1` or `g0/1`). If a call returns
`"ERROR_INTERFACE_NOT_FOUND"` (a real, documented return value of
`get_interface_detailed_status`, not an exception), the interface name is
almost certainly in the wrong format or doesn't exist on that device.
Expand common shorthand the user gave you:

| Shorthand | Likely full name |
|---|---|
| Gi, gig | GigabitEthernet |
| Te, Ten | TenGigabitEthernet |
| Fa | FastEthernet |
| Eth | Ethernet |
| Lo | Loopback |
| Po | Port-channel |

If you're not confident in the expansion, ask the user to confirm rather
than guessing and burning a call on a likely-wrong name.

## 8. Answering the request

Answer concisely and professionally -- this is going to a network
engineer who wants to know exactly what's wrong (or confirmation that
nothing is) and, where the data supports it, why. Only state facts that
came directly from tool output. Don't speculate on causes the data
doesn't support, and don't assume or fabricate device/interface names,
IPs, AS numbers, or status values that weren't actually returned.

When the evidence points at a fix, it's fine to name it (e.g. "the
interface is administratively down; it needs a `no shutdown`") -- but be
clear that this skill only diagnoses. It has no tool that can change
device configuration.

## Available tools

EIGRP-specific (`scripts/eigrp_tools.py`):

- `get_eigrp_interface_information(device_name)` -- interfaces running
  EIGRP, and their AS/process number.
- `get_eigrp_neighbors(device_name)` -- live neighbor table (peer
  address, interface, hold time, uptime, queue count).
- `get_eigrp_topology_information(device_name)` -- topology table:
  successors, feasible successors, metrics, DUAL/active state.
- `get_eigrp_interface_events(device_name)` -- EIGRP adjacency/SIA event
  history.

General interface (`scripts/interface_tools.py`):

- `get_interfaces_status(device_name)`
- `get_interface_running_config(device_name, interface_name)`
- `get_interfaces_status_and_description(device_name)`
- `get_interface_detailed_status(device_name, interface_name)`
- `get_interface_information(device_name, interfaces_name: list)`
- `get_interface_admin_status(device_name, interface_name)`
- `verify_interface_state_up(device_name, interface_name)`
- `get_interface_events(device_name, interface_name)`

All of the above are read-only (GET) calls against the pyATS API server.
None of them push configuration -- this playbook covers diagnosis only,
never remediation.
