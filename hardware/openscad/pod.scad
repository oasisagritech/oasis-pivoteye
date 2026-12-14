// PivotEye camera pod: a downward-looking box that hangs from an arm 1.5–2 m
// ahead of the pivot's drop hoses. One file, two sizes:
//   part = "smart"  -> Pi 5 + colour + NoIR + Lepton (3 windows)
//   part = "cheap"  -> Pi Zero 2 W + one wide camera (1 window)
// and the pieces that go with them: "lid", "hood", "clamp".
// Print in ASA or PETG, white or light grey (heat). 4 perimeters, 30 % infill.
// Seal the lid with a 3 mm foam gasket; glue the windows (acrylic, hydrophobic-coated).

part = "smart";          // smart | cheap | lid | hood | clamp
variant = "smart";       // which body the lid and hood are for: smart | cheap
wall = 3;
arm_d = 34;              // outside diameter of the mounting arm (tube), mm
window_d = 26;           // camera window opening
lepton_d = 18;           // thermal window opening (Lepton needs a germanium or
                         // HDPE window, or an open hole with a drip lip; glass blocks thermal IR)
$fn = 64;

function inner(v) = v == "smart" ? [150, 110, 70] : [90, 70, 45];   // inside x, y, z

module rounded_box(size, r = 6) {
  hull() for (x = [r, size[0] - r], y = [r, size[1] - r])
    translate([x, y, 0]) cylinder(r = r, h = size[2]);
}

module body(v) {
  i = inner(v);
  o = [i[0] + 2 * wall, i[1] + 2 * wall, i[2] + wall];
  difference() {
    rounded_box(o);
    translate([wall, wall, wall]) rounded_box([i[0], i[1], i[2] + 1], 4);
    // windows in the floor (the pod looks down)
    if (v == "smart") {
      translate([o[0] * 0.25, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);   // colour
      translate([o[0] * 0.50, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);   // NoIR + 720 nm filter
      translate([o[0] * 0.75, o[1] / 2, -1]) cylinder(d = lepton_d, h = wall + 2);   // thermal
    } else {
      translate([o[0] / 2, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);
    }
    // cable gland on the side (M16)
    translate([-1, o[1] / 2, o[2] * 0.6]) rotate([0, 90, 0]) cylinder(d = 16.5, h = wall + 2);
    // breather membrane hole (M12 vent plug)
    translate([o[0] + 1, o[1] / 2, o[2] * 0.6]) rotate([0, -90, 0]) cylinder(d = 12.5, h = wall + 2);
  }
  // drip lips around each window so spray runs off instead of across the glass
  for (p = (v == "smart") ? [0.25, 0.5, 0.75] : [0.5])
    translate([o[0] * p, o[1] / 2, -6]) difference() {
      cylinder(d = window_d + 2 * wall + 2, h = 6);
      translate([0, 0, -1]) cylinder(d = window_d + 2, h = 8);
    }
  // lid screw bosses (M4 heat-set inserts)
  for (x = [wall + 5, o[0] - wall - 5], y = [wall + 5, o[1] - wall - 5])
    translate([x, y, wall]) difference() { cylinder(d = 10, h = i[2]); cylinder(d = 5.6, h = i[2] + 1); }
}

module lid(v) {
  i = inner(v);
  o = [i[0] + 2 * wall, i[1] + 2 * wall, wall];
  difference() {
    rounded_box(o);
    for (x = [wall + 5, o[0] - wall - 5], y = [wall + 5, o[1] - wall - 5])
      translate([x, y, -1]) cylinder(d = 4.5, h = wall + 2);
  }
  // two lugs for the arm clamp
  for (x = [o[0] * 0.3, o[0] * 0.7]) translate([x - 6, o[1] / 2 - 15, wall]) cube([12, 30, 8]);
}

// Sun hood: a raised roof with an air gap; keeps the box 10–15 °C cooler in direct sun.
module hood(v) {
  i = inner(v);
  o = [i[0] + 2 * wall + 40, i[1] + 2 * wall + 40];
  difference() {
    translate([0, 0, 0]) rounded_box([o[0], o[1], 2.4], 8);
    for (x = [o[0] * 0.3, o[0] * 0.7]) translate([x - 7, o[1] / 2 - 16, -1]) cube([14, 32, 5]);
  }
  for (x = [12, o[0] - 12], y = [12, o[1] - 12]) translate([x, y, -18]) cylinder(d = 8, h = 18);
}

// Two-piece clamp for a round arm; bolt halves together with 2× M6.
module clamp() {
  difference() {
    translate([-25, -15, 0]) cube([50, 30, arm_d / 2 + 8]);
    translate([0, 16, arm_d / 2 + 8]) rotate([90, 0, 0]) cylinder(d = arm_d + 0.6, h = 32);
    for (x = [-18, 18]) translate([x, 0, -1]) cylinder(d = 6.6, h = 60);
  }
}

if (part == "smart" || part == "cheap") body(part);
else if (part == "lid") lid(variant);
else if (part == "hood") hood(variant);
else if (part == "clamp") clamp();
