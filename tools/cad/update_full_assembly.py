"""Refresh the hand in Full Assembly and re-check the whole arm (Vyom + Claude, 2026-12-23).

The arm's hand is the Hand-1 SUBASSEMBLY, which loads its parts from Arm Human/ - so a gripper
change reaches the Full Assembly through `build_arm_human.py --hand`, not through this script.
Run that first; this script then does the two things that still have to happen by hand:

  * Re-seat the Hand component. build_arm_human builds Hand.SLDASM as a BRAND NEW document, so
    its internal id changes and the Full Assembly's stored reference goes dead - the component
    comes back suppressed (state 5) and neither EditUnsuppress2 nor SetSuppression2 will revive
    it. The fix is to delete the component and insert the file again at the same transform.
  * Re-check the arm, refresh mass_properties.json and the two preview images.

D31 note: Full Assembly/ used to hold its OWN copies of the gripper parts and this script used to
regenerate them. They were never referenced by anything - the hand has always come through the
subassembly - but SolidWorks will not keep two documents of the same name open at once, so those
copies kept hijacking the hand's parts and leaving them suppressed. They are gone; do not add
them back.

Run with SolidWorks installed:   py tools/cad/update_full_assembly.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pythoncom
import win32com.client as w
from win32com.client import gencache

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_gripper as g          # noqa: E402

FULL_DIR = g.OUT / "Full Assembly"
ASM = FULL_DIR / "Full Assembly.SLDASM"
HAND = g.OUT / "Arm Human" / "Hand.SLDASM"


def activate(sw, doc):
    """Make doc the active window.

    ShowNamedView2, ViewZoomtofit2, SaveAs-to-image and every selection act on the ACTIVE
    document, not on the object they are called on. Inserting Hand.SLDASM leaves the hand
    active, so without this the previews come out as pictures of the hand.
    """
    sw.ActivateDoc3(doc.GetTitle, False, 0,
                    w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))


def val(obj, name, *args):
    """Some members of these interfaces bind as properties and some as methods."""
    attr = getattr(obj, name)
    return attr(*args) if callable(attr) else attr


def close_everything(sw):
    """Close every open document, assemblies first (a part held by one will not close).

    Nothing here is hand-authored work in progress: every file this touches is generated. Leaving
    anything open risks the same-name collision described above.
    """
    docs, d = [], sw.GetFirstDocument
    while d:
        docs.append((d.GetTitle, (d.GetPathName or "").lower().endswith(".sldasm")))
        d = d.GetNext
    for title in [t for t, a in docs if a] + [t for t, a in docs if not a]:
        sw.CloseDoc(title)
    return len(docs)


def reseat_hand(tlb, sw, doc):
    """Replace the Hand component with a fresh instance of Hand.SLDASM at the same transform."""
    asm = tlb.IAssemblyDoc(doc._oleobj_)
    old = next((c for c in (tlb.IComponent2(x._oleobj_) for x in asm.GetComponents(True) or [])
                if val(c, "Name2").startswith("Hand")), None)
    if old is None:
        raise RuntimeError("no Hand component in the Full Assembly - nothing to re-seat")
    xform = old.Transform2
    if xform is None:
        raise RuntimeError("could not read the Hand component's transform")
    activate(sw, doc)
    if not old.Select4(False, None, False):
        raise RuntimeError("could not select the Hand component")
    doc.EditDelete()
    if not sw.GetOpenDocumentByName(str(HAND)):
        sw.OpenDoc(str(HAND), 2)           # AddComponent5 needs it open; 2 = assembly
    added = doc.AddComponent5(str(HAND), 0, "", False, "", 0, 0, 0)
    if added is None:
        raise RuntimeError(f"could not insert {HAND.name}")
    new = tlb.IComponent2(added._oleobj_)
    new.Transform2 = xform
    doc.ForceRebuild3(True)
    return val(new, "Name2")


def check_hand(tlb, doc):
    """Every hand component must be fully resolved (2) and load from Arm Human/."""
    asm = tlb.IAssemblyDoc(doc._oleobj_)
    bad = []
    for c in asm.GetComponents(False) or []:
        c = tlb.IComponent2(c._oleobj_)
        name = val(c, "Name2")
        if not name.startswith("Hand"):
            continue
        path = str(val(c, "GetPathName") or "").replace("\\", "/")
        folder = path.rsplit("/", 2)[-2] if "/" in path else "-"
        state = val(c, "GetSuppression2")
        print(f"    {name:30s} suppr={state} <{folder}>")
        if state != 2 or folder != "Arm Human":
            bad.append(name)
    if bad:
        raise RuntimeError(f"hand components not resolved from Arm Human/: {bad}")
    return True


def main():
    sw = w.Dispatch("SldWorks.Application")
    sw.Visible = True
    tlb = gencache.EnsureModule("{83A33D31-27C5-11CE-BFD4-00400513BB57}", 0, 34, 0)

    if not HAND.exists():
        raise SystemExit(f"{HAND} is missing - run: py tools/cad/build_arm_human.py --hand")
    print("closed", close_everything(sw), "documents")

    doc = sw.OpenDoc(str(ASM), 2)
    if doc is None:
        raise RuntimeError(f"could not open {ASM}")
    doc.ForceRebuild3(True)
    print("hand:", reseat_hand(tlb, sw, doc))
    check_hand(tlb, doc)

    found = g.check_interference(tlb, doc)
    hand_hits = [f for f in found if any("Hand" in n for n in f[0])]
    print(f"interferences involving the hand: {len(hand_hits)} {hand_hits}")

    mp = doc.GetMassProperties
    mp = mp() if callable(mp) else mp
    props = {"mass_g": round(mp[5] * 1000, 2),
             "com_mm": [round(v * 1000, 2) for v in mp[:3]],
             "vol_cm3": round(mp[3] * 1e6, 2)}
    print("mass properties:", props)
    (FULL_DIR / "mass_properties.json").write_text(json.dumps(props, indent=2) + "\n",
                                                   encoding="utf-8")

    activate(sw, doc)                 # AddComponent5 left Hand.SLDASM active
    doc.ClearSelection2(True)
    doc.GraphicsRedraw2()
    for view, name in (("*Isometric", "Preview iso.jpg"), ("*Right", "Preview side.jpg")):
        doc.ShowNamedView2(view, -1 if view == "*Right" else 7)
        doc.ViewZoomtofit2()
        doc.GraphicsRedraw2()
        if not doc.SaveAs(str(FULL_DIR / name)):
            print(f"  WARNING: could not write {name}")
        else:
            print(f"  wrote {name}")

    doc.ShowNamedView2("*Isometric", 7)
    doc.ViewZoomtofit2()
    if not doc.SaveAs(str(ASM)):      # Save3 wants by-ref out args; SaveAs to its own path is fine
        print("  WARNING: assembly did not save")
    print("assembly open:", ASM)
    return 0 if not hand_hits else 1


if __name__ == "__main__":
    sys.exit(main())
