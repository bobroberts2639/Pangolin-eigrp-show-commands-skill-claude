import json, os
D = "/sessions/wizardly-cool-ptolemy/mnt/outputs/eigrp-troubleshoot/evals/fixtures"
os.makedirs(D, exist_ok=True)

def w(name, obj):
    with open(os.path.join(D, name), "w") as f:
        json.dump(obj, f, indent=2)

# ---------------- Scenario 1: cat8000v-0, broken neighbor (Gi0/2 admin down) ----------------

w("get_eigrp_interface_information__cat8000v-0.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"name": "EIGRP-IPv4", "eigrp_interface": {
    "GigabitEthernet0/1": {"peers": 1, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 8, "multicast_flow_timer": 50, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": False},
    "GigabitEthernet0/2": {"peers": 0, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 0, "multicast_flow_timer": 50, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": False},
    "Loopback0": {"peers": 0, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 0, "multicast_flow_timer": 0, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": True}
  }}}}}}}})

w("get_eigrp_neighbors__cat8000v-0.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"eigrp_interface": {
    "GigabitEthernet0/1": {"eigrp_nbr": {"10.0.12.2": {
      "peer_handle": 0, "hold": 12, "uptime": "3w2d", "srtt": 0.008, "rto": 100, "q_cnt": 0, "last_seq_number": 148,
      "nbr_sw_ver": {"os_majorver": 23, "os_minorver": 0, "tlv_majorrev": 2, "tlv_minorrev": 0}}}}
  }}}}}}}})

w("get_eigrp_topology_information__cat8000v-0.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"routes": {
    "10.0.12.0/30": {"code": "P", "active": False, "feasible_distance": 2816, "known_via": "connected", "nexthop": {"outgoing_interface": {"GigabitEthernet0/1": {"next_hop": "0.0.0.0", "feasible_distance": 2816, "reported_distance": 0}}}},
    "10.0.13.0/30": {"code": "P", "active": False, "feasible_distance": 2816, "known_via": "connected", "nexthop": {"outgoing_interface": {"GigabitEthernet0/2": {"next_hop": "0.0.0.0", "feasible_distance": 2816, "reported_distance": 0}}}},
    "192.168.10.0/24": {"code": "P", "active": False, "feasible_distance": 130816, "known_via": "eigrp", "nexthop": {"outgoing_interface": {"GigabitEthernet0/1": {"next_hop": "10.0.12.2", "feasible_distance": 130816, "reported_distance": 128256}}}},
    "192.168.30.0/24": {"code": "A", "active": True, "active_time": "00:04:12", "query_origin": "Local origin", "sia_status": "stuck-in-active, awaiting reply from 10.0.13.3", "feasible_distance": 156160, "known_via": "eigrp", "nexthop": {"outgoing_interface": {}}}
  }}}}}}}})

w("get_eigrp_interface_events__cat8000v-0.json", {
  "device": "cat8000v-0",
  "events": [
    {"timestamp": "2026-08-11T09:42:07Z", "severity": 5, "facility": "DUAL", "mnemonic": "NBRCHANGE", "message": "EIGRP-IPv4 100: Neighbor 10.0.13.3 (GigabitEthernet0/2) is down: interface down"},
    {"timestamp": "2026-08-11T09:42:07Z", "severity": 3, "facility": "LINEPROTO", "mnemonic": "UPDOWN", "message": "Line protocol on Interface GigabitEthernet0/2, changed state to down"},
    {"timestamp": "2026-08-11T09:46:19Z", "severity": 3, "facility": "DUAL", "mnemonic": "SIA", "message": "EIGRP-IPv4 100: Route 192.168.30.0/24 stuck-in-active state, cleaning up"},
    {"timestamp": "2026-07-19T14:03:55Z", "severity": 5, "facility": "DUAL", "mnemonic": "NBRCHANGE", "message": "EIGRP-IPv4 100: Neighbor 10.0.12.2 (GigabitEthernet0/1) is up: new adjacency"}
  ]})

w("verify_interface_state_up__cat8000v-0__GigabitEthernet0_2.json", False)
w("verify_interface_state_up__cat8000v-0__GigabitEthernet0_1.json", True)

w("get_interface_detailed_status__cat8000v-0__GigabitEthernet0_2.json", {
  "GigabitEthernet0/2": {"enabled": False, "oper_status": "down", "line_protocol": "down", "admin_state": "administratively down", "description": "to cat8000v-2 Gi0/2", "bandwidth": 1000000, "delay": 10, "duplex_mode": "auto", "port_speed": "auto", "mtu": 1500, "mac_address": "0050.56bf.1a02", "ipv4": {"10.0.13.1/30": {"ip": "10.0.13.1", "prefix_length": "30"}}, "last_input": "00:29:41", "last_output": "00:29:41"}})

w("get_interface_detailed_status__cat8000v-0__GigabitEthernet0_1.json", {
  "GigabitEthernet0/1": {"enabled": True, "oper_status": "up", "line_protocol": "up", "admin_state": "up", "description": "to cat8000v-1 Gi0/1", "bandwidth": 1000000, "delay": 10, "duplex_mode": "full", "port_speed": "1000mbps", "mtu": 1500, "mac_address": "0050.56bf.1a01", "ipv4": {"10.0.12.1/30": {"ip": "10.0.12.1", "prefix_length": "30"}}, "last_input": "00:00:01", "last_output": "00:00:00"}})

w("get_interface_admin_status__cat8000v-0__GigabitEthernet0_2.json", "administratively down")

w("get_interface_running_config__cat8000v-0__GigabitEthernet0_2.json", {
  "GigabitEthernet0/2": {"running_config": "interface GigabitEthernet0/2\n description to cat8000v-2 Gi0/2\n ip address 10.0.13.1 255.255.255.252\n negotiation auto\n shutdown\nend"}})

w("get_interface_running_config__cat8000v-0__GigabitEthernet0_1.json", {
  "GigabitEthernet0/1": {"running_config": "interface GigabitEthernet0/1\n description to cat8000v-1 Gi0/1\n ip address 10.0.12.1 255.255.255.252\n negotiation auto\nend"}})

w("get_interface_events__cat8000v-0__GigabitEthernet0_2.json", {
  "device": "cat8000v-0", "interface": "GigabitEthernet0/2",
  "events": [
    {"timestamp": "2026-08-11T09:42:05Z", "facility": "LINK", "mnemonic": "CHANGED", "message": "Interface GigabitEthernet0/2, changed state to administratively down"},
    {"timestamp": "2026-08-11T09:42:07Z", "facility": "LINEPROTO", "mnemonic": "UPDOWN", "message": "Line protocol on Interface GigabitEthernet0/2, changed state to down"},
    {"timestamp": "2026-06-02T11:15:44Z", "facility": "LINEPROTO", "mnemonic": "UPDOWN", "message": "Line protocol on Interface GigabitEthernet0/2, changed state to up"}
  ]})

w("get_interfaces_status__cat8000v-0.json", {
  "GigabitEthernet0/0": {"oper_status": "up", "line_protocol": "up", "enabled": True},
  "GigabitEthernet0/1": {"oper_status": "up", "line_protocol": "up", "enabled": True},
  "GigabitEthernet0/2": {"oper_status": "down", "line_protocol": "down", "enabled": False},
  "Loopback0": {"oper_status": "up", "line_protocol": "up", "enabled": True}})

w("get_interfaces_status_and_description__cat8000v-0.json", {
  "GigabitEthernet0/0": {"status": "up", "protocol": "up", "description": "mgmt"},
  "GigabitEthernet0/1": {"status": "up", "protocol": "up", "description": "to cat8000v-1 Gi0/1"},
  "GigabitEthernet0/2": {"status": "administratively down", "protocol": "down", "description": "to cat8000v-2 Gi0/2"},
  "Loopback0": {"status": "up", "protocol": "up", "description": "router-id"}})

w("get_interface_information__cat8000v-0__GigabitEthernet0_1_GigabitEthernet0_2.json", [
  {"interface": "GigabitEthernet0/1", "oper_status": "up", "line_protocol": "up", "ipv4": "10.0.12.1/30", "bandwidth": 1000000, "delay": 10},
  {"interface": "GigabitEthernet0/2", "oper_status": "down", "line_protocol": "down", "ipv4": "10.0.13.1/30", "bandwidth": 1000000, "delay": 10}])

# ---------------- Scenario 2: cat8000v-1, healthy ----------------

w("get_eigrp_interface_information__cat8000v-1.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"name": "EIGRP-IPv4", "eigrp_interface": {
    "GigabitEthernet0/1": {"peers": 1, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 7, "multicast_flow_timer": 50, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": False},
    "GigabitEthernet0/2": {"peers": 1, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 9, "multicast_flow_timer": 50, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": False},
    "Loopback0": {"peers": 0, "xmit_q_unreliable": 0, "xmit_q_reliable": 0, "mean_srtt": 0, "multicast_flow_timer": 0, "pending_routes": 0, "hello_interval": 5, "hold_timer": 15, "passive": True}
  }}}}}}}})

w("get_eigrp_neighbors__cat8000v-1.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"eigrp_interface": {
    "GigabitEthernet0/1": {"eigrp_nbr": {"10.0.12.1": {"peer_handle": 0, "hold": 13, "uptime": "3w2d", "srtt": 0.007, "rto": 100, "q_cnt": 0, "last_seq_number": 151, "nbr_sw_ver": {"os_majorver": 23, "os_minorver": 0, "tlv_majorrev": 2, "tlv_minorrev": 0}}}},
    "GigabitEthernet0/2": {"eigrp_nbr": {"10.0.24.4": {"peer_handle": 1, "hold": 11, "uptime": "1w4d", "srtt": 0.009, "rto": 100, "q_cnt": 0, "last_seq_number": 97, "nbr_sw_ver": {"os_majorver": 23, "os_minorver": 0, "tlv_majorrev": 2, "tlv_minorrev": 0}}}}
  }}}}}}}})

w("get_eigrp_topology_information__cat8000v-1.json", {
  "eigrp_instance": {"100": {"vrf": {"default": {"address_family": {"ipv4": {"routes": {
    "10.0.12.0/30": {"code": "P", "active": False, "feasible_distance": 2816, "known_via": "connected", "nexthop": {"outgoing_interface": {"GigabitEthernet0/1": {"next_hop": "0.0.0.0", "feasible_distance": 2816, "reported_distance": 0}}}},
    "10.0.24.0/30": {"code": "P", "active": False, "feasible_distance": 2816, "known_via": "connected", "nexthop": {"outgoing_interface": {"GigabitEthernet0/2": {"next_hop": "0.0.0.0", "feasible_distance": 2816, "reported_distance": 0}}}},
    "192.168.10.0/24": {"code": "P", "active": False, "feasible_distance": 128256, "known_via": "connected", "nexthop": {"outgoing_interface": {"Loopback0": {"next_hop": "0.0.0.0", "feasible_distance": 128256, "reported_distance": 0}}}},
    "192.168.40.0/24": {"code": "P", "active": False, "feasible_distance": 130816, "known_via": "eigrp", "nexthop": {"outgoing_interface": {
        "GigabitEthernet0/2": {"next_hop": "10.0.24.4", "feasible_distance": 130816, "reported_distance": 128256},
        "GigabitEthernet0/1": {"next_hop": "10.0.12.1", "feasible_distance": 156160, "reported_distance": 130816, "feasible_successor": True}}}}
  }}}}}}}})

w("get_eigrp_interface_events__cat8000v-1.json", {
  "device": "cat8000v-1",
  "events": [
    {"timestamp": "2026-07-19T14:03:55Z", "severity": 5, "facility": "DUAL", "mnemonic": "NBRCHANGE", "message": "EIGRP-IPv4 100: Neighbor 10.0.12.1 (GigabitEthernet0/1) is up: new adjacency"},
    {"timestamp": "2026-07-30T08:21:10Z", "severity": 5, "facility": "DUAL", "mnemonic": "NBRCHANGE", "message": "EIGRP-IPv4 100: Neighbor 10.0.24.4 (GigabitEthernet0/2) is up: new adjacency"}
  ]})

w("verify_interface_state_up__cat8000v-1__GigabitEthernet0_1.json", True)
w("verify_interface_state_up__cat8000v-1__GigabitEthernet0_2.json", True)

w("get_interface_detailed_status__cat8000v-1__GigabitEthernet0_1.json", {
  "GigabitEthernet0/1": {"enabled": True, "oper_status": "up", "line_protocol": "up", "admin_state": "up", "description": "to cat8000v-0 Gi0/1", "bandwidth": 1000000, "delay": 10, "duplex_mode": "full", "port_speed": "1000mbps", "mtu": 1500, "mac_address": "0050.56bf.2b01", "ipv4": {"10.0.12.2/30": {"ip": "10.0.12.2", "prefix_length": "30"}}, "last_input": "00:00:00", "last_output": "00:00:01"}})

w("get_interface_detailed_status__cat8000v-1__GigabitEthernet0_2.json", {
  "GigabitEthernet0/2": {"enabled": True, "oper_status": "up", "line_protocol": "up", "admin_state": "up", "description": "to cat8000v-4 Gi0/2", "bandwidth": 1000000, "delay": 10, "duplex_mode": "full", "port_speed": "1000mbps", "mtu": 1500, "mac_address": "0050.56bf.2b02", "ipv4": {"10.0.24.2/30": {"ip": "10.0.24.2", "prefix_length": "30"}}, "last_input": "00:00:01", "last_output": "00:00:00"}})

w("get_interface_running_config__cat8000v-1__GigabitEthernet0_1.json", {
  "GigabitEthernet0/1": {"running_config": "interface GigabitEthernet0/1\n description to cat8000v-0 Gi0/1\n ip address 10.0.12.2 255.255.255.252\n negotiation auto\nend"}})

w("get_interfaces_status__cat8000v-1.json", {
  "GigabitEthernet0/0": {"oper_status": "up", "line_protocol": "up", "enabled": True},
  "GigabitEthernet0/1": {"oper_status": "up", "line_protocol": "up", "enabled": True},
  "GigabitEthernet0/2": {"oper_status": "up", "line_protocol": "up", "enabled": True},
  "Loopback0": {"oper_status": "up", "line_protocol": "up", "enabled": True}})

w("get_interfaces_status_and_description__cat8000v-1.json", {
  "GigabitEthernet0/0": {"status": "up", "protocol": "up", "description": "mgmt"},
  "GigabitEthernet0/1": {"status": "up", "protocol": "up", "description": "to cat8000v-0 Gi0/1"},
  "GigabitEthernet0/2": {"status": "up", "protocol": "up", "description": "to cat8000v-4 Gi0/2"},
  "Loopback0": {"status": "up", "protocol": "up", "description": "router-id"}})

# Scenario 3 (cat8000v-99 / wrong device name): deliberately NO fixtures on disk,
# so every call returns {"ok": false, ...} the way a wrong device name would.

print("wrote", len(os.listdir(D)), "fixtures")
