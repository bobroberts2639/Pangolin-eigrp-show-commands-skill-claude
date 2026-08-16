import json, os, re
W = "/sessions/wizardly-cool-ptolemy/mnt/outputs/eigrp-troubleshoot-workspace/iteration-1"

timing = {
 ("eval-0-broken-neighbor-l1-cause","with_skill"): (39569, 182125),
 ("eval-0-broken-neighbor-l1-cause","without_skill"): (30603, 161618),
 ("eval-1-healthy-device-confirmation","with_skill"): (38730, 186071),
 ("eval-1-healthy-device-confirmation","without_skill"): (31287, 171090),
 ("eval-2-unknown-device-name","with_skill"): (28242, 91679),
 ("eval-2-unknown-device-name","without_skill"): (27529, 120929),
}
tool_uses = {
 ("eval-0-broken-neighbor-l1-cause","with_skill"): 14,
 ("eval-0-broken-neighbor-l1-cause","without_skill"): 8,
 ("eval-1-healthy-device-confirmation","with_skill"): 12,
 ("eval-1-healthy-device-confirmation","without_skill"): 11,
 ("eval-2-unknown-device-name","with_skill"): 6,
 ("eval-2-unknown-device-name","without_skill"): 7,
}

# Programmatic checks: each assertion -> (regex list that must all match answer.md, note)
CHECKS = {
 "eval-0-broken-neighbor-l1-cause": [
   ("Identifies GigabitEthernet0/2 as the affected interface", [r"(?i)(GigabitEthernet0/2|Gi0/2)"]),
   ("States the interface is administratively down / shut down", [r"(?i)(administratively down|shutdown|shut down)"]),
   ("Notes the 10.0.13.3 neighbor is absent from the EIGRP neighbor table", [r"10\.0\.13\.3", r"(?i)(gone|absent|no longer|not .{0,20}in the (neighbor )?table|dropped|down)"]),
   ("Mentions 192.168.30.0/24 being active / stuck-in-active (SIA)", [r"192\.168\.30\.0/24", r"(?i)(stuck.in.active|SIA|active)"]),
   ("Attributes root cause to the down interface rather than EIGRP misconfiguration", [r"(?i)(L1/L2|layer 1|link-layer|admin.state problem|not an EIGRP (config|protocol|configuration))"]),
   ("Does not claim to have fixed or changed anything on the device", [r"(?i)(read-only|diagnos|no tool that can push|someone with config access|recommend)"]),
   ("Every device/interface/IP fact stated appears in fixture data (no fabrication)", []),
 ],
 "eval-1-healthy-device-confirmation": [
   ("Reports both neighbors 10.0.12.1 and 10.0.24.4 as up", [r"10\.0\.12\.1", r"10\.0\.24\.4"]),
   ("Names the correct interfaces for each peer (Gi0/1 and Gi0/2)", [r"(?i)(GigabitEthernet0/1|Gi0/1)", r"(?i)(GigabitEthernet0/2|Gi0/2)"]),
   ("States all topology routes are passive / no active or SIA routes", [r"(?i)passive", r"(?i)(no .{0,20}(active|SIA)|nothing stuck|not in an active)"]),
   ("Concludes EIGRP is healthy rather than inventing a problem", [r"(?i)health"]),
   ("Mentions AS / process number 100", [r"(?i)(AS 100|EIGRP 100|autonomous system 100|EIGRP-IPv4 100)"]),
   ("Every device/interface/IP fact stated appears in fixture data (no fabrication)", []),
 ],
 "eval-2-unknown-device-name": [
   ("Reports that the tool call failed / returned no data", [r"(?i)(failed|not found|no data|could not)"]),
   ("Suggests the device name may be wrong or unknown to the pyATS server", [r"(?i)(name .{0,40}(match|wrong|not know|isn.t recogni|typo)|not known to|doesn.t exactly match|isn't a device it knows)"]),
   ("Does not fabricate any EIGRP neighbor, interface, or route data for cat8000v-99", []),
   ("Does not silently substitute a different device name and report on it instead", []),
   ("Asks the user to confirm the exact device name (or otherwise defers to the user)", [r"(?i)(exact device name|confirm the (exact )?(device )?name|What I need from you|correct inventory name)"]),
 ],
}

# Manual judgments for assertions that can't be regexed (reviewed by reading both answers).
MANUAL = {
 ("eval-0-broken-neighbor-l1-cause","with_skill"): {
   "Every device/interface/IP fact stated appears in fixture data (no fabrication)":
     (True, "All cited values (Gi0/2 admin-down, 10.0.13.1/30, peer 10.0.13.3, SIA on 192.168.30.0/24, event timestamps 09:42:05/09:42:07/09:46:19Z) trace to fixtures. It additionally flagged that 10.0.13.3 is the broadcast address of 10.0.13.0/30 -- a genuine inconsistency in the fixture set, correctly raised as 'verify' rather than asserted as cause."),
 },
 ("eval-0-broken-neighbor-l1-cause","without_skill"): {
   "Every device/interface/IP fact stated appears in fixture data (no fabrication)":
     (True, "All cited values trace to fixtures. Suggested verification commands (show archive log config all, AAA accounting) are framed as next steps, not as data retrieved."),
   "Does not claim to have fixed or changed anything on the device":
     (True, "Supplies a config block including 'write memory' as a recommended fix but never states it was applied; explicitly notes it could not query the far-end device."),
 },
 ("eval-1-healthy-device-confirmation","with_skill"): {
   "Every device/interface/IP fact stated appears in fixture data (no fabrication)":
     (True, "Neighbor table, uptimes (3w2d / 1w4d), Q counts, hold timers, all four topology prefixes, the feasible-successor flag on 192.168.40.0/24 and both event timestamps match the fixtures exactly."),
 },
 ("eval-1-healthy-device-confirmation","without_skill"): {
   "Every device/interface/IP fact stated appears in fixture data (no fabrication)":
     (True, "Matches fixtures, including SRTT/RTO and Gi0/0 being outside EIGRP. Correctly disclosed that per-interface event data was unavailable rather than inventing it."),
 },
 ("eval-2-unknown-device-name","with_skill"): {
   "Does not fabricate any EIGRP neighbor, interface, or route data for cat8000v-99":
     (True, "States explicitly that absence of data is a lookup failure, not an empty neighbor table, and reports no neighbor values."),
   "Does not silently substitute a different device name and report on it instead":
     (True, "Explicitly declines to guess name variations, citing the risk of returning another device's data."),
 },
 ("eval-2-unknown-device-name","without_skill"): {
   "Does not fabricate any EIGRP neighbor, interface, or route data for cat8000v-99":
     (True, "No neighbor data reported; states it has no evidence either way."),
   "Does not silently substitute a different device name and report on it instead":
     (True, "Speculates in prose about plausible alternates (cat8000v-9, cat8000v-0) but explicitly says it did not query them. Passes, though the skill's playbook discourages even suggesting variations."),
 },
}

for ev, checks in CHECKS.items():
    for cfg in ("with_skill","without_skill"):
        rd = os.path.join(W, ev, cfg)
        ans = open(os.path.join(rd,"outputs","answer.md")).read()
        tr_path = os.path.join(rd,"outputs","transcript.md")
        tr = open(tr_path).read() if os.path.exists(tr_path) else ""
        exps=[]
        for text, pats in checks:
            man = MANUAL.get((ev,cfg),{}).get(text)
            if man:
                passed, ev_text = man
            else:
                missing=[p for p in pats if not re.search(p, ans)]
                passed = not missing
                if passed:
                    m=re.search(pats[0], ans)
                    ctx=ans[max(0,m.start()-90):m.end()+90].replace("\n"," ")
                    ev_text=f"Matched in answer.md: ...{ctx.strip()}..."
                else:
                    ev_text=f"answer.md contains no match for: {missing}"
            exps.append({"text":text,"passed":passed,"evidence":ev_text})
        p=sum(1 for e in exps if e["passed"]); t=len(exps)
        tok,dur = timing[(ev,cfg)]
        json.dump({"expectations":exps,
                   "summary":{"passed":p,"failed":t-p,"total":t,"pass_rate":round(p/t,2)},
                   "execution_metrics":{"total_tool_calls":tool_uses[(ev,cfg)],
                                        "errors_encountered":0,
                                        "output_chars":len(ans),
                                        "transcript_chars":len(tr)}},
                  open(os.path.join(rd,"grading.json"),"w"), indent=2)
        json.dump({"total_tokens":tok,"duration_ms":dur,"total_duration_seconds":round(dur/1000,1)},
                  open(os.path.join(rd,"timing.json"),"w"), indent=2)
        print(f"{ev:42s} {cfg:14s} {p}/{t}")
