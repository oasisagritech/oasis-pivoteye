// PivotEye camera pod: a downward-looking box that hangs from an arm 1.5–2 m
// ahead of the pivot's drop hoses. One file, two sizes:
//   part = "smart"  -> Pi 5 + colour + NoIR + Lepton (3 windows)
//   part = "cheap"  -> Pi Zero 2 W + one wide camera (1 window)
// and the pieces that go with them: "lid", "hood", "clamp", "film_ring".
// Print in ASA or PETG, white or light grey (heat). 4 perimeters, 30 % infill.
// The body prints floor-down; the drip lips stand 6 mm proud of the floor, so it needs
// supports under the floor (tree supports, blocked inside the pilot holes).
// Seal the lid with a 3 mm foam gasket; glue the camera windows (acrylic, hydrophobic-coated).
// Thermal window: unpigmented HDPE film, 0.025-0.05 mm, clamped under "film_ring" with
// 4x M3x8 pan-head self-tapping screws (for plastics) and a thin bead of neutral-cure
// silicone. The screws go into a 5 mm pad inside the floor, leaving 2 mm of solid floor. Glass and acrylic
// block thermal IR. Measure the film's transmission (scripts/window_check.py) and set
// thermal_window_transmission in farm.yaml. Replace the film each season or when scratched.

part = "smart";          // smart | cheap | lid | hood | clamp | film_ring
variant = "smart";       // which body the lid and hood are for: smart | cheap
wall = 3;
arm_d = 34;              // outside diameter of the mounting arm (tube), mm
window_d = 26;           // camera window opening
lepton_d = 18;           // thermal opening, covered by HDPE film under the film ring
ring_od = 34;            // film ring outside diameter
ring_t = 3;              // film ring thickness
ring_screw_r = 13;       // radius of the 4 M3 screws around the thermal opening
pad_h = 5;               // screw pad inside the floor around the thermal opening
pad_od = 2 * (ring_screw_r + 3.5);
pilot_depth = wall + pad_h - 2;   // blind: 2 mm of solid floor stays behind each screw
thermal_x = 0.77;        // thermal opening position along the box (0.75 crowded the NoIR lip)
thermal_lip_id = ring_od + 2;   // the thermal drip lip is wider so the ring fits inside it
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
    union() {
      difference() {
        rounded_box(o);
        translate([wall, wall, wall]) rounded_box([i[0], i[1], i[2] + 1], 4);
      }
      // screw pad for the film ring; the Lepton breakout can sit on it
      if (v == "smart")
        translate([o[0] * thermal_x, o[1] / 2, wall - 0.01]) cylinder(d = pad_od, h = pad_h);
    }
    // windows in the floor (the pod looks down)
    if (v == "smart") {
      translate([o[0] * 0.25, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);   // colour
      translate([o[0] * 0.50, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);   // NoIR + 720 nm filter
      translate([o[0] * thermal_x, o[1] / 2, -1]) cylinder(d = lepton_d, h = wall + pad_h + 2);   // thermal
      // M3 self-tapping pilot holes for the film ring (blind, from outside, into the pad)
      for (a = [45 : 90 : 315])
        translate([o[0] * thermal_x + ring_screw_r * cos(a), o[1] / 2 + ring_screw_r * sin(a), -1])
          cylinder(d = 2.5, h = pilot_depth + 1);
    } else {
      translate([o[0] / 2, o[1] / 2, -1]) cylinder(d = window_d, h = wall + 2);
    }
    // cable gland on the side (M16)
    translate([-1, o[1] / 2, o[2] * 0.6]) rotate([0, 90, 0]) cylinder(d = 16.5, h = wall + 2);
    // breather membrane hole (M12 vent plug)
    translate([o[0] + 1, o[1] / 2, o[2] * 0.6]) rotate([0, -90, 0]) cylinder(d = 12.5, h = wall + 2);
  }
  // drip lips around each window so spray runs off instead of across the glass
  for (p = (v == "smart") ? [0.25, 0.5] : [0.5])
    translate([o[0] * p, o[1] / 2, -6]) difference() {
      cylinder(d = window_d + 2 * wall + 2, h = 6);
      translate([0, 0, -1]) cylinder(d = window_d + 2, h = 8);
    }
  if (v == "smart")   // thermal lip, wide enough for the film ring and a screwdriver
    translate([o[0] * thermal_x, o[1] / 2, -6]) difference() {
      cylinder(d = thermal_lip_id + 2 * wall, h = 6);
      translate([0, 0, -1]) cylinder(d = thermal_lip_id, h = 8);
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

// Ring that clamps the HDPE film over the thermal opening (outside the floor, inside its lip).
module film_ring() {
  difference() {
    cylinder(d = ring_od, h = ring_t);
    translate([0, 0, -1]) cylinder(d = lepton_d, h = ring_t + 2);
    // clearance holes for M3 pan-head screws (heads sit inside the drip lip)
    for (a = [45 : 90 : 315])
      translate([ring_screw_r * cos(a), ring_screw_r * sin(a), -1]) cylinder(d = 3.4, h = ring_t + 2);
  }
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
else if (part == "film_ring") film_ring();
