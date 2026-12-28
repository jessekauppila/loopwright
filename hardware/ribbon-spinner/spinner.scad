// Ribbon stick spinner hub, layout C: the gripper servo (servo 6) spins continuously and this hub, screwed to
// its horn in place of the moving jaw, holds the stick at `cone` degrees off the spin axis.
//
// Jaw frame, millimetres (the same frame as layouts.py and both stick holders): servo 6's axis is z through the
// origin, its horn's outer face at z = 17.5, the tool side is -y. The stick leans toward +x, between two horn
// screws. Everything that does not move with the hub is in ../ribbon-spinner/ref/ (layouts.py writes it).
//
//   openscad -D 'part="hub"' -D cone=45 -o stl/hub-45.stl spinner.scad
//
// The collet seat is the first stick holder's: same bore, ridge, slit, pin and butt stop, measured from the butt
// stop, so its printed sleeves (sleeve-6mm, and one built for a 4.5 mm butt) fit this hub too. The squeeze is the
// second holder's: a round slit nose with two seats for hose clamps, no pinch screws or lugs (Jesse, Dec 27).

part = "hub";            // hub | stick | envelope | assembly
cone = 45;               // [deg] the stick's angle from the spin axis; built at 30, 45 and 60
stick_len = 200;         // [mm] of stick drawn for the collision check (the rest depends on the arm's pose)
spin_step = 10;          // [deg] step of the turned copies in the envelope

// --- The horn interface, measured from the official Moving_Jaw_SO101.step (+z ear) ---
horn_face   = 17.5;      // the horn's outer face; the hub seats on it
pocket_d    = 1.5;       // the hub drops this far over the horn, as the stock jaw does (its rim ends at z 16.0, measured)
pocket_r    = 10.15;     // the horn is radius 10.0 (measured); the stock pocket is 10.0 too, 0.15 added for a printed fit
win_h       = 6.0;       // a window above each horn screw's seat, open to the side, for pliers on a stripped head
win_w       = 8.6;       // its width: the head's path and 1.5 mm each side for a jaw
plate_top   = 21.0;      // the screw heads seat here: a 3.5 mm plate, as the stock jaw, so the same four screws fit
hole_d      = 3.2;       // four, on a 7 mm radius at 45 degrees ((+-4.95, +-4.95))
hole_at     = [[4.95, 4.95], [4.95, -4.95], [-4.95, 4.95], [-4.95, -4.95]];
head_d      = 6.8;       // the driver's path, on up through the hub from the seat: Jesse's driver is 6 mm (Dec 27).
                         // The stock counterbore is 5.4; the head still seats on the flat round the 3.2 hole
centre_d    = 6.0;       // recess over the horn's centre screw (stands about 0.6 proud: layouts.py)
centre_h    = 1.5;
disc_r      = 11.5;      // the hub's round foot and the pocket's rim; the gripper body starts 12.4 out (measured)

// --- The clamp, the first holder's (hardware/ribbon-stick-holder/holder.scad), along the stick from its butt ---
bore_d      = 10.0;
fit         = 0.25;
root_back   = 4;         // root starts this far behind the butt stop (v1: 36 - 32)
root_len    = 11;
relief_w    = 1.2;
room        = 13;        // length each hose clamp's screw housing takes (the second holder's; ASSUMED, measure the clamp)
band_w      = 9.5;       // seat for an 8 mm band (the second holder's; ASSUMED)
seat_deep   = 0.8;
seat_ramp   = 2.4;       // each seat rises to the nose over this length, toward the mouth
lip_len     = 5;         // from the second seat's room to the mouth; the ridge is under it
block_w     = 20.4;     // the nose's diameter: the seats are then 18.8 across. Jesse's clamps are stamped 8/22 and
                         // measure 18 outside when closed (Dec 27); whether they go smaller is not known, and 18.8
                         // grips either way (16.4, the second holder's, might not)
block_below = 10.7;      // v1 has 8; here the root reaches 0.5 below the nose, so the nose leaves it through its front
                         // face and not past its rounded bottom edge, where its first layer would hang (Dec 26)
block_above = 10.4;      // just over the nose: level with it (10.2) left an edge shared by more than two faces;  (16 when it carried the pinch screws' lugs)
slit_w      = 3.0;
ridge_h     = 0.5;
ridge_w     = 1.6;
ridge_in    = 6;
pin_d       = 2.2;
pin_in      = 4;
round_r     = 2.0;

// --- Placement ---
clear_r     = 7 + head_d / 2 + 1.0;   // the bore stays outside the drivers' paths (on a 7 mm radius) with 1 mm to spare
// The gripper body rises to z = 27.9 from 12.4 mm out from servo 6's axis to 30 mm, round the +y side (measured on the
// official body, ref/body.stl). Over a whole turn the hub must stay out of that: below keep_z it is only the round
// foot, and beyond the foot its underside is a 45 degree cone rising outward, which prints without supports.
body_top    = 27.9;
keep_z      = body_top + 1.0;
keep_r      = disc_r;     // the keepout trims the foot (drawn 0.5 mm wider) to its size, so no faces coincide
bed_z       = horn_face - pocket_d;   // the rim's end: the bed face
neck_round  = 3.0;       // [mm] rounding of the inside corner where the foot meets the 45 degree underside, on the
                         // side the clamp leans to; 3, the largest tried, still clears the body over a turn (Dec 26)
bed_chamfer = 0.5;       // [mm] on the foot's bed edge, against the first layer's flare

$fn = 64;
eps = 0.01;

// --- Derived ---
bore_r      = (bore_d + fit) / 2;
butt        = (clear_r + bore_r * cos(cone)) / sin(cone);  // butt stop, along the stick from the apex
root_start  = butt - root_back;
// where the stick's line crosses the spin axis: as low as lets the clamp's underside, from its root's lower back
// corner on, clear the keepout cone with 0.5 mm to spare (for cone <= 45 the rest of the underside then clears too)
corner_r    = root_start * sin(cone) + block_below * cos(cone);
// past 45 degrees the clamp's underside is flatter than the keepout cone and would have to climb far to clear it, so
// those hubs get a flat keepout 1 mm over the body's top and print with supports
flat_keep   = cone > 45;
// wrist_lift: with the wrist rolled 135 to 180 degrees the wrist link comes round to 22-25 mm out from the spin axis
// and 2.5 mm into the 60 degree clamp's sweep (4.8 mm3, Dec 27); 4 mm more height clears it
wrist_lift  = flat_keep ? 4.0 : 0;
apex_z      = max(horn_face + 8, keep_z + (flat_keep ? wrist_lift : corner_r - keep_r) + 0.5 - root_start * cos(cone) + block_below * sin(cone));
grip_start  = root_start + root_len + relief_w;
grip_len    = 2 * room + lip_len;   // 31, as the first holder's, so the mouth is where its sleeves expect it
clamp_end   = grip_start + grip_len;
nose_d      = block_w;
seat_at     = [grip_start + room / 2, grip_start + room * 1.5];   // the middle of each clamp's seat

echo(str("cone ", cone, ": apex at z ", apex_z, ", butt stop ", butt, " mm from the apex, mouth at ", clamp_end, " mm; tip of a 600 mm stick ",
         (butt + 600) * sin(cone), " mm off the spin axis"));
assert(cone >= 15 && cone <= 60, "cone outside the range checked");

// along_stick(): +x along the stick, +z the clamp's "above" side (toward the spin axis and up), origin the apex
module along_stick() translate([0, 0, apex_z]) rotate([0, cone - 90, 0]) children();

module rbox(size, r = round_r) {  // a box with rounded edges and corners, same outer size
    hull() for (x = [r, size.x - r], y = [r, size.y - r], z = [r, size.z - r])
        translate([x, y, z]) sphere(r = r, $fn = 20);
}

module root() along_stick() translate([root_start, -block_w / 2, -block_below]) rbox([root_len, block_w, block_below + block_above]);

module nose() along_stick() {
    translate([root_start + root_len - 4, 0, 0]) rotate([0, 90, 0]) hull() {
        cylinder(d = nose_d, h = clamp_end - root_start - root_len + 2);
        cylinder(d = nose_d - 3, h = clamp_end - root_start - root_len + 4);  // rounded-off mouth
    }
}

module foot() translate([0, 0, bed_z]) {
    cylinder(r1 = disc_r - bed_chamfer, r2 = disc_r + 0.5, h = bed_chamfer + 0.5);
    translate([0, 0, bed_chamfer + 0.5 - eps]) cylinder(r = disc_r + 0.5, h = keep_z - bed_z - bed_chamfer - 0.5 + eps);
}

module keepout() rotate_extrude($fn = 128)   // its corner rounded, which rounds the hub's inside corner there
    offset(delta = neck_round) offset(r = -neck_round)
        polygon([[keep_r, horn_face - 10], [300, horn_face - 10], [300, keep_z + (flat_keep ? 0 : 300 - keep_r)], [keep_r, keep_z]]);

module body() {
    // one shape: the round foot and the clamp's root joined by their hull, so it tapers from the horn to the stick
    hull() { foot(); root(); }
    nose();
}

module bore() along_stick() translate([butt, 0, 0]) rotate([0, 90, 0]) cylinder(d = bore_d + fit, h = clamp_end - butt + 1);

module ridge() along_stick() translate([clamp_end - ridge_in, 0, 0]) rotate([0, 90, 0])
    rotate_extrude() translate([bore_r - ridge_h, -ridge_w / 2])
        polygon([[0, ridge_w * 0.3], [0, ridge_w * 0.7], [ridge_h + 0.2, ridge_w], [ridge_h + 0.2, 0]]);

module clamp_cuts() along_stick() {
    translate([grip_start - relief_w, -slit_w / 2, 0]) cube([grip_len + relief_w + 1, slit_w, block_above + 1]);
    translate([grip_start - relief_w, -block_w / 2 - 1, 0]) cube([relief_w, block_w + 2, block_above + 1]);
    translate([butt + pin_in, 0, 0]) rotate([90, 0, 0]) cylinder(d = pin_d, h = block_w + 2, center = true, $fn = 24);
    // the clamps' seats. Each ends in a ramp toward the mouth, not a step: on the leaning nose's underside a square
    // step's edge starts in mid-air (islands of 0.2 mm2 at every angle, Dec 27)
    for (u = seat_at) translate([u - band_w / 2, 0, 0]) rotate([0, 90, 0]) rotate_extrude($fn = 96)
        polygon([[nose_d / 2 - seat_deep, 0], [nose_d / 2 + 1, 0],
                 [nose_d / 2 + 1, band_w + seat_ramp * (1 + seat_deep) / seat_deep], [nose_d / 2 - seat_deep, band_w]]);
}

// the two hose clamps, for the collision check: a band and its screw housing, the housing over the slit (the side
// toward the spin axis, away from the gripper body). Sizes are the second holder's, ASSUMED
module clamps() along_stick() for (u = seat_at) translate([u, 0, 0]) {
    rotate([0, 90, 0]) difference() {
        cylinder(d = nose_d + 1.8, h = 8, center = true);
        cylinder(d = nose_d - 2 * seat_deep, h = 10, center = true);
    }
    translate([-6, -8, nose_d / 2 - seat_deep]) cube([12, 16, 8]);
}

module horn_cuts() {
    translate([-50, -50, bed_z - 50]) cube([100, 100, 50]);                       // nothing below the rim
    translate([0, 0, bed_z - eps]) cylinder(r = pocket_r, h = pocket_d + eps, $fn = 128);   // the pocket over the horn
    for (h = hole_at) translate([h[0], h[1], 0]) {
        cylinder(d = hole_d, h = 100, $fn = 32);
        translate([0, 0, plate_top]) cylinder(d = head_d, h = 200, $fn = 32);      // head, and the driver's path
        // the plier window: from the head outward, leaving a pillar between each pair of screws
        translate([0, 0, plate_top]) linear_extrude(win_h) hull() {
            circle(d = win_w, $fn = 32);
            translate([h[0] * 3, h[1] * 3]) circle(d = win_w, $fn = 32);
        }
    }
    translate([0, 0, horn_face - eps]) cylinder(d = centre_d, h = centre_h + eps, $fn = 32);
}

module hub() {
    difference() {
        union() { difference() { body(); bore(); } ridge(); }
        clamp_cuts();
        horn_cuts();
        keepout();
    }
}

// the hub without its holes, pocket and windows: what the envelope turns. The cut hub, turned in 10 degree steps,
// left a mesh the clash check could not close (Dec 27); this is never smaller than the hub
module solid() difference() {
    body();
    keepout();
    translate([-50, -50, bed_z - 50]) cube([100, 100, 50]);
}

module stick() { along_stick() translate([butt, 0, 0]) rotate([0, 90, 0]) cylinder(d = 6, h = stick_len, $fn = 32); clamps(); }

if (part == "hub") hub();
else if (part == "stick") stick();
else if (part == "envelope") for (a = [0 : spin_step : 360 - spin_step]) rotate([0, 0, a]) { solid(); stick(); }
else if (part == "clamps") clamps();
else { color("orange") hub(); color("steelblue") stick(); }
