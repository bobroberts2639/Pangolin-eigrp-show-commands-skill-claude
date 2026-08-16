"""
EIGRP-specific pyATS API tools.

STATUS: STUBBED. Unlike scripts/interface_tools.py (ported verbatim from
the user's pyats_interface_status_tools.py), the four functions below were
written to mirror the shape of the real pyats_isis_tools.py -- same
ApiClient/Configuration/DefaultApi boilerplate, same docstring style --
but the underlying `DefaultApi` method names and their exact parameters
have NOT been confirmed against a real pyATS API server. Before relying
on this skill against live gear, check that DefaultApi actually exposes:

    get_eigrp_neighbors(device_name=...)
    get_eigrp_interface_information(device_name=...)
    get_eigrp_topology_information(device_name=...)
    get_eigrp_interface_events(device_name=...)

and fix the method names / add parameters (e.g. an AS number or VRF) if
the server's OpenAPI spec differs. Fixture-mode testing
(`pyats_cli.py --fixture-dir`) does not exercise this file at all, so a
passing fixture run says nothing about whether these calls are correct.

Each function makes a read-only REST call against a pyATS API server
(reachable via the PYATS_API_SERVER environment variable) using the
generated `pyats_client` OpenAPI client.

These functions are not meant to be imported and called from arbitrary
Python -- use scripts/pyats_cli.py as the entry point so device/interface
name handling and JSON serialization stay consistent.
"""

import os

from pyats_client import ApiClient, Configuration
from pyats_client.api.default_api import DefaultApi

PYATS_SERVER = os.environ.get("PYATS_API_SERVER")
configuration = Configuration(host=PYATS_SERVER)


def get_eigrp_interface_information(device_name: str):
    """
    Retrieves the interfaces participating in EIGRP on a given device,
    along with the autonomous system / process number they belong to.

    Use this to establish whether EIGRP is configured where the user
    thinks it is, before treating a missing neighbor as a protocol fault.

    Args:
        device_name (str): The exact device name as known to the pyATS
            API server (e.g. "cat8000v-0"). There is currently no
            device-resolver tool -- use the name exactly as given by the
            user or as seen in prior tool output.

    Returns:
        dict: EIGRP interface information, keyed by autonomous system
            number and then by interface name.
    """
    with ApiClient(configuration) as api_client:
        api_instance = DefaultApi(api_client)
        return api_instance.get_eigrp_interface_information(
            device_name=device_name
        )


def get_eigrp_neighbors(device_name: str):
    """
    Retrieves the EIGRP neighbors (peers) for a given device: peer
    address, the local interface the adjacency formed over, hold time,
    uptime, and queue count.

    Like the IS-IS equivalent, this reflects the device's live neighbor
    table -- a neighbor that has gone down is simply absent rather than
    listed with a "down" state. An expected peer missing from this
    result is itself the signal.

    Args:
        device_name (str): The exact device name as known to the pyATS
            API server.

    Returns:
        dict: A dictionary containing the EIGRP neighbor information.
    """
    with ApiClient(configuration) as api_client:
        api_instance = DefaultApi(api_client)
        return api_instance.get_eigrp_neighbors(device_name=device_name)


def get_eigrp_topology_information(device_name: str):
    """
    Retrieves the EIGRP topology table for a given device: per-prefix
    successors and feasible successors, composite metric / feasible
    distance, reported distance, and the DUAL state of each route
    (passive vs. active).

    This is the EIGRP-specific diagnostic surface that has no IS-IS/OSPF
    analogue. A route stuck in the "active" state (stuck-in-active, SIA)
    means DUAL sent a query and never got a reply from every peer, which
    points at a slow/unreachable neighbor or a query-scope problem rather
    than at the local interface.

    Args:
        device_name (str): The exact device name as known to the pyATS
            API server.

    Returns:
        dict: A dictionary containing the EIGRP topology table.
    """
    with ApiClient(configuration) as api_client:
        api_instance = DefaultApi(api_client)
        return api_instance.get_eigrp_topology_information(
            device_name=device_name
        )


def get_eigrp_interface_events(device_name: str):
    """
    Retrieves EIGRP interface/adjacency events for a given device --
    neighbor up/down transitions, retry-limit expiries, SIA events.

    Args:
        device_name (str): The exact device name as known to the pyATS
            API server.

    Returns:
        dict: A dictionary containing the EIGRP interface events.
    """
    with ApiClient(configuration) as api_client:
        api_instance = DefaultApi(api_client)
        return api_instance.get_eigrp_interface_events(device_name=device_name)
