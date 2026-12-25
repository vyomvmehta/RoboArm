"""Build the RoboArm gripper in SolidWorks from Python (Vyom + Claude, 2026-11-09).

Two-jaw parallel gripper: one pinion on the MG90S horn drives two identical racks in
opposite directions, so the jaws stay parallel and centred (CLAUDE.md 4.1, D17).

Run with SolidWorks installed (it opens SolidWorks):   py tools/cad/build_gripper.py
Output: SolidWorks Parts/Gripper/ (Body, Pinion, Rack, Fingers, Cover + Gripper.SLDASM;
        the Rack and the Fingers plate are each printed twice - the jaws are identical)

World frame (all parts are modelled in place, so the assembly needs no mates):
  origin = servo shaft axis at the deck's top face (where the MG90S tabs sit)
  +Z     = towards the fingertips (approach direction)
  X      = jaw travel direction, Y = across the jaws
All numbers below are mm. The SolidWorks API wants metres; MM converts.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pythoncom
import win32com.client as w

# ----------------------------------------------------------------------------- parameters
OUT = Path(__file__).resolve().parents[2] / "SolidWorks Parts"
GRIPPER_DIR = OUT / "Gripper"              # one folder per assembly (Nov 12)

# Gear (D17, revised D30 2026-12-23): module 1.25, 16 teeth -> 20 mm pitch dia.
# D30 moved the rack's fasteners from M2 to M3. An M3 needs more meat behind the tooth roots
# than an M2, and the only way to find it without making the gripper wider was to take 2 mm off
# the pitch radius (12.0 -> 10.0), which RACK_BACK below then spends on the rack's back strip.
# Module 1.25 is the base turntable's module, so it is already proven on a 0.4 mm nozzle.
# The tooth count MUST be even: the second jaw is the same part turned 180 deg, so 180 deg
# has to be a whole number of teeth (15 teeth collided in the interference check).
M = 1.25
Z_TEETH = 16
PA = math.radians(20)            # pressure angle
BACKLASH = 0.10                  # mm taken off EACH tooth's thickness (printing slop)
R = M * Z_TEETH / 2              # pitch radius 11.25
RB = R * math.cos(PA)            # base circle
RA = R + M                       # pinion tip
RF = R - 1.25 * M                # pinion root
P = math.pi * M                  # circular pitch 4.712
RACK_ADD = 1.05                  # rack addendum, 0.84 x M (as 1.25/1.5 was) to avoid undercut
RACK_DED = 1.25 * M              # rack dedendum
CENTRE_GAP = 0.10                # extra pinion-to-rack distance (printing slop)

# Travel: opening 0..40 mm (config/arm.yaml gripper.open_mm) -> 20 mm per jaw.
OPEN_MAX = 40.0
RACK_LEN = 36.0
RACK_BACK = 8.5                  # rack body thickness behind the tooth roots. 6.0 left the stem
                                 # 4.5 wide: an M3 clearance hole there would leave 0.5 mm walls
                                 # (D30). 8.5 makes the stem 7.0 wide -> 1.8 mm walls.

# Heights (Z). ESTIMATES until the MG90S horn is measured: shaft tip ~12.5 above the
# tab underside (28.5 - 16.0), horn hub ~1.5 on top of that.
Z_P0 = 14.0                      # pinion bottom = top of the horn arm (MEASURED 14.0, Nov 10)
PINION_W = 6.0                   # pinion face width
RACK_W = 7.0                     # rack face width (0.5 proud of the pinion top and bottom)
Z_R0 = Z_P0 - 0.5
Z_R1 = Z_R0 + RACK_W

# MG90S: pocket 12.0 x 22.9 = body + 0.10 (UltiMaker fit test Nov 20: "10" snug, "25" pops out),
# shaft 5.6 from one end + half the gap, tab holes 27.5 apart.
SERVO_W, SERVO_L, SHAFT_FROM_END = 12.0, 22.9, 5.65
TAB_PITCH = 27.5
M2_PILOT = 1.8                   # self-tapping M2 into plastic (D15); servo tabs and horn only
M3_PILOT = 2.5                   # self-tapping M3 into plastic (HARDWARE.md; the base's pilots are r 1.25)
M3_CLEAR, M3_NUT_AF, M3_NUT_DEPTH = 3.45, 5.6, 4.2   # D15: depth = nut 3.87 + 0.3 (2.6 was the TEST depth; nuts stuck up)

DECK_T = 2.5
DECK_X = (-35.0, 35.0)
RAIL_W = 2.6                     # thin rail; a round boss carries the hold-down screw
BOSS_D = 7.0                     # was 5.5 for M2; an M3 head needs the extra bearing (D30)
SCREW_X = 8.0                    # rack hold-down screws at (-8, +y) and (+8, -y)
HOLD_SLOT_HW = 1.8               # half-width of the rack's hold-down slot: M3 shank + 0.3
HOLD_CBORE_D = 5.8               # counterbore for the M3 head (5.5) along the slot, D30
HOLD_CBORE_DEEP = 1.0            # sinks the head to ~21.5, clear of the lid at 22.6

# MG90S horn, measured by Vyom 2026-11-10: hub OD 7.0 (sticks up 3.5 above the arm), arm 2.0
# thick at the tips, holes Ø2.0 at r = 6 and r = 17. The arms get TRIMMED to ~8.5 mm radius
# (just past the first holes) so they fit under the pinion and clear the racks and rails.
HORN_HUB_D, HORN_HUB_DEPTH = 7.6, 3.8   # recess: hub Ø7.0 + 0.6, 3.5 tall + 0.3
HORN_ACCESS_D = 5.5              # screwdriver access to the horn's own centre screw (head Ø ~4.5)
HORN_PILOT_R = 6.0               # first horn holes (measured)
HORN_PILOT_D = 1.6               # small self-tapping screws up through the horn into the pinion

# ---- Flat straight fingers (D21, Nov 15-16, team; D31 2026-12-23): FIVE fingers on each rack,
# the same plate printed twice. FLAT and STRAIGHT (no tilt, no curl): every finger's face is in
# one plane, the two faces stay parallel at any opening, so the whole face grips and the opening
# is linear in
# servo angle. Each rack carries a STEM that rises through the cover's slot; the finger plate
# screws onto it from above with 2x M2, a tongue in a pocket takes the twist. The gear and racks
# live INSIDE a cover (Gripper Cover; Arm Human uses its own Palm Cover).
X_CLOSED, X_OPEN = 4.0, 23.0           # rack end positions: opening 2*(x_e - 3) = 2 .. 40
X_E0 = 13.0                            # parts are modelled at 20 mm open
JAW_T = 3.0                            # plate thickness (X); the grip face is at x_e - 3
JAW_Y = 20.0                           # fingers span y -20..20: the whole deck width
JAW_Z = (25.0, 65.0)                   # face from z 25 to the longest fingertip (grasp mid-face, l3 84)
BAND_Z = 33.0                          # solid "palm" band; the fingers are separate above it
# D31: five equal fingers per jaw, both jaws the same plate. 5 x 6.8 + 4 x 1.5 gaps = the 40 mm
# span, and the set is symmetric about y = 0 - so the 180 deg turn that makes jaw B lands every
# finger exactly opposite its twin, tip height included. The old 4 + thumb layout only ever
# gripped where the 14 mm thumb overlapped the fingers: 12.5 mm of the 40 mm jaw. This is 34.
FINGER_W, FINGER_GAP = 6.8, 1.5         # 5 x 6.8 + 4 x 1.5 = 40.0, the full jaw span
FINGER_TIPS = (60.0, 63.0, 65.0, 63.0, 60.0)      # a symmetric arch, centre finger longest
FINGERS = [(round(y, 3), round(y + FINGER_W, 3), zt)          # (y0, y1, tip z), -y outwards
           for y, zt in ((-JAW_Y + k * (FINGER_W + FINGER_GAP), t)
                         for k, t in enumerate(FINGER_TIPS))]
TIP_CHAMFER = 2.0
FOOT_T = 3.0                           # the plate's foot on top of the stem
STEM_X = (-5.0, 8.0)                   # stem, relative to x_e: 5 mm over the rack, 8 mm past its end
STEM_IN = 1.5                          # stem starts 1.5 in from the tooth roots: the cover's slot
                                       # then stays 1 mm clear of the teeth (no gear in sight)
STEM_Z0 = 14.0                         # past the rack's end the stem rides 0.5 above the rail
JAW_SCREWS = (4.0,)                    # ONE M3, x relative to x_e (mid-stem in y). D30: the old
                                       # pair sat 3.5 mm apart, so two M3 clearance holes (3.45)
                                       # would have merged into a slot, and moving them apart ran
                                       # the cover's lid slot off the end of the cover. One M3 has
                                       # 5.03 mm2 of stress area against 3.14 for two M2, and the
                                       # tongue in its pocket still takes the twist.
TONGUE_Z = 22.0                        # the plate's tongue reaches down into the stem to here
GROOVE_W, GROOVE_D, GROOVE_PITCH = 1.0, 0.8, 2.5   # horizontal grip grooves on the face
# D30's back ribs and stem fin are GONE (D31). The rib was there for the thumb, which carried all
# four fingers' reaction on one plate (10.5 MPa, 0.49 mm at the tip). With five fingers a side the
# load splits five ways: 1.77 N each, and the narrower 6.8 mm section cancels it exactly, so peak
# finger stress is 5.5 MPa either way - a tenth of PLA. The stem root was never close: 1.4 MPa.
# Equal-length twins also deflect equally, so the two faces stay parallel without any stiffening.
COVER_POSTS = ((30.0, 0.0), (-30.0, 0.0))          # the cover's lid screws onto these posts
COVER_LID_Z = 22.6                     # underside of the lid. D30 first raised this to 23.2 to
                                       # clear the taller M3 hold-down head, but Arm Human's Palm
                                       # Cover is cut off at LID top and its own top section is
                                       # 24.4, so 23.2 + 1.2 made that cut degenerate and the Palm
                                       # Cover failed to build. The head is recessed into the rack
                                       # instead (HOLD_CBORE), which leaves this and every part
                                       # built on it - Gripper Cover, Palm Cover, Wrist Cuff - alone.
COVER_LID_T = 1.4
COVER_OUT = (40.0, 24.0, 8.0)          # Gripper Cover: half-x, half-y, corner radius (outside)
COVER_WALL = 1.6
M2_CLEAR = 2.4


def opening_mm(x_e):
    return 2 * (x_e - 3.0)


# Derived rack geometry (rack A, on the +Y side; jaw B is the same part turned 180 deg).
Y_PITCH = R + CENTRE_GAP
Y_TIP = Y_PITCH - RACK_ADD
Y_ROOT = Y_PITCH + RACK_DED
Y_BACK = Y_ROOT + RACK_BACK
Y_SCREW = (Y_ROOT + Y_BACK) / 2
STEM_Y = (Y_ROOT + STEM_IN, Y_BACK)           # stem (and the finger plate's foot) in y
JAW_SCREW_Y = (STEM_Y[0] + STEM_Y[1]) / 2


def lid_slots():
    """The cover lid's two slots (rack A's stem, rack B's stem) over the whole travel, 0.5 clear."""
    lo, hi = X_CLOSED + STEM_X[0] - 0.5, X_OPEN + STEM_X[1] + 0.5
    ya, yb = STEM_Y[0] - 0.5, STEM_Y[1] + 0.5
    return [(lo, ya, hi, yb), (-hi, -yb, -lo, -ya)]


def rrect_pts(hx, hy, r, n=8):
    pts = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n)))
                for k in range(n + 1)]
    return pts

MM = 0.001


# ----------------------------------------------------------------------------- SolidWorks helpers
NOTHING = w.VARIANT(pythoncom.VT_DISPATCH, None)


class Part:
    def __init__(self, sw, name, folder=None):
        self.sw, self.name = sw, name
        self.folder = folder or GRIPPER_DIR
        self.doc = sw.NewDocument(sw.GetUserPreferenceStringValue(8), 0, 0, 0)
        self.skm = self.doc.SketchManager
        self.fm = self.doc.FeatureManager

    # --- sketches on the Front Plane (world XY), entities given in mm
    def sketch(self, draw):
        self.doc.ClearSelection2(True)
        self.doc.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
        self.skm.InsertSketch(True)
        self.skm.AddToDB = True
        draw(self)
        self.skm.AddToDB = False
        self.skm.InsertSketch(True)
        name = self.doc.FeatureByPositionReverse(0).Name
        self.doc.ClearSelection2(True)
        self.doc.Extension.SelectByID2(name, "SKETCH", 0, 0, 0, False, 0, NOTHING, 0)
        return name

    def poly(self, pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            self.skm.CreateLine(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0)

    def rect(self, x1, y1, x2, y2):
        self.poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])

    def circle(self, x, y, d):
        self.skm.CreateCircleByRadius(x * MM, y * MM, 0, d / 2 * MM)

    def hexagon(self, x, y, af):
        r = af / math.sqrt(3)  # corner radius from across-flats
        self.poly([(x + r * math.cos(a), y + r * math.sin(a))
                   for a in (math.radians(30 + 60 * i) for i in range(6))])

    # --- sketches on the Right Plane (model YZ) or Top Plane (model XZ). `pm` is a PlaneMap
    #     from probe_plane(): it converts model coordinates into that plane's sketch axes.
    def side_cut(self, pm, shapes, mid=None, depth=None):
        """shapes: list of ("circle", a, b, d) / ("rect", a0, b0, a1, b1) / ("poly", [(a, b), ..])
        in the plane's two
        MODEL axes. Through everything, or mid-plane `depth` centred at model normal = mid."""
        self.doc.ClearSelection2(True)
        self.doc.Extension.SelectByID2(pm.plane, "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
        self.skm.InsertSketch(True)
        self.skm.AddToDB = True
        for sh in shapes:
            if sh[0] == "circle":
                u, v = pm.uv(sh[1], sh[2])
                self.skm.CreateCircleByRadius(u * MM, v * MM, 0, sh[3] / 2 * MM)
            elif sh[0] == "poly":
                uv = [pm.uv(a, b) for a, b in sh[1]]
                for (u1, v1), (u2, v2) in zip(uv, uv[1:] + uv[:1]):
                    self.skm.CreateLine(u1 * MM, v1 * MM, 0, u2 * MM, v2 * MM, 0)
            else:
                corners = [pm.uv(a, b) for a, b in ((sh[1], sh[2]), (sh[3], sh[2]),
                                                    (sh[3], sh[4]), (sh[1], sh[4]))]
                for (u1, v1), (u2, v2) in zip(corners, corners[1:] + corners[:1]):
                    self.skm.CreateLine(u1 * MM, v1 * MM, 0, u2 * MM, v2 * MM, 0)
        self.skm.AddToDB = False
        self.skm.InsertSketch(True)
        name = self.doc.FeatureByPositionReverse(0).Name
        self.doc.Extension.SelectByID2(name, "SKETCH", 0, 0, 0, False, 0, NOTHING, 0)
        if mid is None:
            args, start = (False, False, False, 1, 1, 0, 0), (0, 0, False)
        else:
            off = mid * pm.normal_sign                     # offset along the plane's normal
            args = (True, False, False, 6, 0, depth * MM, 0)  # 6 = mid-plane
            start = (3, abs(off) * MM, off < 0)
        f = self.fm.FeatureCut4(*args, False, False, False, False, 0, 0, False, False,
                                False, False, False, True, True, True, True, False,
                                *start, False)
        if f is None:
            raise RuntimeError(f"{self.name}: side cut on {pm.plane} failed")
        return f

    def side_boss(self, pm, outline, a0, a1):
        """Extrude an outline drawn in a side plane's model axes (e.g. x, z on the Top Plane)
        from normal coordinate a0 to a1 (e.g. y from -12 to 23.5)."""
        self.doc.ClearSelection2(True)
        self.doc.Extension.SelectByID2(pm.plane, "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
        self.skm.InsertSketch(True)
        self.skm.AddToDB = True
        uv = [pm.uv(a, b) for a, b in outline]
        for (u1, v1), (u2, v2) in zip(uv, uv[1:] + uv[:1]):
            self.skm.CreateLine(u1 * MM, v1 * MM, 0, u2 * MM, v2 * MM, 0)
        self.skm.AddToDB = False
        self.skm.InsertSketch(True)
        name = self.doc.FeatureByPositionReverse(0).Name
        self.doc.Extension.SelectByID2(name, "SKETCH", 0, 0, 0, False, 0, NOTHING, 0)
        off = a0 * pm.normal_sign
        f = self.fm.FeatureExtrusion3(True, False, pm.normal_sign < 0, 0, 0, (a1 - a0) * MM, 0,
                                      False, False, False, False, 0, 0, False, False, False, False,
                                      True, True, True, 3, abs(off) * MM, off < 0)
        if f is None:
            raise RuntimeError(f"{self.name}: side boss on {pm.plane} failed")
        return f

    def volume(self):
        mp = self.doc.GetMassProperties
        mp = mp() if callable(mp) else mp
        return mp[3] * 1e9                                    # mm3

    # --- features. z0 = start height, depth = along +Z.
    def boss(self, draw, z0, depth):
        self.sketch(draw)
        f = self.fm.FeatureExtrusion3(
            True, False, False, 0, 0, depth * MM, 0, False, False, False, False, 0, 0,
            False, False, False, False, True, True, True,
            3 if z0 else 0, abs(z0) * MM, z0 < 0)
        if f is None:
            raise RuntimeError(f"{self.name}: boss at z={z0} failed")
        return f

    def cut(self, draw, z0=None, depth=None):
        """Through everything (default) or a blind pocket from z0 going +Z by depth."""
        self.sketch(draw)
        if z0 is None:
            args = (False, False, False, 1, 1, 0, 0)
            start = (0, 0, False)
        else:
            args = (True, False, True, 0, 0, depth * MM, 0)  # Dir=True: cut towards +Z
            start = (3 if z0 else 0, abs(z0) * MM, z0 < 0)
        f = self.fm.FeatureCut4(*args, False, False, False, False, 0, 0, False, False,
                                False, False, False, True, True, True, True, False,
                                *start, False)
        if f is None:
            raise RuntimeError(f"{self.name}: cut failed")
        return f

    def finish(self):
        self.doc.SetMaterialPropertyName2("Default", "SOLIDWORKS Materials", "PLA")
        self.doc.ForceRebuild3(False)
        self.doc.ShowNamedView2("*Isometric", 7)
        self.doc.ViewZoomtofit2()
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"{self.name}.SLDPRT"
        if not self.doc.SaveAs(str(path)):
            raise RuntimeError(f"could not save {path}")
        mp = self.doc.GetMassProperties  # [cx, cy, cz, volume, area, mass, ...] in SI
        mp = mp() if callable(mp) else mp
        vol_cm3 = mp[3] * 1e6
        return path, vol_cm3


class PlaneMap:
    """How a plane's sketch (u, v) axes and normal map onto model axes, found by probing."""
    AX = {"x": 0, "y": 1, "z": 2}

    def __init__(self, plane, centre):
        # The probe drew a circle at sketch (10, 20) and extruded it 1 mm along the normal.
        self.plane = plane
        self.u = self.v = None
        for name, i in self.AX.items():
            if abs(round(centre[i])) == 10:
                self.u = (name, 1 if centre[i] > 0 else -1)
            elif abs(round(centre[i])) == 20:
                self.v = (name, 1 if centre[i] > 0 else -1)
        n = ({"x", "y", "z"} - {self.u[0], self.v[0]}).pop()
        self.normal = n
        self.normal_sign = 1 if centre[self.AX[n]] > 0 else -1
        self.axes = sorted({self.u[0], self.v[0]}, key=lambda k: self.AX[k])   # model order

    def uv(self, a, b):
        """Model coordinates along self.axes (e.g. (y, z) for the Right Plane) -> sketch."""
        model = dict(zip(self.axes, (a, b)))
        return model[self.u[0]] * self.u[1], model[self.v[0]] * self.v[1]


def probe_plane(sw, plane):
    p = Part(sw, "_probe")
    p.doc.Extension.SelectByID2(plane, "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
    p.skm.InsertSketch(True)
    p.skm.AddToDB = True
    p.skm.CreateCircleByRadius(0.010, 0.020, 0, 0.001)
    p.skm.AddToDB = False
    p.skm.InsertSketch(True)
    name = p.doc.FeatureByPositionReverse(0).Name
    p.doc.Extension.SelectByID2(name, "SKETCH", 0, 0, 0, False, 0, NOTHING, 0)
    p.fm.FeatureExtrusion3(True, False, False, 0, 0, 0.001, 0, False, False, False, False, 0, 0,
                           False, False, False, False, True, True, True, 0, 0, False)
    box = p.doc.GetBodies2(0, True)[0].GetBodyBox
    box = box() if callable(box) else box
    centre = [(box[i] + box[i + 3]) / 2 * 1000 for i in range(3)]
    sw.CloseDoc(p.doc.GetTitle)
    pm = PlaneMap(plane, centre)
    print(f"{plane}: sketch u -> {pm.u}, v -> {pm.v}, normal {pm.normal}{'+' if pm.normal_sign > 0 else '-'}")
    return pm


# ----------------------------------------------------------------------------- geometry
def involute(alpha):
    return math.tan(alpha) - alpha


def pinion_outline():
    s = P / 2 - BACKLASH                       # tooth thickness at the pitch circle
    psi = s / 2 / R
    inv_p = involute(PA)

    def half(rho):  # half tooth angle at radius rho (radial flank below the base circle)
        rho = max(rho, RB)
        return psi + inv_p - involute(math.acos(RB / rho))

    radii = [RB + (RA - RB) * i / 6 for i in range(7)]
    pts = []
    # Phase: rack A has a tooth centred at x = P/4, so the pinion needs a SPACE at the top
    # rotated back by (P/4)/R; teeth sit half a tooth further on. With an even tooth count
    # the bottom of the pinion then lines up with rack B (rack A turned 180 deg).
    first_tooth = math.pi / 2 - (P / 4) / R + math.pi / Z_TEETH
    for k in range(Z_TEETH):
        c = first_tooth + k * 2 * math.pi / Z_TEETH
        pol = lambda r, a: (r * math.cos(a), r * math.sin(a))
        pts.append(pol(RF, c - half(RB)))
        pts += [pol(r, c - half(r)) for r in radii]
        pts.append(pol(RA, c))
        pts += [pol(r, c + half(r)) for r in reversed(radii)]
        pts.append(pol(RF, c + half(RB)))
        nxt = c + 2 * math.pi / Z_TEETH - half(RB)
        mid = (c + half(RB) + nxt) / 2
        pts.append(pol(RF, mid))
    return pts


def rack_outline(x_e):
    """Rack A at end position x_e: back edge, then the toothed edge from +X to -X."""
    x0 = x_e - RACK_LEN
    wt = (P / 2 - BACKLASH) / 2 - RACK_ADD * math.tan(PA)   # half width at the tip
    wr = (P / 2 - BACKLASH) / 2 + RACK_DED * math.tan(PA)   # half width at the root
    pts = [(x0, Y_BACK), (x_e, Y_BACK), (x_e, Y_ROOT)]
    # Teeth only where they can mesh: within 1 mm of each end, 31 mm of toothed length.
    centres = [P / 4 + k * P for k in range(-20, 20)]
    for xc in sorted((c for c in centres if x_e - 31 <= c - wr and c + wr <= x_e - 1),
                     reverse=True):
        pts += [(xc + wr, Y_ROOT), (xc + wt, Y_TIP), (xc - wt, Y_TIP), (xc - wr, Y_ROOT)]
    pts.append((x0, Y_ROOT))
    return pts


# ----------------------------------------------------------------------------- parts
def build_pinion(sw):
    p = Part(sw, "Gripper Pinion")
    p.boss(lambda s: s.poly(pinion_outline()), Z_P0, PINION_W)
    p.cut(lambda s: s.circle(0, 0, HORN_ACCESS_D))
    p.cut(lambda s: s.circle(0, 0, HORN_HUB_D), Z_P0, HORN_HUB_DEPTH)
    p.cut(lambda s: (s.circle(HORN_PILOT_R, 0, HORN_PILOT_D),
                     s.circle(-HORN_PILOT_R, 0, HORN_PILOT_D)))
    return p.finish()


def build_rack(sw, top):
    """Rack + stem (modelled at x_e = X_E0). Rack B is the same part turned 180 deg about Z."""
    x_e = X_E0
    j = Part(sw, "Gripper Rack")
    j.boss(lambda s: s.poly(rack_outline(x_e)), Z_R0, RACK_W)
    # Stem over the rack's back strip and past its end, up to the jaw's foot
    j.boss(lambda s: s.rect(x_e + STEM_X[0], STEM_Y[0], x_e + STEM_X[1], STEM_Y[1]), STEM_Z0,
           JAW_Z[0] - STEM_Z0)
    # Pocket for the jaw's tongue (0.15 clearance) and the pilots for the jaw's 2 M2
    j.cut(lambda s: s.rect(x_e - JAW_T - 0.15, STEM_Y[0] + 0.15, x_e + 0.15, STEM_Y[1] - 0.15),
          TONGUE_Z - 0.3, JAW_Z[0] - TONGUE_Z + 0.4)
    j.cut(lambda s: [s.circle(x_e + dx, JAW_SCREW_Y, M3_PILOT) for dx in JAW_SCREWS],
          JAW_Z[0] - 9.0, 9.1)
    # Hold-down slot: the body's screw at x = -SCREW_X, seen from this rack over its travel
    # X_CLOSED..X_OPEN. The slot ends are also the END STOPS (2 and 40 mm opening).
    s_lo, s_hi = -SCREW_X + (x_e - X_OPEN), -SCREW_X + (x_e - X_CLOSED)
    j.cut(lambda s: s.rect(s_lo, Y_SCREW - HOLD_SLOT_HW, s_hi, Y_SCREW + HOLD_SLOT_HW))
    j.cut(lambda s: (s.circle(s_lo, Y_SCREW, M3_CLEAR), s.circle(s_hi, Y_SCREW, M3_CLEAR)))
    # Recess the M3 head along the slot so it stays under the cover lid (D30). An M2 head cleared
    # 22.6 with 0.1 mm to spare; an M3 head does not, and raising the lid breaks the Palm Cover.
    cb = HOLD_CBORE_D / 2          # one rect, square ends: overlapping outlines fail the cut
    j.cut(lambda s: s.rect(s_lo - cb, Y_SCREW - cb, s_hi + cb, Y_SCREW + cb),
          Z_R1 - HOLD_CBORE_DEEP, HOLD_CBORE_DEEP + 0.1)
    # Root fin (D30): fills the corner between the stem's inner face and the rack's top face,
    # on the 1.5 mm ledge STEM_IN leaves. Drawn in x-z on the Top Plane and extruded across that
    # ledge, so it stiffens the stem in the plane the grip reaction bends it in. It stops below
    # the cover lid, and stays outside the lid's slot, so neither has to change for it.
    return j.finish()


def build_finger(sw, top, right):
    """The five-finger jaw plate, modelled for rack A at x_e = X_E0; jaw B is the SAME part turned
    180 deg like its rack, so one file is printed twice. Grip face at x = x_e - 3, grooved; a solid
    band up to BAND_Z joins the fingers and reaches the stem; a foot on the stem, a tongue into it."""
    x_e = X_E0
    j = Part(sw, "Gripper Fingers")
    fingers = FINGERS
    j.boss(lambda s: s.rect(x_e - JAW_T, -JAW_Y, x_e, JAW_Y), JAW_Z[0], BAND_Z - JAW_Z[0])
    top_z = max(f[2] for f in fingers)
    j.boss(lambda s: [s.rect(x_e - JAW_T, y0, x_e, y1) for y0, y1, _ in fingers], BAND_Z - 0.5,
           top_z - BAND_Z + 0.5)
    j.boss(lambda s: s.rect(x_e, STEM_Y[0], x_e + STEM_X[1], STEM_Y[1]), JAW_Z[0], FOOT_T)
    j.boss(lambda s: s.rect(x_e - JAW_T, STEM_Y[0] + 0.3, x_e, STEM_Y[1] - 0.3), TONGUE_Z,
           JAW_Z[0] - TONGUE_Z)
    j.cut(lambda s: [s.circle(x_e + dx, JAW_SCREW_Y, M3_CLEAR) for dx in JAW_SCREWS])
    # Grip grooves across the face (Top Plane = model x, z; through all along y)
    face = x_e - JAW_T
    n = int((top_z - JAW_Z[0] - 7.0) / GROOVE_PITCH)
    zs = [JAW_Z[0] + 4.0 + k * GROOVE_PITCH for k in range(n)]
    j.side_cut(top, [("rect", face - 1.0, z, face + GROOVE_D, z + GROOVE_W) for z in zs])
    # Fingertips: each finger cut to its length, both tip corners chamfered (Right Plane = y, z)
    c, cuts = TIP_CHAMFER, []
    lengths = [("rect", y0 - 0.7, zt, y1 + 0.7, top_z + 5) for y0, y1, zt in fingers if zt < top_z]
    if lengths:                          # separate sketch: overlapping outlines fail the cut
        j.side_cut(right, lengths)
    for y0, y1, zt in fingers:
        cuts.append(("poly", [(y0 - 0.7, zt - c - 0.7), (y0 - 0.7, zt + 1), (y0 + c + 1, zt + 1)]))
        cuts.append(("poly", [(y1 + 0.7, zt - c - 0.7), (y1 - c - 1, zt + 1), (y1 + 0.7, zt + 1)]))
    j.side_cut(right, cuts)
    return j.finish()


def build_cover(sw):
    """Gripper Cover: a rounded box over the deck, pinion and racks; only the two finger stems
    come up through the lid. Drops on from above (before the finger plates) and screws to the
    body's two posts with 2x M2."""
    c = Part(sw, "Gripper Cover")
    hx, hy, r = COVER_OUT
    t = COVER_WALL
    z0, z1 = -DECK_T, COVER_LID_Z + COVER_LID_T
    c.boss(lambda s: s.poly(rrect_pts(hx, hy, r)), z0, z1 - z0)
    c.cut(lambda s: s.poly(rrect_pts(hx - t, hy - t, r - t)), z0 - 0.5, COVER_LID_Z - z0 + 0.5)
    c.cut(lambda s: [s.rect(*sl) for sl in lid_slots()])
    c.cut(lambda s: [s.circle(x, y, M2_CLEAR) for x, y in COVER_POSTS])
    return c.finish()


def build_body(sw, cover_posts=True):
    b = Part(sw, "Gripper Body")
    sx0, sx1 = -SHAFT_FROM_END, SERVO_L - SHAFT_FROM_END
    sc = (sx0 + sx1) / 2
    # Deck the servo tabs sit on, two thin rails the racks slide on (each with a round boss
    # for its hold-down screw), and two posts for the wrist bracket.
    b.boss(lambda s: s.rect(DECK_X[0], -Y_BACK, DECK_X[1], Y_BACK), -DECK_T, DECK_T)
    b.boss(lambda s: s.rect(-35, Y_SCREW - RAIL_W / 2, 25, Y_SCREW + RAIL_W / 2), 0.0, Z_R0)
    b.boss(lambda s: s.rect(-25, -Y_SCREW - RAIL_W / 2, 35, -Y_SCREW + RAIL_W / 2), 0.0, Z_R0)
    b.boss(lambda s: (s.circle(-SCREW_X, Y_SCREW, BOSS_D), s.circle(SCREW_X, -Y_SCREW, BOSS_D)),
           0.0, Z_R0)
    # Ø10 posts: the 5.6 hex nut is 6.5 across corners, so Ø7.5 left only 0.5 mm of wall.
    b.boss(lambda s: (s.circle(-31, 6, 10.0), s.circle(-31, -6, 10.0)), -19.0, 19.0 - DECK_T)
    if cover_posts:                      # the cover's lid screws down onto these
        b.boss(lambda s: [s.circle(x, y, 6.0) for x, y in COVER_POSTS], 0.0, COVER_LID_Z)
        b.cut(lambda s: [s.circle(x, y, M2_PILOT) for x, y in COVER_POSTS], COVER_LID_Z - 8.0, 8.1)
    # Servo opening and tab screw pilots.
    b.cut(lambda s: s.rect(sx0, -SERVO_W / 2, sx1, SERVO_W / 2))
    b.cut(lambda s: (s.circle(sc - TAB_PITCH / 2, 0, M2_PILOT),
                     s.circle(sc + TAB_PITCH / 2, 0, M2_PILOT)))
    # Rack hold-down screw pilots (M2 self-tapping, from the top of each rail).
    b.cut(lambda s: (s.circle(-SCREW_X, Y_SCREW, M2_PILOT),
                     s.circle(SCREW_X, -Y_SCREW, M2_PILOT)))
    # Wrist mount: 2x M3 up through the posts, captive nuts in the deck top.
    b.cut(lambda s: (s.circle(-31, 6, M3_CLEAR), s.circle(-31, -6, M3_CLEAR)))
    b.cut(lambda s: (s.hexagon(-31, 6, M3_NUT_AF), s.hexagon(-31, -6, M3_NUT_AF)),
          -M3_NUT_DEPTH, M3_NUT_DEPTH)
    return b.finish()


OPENINGS = (X_CLOSED, 6.0, 9.0, 13.0, 18.0, X_OPEN)        # rack positions the check visits


def jaw_poses(x_e):
    """(rx, ry, rz, t) for pinion, rack/jaw A and rack/jaw B at rack position x_e."""
    d = x_e - X_E0                       # rack A displacement from the modelled position
    th = -d / R                          # pinion turns with the racks (rolling, no slip)
    c, sn = math.cos(th), math.sin(th)
    return {"pinion": ((c, sn, 0), (-sn, c, 0), (0, 0, 1), (0, 0, 0)),
            "A": ((1, 0, 0), (0, 1, 0), (0, 0, 1), (d, 0, 0)),
            "B": ((-1, 0, 0), (0, -1, 0), (0, 0, 1), (-d, 0, 0))}


def build_assembly(sw, parts, path=None, extras=()):
    """Body, pinion, 2 racks, 2 finger plates (+ `extras`: fixed parts, e.g. covers), driven
    through the whole opening range; interference-checked at each step; saved fully open."""
    for p_ in parts.values():
        if not sw.GetOpenDocumentByName(str(p_)):
            sw.OpenDoc(str(p_), 1)
    doc = sw.NewDocument(sw.GetUserPreferenceStringValue(9), 0, 0, 0)
    order = ["body", "pinion", "rack", "rack", "fingers", "fingers", *extras]
    comps = [doc.AddComponent5(str(parts[k]), 0, "", False, "", 0, 0, 0) for k in order]
    if any(c is None for c in comps):
        raise RuntimeError("a component failed to insert")
    # MathUtility needs early binding, and arrays must be explicit VT_R8 SAFEARRAYs.
    from win32com.client import gencache
    sw_tlb = gencache.EnsureModule("{83A33D31-27C5-11CE-BFD4-00400513BB57}", 0, 34, 0)
    mu = sw_tlb.ISldWorks(sw._oleobj_).GetMathUtility()
    mu = sw_tlb.IMathUtility(getattr(mu, "_oleobj_", mu))
    comps = [sw_tlb.IComponent2(c._oleobj_) for c in comps]

    def put(comp, rx, ry, rz, t):
        """rx/ry/rz = where the part's X/Y/Z axes point; t = translation (mm)."""
        a = [*rx, *ry, *rz, t[0] / 1000, t[1] / 1000, t[2] / 1000, 1, 0, 0, 0]
        comp.Transform2 = mu.CreateTransform(w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                                       [float(v) for v in a]))

    def set_opening(x_e):
        jp = jaw_poses(x_e)
        put(comps[1], *jp["pinion"])
        for k in (2, 4):                     # rack A + plate A, rack B + plate B (turned 180 deg)
            put(comps[k], *jp["A"])
            put(comps[k + 1], *jp["B"])
        for k in [0] + list(range(6, len(comps))):
            put(comps[k], (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0))
        doc.ForceRebuild3(False)

    results = []
    for x_e in OPENINGS:
        set_opening(x_e)
        results.append((opening_mm(x_e), check_interference(sw_tlb, doc, quiet=True)))
    set_opening(X_OPEN)                       # save it at rest: fully open
    doc.ShowNamedView2("*Isometric", 7)
    doc.ViewZoomtofit2()
    path = path or GRIPPER_DIR / "Gripper.SLDASM"
    doc.SaveAs(str(path))
    return path, results


def check_interference(sw_tlb, doc, quiet=False):
    """Overlapping parts (touching faces are allowed), as [(names, mm3)]."""
    idm = sw_tlb.IAssemblyDoc(doc._oleobj_).InterferenceDetectionManager
    idm.TreatCoincidenceAsInterference = False
    found = []
    for r in idm.GetInterferences() or []:
        r = sw_tlb.IInterference(r._oleobj_)
        found.append((sorted(sw_tlb.IComponent2(c._oleobj_).Name2 for c in r.Components),
                      round(r.Volume * 1e9, 2)))
    idm.Done()
    if not quiet:
        print(f"interference check: {len(found)} overlap(s) {found}")
    return found


def build_all(sw, cover=True):
    """Every gripper part, saved into GRIPPER_DIR (a caller may point that elsewhere). cover=False
    leaves out the Gripper Cover (Arm Human has its own); the body's posts are always there."""
    top, right = probe_plane(sw, "Top Plane"), probe_plane(sw, "Right Plane")
    built = {}
    steps = [("pinion", lambda: build_pinion(sw)), ("rack", lambda: build_rack(sw, top)),
             ("fingers", lambda: build_finger(sw, top, right)),
             ("body", lambda: build_body(sw))]
    if cover:
        steps.append(("cover", lambda: build_cover(sw)))
    for key, fn in steps:
        path, vol = fn()
        built[key] = path
        print(f"{path.stem:16s} {vol * 1.24:5.1f} g solid PLA")
    return built


def close_ours(sw):
    """Close every open copy of a gripper part, in ANY folder, and any assembly holding one.

    SolidWorks will not keep two documents of the same name open at once, so an assembly opened
    from Full Assembly/ or Arm Human/ silently resolves "Gripper Pinion" onto a Gripper/ copy
    that is already open - and then that copy cannot be saved over. Matching on the file NAME
    rather than the full path is what actually frees the files; assemblies go first, because a
    part held by an open assembly will not close.
    """
    names = {f"{n}.sldprt" for n in
             ("Gripper Body", "Gripper Pinion", "Gripper Rack", "Gripper Fingers",
              "Gripper Thumb", "Gripper Jaw", "Gripper Cover")}   # Thumb: deleted by D31, but an
    names |= {"gripper.sldasm", "hand.sldasm"}                     # open copy still locks the name
    asms, parts = [], []
    d = sw.GetFirstDocument
    while d:
        path = (d.GetPathName or "").lower()
        base = path.rsplit("\\", 1)[-1]
        if base in names or (not path and d.GetTitle.startswith(("_probe", "Part"))):
            (asms if path.endswith(".sldasm") else parts).append(d.GetTitle)
        elif path.endswith(".sldasm") and str(OUT).lower() in path:
            asms.append(d.GetTitle)            # holds our parts as references
        d = d.GetNext
    for t in asms + parts:                     # assemblies first: they pin the parts open
        sw.CloseDoc(t)
    return asms + parts


def main():
    sw = w.Dispatch("SldWorks.Application")
    sw.Visible = True
    close_ours(sw)
    built = build_all(sw)
    asm, results = build_assembly(sw, built, extras=("cover",))
    for opening, found in results:
        print(f"opening {opening:4.1f} mm  interferences: {len(found)} {found}")
    print("assembly:", asm)


if __name__ == "__main__":
    sys.exit(main())
