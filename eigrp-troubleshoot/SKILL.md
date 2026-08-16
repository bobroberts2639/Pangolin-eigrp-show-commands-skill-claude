---
name: eigrp-troubleshoot
description: Diagnose EIGRP (Enhanced Interior Gateway Routing Protocol) issues on Cisco network devices -- down or missing neighbors/peers, interfaces not participating in EIGRP, AS/process number mismatches, stuck-in-active (SIA) routes, missing successors or feasible successors, unexpected metric/path selection -- by querying a live pyATS API server for the EIGRP neighbor table, EIGRP interface state, the DUAL topology table, and interface config/event history. Use this whenever the user mentions EIGRP in a networking context, asks to check or troubleshoot EIGRP neighbors, adjacencies or peerings on a named device, or describes symptoms like "EIGRP neighbor is down", "peer won't come up", "route is stuck in active", "SIA", "no feasible successor", "traffic is taking the wrong EIGRP path", or "is EIGRP even configured on this box." Also use it for general Cisco interface health checks (admin/oper status, config, events) even without an explicit EIGRP angle, since the same read-only tool set covers both.
---

# EIGRP Troubleshooting

Diagnose EIGRP routing problems on network devices by querying a pyATS
API server. This replaces an older LangGraph/OpenAI-based agent with the
same underlying tools -- you (Claude) now run the tool calls and do the
reasoning directly, no second LLM involved.

## Before you start

This skill requires a `PYATS_API_SERVER` environment variable pointing at
a running pyATS API server, and the `pyats_client` Python package
installed in the environment `scripts/pyats_cli.py` runs in. If either is
missing, calls will fail with a clear JSON error (`"ok": false`) --
surface that to the user directly rather than retrying or fabricating
data. If you don't have a live server available (e.g. you're testing),
pass `--fixture-dir` to `pyats_cli.py` to run against mock data instead
-- see `evals/fixtures/`.

All tools here are **read-only**. Nothing in this skill pushes
configuration to a device. If a user asks you to *fix* something (not
just diagnose it), say so explicitly -- that's out of scope.

## How to call a tool

Every tool is invoked through one CLI, from the `scripts/` directory:

```bash
python pyats_cli.py <function_name> --device <device_name> [--interface <name>] [--interfaces <name1> <name2> ...]
```

It always prints one JSON object: `{"ok": true, "result": ...}` on
success, or `{"ok": false, "error": "...", "error_type": "..."}` on
failure. Check `"ok"` before trusting `"result"`.

Full tool list and when to use each one: `references/eigrp_playbook.md`.
Read that file before your first tool call on a new request. It covers
the diagnostic order (is EIGRP configured here at all -> neighbor table
-> physical/L1-L2 check -> DUAL topology table -> events), the fact that
`get_eigrp_neighbors` only returns neighbors that are currently up (down
ones are simply absent, not flagged), how to read stuck-in-active routes,
and how to expand interface shorthand like "Gi0/1" into the full name the
API expects.

Two things worth carrying in your head before you even open the playbook,
because they shape which tool you reach for first:

- **A missing neighbor is not automatically an EIGRP problem.** Check
  whether the interface is physically up (`verify_interface_state_up`)
  before theorizing about protocol config -- otherwise you can spend
  several calls diagnosing a shut interface.
- **EIGRP's distinctive failures live in the topology table, not the
  neighbor table.** Complaints about routes -- missing prefixes, wrong
  path, slow convergence, adjacencies that reset for no visible link
  reason -- point at `get_eigrp_topology_information` and stuck-in-active
  behavior, which has no IS-IS/OSPF equivalent.

## Device names

There is no device-lookup/resolver tool. Use the device name exactly as
the user provides it. If a call fails or returns empty, tell the user the
device name may not match what the pyATS server knows it as -- don't
guess variations.

## Answering

Once you've gathered what you need, give a concise, professional answer
aimed at a network engineer: what you checked, what you found, and what
it means -- grounded only in what the tools actually returned. Don't
state a fact (an IP, an interface name, an AS number, a status) that
didn't come from a tool call.
