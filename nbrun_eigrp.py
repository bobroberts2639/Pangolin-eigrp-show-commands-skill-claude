import json, sys, io, contextlib, traceback
nb = json.load(open("/sessions/wizardly-cool-ptolemy/mnt/outputs/eigrp-troubleshoot/notebooks/eigrp_troubleshooting.ipynb"))
cells = [ "".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code" ]
ns = {"__name__":"__main__"}
fails = 0
for i, src in enumerate(cells):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"<cell-{i}>", "exec"), ns)
        out = buf.getvalue()
        print(f"===== CELL {i} OK =====")
        print(out.rstrip()[:1800])
    except Exception:
        fails += 1
        print(f"===== CELL {i} FAILED =====")
        print(buf.getvalue()[-500:])
        traceback.print_exc()
print("\n\n########## failures:", fails, "##########")
