"""Push the current gripper into Full Assembly/ and re-check the whole arm (Vyom + Claude, 2026-12-23).

Full Assembly/ was put together by hand (f46f59d) and holds its OWN copies of the gripper parts,
so a change to tools/cad/build_gripper.py does not reach it - after D30 those copies were still
module 1.5. This script regenerates them in place, keeping the file names the assembly already
references (its components are modelled in place, so there are no mates to break), rebuilds
Full Assembly.SLDASM, runs interference detection over the whole arm, refreshes the two preview
images and mass_properties.json, and leaves the assembly open for a look.

Run with SolidWorks installed:   py tools/cad/update_full_assembly.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import win32com.client as w
from win32com.client import gencache

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_gripper as g          # noqa: E402

FULL_DIR = g.OUT / "Full Assembly"
ASM = FULL_DIR / "Full Assembly.SLDASM"
GRIPPER_PARTS = ("Gripper Body", "Gripper Pinion", "Gripper Rack", "Gripper Fingers",
                 "Gripper Thumb", "Gripper Cover")


def close_ours(sw):
    """Close only the documents this script is about to rewrite - never other open work."""
    ours = {str(FULL_DIR / f"{n}.SLDPRT").lower() for n in GRIPPER_PARTS}
    ours |= {str(FULL_DIR / n).lower() for n in ("Full Assembly.SLDASM", "Gripper.SLDASM")}
    ours |= {str(g.GRIPPER_DIR / f"{n}.SLDPRT").lower() for n in GRIPPER_PARTS}
    ours |= {str(g.GRIPPER_DIR / "Gripper.SLDASM").lower()}
    d, titles = sw.GetFirstDocument, []
    while d:
        if (d.GetPathName or "").lower() in ours:
            titles.append(d.GetTitle)
        d = d.GetNext
    for t in titles:
        sw.CloseDoc(t)
    return titles


def main():
    sw = w.Dispatch("SldWorks.Application")
    sw.Visible = True
    tlb = gencache.EnsureModule("{83A33D31-27C5-11CE-BFD4-00400513BB57}", 0, 34, 0)

    print("closing:", close_ours(sw) or "nothing was open")

    # Rebuild the gripper straight into Full Assembly/, under the names it already references.
    keep = g.GRIPPER_DIR
    g.GRIPPER_DIR = FULL_DIR
    try:
        parts = g.build_all(sw, cover=True)   # the Full Assembly carries the Gripper Cover
    finally:
        g.GRIPPER_DIR = keep
    for key, path in parts.items():
        print(f"  wrote {path.name}")

    doc = sw.OpenDoc(str(ASM), 2)
    if doc is None:
        raise RuntimeError(f"could not open {ASM}")
    doc.ForceRebuild3(True)

    found = g.check_interference(tlb, doc)

    mp = doc.GetMassProperties
    mp = mp() if callable(mp) else mp
    props = {"mass_g": round(mp[5] * 1000, 2),
             "com_mm": [round(v * 1000, 2) for v in mp[:3]],
             "vol_cm3": round(mp[3] * 1e6, 2)}
    print("mass properties:", props)
    (FULL_DIR / "mass_properties.json").write_text(json.dumps(props, indent=2) + "\n",
                                                   encoding="utf-8")

    for view, name in (("*Isometric", "Preview iso.jpg"), ("*Right", "Preview side.jpg")):
        doc.ShowNamedView2(view, -1 if view == "*Right" else 7)
        doc.ViewZoomtofit2()
        if not doc.SaveAs(str(FULL_DIR / name)):
            print(f"  WARNING: could not write {name}")
        else:
            print(f"  wrote {name}")

    doc.ShowNamedView2("*Isometric", 7)
    doc.ViewZoomtofit2()
    if not doc.SaveAs(str(ASM)):      # Save3 wants by-ref out args; SaveAs to its own path is fine
        print("  WARNING: assembly did not save")
    print("assembly open:", ASM)
    return 0 if not found else 1


if __name__ == "__main__":
    sys.exit(main())
