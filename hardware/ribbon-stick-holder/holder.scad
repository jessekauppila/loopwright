// ============================================
// Ribbon stick holder for the SO-101 gripper servo
//
// Replaces the moving jaw. The gripper servo then swings a stick instead of
// closing a jaw. Built from the stock moving jaw with its finger cut off (so
// the fit on the servo is the stock fit), plus an arm, two side ribs and a
// pinch clamp. Everything added is trimmed by the space the servo and the
// gripper body sweep through over the jaw's whole travel, so it cannot touch
// them at any angle.
//
// The yoke and gripper body are the official SO-101 print files; the servo is
// the simulation model's shape. Nothing here has been printed or test-fitted.
//
//   part = "holder"     the new moving part (print one)
//   part = "body"       the stock gripper body with its fixed jaw cut off
//   part = "sleeve"     a slit sleeve for one stick size (set stick_d)
//   part = "assembly"   everything together, for looking at (set jaw_deg)
//   part = "clash"      what the holder would hit at jaw_deg (should be empty)
// ============================================

part = "assembly";
shaped = false;          // true: use the filleted shape from holder_cq.py (stl/holder-shaped.stl) for everything added
slide_mm = 0; slide_what = "holder";  // used by the slide-on probe only
jaw_deg = 45;            // jaw servo angle shown in the assembly, -10 to 100
stick_d = 4.0;           // [mm] stick diameter at the clamp's mouth
sleeve_flat = false;     // true: one flat on the sleeve's lip, to tell two sleeves of the same size apart
stick_d_butt = 0;        // [mm] stick diameter at its butt end, for a tapered rod; 0 means the same as stick_d

// --- Parameters ---
inline_deg   = 45;       // jaw angle at which the stick is in line with the forearm
bore_d       = 10.0;     // [mm] clamp bore; sleeves step it down to the stick
root_start   = 32;       // [mm] from the jaw's axis to where the clamp's root begins
butt_stop    = 36;       // [mm] from the jaw's axis to the stick's butt end
root_len     = 11;       // [mm] solid root the arm and ribs join; it does not pinch
relief_w     = 1.2;      // [mm] cross cut that frees the pinching part from the root
lug_len      = 9;        // [mm] each of the two blocks that carry a pinch screw
seat_len     = 13;       // [mm] round stretch between them, long enough for one hose clamp and its screw housing
window_w     = 9.5;      // [mm] slot through the rib and brace for the hose clamp's 8 mm band
band_gap     = 3.5;      // [mm] room left all round that stretch for a hose clamp's band
grip_len     = 2 * lug_len + seat_len;  // [mm] length of stick pinched
block_w      = 18;       // [mm] clamp block, across the stick
block_below  = 8;        // [mm] block below the stick's axis
block_above  = 16;       // [mm] block above it; the pinch screws sit here
round_r      = 2.0;      // [mm] rounding on the added edges and ends
roof_deg     = 40;       // [deg] the bore's roof is peaked at this slope, so it prints without support inside
slit_w       = 3.0;      // [mm] slit the pinch screws close. To take up the bore's clearance and squeeze the sleeve onto
                         // the stick, the bore's circumference has to shrink by about 2.4 mm; a 1.6 mm slit would close first
screw_d      = 3.4;      // [mm] M3 clearance
screw_at     = [lug_len / 2 / grip_len, 1 - lug_len / 2 / grip_len];  // the pinch screws, one in the middle of each lug
nut_flat     = 5.7;      // [mm] M3 nut across flats, with clearance
nut_depth    = 2.6;      // [mm]
finger_cut_y = -27;      // [mm] the stock finger is cut off below this
jaw_cut_z    = 42;       // [mm] the body's fixed jaw is cut off above this (body's own z)
stop_lo      = -12;      // [deg] jaw angle at which the holder comes up against the gripper body, closing
stop_hi      = 103;      // [deg] and opening. The servo's own limits are set just inside these
stop_blend   = 3;        // [deg] within this much of a stop, surfaces are cut to touch the body there
stop_reach   = 20;       // [deg] how far the opening stop's pad reaches ahead of the stock bridge
sweep_step   = 1;
gap          = 1.0;      // [mm] least gap left to the gripper body
grow         = 1.04;     // the swept shapes are enlarged by this for clearance (about 1 mm)
keel_back    = 10;       // [mm] how far the rib runs back past the clamp's root, to bury its end in the wedge
keel_h       = 5;        // [mm] height of the rib that runs under the clamp, below the hose clamp's band
ridge_h      = 0.5;      // [mm] ring inside the bore that the sleeve's groove snaps over
ridge_w      = 1.6;      // [mm]
brace_h      = 7;        // [mm] height of the brace across the bend; it sits below the stick so the clamp can still pinch
pin_d        = 2.2;      // [mm] cross hole for a retaining pin or M2 screw; drill the stick to match
pin_in       = 4;        // [mm] pin's distance from the stick's butt end, inside the solid root
ridge_in     = 6;        // [mm] ring's distance in from the clamp's mouth
sleeve_lip   = 1.5;      // [mm] lip that stops the sleeve sliding through
slot_w       = 0.8;      // [mm] width of each slot in the sleeve; 0.6 risked the slots fusing shut in printing
slot_bridge  = 6;        // [mm] solid length each slot stops short by, at alternate ends
fit          = 0.25;     // [mm] close fit; a declared default, not measured on this printer

$fn = 48;
eps = 0.01;

// --- Derived ---
stick_polar = -90 - inline_deg;                 // stick direction in the jaw's own frame
grip_start  = root_start + root_len + relief_w;
clamp_end   = grip_start + grip_len;
bore_r      = (bore_d + fit) / 2;
nose_d      = bore_d + 8;                    // the round part of the clamp, 4 mm of wall round the bore
screw_z     = bore_d / 2 + (block_above - bore_d / 2) / 2 + 1;
sleeve_od   = bore_d - fit;
sleeve_len  = clamp_end - butt_stop - 0.5;   // from the mouth to just short of the stick's stop
sleeve_id   = stick_d + fit;
sleeve_slots = stick_d < 4 ? 4 : 6;
sleeve_id_butt = (stick_d_butt > 0 ? stick_d_butt : stick_d) + fit;
assert(sleeve_od - max(sleeve_id, sleeve_id_butt) >= 2 * (ridge_h + 0.2) + 1.6, "sleeve wall too thin under its groove: use a bigger bore or a thinner stick");
assert(block_w - bore_d >= 6, "clamp walls too thin");

// --- Stock shapes, in millimetres ---
// The jaw and gripper body are the official print files (millimetres), fetched by
// build.sh. They sit in the same frame as the simulation model's shapes and match
// them to within 0.1% by volume (checked Dec 14, 2026). The servo has no print
// file, so it is the simulation model's shape.
module stock_jaw()   import("../../data/so101/print/Moving_Jaw_SO101.stl", convexity = 10);
module stock_body()  import("../../data/so101/print/Wrist_Roll_Follower_SO101.stl", convexity = 10);
module stock_servo() scale(1000) import("../../data/so101/assets/sts3215_03a_v1.stl", convexity = 10);

// --- Frames. The assembly is drawn in the wrist-roll link's frame (the forearm line is -z) ---
pivot = [20.2, 18.8, -23.4];   // the jaw's axis, from the public model's "gripper" joint
module in_roll_frame_body()  translate([0, -0.218, 0.95]) rotate([180, 0, 0]) children();
module in_roll_frame_servo() translate([7.7, 0.1, -23.4]) rotate([-90, 0, 0]) children();
module in_jaw_frame(deg)     translate(pivot) rotate([90, 0, 0]) rotate([0, 0, deg]) translate([0, 0, 18.9]) children();
module to_jaw_frame(deg)     translate([0, 0, -18.9]) rotate([0, 0, -deg]) rotate([-90, 0, 0]) translate(-pivot) children();
module grown(centre, k)      translate(centre) scale(k) translate(-centre) children();

// --- Body with the fixed jaw removed ---
module body_cut() {
    intersection() {
        stock_body();
        translate([-100, -100, -100]) cube([200, 200, 100 + jaw_cut_z]);
    }
}

// Everything the holder must stay out of, in the jaw's own frame: the servo
// and the gripper body at every angle of the jaw's travel, slightly enlarged.
module keepout() {
    // Through the travel: the servo and body, enlarged and nudged, so nothing rubs.
    for (deg = [stop_lo + stop_blend : sweep_step : stop_hi - stop_blend]) to_jaw_frame(deg) {
        grown([7.7, 0.5, -23.4], grow) in_roll_frame_servo() hull() stock_servo();
        grown([-2, -2, -21], grow) in_roll_frame_body() body_cut();
        for (nudge = [[gap, 0, 0], [-gap, 0, 0], [0, 0, gap], [0, 0, -gap]])
            translate(nudge) in_roll_frame_body() body_cut();
    }
    // Near each stop: the body at its true size, so the holder meets it face to
    // face at the stop angle. The servo keeps its clearance right to the end.
    for (deg = concat([for (d = [stop_lo : 0.5 : stop_lo + stop_blend]) d],
                      [for (d = [stop_hi - stop_blend : 0.5 : stop_hi]) d])) to_jaw_frame(deg) {
        grown([7.7, 0.5, -23.4], grow) in_roll_frame_servo() hull() stock_servo();
        in_roll_frame_body() body_cut();
    }
}

// --- Holder ---
module rbox(size, r = round_r) {  // a box with rounded edges and corners, same outer size
    hull() for (x = [r, size.x - r], y = [r, size.y - r], z = [r, size.z - r])
        translate([x, y, z]) sphere(r = r, $fn = 20);
}

module yoke() {  // the stock jaw's two ears and bridge, without the finger
    intersection() {
        stock_jaw();
        translate([-50, finger_cut_y, -50]) cube([100, 100, 100]);
    }
}

module along_stick() {  // puts +x along the stick, origin on the jaw's axis
    rotate([0, 0, stick_polar]) children();
}

module clamp_block() {
    // A solid root, then a round nose that pinches the stick. Two lugs on the
    // nose carry the pinch screws; between them the nose is left round, with
    // room all round, so a hose clamp can be put on if the screws ever prove
    // not to hold.
    clamp_root();
    along_stick() {
        translate([root_start + root_len - 1, 0, 0]) rotate([0, 90, 0]) hull() {
            cylinder(d = nose_d, h = clamp_end - root_start - root_len - 1);
            cylinder(d = nose_d - 3, h = clamp_end - root_start - root_len + 1);  // rounded-off mouth
        }
        for (from = [grip_start, clamp_end - lug_len])
            translate([from, -block_w / 2, -2]) rbox([lug_len, block_w, block_above + 2]);
    }
}

module clamp_root() {  // the solid end of the block that the arm and ribs join
    along_stick() translate([root_start, -block_w / 2, -block_below])
        rbox([root_len, block_w, block_below + block_above]);
}

module web() {
    // One solid wedge from the stock yoke (its bridge and the roots of both ears)
    // to the clamp's root. The servo's pocket is carved out of it when everything
    // added is trimmed to clear the servo and body.
    hull() {
        translate([-10, finger_cut_y, -24]) rbox([19, 14, 48]);
        clamp_root();
    }
}

module keel() {
    // A solid rib along the underside of the clamp, on the side away from the
    // screws, joined to the nose all the way. One slot is cut through it later
    // for a hose clamp's band.
    low = nose_d / 2 + band_gap + keel_h;
    along_stick() translate([root_start - keel_back, -3, -low]) rbox([clamp_end - root_start + keel_back, 6, low], 1.5);
}

module ridge() {  // a ring inside the bore; the sleeve's groove snaps over it
    along_stick() translate([clamp_end - ridge_in, 0, 0]) rotate([0, 90, 0])
        rotate_extrude() translate([(bore_d + fit) / 2 - ridge_h, -ridge_w / 2])
            polygon([[0, ridge_w * 0.3], [0, ridge_w * 0.7], [ridge_h + 0.2, ridge_w], [ridge_h + 0.2, 0]]);
}

module brace() {  // ties the far end of the clamp back to the yoke across the open side of the bend
    hull() {
        translate([3, finger_cut_y, -block_below]) rbox([6, 11, brace_h], 1.5);
        along_stick() translate([clamp_end - lug_len, block_w / 2 - 3, -block_below]) rbox([lug_len, 5, brace_h], 1.5);
    }
}

module stop_pad() {
    // Meets the gripper body when the jaw opens to stop_hi. Left alone, the stock
    // yoke runs on to about 120 degrees before the leading edges of its ears touch
    // the body; these pads sit on those edges and reach that much further ahead.
    for (side = [1, -1]) hull() for (ahead = [0, stop_reach]) rotate([0, 0, ahead])
        translate([5, -20, side > 0 ? 18.5 : -24]) rbox([4.5, 15, 5.5], 1.2);
}

module clamp_cuts() {
    along_stick() {
        // slit from the bore up through the top of the pinching part
        translate([grip_start - relief_w, -slit_w / 2, 0]) cube([grip_len + relief_w + 1, slit_w, block_above + 1]);
        // cross cut above the bore, so the pinching part can close without bending the root
        translate([grip_start - relief_w, -block_w / 2 - 1, 0]) cube([relief_w, block_w + 2, block_above + 1]);
        // room for a hose clamp: a clear ring round the nose between the lugs,
        // cut through the brace and above the keel, and a flat on top for its screw housing
        // (one slot, in the middle of the round stretch, wide enough for an 8 mm band)
        translate([grip_start + lug_len + (seat_len - window_w) / 2, 0, 0]) rotate([0, 90, 0]) difference() {
            cylinder(d = nose_d + 2 * band_gap, h = window_w);
            translate([0, 0, -1]) cylinder(d = nose_d, h = window_w + 2);
        }
        translate([grip_start + lug_len, -block_w, nose_d / 2 - 1.5]) cube([seat_len, 2 * block_w, block_above]);
        // a peaked roof on the bore (it prints with the slit side up): two flats tangent
        // to the bore meeting above it, so no part of the roof is flatter than roof_deg
        translate([butt_stop, 0, 0]) rotate([90, 0, 90]) linear_extrude(clamp_end - butt_stop + 1)
            polygon([[-bore_r * sin(roof_deg), bore_r * cos(roof_deg)], [bore_r * sin(roof_deg), bore_r * cos(roof_deg)],
                     [0, bore_r / cos(roof_deg)]]);
        // cross hole through the root, the sleeve and the stick for a retaining pin
        translate([butt_stop + pin_in, 0, 0]) rotate([90, 0, 0]) cylinder(d = pin_d, h = block_w + 2, center = true, $fn = 24);
        // two pinch screws across the slit, each with a nut trap on one side
        for (at = screw_at) translate([grip_start + at * grip_len, 0, screw_z]) {
            rotate([90, 0, 0]) cylinder(d = screw_d, h = block_w + 2, center = true);
            translate([0, block_w / 2 - nut_depth, 0]) rotate([-90, 0, 0])
                cylinder(d = nut_flat / cos(30), h = nut_depth + 1, $fn = 6);
        }
    }
}

module added() {  // everything new, trimmed so it clears the servo and body at every jaw angle
    difference() {
        if (shaped) import("stl/holder-shaped.stl", convexity = 10);  // filleted, not yet cut; it includes the yoke, which is
                                                                      // put back whole below, so trimming never thins it
        else union() { web(); keel(); brace(); stop_pad(); clamp_block(); }
        keepout();
    }
}

module bore() {  // blind at the butt end so the stick has a stop
    along_stick() translate([butt_stop, 0, 0]) rotate([0, 90, 0]) cylinder(d = bore_d + fit, h = clamp_end - butt_stop + 1);
}

module holder() {
    difference() {
        union() {
            difference() { union() { yoke(); added(); } bore(); }
            ridge();
        }
        clamp_cuts();
    }
}

// --- Sleeve ---
module sleeve() {
    difference() {
        union() {
            cylinder(d = sleeve_od, h = sleeve_lip + sleeve_len);
            cylinder(d = sleeve_od + 3, h = sleeve_lip);
        }
        translate([0, 0, -eps]) cylinder(d1 = sleeve_id, d2 = sleeve_id_butt, h = sleeve_lip + sleeve_len + 2 * eps);  // the lip end is the mouth
        // groove that snaps over the ring in the bore; the lip sits against the clamp's mouth
        translate([0, 0, sleeve_lip + ridge_in]) rotate_extrude()
            translate([sleeve_od / 2 - ridge_h - 0.2, -ridge_w / 2 - 0.2]) square([ridge_h + 1, ridge_w + 0.4]);
        // Slots like a machine collet's: they start from alternate ends and each stops
        // short of the other end, so the sleeve stays one piece and closes evenly all
        // round. Four slots for thin sticks, six for thicker ones, placed so none
        // meets the retaining pin's hole.
        for (i = [0 : sleeve_slots - 1]) rotate([0, 0, i * 360 / sleeve_slots + (sleeve_slots == 4 ? 45 : 0)])
            translate([0, -slot_w / 2, i % 2 == 0 ? -eps : slot_bridge])
                cube([sleeve_od, slot_w, sleeve_lip + sleeve_len - slot_bridge + eps]);
        // a flat on one side of the lip, as a mark
        if (sleeve_flat) translate([sleeve_od / 2 + 0.2, -10, -eps]) cube([5, 20, sleeve_lip + 2 * eps]);
        // the retaining pin's hole
        translate([0, 0, sleeve_lip + clamp_end - butt_stop - pin_in]) rotate([90, 0, 0])
            cylinder(d = pin_d, h = sleeve_od + 2, center = true, $fn = 24);
    }
}

// --- Assembly ---
module stick(len = 150) {
    along_stick() translate([butt_stop, 0, 0]) rotate([0, 90, 0]) cylinder(d = stick_d, h = len);
}

module assembly(deg) {
    color("gainsboro") in_roll_frame_body() body_cut();
    color("dimgray") in_roll_frame_servo() stock_servo();
    in_jaw_frame(deg) {
        color("orange") holder();
        color("red") stick();
    }
}

module clash(deg) {  // the added shapes against the servo and body at their true size
    intersection() {
        in_jaw_frame(deg) union() { added(); stick(60); }
        union() { in_roll_frame_body() body_cut(); in_roll_frame_servo() hull() stock_servo(); }
    }
}

if (part == "holder") holder();
else if (part == "body") body_cut();
else if (part == "sleeve") sleeve();
else if (part == "clash") clash(jaw_deg);
else if (part == "keepout") keepout();
// Probes used when placing the end stops: what would overlap with nothing trimmed.
else if (part == "probe_added") intersection() {
    in_jaw_frame(jaw_deg) union() { web(); keel(); brace(); clamp_block(); }
    union() { in_roll_frame_body() body_cut(); in_roll_frame_servo() hull() stock_servo(); } }
else if (part == "probe_pad_body") intersection() { in_jaw_frame(jaw_deg) stop_pad(); in_roll_frame_body() body_cut(); }
else if (part == "probe_pad_servo") intersection() { in_jaw_frame(jaw_deg) stop_pad(); in_roll_frame_servo() hull() stock_servo(); }
else if (part == "probe_pad_left") difference() { stop_pad(); keepout(); }
// Review probes: holder material in the way of a long pin, of the pinch screws and their driver, and of the sleeve going in.
else if (part == "probe_pin") intersection() { holder(); along_stick() translate([butt_stop + pin_in, 0, 0]) rotate([90, 0, 0]) cylinder(d = pin_d - 0.2, h = 120, center = true); }
else if (part == "probe_screws") intersection() { holder(); along_stick() for (at = screw_at) translate([grip_start + at * grip_len, 0, screw_z]) rotate([90, 0, 0]) cylinder(d = 6, h = 160, center = true); }
else if (part == "probe_mouth") intersection() { holder(); along_stick() translate([clamp_end + 0.5, 0, 0]) rotate([0, 90, 0]) cylinder(d = bore_d + 4, h = 80); }
// Can it be slid on like the stock jaw? The holder (or the bare yoke) pulled back along
// its own length by slide_mm, against the real servo and body.
else if (part == "probe_slide") intersection() {
    in_jaw_frame(jaw_deg) translate([0, -slide_mm, 0]) { if (slide_what == "yoke") yoke(); else holder(); }
    union() { in_roll_frame_body() body_cut(); in_roll_frame_servo() stock_servo(); } }
else if (part == "probe_yoke") intersection() { in_jaw_frame(jaw_deg) yoke(); in_roll_frame_body() body_cut(); }
// The pieces placed as in the assembly, one at a time, for the viewer page.
else if (part == "placed_body") in_roll_frame_body() body_cut();
else if (part == "placed_servo") in_roll_frame_servo() stock_servo();
else if (part == "placed_holder") in_jaw_frame(jaw_deg) holder();
else if (part == "placed_stick") in_jaw_frame(jaw_deg) stick();
else assembly(jaw_deg);
