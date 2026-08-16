#!/usr/bin/env python3
"""
pyats_cli.py -- single entry point for calling the EIGRP/interface pyATS
tools from the command line, so Claude can run one Bash call per tool
instead of writing throwaway Python each time.

Usage:
    python pyats_cli.py <function_name> --device DEVICE_NAME [options]

Examples:
    python pyats_cli.py get_eigrp_neighbors --device cat8000v-0
    python pyats_cli.py get_eigrp_topology_information --device cat8000v-0
    python pyats_cli.py get_interface_detailed_status --device cat8000v-0 --interface GigabitEthernet0/1
    python pyats_cli.py get_interface_information --device cat8000v-0 --interfaces GigabitEthernet0/0 GigabitEthernet0/1

Offline / mock testing:
    Add --fixture-dir <path> to read canned JSON responses instead of
    calling the real PYATS_API_SERVER. Fixture files must be named:
        <function_name>__<device_name>.json
        <function_name>__<device_name>__<interface_name>.json   (interface names with "/" become "_")
    See evals/fixtures/ for examples. Note that fixture mode never imports
    eigrp_tools.py, so a clean fixture run does not validate the real API
    method names in that (stubbed) module.

Output:
    Always prints a single JSON object to stdout:
        {"ok": true, "result": ...}
        {"ok": false, "error": "...", "error_type": "..."}
    A non-zero exit code is also used on failure, but the JSON body is
    the reliable signal to parse -- check "ok" first.
"""

import argparse
import json
import os
import sys

# function_name -> (module_name, required_positional_args)
# module_name is resolved lazily so fixture-mode never needs pyats_client installed.
REGISTRY = {
    "get_eigrp_interface_information": ("eigrp_tools", ["device_name"]),
    "get_eigrp_neighbors": ("eigrp_tools", ["device_name"]),
    "get_eigrp_topology_information": ("eigrp_tools", ["device_name"]),
    "get_eigrp_interface_events": ("eigrp_tools", ["device_name"]),
    "get_interfaces_status": ("interface_tools", ["device_name"]),
    "get_interface_running_config": ("interface_tools", ["device_name", "interface_name"]),
    "get_interfaces_status_and_description": ("interface_tools", ["device_name"]),
    "get_interface_detailed_status": ("interface_tools", ["device_name", "interface_name"]),
    "get_interface_information": ("interface_tools", ["device_name", "interfaces_name"]),
    "get_interface_admin_status": ("interface_tools", ["device_name", "interface_name"]),
    "verify_interface_state_up": ("interface_tools", ["device_name", "interface_name"]),
    "get_interface_events": ("interface_tools", ["device_name", "interface_name"]),
}


def to_serializable(obj):
    """
    Best-effort conversion of whatever the pyats_client OpenAPI models
    return into plain JSON-safe data. Different OpenAPI generators expose
    different serialization methods, so this tries the common ones in
    order rather than assuming one specific generator.

    NOT YET VERIFIED against a live pyATS API server / real pyats_client
    package (unavailable in this sandbox). If real responses come back
    malformed, check which of these branches is actually firing and
    trim the rest.
    """
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [to_serializable(item) for item in obj]
    if isinstance(obj, dict):
        return {key: to_serializable(value) for key, value in obj.items()}

    # openapi-generator (Java-style) python clients
    if hasattr(obj, "to_dict") and callable(obj.to_dict):
        return to_serializable(obj.to_dict())

    # pydantic v2
    if hasattr(obj, "model_dump") and callable(obj.model_dump):
        return to_serializable(obj.model_dump())

    # pydantic v1 / some dataclasses-as-models
    if hasattr(obj, "dict") and callable(obj.dict):
        try:
            return to_serializable(obj.dict())
        except TypeError:
            pass

    # plain dataclasses or simple objects
    if hasattr(obj, "__dict__"):
        return to_serializable(vars(obj))

    # last resort: string representation, plus a flag so callers know
    # this wasn't a clean structured conversion
    return {"_unserialized_repr": str(obj)}


def load_fixture(fixture_dir, function_name, device_name, interface_name=None):
    fname = f"{function_name}__{device_name}"
    if interface_name:
        fname += "__" + interface_name.replace("/", "_")
    fname += ".json"
    path = os.path.join(fixture_dir, fname)
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"No fixture at {path}. Expected fixture files are named "
            f"<function_name>__<device_name>[__<interface_name>].json"
        )
    with open(path) as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="Call an EIGRP/interface pyATS tool and print JSON.")
    parser.add_argument("function_name", choices=sorted(REGISTRY.keys()))
    parser.add_argument("--device", required=True, help="Exact device name as known to the pyATS API server.")
    parser.add_argument("--interface", help="Interface name, for tools that need a single interface.")
    parser.add_argument("--interfaces", nargs="+", help="List of interface names (get_interface_information only).")
    parser.add_argument("--fixture-dir", help="Read canned JSON responses from this directory instead of calling PYATS_API_SERVER.")
    args = parser.parse_args()

    module_name, required_args = REGISTRY[args.function_name]

    try:
        if args.fixture_dir:
            interface_for_fixture = args.interface
            if "interfaces_name" in required_args and args.interfaces:
                interface_for_fixture = "_".join(args.interfaces)
            result = load_fixture(args.fixture_dir, args.function_name, args.device, interface_for_fixture)
        else:
            if not os.environ.get("PYATS_API_SERVER"):
                raise RuntimeError(
                    "PYATS_API_SERVER is not set. Either export it (pointing at your pyATS API "
                    "server) or pass --fixture-dir to run against mock data."
                )
            import importlib
            module = importlib.import_module(module_name)
            func = getattr(module, args.function_name)

            call_kwargs = {}
            if "device_name" in required_args:
                call_kwargs["device_name"] = args.device
            if "interface_name" in required_args:
                if not args.interface:
                    raise ValueError(f"{args.function_name} requires --interface")
                call_kwargs["interface_name"] = args.interface
            if "interfaces_name" in required_args:
                if not args.interfaces:
                    raise ValueError(f"{args.function_name} requires --interfaces (one or more)")
                call_kwargs["interfaces_name"] = args.interfaces

            raw_result = func(**call_kwargs)
            result = to_serializable(raw_result)

        print(json.dumps({"ok": True, "result": result}, indent=2, default=str))
        return 0

    except Exception as exc:  # noqa: BLE001 -- deliberately broad: this is a CLI boundary
        print(json.dumps({
            "ok": False,
            "error": str(exc),
            "error_type": type(exc).__name__,
        }, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
