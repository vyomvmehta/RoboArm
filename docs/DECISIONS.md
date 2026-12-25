# Design Decisions

Format: **Decision**, then why, the alternatives considered, the date and who decided.

---

## D0: Project choice: gesture-controlled robot arm (2026-10-09, Vyom)

**Decision:** Build a 5-servo 3D-printed desktop arm controlled by hand gestures (see CLAUDE.md).

**Why:** The ball-balancing plate came to ~$90–215, which was over budget. The arm fits ~$80–95 total and reuses Vyom's MediaPipe gesture controller.

**Alternatives considered:**
- Ball-balancing plate: over budget.
- VEX IQ ball-and-beam (free hardware): only made sense as MTE coursework, and this is a personal project.

_Open decisions from the 2026-10-09 review: ownership balance, CAD tool (SolidWorks vs Fusion 360), joint support (idler bearings), DISARMED semantics, direct-drive vs four-bar._

---

## D1: Team of 3; Vyom owns software + firmware (2026-10-16, Vyom). Supersedes the 2-person split in CLAUDE.md.

- **Vyom:** software (vision, gestures, filter, mapping, IK, sim, modes, logging) **and firmware**; the protocol; the calibration code and file format.
- **Ishaan (Tron):** mechanical CAD, printing, assembly.
- **Siddharth (EE):** power electronics, wiring, KiCad board, physical calibration measurements, bench-test sketches.
- Torque analysis: all three do it, then compare. Open: who designs one SolidWorks part (depends on D3).
- **Risk:** Vyom has the heaviest software load plus midterms (Oct 21–27) and finals (Dec 10–22). Pressure valve: Siddharth writes the throwaway bench-test sketches and reviews the firmware.

## D2: Servo shortfall: MG996R "360°" are probably continuous-rotation (2026-10-16)

- **Status:** to be confirmed by a bench test when the parts arrive (Oct 20–27). Do **not** tap "Confirm received" before testing.
- **Plan:** order replacement positional (180°) MG996R now as insurance (Vyom's call, pending), decide by Nov 3 whether to buy from Amazon.ca if the order hasn't arrived.
- **Alternatives:** wait and test first (slower); rebuild the potentiometer in each servo (risky, for later); refund (not guaranteed, since the listing said 360°).

## D3: CAD tool: undecided (2026-10-16)

Waiting on Ishaan. Options: Fusion assembly + one SolidWorks part exported as STEP; all SolidWorks; all Fusion.

## D4: Servo power chain (2026-10-16, team plan; Claude's concerns recorded)

- **Chain:** Apple 96 W charger → USB-C PD trigger (9 V) → LM2596 set to 6.0 V → fuse → switch → PCA9685 V+ rail → servos.
- **Concerns:** LM2596 limited to about 3 A (2 A without a heatsink); four MG996R can exceed it. The 8 A fuse is too large. Must measure peak current before trusting it.
- **Fallback:** buy a certified 6 V ≥ 5 A supply (about C$20).

## D5: Minimal printing + shifted timeline (2026-10-16, Vyom)

- **Decision:** 3 print batches maximum: A (test coupon, ~$1), B (whole arm once, ≤ 300 g, ~$15–20), C (failed parts only, capped at ~$5). Measure real parts before designing. Design review by all three before Batch B. Laser-cut flat parts where possible, no TPU.
- **Why:** the budget is already exceeded (~C$130 on AliExpress). The team accepts a 1–2 week delay to save money. All three have midterms Oct 21–27.
- **Consequence:** demo-ready moves from early December to early January. See `docs/TIMELINE.md` v2.
- **Alternatives:** 5 iterative batches (v1 plan): faster learning, but costs ~2× in reprints.

## D6: Protocol design choices (2026-10-31, Vyom)

- **Checksum:** XOR of every byte before `*`, as 2 upper-case hex characters. *Alternatives:* CRC-8 (stronger, more code, hard to check by hand); none (in-range corrupted digits would get through).
- **DISARMED = limp** (no pulses) + a **park pose** the arm rests in safely when limp. Arming assumes the arm is at park; `D` moves to park through the limiter, then goes limp. *Why:* hobby servos give the Nano no position feedback, so after a reset it can't know the pose; any pulse would snap the joint at full speed. *Alternative:* hold on `D` (only works when the pose is known, never after a reset). **Mechanical requirement for Ishaan:** a stable limp park pose.
- **Auto-reset:** the Nano sends an `R` boot banner; the laptop waits up to 3 s for it before sending anything. *Alternative:* a 10 µF RESET capacitor (has to be removed for every upload).
- **Out-of-range pulse:** reject the whole frame, keep the previous target, reply `E,<seq>,3`. *Why:* the laptop already clamps to the workspace, so this only trips on bugs, which should show up loudly. *Alternative:* clamp (hides IK bugs).
- **Status:** v1 is agreed once Ishaan and Siddharth have read it.

## D7: 3-person plan details (2026-10-31, Vyom)

- **CAD tool: all SolidWorks** (resolves D3). Ishaan learns SolidWorks; Vyom's SolidWorks part is the **base turntable** (proposed, due Nov 12).
- **Servo replacement scope:** only the MG996R (J0–J2) need 180° replacements (3, plus 1 spare). The MG90S were ordered as 180° (fine). The SG90 aren't used, so no replacement.
- **Vyom's hours:** ~5–8 h/week (updated later on Oct 31; was 4–7). Vyom **keeps firmware** (D1). Fallback: Siddharth takes the laptop side of the protocol (`arm/comms`) if Vyom falls behind.
- **Kinematics code:** written by Claude at Vyom's request (`arm/kinematics/`, `tests/test_kinematics.py`, 10 tests), following Vyom's hand derivation. Credit for Claude goes in the README only (D9), not in commit lines.
- **Plan page:** https://claude.ai/artifact/FYa2ohKX7dTyKSVxJqvHiQ; `docs/TIMELINE.md` v3 mirrors it.
- **Assumption to confirm:** Ishaan and Siddharth at ~5–8 h/week each.

## D8: New split: everyone owns half of two areas (2026-10-31, agreed on a call by all three). Supersedes D1 and the role parts of D7.

| Area | First half | Second half |
| --- | --- | --- |
| Software | **Vyom:** laptop: vision/hand tracking, smoothing filter, mapping, IK (done), sim, gesture modes, logging/metrics | **Ishaan:** Arduino firmware (parser, states, watchdog, PCA9685, motion limiter), laptop↔Arduino comms (`arm/comms`), calibration code |
| Electronics | **Siddharth:** power chain (charger → PD trigger → LM2596 → fuse → switch → servo rail), power board, current measurement | **Ishaan:** signals: Nano ↔ PCA9685 hookup, pin map, servo cables/harness, servo test, calibration measurements |
| Mechanical | **Vyom:** SolidWorks of the arm links + base turntable, full assembly model, `config/arm.yaml`, test coupon + all printing | **Siddharth:** caliper measurement sheet, collects the torque estimates → arm size, gripper in SolidWorks, non-printed hardware, assembly + fit fixes |

- **Checks:** Vyom checks Ishaan's firmware and Siddharth's gripper. Ishaan checks Vyom's laptop code and Siddharth's power board. Siddharth checks Vyom's CAD before printing and Ishaan's signal wiring.
- **Why:** each person gets two areas (breadth for interviews) and every area has two people (no single point of failure).
- **Trade-offs:** Vyom gives up firmware (the embedded gap on the resume), but gains real SolidWorks + DFM + printing work. Ishaan implements the protocol Vyom designed (D6).
- Hours: all three ~5–8 h/week. Plan page: https://claude.ai/artifact/FYa2ohKX7dTyKSVxJqvHiQ (v3 has this split).
- **Update 2026-11-08 (swap):** Siddharth had already started the base (`SolidWorks Parts/Enclosure.SLDPRT`), so **Siddharth now owns the base enclosure + lid + turntable** and **Vyom owns the gripper**. Vyom keeps the arm links + shoulder bracket, the full assembly and printing. Checks swap with it: Vyom checks Siddharth's base, Siddharth checks Vyom's gripper and links.

## D9: Repository setup (2026-10-31, Vyom)

- **Public** GitHub repo `RoboArm` (vyomvmehta/RoboArm). Branch protection on `main` (PR + 1 approval, no force-push). Collaborators: Ishaan, Siddharth.
- **Not pushed (stays on Vyom's laptop):** `CLAUDE.md` and `docs/PROGRESS.md`. Pushed: README, PROTOCOL, TIMELINE, DECISIONS, CHECKLIST, code, tests.
- **Credit for Claude:** a "How we built this" section in the README only; **no Co-Authored-By lines** on commits.
- *Alternatives:* private until the demo (needs GitHub Pro for branch protection); sharing CLAUDE.md too.

## D10: V1 = interface control, V2 = gesture control (2026-10-31, team; Siddharth's idea)

- **V1 (the plan up to the January demo):** the arm is controlled from a **web page** served by the laptop. It opens in the laptop's browser or on a phone (over a hotspot, since UW eduroam often blocks phone→laptop connections). Two modes: **a slider per joint** (testing, calibration) and **point-and-go** (type a target x/y/z and the IK solves it). V1 demo: **live pick-and-place from the page** (no record/replay in V1).
- **V2 (later):** hand-gesture control (MediaPipe) as originally planned, swapping the web page for the camera as the input. Vyom starts V2 hand tracking early **only if V1 software is on track**.
- **Why:** removes the riskiest, least predictable part (single-camera depth, jitter, smoothing lag) from the critical path, so a working arm is far more likely by Dec 9. The laptop↔Arduino protocol, IK, calibration and firmware are identical in V1 and V2; only the input changes.
- **Alternatives:** gestures straight away (original plan; higher risk); a desktop-only window (simpler, but no phone control).
- **Trade-off:** "gesture-controlled" is only true once V2 ships. Until then the resume line is "web/phone-controlled 5-DOF arm with IK".

## D11: Finish V1 in November (2026-10-31, team)

- **Constraint:** finals run from about Dec 7 to Dec 20, then travel. From January, Ishaan and Siddharth are on co-op away from Waterloo; Vyom has a study term.
- **Decision:** compress V1 into November. V1 works by **Sun Nov 22**, demo video by **Sun Nov 29**, spare week to **Sun Dec 6** (hard stop). The arm stays with Vyom. January = Vyom solo: write-up + V2. See `docs/TIMELINE.md` v4.
- **What changes:** CAD in one week (review Sun Nov 8, was Nov 13). The whole arm printed Nov 9–12 (was Nov 16–20). Missing parts (incl. the MG996R replacements) bought on **Amazon.ca on Mon Nov 2** for speed instead of AliExpress. Build days Nov 14–15 and Nov 22. Hours: Vyom ~8–10, others ~6–8 h/week in November.
- **Cut order if behind:** phone support → point-and-go → a simpler gripper.
- **Alternative considered:** keep the Jan 10 target. Rejected: only Vyom will be in Waterloo after December.
- **Update 2026-11-05 (Vyom):** the demo video and write-up material move to **January** (Vyom, during the 1B term). The team's only goal before Dec 6 is a **working arm, as early as possible**; Nov 23 – Dec 6 becomes fix-and-harden time instead of demo time.

## D12: Torque estimate: one owner + one checker (2026-11-01, Vyom)

- **Decision:** Vyom does the shoulder-torque estimate (Claude checks the method and arithmetic); **Siddharth re-checks it against the real masses** from his measurement sheet. Replaces "all three do it independently".
- **Why:** saves two people ~30 min each in the busiest week. A check against measured masses still catches the riskiest errors (wrong inputs), which a method check alone wouldn't.
- **Alternative:** three independent estimates (stronger cross-check, more time).

## D13: Electronics inside the base (2026-11-01, Vyom; team to confirm on the Nov 2 call)

- **Decision:** the Nano, PCA9685, power board (LM2596, fuse, capacitor) and kill switch go **inside the arm's base**, which doubles as an enclosure. The links carry only the motors and their cables.
- **Why:** it's a portfolio piece, so it should look finished; a closed base also protects the boards and is easier to carry.
- **Requirements this creates** (for the cable and board plan and the base CAD):
  - **Access without taking the arm apart:** a bottom plate or side panel held by screws, so boards can be probed and re-plugged during the current measurement (Nov 18) and calibration (Nov 21).
  - **Openings:** kill switch on the front, within reach; USB-C to the Nano; the power cable in.
  - **Vent slots** beside the LM2596 (it gets warm under load).
  - **Cables** from the turntable into the base pass close to the rotation axis, with slack for the base's full rotation.
  - **Stability:** the stretched-out arm tries to tip the base, so give it a wide, heavy bottom (e.g. an MDF plate) that can be clamped or weighted.
- **Cost:** roughly 50–80 g of extra PLA (about $3–5) for the enclosure walls. Check against the ≤ 300 g batch B cap (D5) at the Nov 8 review; if it's over, make the bottom plate from MDF/plywood instead of printing it.
- **Alternatives:** boards on an open plate beside the base (cheaper, easiest to probe, no heat issue, but looks unfinished); boards on the arm (rejected: adds torque at the shoulder and wires flexing across joints).

## D14: Arm size 11 / 10 / 7 cm (2026-11-04, team)

> **DECIDED (2026-11-09, all three): option C, four-bar elbow, designed to 13 / 12 / 7 cm.** Both shoulder-axis MG996Rs sit on the turntable (coaxial); the elbow motor drives the forearm through a crank and rod, so the forearm's angle is set absolutely. 13/12 keeps the shoulder at ~35% of rated stall and ≤ 50% even if the clones are only 70% as strong. Upsize to 15/14 only if the water-bag stall test (MG996Rs arrive ~Nov 17) shows the motors are close to rated. Cost: ~3 more days of CAD, bearings at the elbow, dead positions at straight / fully folded, and the elbow servo maps to the forearm's absolute angle (θ1 + θ2) in calibration. Below is the original record.
>
> **ON HOLD (2026-11-05, team):** the team wants the arm as big as possible and is weighing (A) direct drive 11/10/7, (B) direct drive with a stronger shoulder servo, ~14/12/7, (C) a four-bar elbow, 13/12/7 to 17/16/7 depending on the measured MG996R stall torque (four-bar table in PROGRESS.md, Nov 5). Parts get tested first (servo stall torque, LM2596 stall test, PD trigger). The CAD waits for this decision; every day of waiting moves V1 by about a day.

- **Decision:** upper arm (shoulder → elbow axis) **110 mm**, forearm (elbow → wrist axis) **100 mm**, wrist axis → grasp point **70 mm**. Direct-drive elbow (no four-bar). `config/arm.yaml` uses these.
- **Why:** every joint holds the worst case (arm stretched flat, 30 g block) well inside the 50 % rule: shoulder 34 % of MG996R stall (49 % even if the clones are 30 % weak), elbow 13 %, wrist 18 % of MG90S stall ([TORQUE.md](TORQUE.md)). It picks a block straight down anywhere about 90–210 mm from the base axis, and the demo layout is flexible (we fit the block and target zone inside that ring later).
- **Alternatives:** 10 / 9 / 7 (≈ 32 % shoulder, reach ~205 mm: a bit more precise, less reach); 12 / 11 / 7 (≈ 37 %, reach ~245 mm: more sag and tip error, more plastic). Four-bar elbow (less shoulder torque, but more parts and IK changes; not needed at 34 %).
- **Re-check** with the SolidWorks masses at the Nov 8 review.

## D15: Print clearances from the test print (2026-11-03, Vyom; provisional until the two checks below)

Batch A (screw strip + bearing block), printed on a **Bambu Lab P2S, Bambu PLA Basic (black), default profile** (0.4 mm nozzle, 0.2 mm layers). Measured with calipers by Vyom + Siddharth. **Valid for this printer, filament and profile only**: print batch B the same way.

| Feature | Drawn (mm) | Measured (mm) | Fit | Use |
| --- | --- | --- | --- | --- |
| M3 hole | 3.0 / 3.2 / 3.4 | 2.79 / 2.90 / 3.2–3.4 (oval) | screw test still to do | **Draw 3.45** (Vyom: 3.4 came out 3.2 × 3.4, nearly enough; more risks a loose fit) |
| M3 nut pocket (across flats) | 5.6 / 5.8 / 6.0 | 5.54 / 5.80 / 5.97 | 5.6: drops in, doesn't spin (falls out); 5.8 spins slightly; 6.0 spins | **Draw 5.6** |
| M3 nut pocket depth | 2.6 | 2.6–2.7 | nut sticks up in all three | **Nut thickness + 0.3** (measure the nut) |
| 608 seat | 22.0 / 22.2 / 22.4 | 21.97 / 22.07 / 22.32 | 22.0: firm press, hard to remove; 22.2: stays in, easy to remove; 22.4: drops through. Bearing spins freely in both | **22.0** where the bearing stays in for good; **22.2** where it must come out |

- **Lesson:** shrinkage depends on size. Small holes lost 0.2–0.3 mm; the 22 mm seats and the hexagons lost only about 0.03–0.1 mm. One global "add 0.2 mm" rule would have been wrong for both. (Before printing, Claude predicted 22.2 would be the press fit; it was 22.0.)
- **Still to check:** (1) push a real M3 screw through the 3.4 hole (borrowed from RidgidWare); if it slides, 3.45 has a little margin; (2) measure the nut's thickness to set the pocket depth.
- **Motor pockets (frames, tested 2026-11-04 by feel, no calipers):** pocket = body + clearance, 5 mm plate, motor pushed in bottom-first until the tabs rest on the plate.

  | Motor (body) | +0.10 pocket | Use |
  | --- | --- | --- |
  | MG996R (19.8 × 40.5) | firm fit, no wiggle, stays in upside down | **Draw 19.9 × 40.6** (+0.10). Also confirms the 40.5 length (the sheet's 39.3 is another dimension). |
  | MG90S (11.9 × 22.8) | goes in, stays in upside down, some wiggle, pushes out easily | **Draw 11.9 × 22.8** (+0.00), untested; the tab screws hold it anyway |

  - **The cables jam.** The wires leave the bottom of one end face and have nowhere to go in a closed pocket. Every motor pocket gets a **cable slot** in the wall at the cable end, running the full depth of the pocket: about 6 mm wide for the MG996R and 4 mm for the MG90S (check with a ruler across the cable exit).
- **Servo mounting dimensions (Nov 8, team; match the published drawings; spot-check tab span + hole spacing on a real servo):**

  | | MG996R | MG90S |
  | --- | --- | --- |
  | Tab span, tip to tip | 54.0 | 32.2 |
  | Body bottom → underside of tabs | 26.8 | 16.0 |
  | Tab hole | 4.4 (no grommet/eyelet) | 2.0 |
  | Hole spacing along × across (centre-centre) | 49.0 × 10.0 (2 holes per tab) | 27.5 (1 hole per tab) |
  | Shaft centre → nearest body end | 10.5 | 5.6 |

  - MG996R: skip the rubber grommets and brass eyelets (rubber lets the motor wobble). M3 screws through the 4.4 tab holes into captive M3 nuts; printed holes 3.45. The pocket locates the motor; the screws only clamp it.
  - MG90S: M2 screws. Printed clearance hole about 2.4 mm (small holes print 0.2–0.3 mm undersize, D15), or 1.7–1.8 mm if using self-tapping M2 screws into the plastic.
- The motor-arm recess is still untested.

## D16: Servo power from the Apple 96 W charger at 15 V; try the LM2596 first (2026-11-03, Vyom + Siddharth). Updates D4.

- **Chain:** Apple 96 W USB-C charger → USB-C PD trigger (ZY12PDN) set to **15 V** → **LM2596** set to **6.0 V** → **5 A slow-blow fuse** → kill switch → motor rail (2200 µF / 16 V) → PCA9685 V+. Nano powered from the laptop's USB; all grounds tied.
- **Why 15 V:** at 9 V the charger offers only 3 A (27 W, roughly 3.8 A at 6 V); at 15 V it offers 45 W, plenty for the arm's realistic 3–5 A peaks at 6 V.
- **Why the LM2596 first:** we already own it. It's good for about 2 A continuous (3 A peak, with a heatsink), and the chip has its own current limit and thermal shutdown. **Test it** on the power board (one MG996R held stalled for 1–2 s) and at the Nov 18 current measurement. **If it sags, gets too hot or cuts out, switch to an XL4015 5 A CC/CV module** (about $5–8).
- **Fuse:** 5 A slow-blow, protecting the wiring against shorts (the LM2596 limits itself). The 8 A fuses we own are being returned.
- **Risk:** if the arm pulls more than the charger agreed to, a PD charger cuts power briefly (motors limp, then a jump when it returns). While the charger runs the arm, the laptop runs on battery.
- **Alternatives:** buy the XL4015 now (more margin, about $6, but delivery lead time); a 6 V ≥ 5 A barrel supply (simplest); the original 9 V trigger (marginal).

**Update 2026-11-04 (team, while ordering).** AliExpress shipping was too expensive, so the order moved to Amazon.ca (Prime):

- **PD trigger:** a DIP-switch USB-C PD trigger board (5/9/12/15/20 V, USB-C socket input) from Amazon.ca instead of the ZY12PDN, set to **15 V**. **Arrives by Nov 6.** Check 15 V with a multimeter before connecting anything; if it reads 9 V or 5 V, try another USB-C cable.
- **Fuse: use the 8 A fuses we already own** (3.6 × 10 mm, wire leads), soldered straight onto the power board between the converter and the kill switch. No holder, no 5 A fuses, no return. Why it's acceptable: the charger supplies at most 3 A at 15 V and the LM2596 limits itself at about 3 A, so even a 5 A fuse would almost never blow. The fuse is the last line of defence against a dead short in the wiring after the converter, and 8 A still blows before 18 AWG wire overheats. Revisit if we switch to a supply that can deliver 5 A or more (or set the XL4015's current-limit knob to about 4.5 A).
- **XL4015: not bought.** On Amazon.ca it arrived Nov 14–20 for about $15 with shipping: too slow to help and too expensive as an idle spare. Instead:
  1. **Test the LM2596 this week** on a bench supply (15 V, 2 A limit): set 6.0 V first, then hold one MG996R stalled 1–2 s. Pass = stays above about 5.5 V, warm but touchable, never cuts out.
  2. **If it sags:** run the motors gently (the motion limiter ramps speed; the web page can move one joint at a time). Normal motion draws about 0.2–0.5 A per motor holding and 0.5–1 A moving; peaks come from several MG996Rs starting together.
  3. **If it dies:** set the PD trigger to **5 V** and power the motor rail directly (no converter). Still capped at 3 A; the MG996R loses torque (about 9.4 instead of 11 kg·cm stall), so the shoulder runs at about 34 % of stall instead of 29 %, still under the 50 % rule.
  4. **For the demo:** a borrowed bench supply (6 V, 5 A limit) removes any doubt.
  5. Ask RidgidWare whether they sell a buck converter module; buy one only if it's a few dollars.
- **Heatsink** for the LM2596 from RidgidWare (cheapest way to raise its sustained current).

**Test result 2026-11-08 (no meter yet):** trigger at 9 V, LM2596 at 6.0 V; one MG996R (360° version, used as a load) stalled by hand for 1–2 s through the PCA9685: no cut-out, LM2596 not warm. Provisional **pass**; still to read the output voltage during a stall with a multimeter.

## D17: Gripper = rack-and-pinion parallel jaws, built by script (2026-11-09, Vyom; Siddharth checks)

- **What:** one MG90S turns a printed pinion (module 1.5, **16 teeth**, 24 mm pitch dia, 20° PA) between two **identical** racks; the second jaw is the same part turned 180°. Opening 0–40 mm = 20 mm per jaw = 96° of servo turn. Racks slide on rails in the body, held down by an M2 screw in a slot. Parts: `SolidWorks Parts/Gripper Body|Pinion|Jaw.SLDPRT` + `Gripper.SLDASM`, generated by `tools/cad/build_gripper.py` (every dimension is a named parameter at the top).
- **Why:** jaws stay parallel and centred on the IK's grasp point; opening is exactly linear in servo angle, so `gripper_to_pulse` (straight line) is correct; fewer pivots than a linkage. Module 1.5 because module-1 teeth don't print cleanly with a 0.4 mm nozzle. Rack addendum shortened to 1.25 mm to avoid interference near the pinion root. 0.1 mm backlash per tooth and 0.1 mm extra centre distance for print slop. Grip force at stall ~1.5 kg (1.8 kg·cm / 1.2 cm); close to just under the block size so the servo doesn't sit stalled.
- **Verified in SolidWorks:** interference check = 0 overlaps at closed, half-open and fully open (pinion turned by travel/R); turning the pinion the wrong way shows 4 collisions, so the check is sensitive.
- **Found while building:** with 15 teeth (first version) the second jaw collided with the pinion: an odd tooth count puts the top and bottom of the pinion half a tooth out of phase, so two identical racks 180° apart can't both mesh. The tooth count must be even.
- **Alternatives:** single moving jaw (block lands off-centre), parallelogram linkage (more pivots, opening not linear in angle), worm drive (slow, heavy).
- **Placeholders (update before printing):** pinion-to-horn screw holes (horn hole radius not measured yet; placeholder r = 6 mm, Ø1.2 pilots), pinion height Z_P0 = 14 mm (depends on the real horn thickness; check with the servo + horn in hand), wrist mount (2× M3 posts until the wrist bracket exists), TPU finger pads not modelled.
- **Mass:** 28.7 g if printed solid (body 14.5, pinion 3.0, jaws 2× 5.6). The torque check budgeted ~20 g printed; expect ~22–25 g printed, which adds roughly 0.1–0.2 kg·cm at the shoulder (~2% of stall). Acceptable; trim the body if the four-bar check gets tight.

### D15 update (2026-11-10): horns measured (Vyom, ruler, mm)
| Horn | Hub | Holes (centre to hole centre) | Hole size | Thickness |
| --- | --- | --- | --- | --- |
| MG90S (plastic, double arm) | OD 7.0, sticks up 3.5 above the arm; screw hole Ø3.0, head recess Ø5.0 | 6.0 (first), 17.0 (outermost) | Ø2.0 | 5.0 at the hub, 2.0 at the tips |
| MG996R 25T aluminium | — | 8, 20, 29 | Ø3.0 (M3) | 6 at the hub, 4 at the arms; tab underside → top of fitted horn 13 |

MG90S height, tab underside to the top of the fitted horn arm: **14.0** (sets the pinion height Z_P0). Board heights: Nano 19, PCA9685 15, LM2596 15 + heatsink, PD trigger 14; base interior ≥ 30.

Gripper: the MG90S horn arms are trimmed to ~8.5 mm radius so they fit under the pinion and clear the racks/rails; the pinion screws to the horn through the r = 6 holes (Ø1.6 pilots) and has a Ø7.6 × 3.8 recess for the hub and a Ø5.5 hole for a screwdriver to reach the horn's centre screw.

### D17 update (2026-11-10): mitten look, fixed fingers (team)
Jaws reshaped as a thumb and four joined fingers ("mitten"), fingertips curled slightly inward, so the gripper looks like a pinching hand. The mechanism is unchanged: the grip faces stay flat and parallel, so the opening stays linear in servo angle. Rejected for now: fingers that tilt outward when open and inward when closing (pivot + cam slot): grip faces parallel at only one opening, curved calibration, +2 pivots of slop, ~1 day of CAD on a part due to print ~Nov 18. Candidate for January with the swappable one-servo hand. Extra cost: none beyond a few grams of PLA.

### D15 update (2026-11-10): M3 nut pocket depth = 4.2
Rule from the test print: nut thickness + 0.3. The nut measured 3.87 (Nov 4), so **draw 4.2 deep**. (2.6 was only the test depth: the nuts stuck up.) Leave ≥ 2.5 mm of plastic behind the nut, because the screw pulls the nut into that floor.

### D15 update (2026-11-20): fits on the UltiMaker S5 (the printer for batch B)
The Prusas need SD cards we don't have, so batch B prints on the UltiMaker S5 (Cura, Generic PLA, AA 0.4, Fast 0.2 mm, 195 °C). Fit test reprinted there with supports **off** (with supports on, Cura filled the holes and nut pockets with pillars). Press-in results (Vyom + team; caliper had no battery, so fits were judged by feel):
| Feature | Fits | Drawn in the parts now |
| --- | --- | --- |
| MG996R pocket | **+0.25** snug, no wobble | Shoulder Bracket 19.9 × 40.6 → **20.05 × 40.75** (grown about its old centre) |
| MG90S pocket | **+0.10** snug (+0.25 pops out) | Forearm + Gripper Body 11.9 × 22.8 → **12.0 × 22.9** |
| 608 seat | **22.2** firm (22.0 too tight to remove, 22.4 drops out) | Upper Arm Ø22.0 → **Ø22.2** |
| M3 nut pocket | 5.6 prints 5.6 | unchanged (5.6 AF × 4.2) |
Arm Human rebuilt with these: 0 interferences at the 20 poses, hand clear at 2–40 mm. Print set re-exported to `STL/Arm Human/`; tight-fit plate = `Print Nov 18/UltiMaker plates/Plate 5`. Plain `Arm/` and `Gripper/` STLs in `STL/Arm (plain, not used)/` still have the old sizes. Hardware check (Nov 20): an M3 nut presses into the 5.6 pocket and stays (perfect); an M3 screw passes 3.2 and up and is a snug slide in 3.4, so the 3.45 clearance holes stay. (An M2 is slightly loose in 3.0.)

## D18: Shoulder bracket for the four-bar (2026-11-10, Vyom built it in SolidWorks; Siddharth checks)

- **What:** `SolidWorks Parts/Shoulder Bracket.SLDPRT`. 80 × 60 × 5 base plate (mid-plane, so its top is at +2.5) with 4× M3 (Ø3.45) on a **60 × 40** pattern = the interface to Siddharth's turntable/lid. Two 50 × 66 towers, **7 mm** thick, inner faces **39 mm** apart. MG996R pockets 19.9 × 40.6 cut through both towers in one feature; shaft axis **47.5 above the origin = 45 above the plate top = 50 above the plate's underside**; 4× Ø3.45 tab holes per servo on 49 × 10; M3 nut pockets 5.6 AF × 4.2 deep on the outer faces. Mass 71.4 g (PLA, solid).
- **Why:** both MG996Rs coaxial with their shafts pointing inward, so the upper arm and the four-bar crank sit between the towers. Gap 39 = horn 13 + upper arm 6 + clearance 2 + crank 5 + horn 13 (tab underside → top of the fitted aluminium horn measured 13). Axis 45 above the plate because the aluminium horn reaches ~33 mm from the shaft. Towers 66 tall so the top tab holes keep 4.6 mm of plastic above them; 7 thick so the 4.2 nut pockets keep a 2.8 mm floor.
- **Checked:** volume matches a hand calculation to 0.1 mm³ (57,580 mm³), so every feature is where intended. Cable slot not needed: through-pockets, and the MG996R cable exits near the body bottom, ~20 mm outside the tower (confirm with a real servo).
- **Still to add:** a cable hole matching Siddharth's turntable layout. Aluminium horn: 6 mm at the hub, 4 mm at the arms (confirmed Nov 10).
- arm.yaml: `shoulder_offset` → 0 (the bracket is centred on the turntable axis); `shoulder_height` = base + turntable + 50, still an estimate.

### D18 update (2026-11-11): towers 44 mm apart
The four-bar needs a layer for the rod as well, so the gap is 13 + 6 (upper arm) + 1 + 5 (rod) + 1 + 5 (crank) + 13 = **44**, not 39. Plane1 offset 19.5 → **22** (one number; everything else follows).

## D19: Four-bar arm links (2026-11-11, Claude built by script for Vyom; Siddharth checks)

- **Parts** (`SolidWorks Parts/`, generated by `tools/cad/build_arm.py`): Upper Arm 18.0 g, Crank 3.1, Rod 8.8, Forearm (+ lever) 15.0, Elbow Spacer 0.1, Wrist Bracket 12.7 = **57.8 g** solid PLA. `Arm.SLDASM` = shoulder bracket + links + gripper.
- **Geometry:** parallelogram O–E–L–C: upper arm 130, rod 130, crank 30 = lever 30 (lever points back from the elbow, so forearm angle = crank angle + 180°). IK is unchanged (still a 130/120/75 serial arm); only calibration changes: the elbow servo sets the forearm's absolute angle θ1 + θ2.
- **Layers along the shoulder axis** (z from the bracket's centre): upper arm +3..+9 (elbow boss +2.5..+10.5), rod −3..+2, crank and forearm −9..−4. Links in different layers can't collide; they meet only at pins.
- **Crank 30, not 25:** at 25 the pin hole sat 1.5 mm from the horn screw at 20.
- **Elbow:** 608 pressed into the upper arm's boss (seat Ø22.0 × 7, 1 mm lip, lip hole Ø16 holds only the outer ring). Forearm boss + Ø11 collar and a printed Ø11 spacer under the bolt head clamp **only the inner ring**, so the bearing turns freely. **M8 × 30 bolt + nut + washer (to buy).**
- **Rod pins:** M3 screws with nylock nuts; Ø7 × 1 mm pads so the rod rubs on a small ring, not a whole face. Snug the nylock, then back off ~¼ turn. 623 bearings would remove the slop later.
- **Wrist bracket:** disc on the MG90S horn + a plate 20 mm out that the gripper's 2× M3 posts bolt to → wrist axis to grasp point 75 → **arm.yaml l3 70 → 75**.
- **Checked in SolidWorks:** interference = 0 at home, far reach, near, reaching high, park, wrist −70 to −100 and +50, elbow folded (−145) and nearly straight. Three real problems found and fixed along the way: the forearm's rounded end reached 8 mm further than designed and hit the wrist bracket; the elbow boss reached into the rod's layer and hit the rod with the elbow folded; the wrist bracket + gripper fold into the forearm at −110°, so the **wrist limit is now −95°** (clear at −100). Straight-down picks across the 100–240 mm ring still pass. Wrist bracket volume matches a hand calculation exactly (10,239.8 mm³), which confirms the side holes.
- **Assembly order:** (1) captive nuts + servos into the shoulder bracket, servos at 1475 µs (corrected from 1500 on 2026-11-24, D28: 1475 is the measured mid-travel, and `config/calibration.yaml` has always said so); (2) crank onto the elbow horn (horn screws from the top, pin screw head underneath) and press it on; centre screw down through the crank's Ø6.5 hole; (3) rod onto the crank pin, nylock on top; (4) upper arm onto the shoulder horn (screws from below), press on, centre screw down the axis; (5) 608 into the upper arm; forearm boss up through the lip, spacer on top, M8 bolt down, nut underneath; (6) rod's other end onto the lever (head on top, nylock underneath); (7) wrist MG90S into the forearm from below (M2 screws), horn + bracket screwed together, pressed on, centre screw through the bracket's Ø5.5 hole; (8) gripper onto the bracket, 2× M3 from behind.
- **Rough torque split (solid masses, for Vyom/Siddharth to redo properly in TORQUE.md):** arm stretched flat with a 30 g block, both servos act about O. Elbow servo ≈ forearm-side moment about E ≈ 1.7 kg·cm; shoulder ≈ total moment about O − elbow ≈ 3.4 − 1.7 ≈ 1.7 kg·cm, so each is about 18% of the MG996R's rated 9.4. The four-bar splits the load between the two motors.

### D17 update (2026-11-11): tilting fingers (Vyom: 15° flare, option b = tips in)
Replaces the fixed mitten (Nov 10). Each finger is its own part on an M2 pivot on its rack's block; a follower pin H_F = 14.3 below the pivot rides in a **vertical slot** fixed to the gripper body at x = 17.8. The rack moves the pivot sideways but not the follower, so sin(tilt) = (x_pivot − 17.8) / 14.3 ≈ 4°/mm: **+15.0° at 40 mm (rest, flared), −5.2° at 30 mm (tips in, pinch), −17.5° at 24 mm.** Below ~24 mm the fingertips collide, so the rack slot (also the end stop) now limits the opening to **24–40 mm** (`arm.yaml` closed_mm 24) = 8 mm of rack travel = ~38° of servo turn. Mitten: four fingers (three 1.2 mm gaps) on rack A, a shorter thumb on rack B; the gear and racks are unchanged and the opening is still linear in servo angle.
- Parts: Gripper Rack (×2, identical) 2.4 g, Fingers 2.5, Thumb 1.6, Body 17.3 (+ follower plates), Pinion 2.9 = 29.1 g solid. `Gripper Jaw` is retired.
- Checked: 0 interferences at 24, 28, 30, 34, 38, 40 mm; a control (fingers forced to −45° at 24 mm) collides, so the check is sensitive. The follower slot cut was verified by volume.
- Knock-on: l3 75 → **80** (the grasp moves to the tilted tips); whole arm re-checked with the new gripper: the elbow fully folded (−145°) let the thumb graze the shoulder bracket, so the **elbow limit is now −140°** (the closest pick needs ~−133°). Calibration: the gripper now spans 24–40 mm over ~38° (~420 µs at 11 µs/°), so update the gripper pulses on `calib/provisional`.
- Costs accepted: grip at the fingertips (fine for light blocks), 2 pivots of slop per finger, +4 small screws (2× M2 pivot, 2× M2 follower).

### D17 update (2026-11-12): curled fingers (Vyom chose option A)
Fingers are now bent like a relaxed hand: palm 9 mm straight, middle segment 7 mm curled 20° in, fingertip 6 mm curled 40° in, rounded tips; thumb 8 mm + 8 mm curled 30°. The four fingers separate from the big knuckle up; the palm stays one piece. Still on the tilting mechanism (15° flare at rest).
- **Option B was also built and shown** (fixed bent fingers, no tilt: middle + tip lie flat on the block at any size, fewer parts). Vyom chose A for the look, accepting that **only the fingertips touch** the block (measured: palm and middle segments stay 3.5–4.9 mm clear at a 30 mm block, which is gripped at a base opening of 36.2 mm). Fine for light blocks; fingertips take the load.
- Minimum opening 24 → **26 mm**: at 24 the curled tips would pass only 1.3 mm apart (6.1 mm at 26). Rack end stop moved; `arm.yaml` closed_mm 26.
- **l3 80 → 88** (the grasp is now at the fingertips). Whole arm re-checked: 0 interferences at all 11 poses; tests pass. Gripper 0 interferences 26–40 mm. Calibration (calib/provisional): gripper 1316–1684 µs (7 mm of rack travel = 33° of servo).
- Note: "opening" in arm.yaml / the web page is the distance between the finger roots, not between the fingertips.

## D20: Encased arm, option (2026-11-13, Vyom asked; Claude built by script; PROPOSED, team to decide)

- **What:** `SolidWorks Parts/Arm Encased/` = the D19 four-bar arm (same links, IK, calibration) plus 1.2 mm shells so no servo or wire is visible: two fixed **Shoulder Caps** over the towers and MG996R bodies; a drum ring on the **Crank** and one on the **Upper Arm Shell** (Ø84, centred on the shoulder axis) that turn with their joints and hide both servo tops and horns; an **Upper Arm Shell** wide enough to contain the rod's whole sweep, with a dome over the elbow bolt; a **Forearm Shell** (cable trough underneath + housing over the wrist MG90S); a **Hand Shell** round the gripper servo with a hood back over the wrist axis. Built by `tools/cad/build_arm_encased.py` from build_arm's own functions, so the originals stay the single source of truth.
- **Cable path:** gripper lead → hood → down the wrist axis (twist only) → forearm trough ← wrist lead; elbow: through a **hollow M8 bolt** (Ø4.5–5 bore, replaces the plain M8) → upper arm shell → into the shoulder drum, a U-turn loop round the shoulder servo (inner side fixed, outer side turns with the arm) → Ø6 hole in the shoulder-side tower → cap → base. MG996R leads drop down inside the caps. Servo plugs don't fit the bores: de-pin the Dupont housings (or splice) to thread the leads.
- **Changes to the mechanism parts (copies only):** Shoulder Bracket + Ø6 cable hole at (−16, −33.4) from the axis; Upper Arm and Forearm + 2 heat-set M3 insert holes each; Crank + drum ring and 2 spokes. Two servo tab screws per side become M3 × 30 with the nut in the cap's boss.
- **Limits tighten:** elbow −140 → **−135** (at −140 the hand shell hits the shoulder drums/caps; closest table pick needs −133); wrist −95 → **−90** (at −95 the hand shell hits the forearm shell). Table picks (z ≤ 80, r 100–220) are unaffected; a few straight-down poses at z 80–120 and r ≥ 180 are lost.
- **Checked in SolidWorks:** 0 interferences at 20 poses (IK home/far/near/high/park, wrist −70..−90 and +50, elbow straight, −130, −135, shoulder −20 and 140 with the elbow straight and folded, flat reach with the wrist at −85/−90/+50). The first runs found and fixed: the sleeve hitting the base plate at shoulder −20, the wrist housing's back wall crossing the forearm, and the two limits above. Servos, horns and screws are not in the CAD; their clearances come from spec-sheet sizes (tightest: drum ring 1.8 mm outside the MG996R tab corners). **Measure a real MG996R before printing.**
- **Mass (moving, PLA):** shells 68.7 g (Upper Arm 29.3, Forearm 24.3, Hand 15.1) + crank drum 9.4 g; LW-PLA shells ≈ 42 g. Torque: see TORQUE.md "Encased arm".
- **Not decided:** whether to build it at all (printing budget D5; V1 deadline Nov 29). Nothing in config/arm.yaml changes unless the team adopts it.

## D21: Flat straight fingers, gear enclosed; human-arm option (2026-11-15/16, team decision on the fingers; Claude built by script)

### Fingers (ADOPTED by the team, Nov 15–16): flat, straight, parallel, gear inside a cover
Replaces the tilting, curled mitten fingers (D17 updates Nov 11–12). Nov 15 the team asked for flat, robotic fingers that don't bend or tilt and maximise grip; a plain 40 × 40 jaw was tried first, then (Nov 16, Vyom) it must still read as **fingers**, and the **gear must be inside** the gripper.
- **What:** **Gripper Fingers** (rack A): four flat, straight fingers (8.9 mm wide, 1.5 mm gaps; tips at z 61 / 65 / 63 / 57 like index–little, 2 mm tip chamfers) on a solid band up to z 33, all in one 3 mm plate, y ±20. **Gripper Thumb** (rack B, turned 180°): one flat thumb 14 mm wide, tip z 58. Every face is one plane with horizontal **grip grooves** (1.0 wide, 0.8 deep, 2.5 pitch); fingers and thumb stay parallel at every opening.
- **Mount:** each rack carries a **stem** (x_e −5..+8, y 15.5..20, up to z 25); the finger plate's foot screws onto it with **2× M2 from above** and a tongue in a pocket takes the twist. Plates can be swapped later (TPU pads, other shapes) without reprinting the racks.
- **Gear inside:** **Gripper Cover**, a rounded box (80 × 48, 1.6 walls, lid z 22.6–24.0) over deck, pinion and racks, screwed to two new posts on the body (2× M2). Only the stems come through the lid (two slots); the stems start 1.5 mm in from the tooth roots so the slots stay 1 mm clear of the teeth: **no gear or rack teeth visible**. The follower plates, pivots and tilting fingers are gone.
- **Opening 2–40 mm** (`arm.yaml` closed_mm 26 → **2**; the rack slot is still the end stop). 19 mm of rack travel per side = ~91° of servo turn: **re-measure the gripper pulses** on calib/provisional (the 26–40 mm values no longer apply).
- **l3 88 → 84:** the grasp point is mid-face (gripper z 45 = wrist axis + 39 + 45).
- **Checked in SolidWorks:** 0 interferences at 2, 6, 12, 20, 30, 40 mm.
- **Mass (solid PLA):** Body 17.4, Pinion 2.9, Rack 2× 2.3, Fingers 4.6, Thumb 2.0, Cover 17.7 = 49.2 g (was 29.1; the cover is most of it).
- **Whole arm re-checked** (plain Arm/ with the new Gripper.SLDASM, l3 84): the cover hit the shoulder bracket (317 mm³) with the elbow fully folded at −140, so the **elbow limit is now −135** (as D20; the closest table pick needs ~−133). At −135: 0 interferences at all 11 poses (IK home/far/near/high/park, wrist −70..−90 and +50, elbow −135 and straight).
- **Print:** finger plates flat on their back face (grooves up, no supports); cover upside down on its lid; rack as before, stem up.

### Arm Human (ADOPTED by the team, Nov 17; was an option Nov 13–16): human-looking skins round the same arm
`SolidWorks Parts/Arm Human/`, built by `tools/cad/build_arm_human.py` from build_arm / build_arm_encased / build_gripper (same links, IK, calibration and cable path as D20):
- **Upper Arm Skin:** spline loft with a rounded shoulder, bicep bulge and a rounded, capped elbow knob. **Forearm Skin:** fullest a third of the way down, one smooth taper to an oval wrist, a gradual scoop on top near the elbow.
- **Wrist:** the wrist bracket's flange is one smooth teardrop from the horn disc to the plate, with a round **Wrist Cap** over the horn screws (glue dot or tape pad; prise off for the screws). The gripper lead loops over the wrist in a sleeve between two grommets (forearm x 104, cuff side), like a tendon.
- **Hand:** a **Wrist Cuff** (wrist to deck, round the bracket plate and gripper servo) and a **Palm Cover** (a rounded box over deck, pinion and racks with a lid at z 22.6–23.8, screwed to two posts on the body). It replaces the Gripper Cover on this arm. Only the finger stems come through the lid (two slots); the fingers slide just above it.
- **Limits** as D20: elbow −135, wrist −90.
- **Checked in SolidWorks:** hand 0 interferences at 2–40 mm; whole arm (with the flat fingers) 0 interferences at the 20 D20 poses (an earlier run found a 0.0 mm³ touch between the cuff's corner notch and the new flange's rounded corner at every pose; notch widened by 1 mm).
- **Mass (solid PLA):** Upper Arm Skin 31.9, Forearm Skin 18.0, Wrist Cuff 8.3, Palm Cover 14.2, Wrist Cap 2.7, Wrist Bracket 12.4. Moving mass incl. block 275 g (PLA covers) / 246 g (LW-PLA).
- **Torque (worst pose, PLA covers):** shoulder 3.01 kg·cm = 32 % of stall at 4.8 V, elbow 2.24 = 24 %, wrist 0.57 = 32 %: inside the ≤ 50 % rule, also for a 70 % clone at 6 V (39 %). See TORQUE.md.
- **Decided Nov 17 (team):** this is the arm we print, with the flat fingers above. `arm.yaml` wrist limit −95 → **−90** (the Arm Human limit). The plain `Arm/` and `Gripper/` stay as the mechanism reference; their STLs are in `STL/Arm (plain, not used)/`.

### Full assembly on Siddharth's base (2026-11-17)
`SolidWorks Parts/Full Assembly/Full Assembly.SLDASM`: Arm Human + flat-finger hand on Siddharth's base (PR #10: his positioned base STEP converted to parts, with his real `Enclosure.SLDPRT` in place of the stand-in box; copies, so this folder works on its own until PR #10 merges). Arm on the lid: shoulder axis 164 above the box bottom = 174.5 above the table. That figure includes the 40 mm electronics tier, which is not being printed: on the as-built base the axis is 124 above the box bottom and 134.5 above the table, which is what `arm.yaml` now carries (D28).
- **Checked in SolidWorks, 20 poses:** every pick and normal pose clears the base; the shoulder caps sit flush on the lid (touching only). Three poses drive the arm into the base: shoulder 60 with the elbow at −130 / −135 (gripper into the lid and tray) and shoulder −20 with the elbow folded (forearm and hand into the tray). All are inside the joint limits, so a host-side **base-clearance rule** refuses them (separate branch, safety/base-clearance).
- **Base fit issues found (for Siddharth, before printing the box and tray):** the tray's lip corners (R6) don't fit the box's R10 inside corners (~20 mm³ per corner, so the tray won't seat): lip corner radius ≥ 10.4. The box's corner pilot holes sit ~1 mm outside the middle of the wall (~1.25 mm skin outside an M3). Horn + servo tab height in `grap_base_pivot.py` are still guesses (planet gear, servo bridge). No STL of the box yet.
- **Print set (Nov 18):** `SolidWorks Parts/STL/Arm Human/`, 18 files, Fine, mm: Shoulder Bracket, Shoulder Cap ×2, Upper Arm, Upper Arm Skin, Crank, Rod, Forearm, Forearm Skin, Elbow Spacer, Wrist Bracket, Wrist Cap, Wrist Cuff, Palm Cover, Gripper Body, Pinion, Rack ×2, Fingers, Thumb. ~296 g if solid (normal infill: well under the 300 g batch B budget). Bambu P2S, PLA Basic, default profile (D15). Skins, cuff and palm cover are thin curved shells: check supports in the slicer.

## D24: Disarm parks first; a second press is the emergency stop (2026-11-18, Vyom; PR #15, needs Ishaan + Siddharth to agree)

> **Restored 2026-11-22.** Added by a9d653d on Nov 18 and then dropped by a merge
> resolution on `cad/arm-shell`, so D24 was cited by `arm/control.py` and
> `docs/PROTOCOL.md` while the decision itself was missing from this file. The text
> below is verbatim from a9d653d; nothing has been reworded.

**What:** pressing Disarm makes the laptop ramp the arm to the park pose (normal speed caps, firmware limiter behind it) and only then send `D`. While it is parking the button reads **"Stop now"**: pressing it sends `D` immediately, wherever the arm is. The browser disconnecting also parks first (dead-man rule). If the park move is refused on the way or takes over 15 s, the laptop goes limp where the arm stopped and shows the reason on the page.
**Why:** `D` makes every servo limp at once; sent mid-reach it drops the arm onto the base or the table. Park is where a limp arm rests, so parking first makes going limp a non-event. But the button exists for the moment a finger is in the way, so an instant stop must stay one press away (Ishaan's review of PR #15).
**Alternatives:** (a) firmware ramps to park on `D`: needs park as pulses in the sketch, a copy of the laptop's calibration in the hardest place to change it (PR #12 discussion); (b) `D` always instant: simplest, but every normal disarm drops the arm; (c) a separate always-limp button: works too, but two red buttons is easier to get wrong under pressure than one button whose label changes.
**Protocol:** wire format unchanged; only *when* the laptop sends `D` changed (PROTOCOL.md section 3).

## D25: Aluminium servo horn measured; base print set (2026-11-22, Siddharth measured, Claude applied)

> **Superseded the same day by D26.** The horn Siddharth measured was not the one that goes
> on the turntable. Its numbers are kept below for the record; do not build from them.

The planet gear's horn pocket was built from guessed numbers (`HORN_LEN 35.0, HORN_W 8.0,
HORN_HUB_D 13.0, HORN_SCREWS [10.0, 20.0]`). Siddharth put calipers on the real horn, all
from the hub centre: **27.5** to the end of the horn, screw holes at **20.0** and **24.5**
(centre to centre), hub **10.5** across.

The arm width falls out of those for free: the outer screw sits on the centre of the rounded
tip, so the half-width is `27.5 - 24.5 = 3.0` and the arm is **6.0** wide. That also explains
the "35 x 6" on the datasheet - the 6 was the width, and it had been read as the thickness.

| | guessed | measured |
|---|---|---|
| hub pocket radius | 6.80 | **5.55** |
| arm pocket width | 8.60 | **6.60** |
| tip reach | 32.80 | **27.80** |
| screw holes | 10.0, 20.0 | **20.0, 24.5** |

The hub pocket was 2.5 mm oversize on diameter. The hub is where nearly all the drive torque
crosses from horn to planet gear, so that slop would have gone straight into the box's
rotation, and the 2.25:1 ratio (D22) multiplies it at the arm. Caught before printing.

`Base/grap_base_pivot.py` here carries the measured constants; PR #10 still has the guesses,
so expect a conflict in that one file when #10 merges - keep this version. All seven base
parts rebuild `valid=True` and servo top 66.5 still clears the 70 box height.

Print set: `Print Nov 18/UltiMaker plates/` Plate 6 (planet gear, 4 wheel forks, sun gear),
Plate 8 (base plate), Plate 9 (lid), Plate 10 (electronics tier). 8/9/10 are each alone on a
plate because no two of them fit side by side on the 320 mm usable bed.

**Still blocked:** `servo_bridge` is on no plate. Its height rides on `SERVO_TAB_FACE` (10.5,
a guess) and `HORN_T` (6.0, datasheet not calipers), which set where the horn meets the planet
gear - a wrong value breaks the mesh. Two more readings close it. Related: the two bridge pilot
holes sit ~0.5 mm inside `SLOT_R_IN` and clear the arc slots only through the angular gap;
recheck once `SERVO_SHAFT_OFFSET` is confirmed.

## D26: The horn measured was the wrong horn; hub is 14.0 (2026-11-22, Vyom measured, Claude applied)

There are three aluminium horns in the pack. D25's readings came off one of them; Vyom put
calipers on **the one that actually goes on the turntable servo** and it is a different part.
That is the whole explanation for the conflict between Ishaan's Nov 10 record (three holes at
8 / 20 / 29, Ø3.0) and Siddharth's Nov 21 record (two holes at 20.0 / 24.5) - they were
measuring different horns, and neither was necessarily this one.

Settled first, because it needs no datum: **the horn has two holes, 5.0 mm apart**, measured
same-edge to same-edge. Ishaan's three-hole horn would have given gaps of 12 and 9, so
8/20/29 is not this part.

| | D25 (wrong horn) | D26 (turntable horn) |
|---|---|---|
| hub OD | 10.5 | **14.0** |
| hub pocket radius | 5.55 | **7.30** |
| screw holes from hub centre | 20.0, 24.5 | **20.0, 25.0** |
| hub centre to tip | 27.5 | **27.0** |
| blade width | 6.0 *inferred* | **6.0 measured** (waists to 4.0 mid-blade) |
| height through the hub | 6.0 *datasheet* | **6.0 measured** |
| `SERVO_TAB_FACE` | 10.5 *guess* | **9.0** |
| `SERVO_SHAFT_OFFSET` | 10.0 *guess* | **8.0** |
| tab hole spacing | 49 x 10 *assumed* | **49 x 10 confirmed** |

**The hub is the part that matters.** D25 moved that pocket from radius 6.80 down to 5.55 and
called the old value 2.5 mm oversize on diameter. It was the correction that was wrong: the
hub measures 7.00, so 5.55 is 1.45 mm *undersize* on radius and the horn does not drop in at
all. The original guess of 13.0 was nearer the truth than the "measurement" that replaced it.

**D25's inference about the arm width was also unsound**, even though the answer came out
right. 6.0 was derived as `2 x (27.5 - 24.5)`, which assumes the outer screw sits exactly on
the centre of the tip circle, and rests on the disputed 24.5. The sheet records the horn's
*height* as 0.6 cm, so the "6" on it is the thickness, not the width. Measuring the blade
directly gives 6.0 at the hub end and at the tip, waisting to 4.0 in the middle - so a
straight 6.0-wide pocket touches at the hub and the tip only, which is fine.

**Still unmeasured, and printed around rather than guessed:**

- *Blade thickness.* It sets `POCKET`, the pocket depth. The constraint is one-sided: a pocket
  shallower than the blade merely engages less, a pocket deeper leaves the horn loose. So
  `POCKET = 2.0`, at or below every plausible blade (the OEM plastic horn on the sheet is the
  thinnest thing in the family at 2.0, and aluminium blades are thicker). Not a guess - a
  bound. `POCKET` feeds `z_horn_bottom` 1:1, so it also sets the bridge height: 2.0 gives a
  34.5 bridge and 2.50 of headroom under the 70 box, 4.0 would give 32.5 and 4.50. Every value
  in that range clears, so this cannot fail by fouling the lid. If the blade measures thicker,
  deepening the pocket is a reprint of the planet gear alone.
- *Horn hole diameter.* The tap holes in the planet gear stay Ø2.4, right for M3. If the holes
  turn out to be M4 a Ø2.4 hole can be drilled out; an oversize one cannot be undone.

**Two findings that are design questions, not measurements:**

1. The outer screw at 25.0 lands off the planet gear's top plate - its hole edge reaches 26.2
   and the plate stops at radius 23.75 - so only the inner screw at 20.0 bites, and the horn's
   tip overhangs the plate by 4.25 mm. With the hub now 14.0 the hub pocket carries the torque
   properly in shear, so one screw is probably enough. Making both land means growing the plate
   to about radius 27, which would then sit over the sun gear with 0.5 mm of clearance. Open.
2. `SERVO_SHAFT_OFFSET` 10.0 -> 8.0 moved the servo 2 mm (`servo_cx` -22.2 -> -20.2). Good:
   the bridge pilot foot that sat 0.51 mm inside `SLOT_R_IN` is now 1.92 mm clear. Bad: if the
   12 floor pilots in `Enclosure.SLDPRT` were placed against the old bridge they are 2 mm out.
   **Confirmed 2026-11-24 (D29): they are.** The STL does hold all 12 pilots - the earlier
   "no pilot features at all" reading was wrong - and its four bridge pilots are at the old
   -22.2 position, 2.0 mm from where the current bridge wants them.

**Print set.** Plate 6 is rebuilt and now holds all seven unprinted mechanism parts in one
job, 297 x 145 mm: planet gear, servo bridge, 4 wheel forks, sun gear. The servo bridge is on
a plate for the first time, because `SERVO_TAB_FACE` and `HORN_T` are what had blocked it.
The Nov 21 Plate 6 is deleted - besides the hub, its wheel forks were upside down with 0.01
cm2 of flat face on the bed against 3.15 cm2 flipped. Plates 8 and 9 are byte-identical to
what was committed at 0aa2d40 and can be printed as they are. Plate 10 (electronics tier) is
withdrawn: the four board hole patterns have never been measured, nothing in the turntable
test needs the tier, and at 197 cm3 it is the longest print of the set.

All seven parts rebuild `valid=True`.

## D27: Two packed plates for the whole base, four-plate set deleted (2026-11-22, Vyom chose)

All twelve unprinted parts - base plate, lid, servo bridge, planet gear, sun gear, 4 wheel
forks, 3 elbow spacers - go on **two** plates instead of four. 407 cm3 either way.

| | contents | footprint | plastic | tallest |
|---|---|---|---|---|
| Plate 11 | base plate, servo bridge, planet gear, 1 fork, 3 spacers | 305 x 200 | 275 cm3 | 34.5 |
| Plate 12 | lid, 3 forks, sun gear | 170 x 220 | 132 cm3 | 13.1 |

**Two is a floor, not a preference.** The base plate is 200 x 200 and the lid is 170 x 170.
Once the base is placed on a 320 mm bed the widest *contiguous* free width left is 120 mm, and
the lid needs 170 in either orientation because it is square. So one of the two always starts a
second plate, however the small parts are packed around them.

`make_plates.plate()` could not produce this. It fills the bed in rows, and a row-based layout
cannot reach the 105 x 230 column beside a 200 mm square part - it was failing the bed-depth
check at 262 mm. `Print Nov 18/pack_plates.py` is a free-rectangle guillotine packer with
90-degree rotation and first-fit-decreasing across plates. Verified by parsing the written 3MF
files back rather than trusting the packer: 12 parts, each present exactly once, no
bounding-box overlaps, everything inside the bed and sitting on z = 0.

**The accepted risk.** Plate 11 puts the 200 x 200 base plate - the most warp-prone part in the
project and the most expensive to redo - in a job with six others, so one lifted corner costs
all seven. The three elbow spacers are 1.5 mm tall and then sit under ~160 further layers of
nozzle travel. Vyom chose this over the four-plate alternative; the README says to brim it and
watch the first layers.

**Plates 6 to 9 are deleted**, not kept as an alternative. Every part on them is on 11 or 12,
so leaving both sets in the folder invited printing something twice - the exact failure the
packing was meant to avoid. They are recoverable from history at 11341f8 if the plates ever
need splitting back up.

Plate 10 (electronics tier) remains out of the set and must not be printed: the four board
mounting-hole patterns have never been measured, so its standoffs and pilots are guesses.

Side effect worth recording: `make_plates.py` had never been committed. It existed only in a
scratch directory, so no teammate and no other Claude session could regenerate **any** plate in
that folder, the arm plates included. It and `pack_plates.py` are now in the repo with relative
paths and run under plain python with no cadquery.

## D28: arm.yaml described a base we are not building; shoulder is 134.5, not 174.5 (2026-11-24, Claude found while writing ASSEMBLY.md, Vyom to confirm)

Two numbers in `config/arm.yaml` silently assumed the 40 mm electronics tray that **is not
printed and must not be printed** (Plate 10 waits on the four board mounting-hole patterns, D27).

| | was | now | made of |
|---|---|---|---|
| `links.shoulder_height` | 174.5 | **134.5** | plate 6 + wheel gap 4.5 + box 70 + lid 4 + 50 to the bracket axis |
| `base_clearance.plate_top_below_shoulder` | 168.5 | **128.5** | `shoulder_height - 6` |

The second one was wrong in the unsafe direction. `arm/clearance.py` treats the fixed base plate
as an obstacle at `z <= -plate_top_below_shoulder`, so an over-large value puts the plate further
below the arm than it really is and lets through poses that reach it. Keep the two in step:
`plate_top_below_shoulder = shoulder_height - 6`, always.

`lid_below_shoulder: 50` is unaffected and stays. The lid turns with the arm and its distance to
the shoulder axis is set by the bracket (axis 50.0 above its underside), not by the tray. That is
also why the joint `limits` and the `park` wrist angle need no revisiting: they came from
lid-relative CAD checks.

**The cost: one pose.** Of the 20 poses in the Nov 17 SolidWorks check (D23), 19 still clear.
**"near" (theta1 24, forearm -80, wrist -10) does not.** The palm cover reaches r 100, z -126
from the shoulder axis, against a plate top now at -128.5 — it fails the 3 mm margin by about
half a millimetre. `tests/test_clearance.py` records this explicitly rather than hiding it:
"near" is out of the `CLEAR` list and has its own test asserting both that it is refused at
128.5 and that it clears at 168.5.

**Do not widen `margin` to get the pose back.** Either fit a 40 mm spacer under the Shoulder
Bracket, which restores exactly the geometry the CAD check validated, or print the tray once the
board holes are measured and put both numbers back to 174.5 / 168.5.

Also fixed in the same pass: the assembly note at the bottom of `arm.yaml` said to fit each horn
with the servo at **1500 µs**. `config/calibration.yaml` has said `center_us: 1475` for every
joint since it was written, and says "not 1500" in as many words. The note was simply stale, and
it is the note a person reads while holding a servo. Now 1475.

## D29: the box's four bridge pilots were 2.0 mm out; fixed in the STL before printing (2026-11-24, Claude measured and corrected, Enclosure.SLDPRT still to fix)

D26 left this open as "not confirmable from the `Enclosure.STL` we hold - it shows no pilot
features at all". That reading was wrong. The STL does carry all 12 floor pilots, and reading
their positions out of the mesh settles the question: **four of the twelve are 2.0 mm out.**

**How it was measured.** `SolidWorks Parts/STL/Enclosure.STL` is a 5042-triangle binary STL in the
Enclosure's own SolidWorks frame - Y up, box corner on the origin, so the 170 mm square lies in X-Z
and the box bottom is at Y 0. Clustering its vertices by Y plane and testing each cluster for
circularity finds, at **Y = 0.5**, exactly twelve circular profiles of radius 1.25 mm, each 37
vertices (36 on the rim plus a centre). Y = 0.5 is the blind bottom of a 4.5 mm pilot in a 5 mm
floor, and 12 x 37 = 444 is the entire vertex count on that plane, so those twelve profiles are
all of it and nothing else sits there. PILOT_D is 2.5 and PILOT_DEPTH 4.5, which is what r 1.25 at
Y 0.5 is.

**The eight fork pilots are right.** Their centres sit at radius 55.5 from the box axis, offset
+-13.5 either side of each of the four slot centrelines - `FORK_SCREW_R` 55.5 and `FORK_SCREW_Y`
13.5 exactly. Use them as drilled.

**The four bridge pilots are not.** `floor_pilots()` puts them at `servo_cx +- 24`, `+-45`, and
`bridge_part()` uses the same `x0, x1 = servo_cx -+ 32`. The STL's four are at X 38.8 and 86.8 in
the box frame, Z 40 and 130: a 48 x 90 footprint, which matches, centred on X 62.8. The box centre
is 85, so the STL's `servo_cx` is **-22.2**.

| `SERVO_SHAFT_OFFSET` | `servo_cx` | bridge pilots, box frame |
| --- | --- | --- |
| 10.0 (before Nov 22) | -22.2 | **38.8 / 86.8** - what the STL has |
| 8.0 (measured Nov 22, D26) | -20.2 | 40.8 / 88.8 - what the bridge needs |

`servo_cx = -centre_dist + SERVO_L / 2 - SERVO_SHAFT_OFFSET` = -32.5 + 20.3 - 8.0 = -20.2 now. So
the box was drilled against the pre-D26 bridge and the four pilots are **2.0 mm too close to the
-x wall**. The 2 mm is the whole of the offset change; nothing else moved.

**What to do.** Either Siddharth moves those four pilots +2.0 mm in X in `Enclosure.SLDPRT`, or
whoever assembles drills four fresh pilots at 40.8 / 88.8 and ignores the originals. The holes are
2.5 mm blind pilots in a 5 mm floor, 48 mm apart, so a fresh set 2 mm away does not break into the
old one - it overlaps it, which is worth knowing before drilling: expect the bit to wander into the
existing hole. Clamp a guide, or print the box again from a corrected part. Do **not** enlarge the
existing pilots to span both positions; an M3 self-tapper needs full material around it and the
floor is only 5 thick.

**Not a reason to delay plates 11 and 12.** The bridge itself is correct and on Plate 11; only the
box's holes were wrong.

### Resolved the same day, because nothing had been printed

The advice above assumed the box existed and the holes would have to be drilled out. Vyom
confirmed on Nov 24 that **nothing in the base has been printed** - the three of them have done
every print together, and Siddharth has printed nothing - so the holes could simply be moved
before anyone printed anything. No drilling, no overlapping pilots, no guide.

`SolidWorks Parts/Print Nov 18/fix_enclosure_pilots.py` translates every vertex within 1.3 mm of
each of the four pilot axes by +2.0 mm in x, and writes
`STL/Enclosure corrected (bridge pilots +2mm, D29).STL`. Each pilot is exactly 73 vertices - 36
on the rim at y 0.5 plus that blind cap's fan centre, 36 on the rim at y 5.0 - so the cylinder
and its cap move rigidly and only the floor's top face stretches around them. **No triangle is
added or removed, so watertightness is preserved by construction**, and the nearest vertex
outside any pilot is 5.77 mm away (6.07 mm in the +x direction) against the 3.25 mm that would
be needed to fold a triangle over. Facet normals are recomputed from the winding, since the
stretched floor triangles change plane slightly.

Verified against the original, and the numbers are identical where they should be:

| | original | corrected |
| --- | --- | --- |
| triangles | 5042 | 5042 |
| volume | 265.2573 cm3 | 265.2573 cm3 |
| watertight | closed, 0 unpaired | closed, 0 unpaired |
| degenerate triangles | 0 | 0 |
| smallest triangle | 0.135653 mm2 | 0.135653 mm2 |
| 8 fork pilots | r 57.1 | unchanged, identical |
| 4 bridge pilots | x 38.8 / 86.8 | **x 40.8 / 88.8** |

Plate 13 is built from the corrected STL, and the plate was re-checked after the fix: its
bridge group reads `servo_cx` -20.2, negative, so it is the corrected position and not a
mirror image.

**`Enclosure.SLDPRT` is still wrong.** This is a mesh correction on a derived file, not a fix
to the source part. Siddharth still needs to move those four holes in SolidWorks, and until he
does, re-exporting the STL brings the error straight back - which is why the corrected file is
named rather than overwriting `Enclosure.STL`, and why the script stays in the repo so the
correction can be reapplied to a fresh export.

## D30: the gripper's rack and fingers take M3, the gear drops to module 1.25, and both get ribs (2026-12-23, Vyom)

Asked for over the winter break, with the team away from Waterloo and nothing printable until
term starts. Vyom's call: the already-printed gripper parts have had holes drilled in them, so
backward compatibility with them is explicitly NOT a constraint - these parts get reprinted.

**M2 -> M3 on everything the rack carries.** Two places took M2 and both moved:
- the rack-to-finger joint (the finger plate's foot onto the rack's stem), and
- the rack hold-down screws, which pass through the rack's slot and double as its end stops.
The servo tab pilots (1.8) and the horn pilots (1.6) stay as they are: those are set by the
MG90S's own tabs and horn, not by us.

**The gear had to give up radius.** With RACK_BACK at 6.0 the stem was 4.5 mm wide, so an M3
clearance hole in it would have left 0.5 mm walls. The 2 mm had to come from somewhere, and
widening the gripper would have meant a new cover and body. Instead the pinion went from module
1.5 to **module 1.25, still 16 teeth**: pitch radius 12.0 -> 10.0, and RACK_BACK took the 2 mm
(6.0 -> 8.5), which makes the stem 7.0 wide - 1.775 mm walls around the M3 clearance hole and
2.25 around the self-tapping pilot. Module 1.25 is the base turntable's module, so it is already
proven on a 0.4 mm nozzle; the tooth is 1.863 mm thick at the pitch line, about 4.7 extrusion
widths. The rack addendum went 1.25 -> 1.05 to hold the same 0.84 x M that was chosen to avoid
undercut at 16 teeth. The gripper's outside size is unchanged: the rack's back face moved out by
0.19 mm and the cover had 2.2 mm to spare.

Cost of the smaller gear: the servo now turns **109 deg** instead of 91 to drive the full 19 mm
of rack travel. That is still inside 180, and the 2..40 mm opening is unchanged, so
`config/arm.yaml` does not move. A smaller pitch radius also means more jaw force per unit of
servo torque, which is the right direction.

**One M3 where there were two M2.** The old pair sat 3.5 mm apart. Two M3 clearance holes (3.45)
at that spacing would have merged into a slot, and spreading them far enough apart pushed the
cover's lid slot past the end of the cover. One M3 carries 5.03 mm2 of stress area against 3.14
for two M2, and the tongue in its pocket already takes the twist, so this is a stronger joint
with fewer parts rather than a compromise.

**Ribs.** Each finger and the thumb is a 3 mm plate standing up to 40 mm out of the band, weak in
bending about Y - the exact direction the grip reaction loads it. Each now has a 2.0 mm rib on its
BACK face (3.0 wide on the fingers, 4.0 on the thumb), running from just inside the band to 6 mm
below that finger's own tip. It is on the back so the grip face stays flat and grooved, and it
stops short of the tip so the fingertip stays slim and no mass lands where the wrist torque
budget feels it most. The rack's stem got the second rib: a 1.5 x 2.0 fin on the ledge STEM_IN
leaves, bridging the stem's root to the rack's top face in the x-z plane, which is the plane the
grip reaction bends the stem in. It sits under the cover lid and outside the lid's slot, so
neither had to change for it.

**The knock-on, and the mistake it caught.** An M3 hold-down head stands about 0.7 mm taller than
the M2 it replaces, and the old lid at 22.6 left it only 0.1 mm. The first attempt raised the lid
to 23.2 - which broke the build. Arm Human's Palm Cover is cut off at the lid's top face
(`build_arm_human.py` line 249) and its own top section is at 24.4, so 23.2 + 1.2 made that cut
degenerate and the Palm Cover failed to build outright. COVER_LID_Z is shared by the Gripper
Cover, the Palm Cover and the Wrist Cuff, so it is the wrong thing to move. The head is recessed
into the rack instead: a 5.8 x 1.0 counterbore along the hold-down slot drops it to about 21.5,
which is 1.1 mm under the lid where the M2 had 0.1, and leaves every part built on COVER_LID_Z
untouched.

**Found while checking it: the Full Assembly's gripper had been suppressed.** All six components
(body, pinion, both racks, fingers, thumb) were switched off in Full Assembly.SLDASM, which is why
the arm had always rendered ending in a blank palm and why no interference check had ever covered
the hand. They are resolved now. Two cautions for anyone doing this again: a suppressed component
reports the path it was last saved with, not the file it would load (ours reported Full Assembly/
while resolving to Arm Human/), and selection only applies to the ACTIVE document, so
`EditUnsuppress2` silently does nothing unless `ActivateDoc3` was called first.

**Verified after the fix.** `build_gripper.py` on its own: 0 interferences at all six openings.
`build_arm_human.py --hand` (gripper + Wrist Cuff + Palm Cover -> Hand.SLDASM): 0 at all six.
Full Assembly with the hand resolved: 17 interferences, none of them involving the hand - all 17
are pre-existing base problems, led by Base box vs Enclosure at 265 cm3, which is the stand-in box
and the real printed box occupying the same space. That duplicate is not D30's and is still open.

**Not verified by print.** Nothing here has been printed or fitted; it is a source change checked
against the numbers and SolidWorks' own interference check. The pinion, both racks, both jaw
parts, the body and the cover all need reprinting together - a module 1.25 pinion will not mesh
with a module 1.5 rack.
## D31: the thumb goes, both jaws take five fingers, and the ribs come off (2026-12-23, Vyom)

D30 gave the fingers and the thumb back ribs. Measuring what those ribs were worth turned up a
better change: **the thumb was both the weak member and the reason the gripper barely gripped.**

The thumb was 14 mm wide and sat at y -7..+7, so it only ever overlapped the middle and ring
fingers. The real contact width was **12.5 mm of a 40 mm jaw** - the index and little fingers
closed on nothing at all. It also carried the reaction of all four fingers on one plate: 10.5 MPa
at the root and 0.49 mm at the tip, about double any finger, which is what the rib was really for.

So the thumb is gone and **both racks now carry the same five-finger plate**, 5 x 6.8 mm with
4 x 1.5 mm gaps across the same 40 mm span. Contact width goes to **34 mm, 2.7x what it was**.

The set is symmetric about y = 0 and so are the tip heights (60 / 63 / 65 / 63 / 60, a symmetric
arch with the centre finger longest), so the 180 deg turn that makes jaw B out of jaw A lands
every finger exactly opposite its twin, tip height included. One file, printed twice: the gripper
drops from six distinct printed parts to five.

**The ribs and the rack's stem fin come off with it.** Five fingers a side split the stall
reaction five ways - 1.77 N each instead of 2.21 N - and the narrower 6.8 mm section cancels the
lighter load exactly, so peak finger stress is **5.54 MPa either way**, a tenth of PLA. The one
member that was twice that is the member we deleted. Equal-length twins also deflect equally, so
the two faces stay parallel without any stiffening, and the stem root was never close at 1.4 MPa.

Hardware is unchanged: still 4 x M3 x 10 self-tapping (one per jaw plate, two rack hold-downs).

| check | before (D30) | after (D31) |
| --- | ---: | ---: |
| contact width | 12.5 mm | **34.0 mm** |
| worst root stress at stall | 10.5 MPa (thumb) | **5.54 MPa** |
| worst tip deflection | 0.49 mm (thumb) | **0.42 mm** |
| distinct printed parts | 6 | **5** |
| whole arm | 1570.49 g | **1571.71 g** |

Verified: gripper alone **0 interferences at all six openings** (2, 6, 12, 20, 30, 40 mm),
including fully closed where the two combs now meet face to face; `build_arm_human.py --hand`
**0 at all six**; Full Assembly **0 involving the hand** (the 17 that remain are the pre-existing
`Base box` vs `Enclosure` duplicate, below); **121 tests pass**. `config/arm.yaml` needs no edit -
the opening is still 2..40 mm.

### Three SolidWorks traps this turned up, all now handled in the scripts

1. **Two documents of the same name cannot both be open.** `Gripper/`, `Arm Human/` and
   `Full Assembly/` all held parts called "Gripper Body" and so on. An assembly opened while
   another folder's copy was open silently bound to that copy - which is why a save would fail
   with "could not save", and why the hand came back with parts suppressed. `close_ours` now
   matches on the file NAME in any folder and closes assemblies first, since a part held open by
   an assembly will not close.
2. **`Full Assembly/` held its own copies of the gripper parts and nothing referenced them.** The
   hand has always come through the `Hand-1` subassembly from `Arm Human/`. Those six copies plus
   a `Gripper.SLDASM` existed only to hijack name resolution, and did so twice. Deleted.
   `update_full_assembly.py` no longer writes them; it re-seats the hand instead.
3. **View, selection and image saves act on the ACTIVE document, not the object you call them
   on.** Inserting `Hand.SLDASM` leaves the hand active, so the arm's "preview" came out as a
   picture of the hand, saved under the arm's filename. `activate()` now runs before any of it.

Re-seating is itself a standing requirement: `build_arm_human.py` rebuilds `Hand.SLDASM` as a
brand new document, so its internal id changes and the Full Assembly's stored reference goes
dead - the component returns suppressed in state 5, and neither `EditUnsuppress2` nor
`SetSuppression2` revives it. Delete the component and insert the file again at the same
transform. `update_full_assembly.py` does this every run and then asserts that all nine hand
components resolve from `Arm Human/`.

**Still open, and not D31's:** `Base box` overlaps `Enclosure` by 265 124 mm3 in the Full
Assembly - the stand-in box and the real printed box in the same place. The other 16 are 0.06 mm3
touching-face noise between the box and the forks.

**Not verified by print.** Nothing here has been printed or fitted. The pinion, both racks, both
jaw plates, the body and the cover still all need reprinting together (D30's module 1.25), and
the jaw plate is now one file printed twice. `SolidWorks Parts/Print Nov 18/make_plates.py` still
names a "Gripper Thumb" on its plate 2; it is a record of a print that happened, so it is left
as it was.
