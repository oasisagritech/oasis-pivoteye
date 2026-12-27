// PivotEye camera pod (revision 3, 2026-12-18: softened edges, corner lid bosses, saddle clamp).
// PivotEye camera pod: a downward-looking box that hangs from an arm 1.5â€“2 m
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

// ---------- material profile: https://oasisagritech.org/designs/print-guide/ ----------
// Starting values, not print-tested. Export mating parts with the same profile.
material_profile = "PLA_BENCH";  // "PLA_BENCH" (geometry as drawn) | "PETG_FIELD" | "ASA_FIELD"
shrink_comp = -1;                // added size in percent; -1 = profile value (ASA 0.3, others 0)
fit_clearance = -1;              // added radial clearance in mm on sliding and snap fits; -1 = profile value
mat_shrink = shrink_comp >= 0 ? shrink_comp : material_profile == "ASA_FIELD" ? 0.3 : 0;
mat_fit = fit_clearance >= 0 ? fit_clearance : material_profile == "ASA_FIELD" ? 0.2 : material_profile == "PETG_FIELD" ? 0.1 : 0;
assert(material_profile == "PLA_BENCH" || material_profile == "PETG_FIELD" || material_profile == "ASA_FIELD", "unknown material_profile");
module mat_scale() { scale((1 + mat_shrink / 100) * [1, 1, 1]) children(); }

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

// ---------- revision 3 shape helpers ----------
eps = 0.05;
module rr2d(w, d, r) {   // rounded rectangle, centred; hull of four circles stays solid even when r = d/2
  rr = min(r, w / 2, d / 2);
  hull() for (sx = [-1, 1], sy = [-1, 1]) translate([sx * (w/2 - rr), sy * (d/2 - rr)]) circle(r = rr);
}
// outer shell: rounded vertical edges, chamfer ch on the bottom edge, softened top edge t (0 = sharp, for a gasket face)
module soft_box(size, r = 6, ch = 0.6, t = 0) {
  hull() for (x = [r, size[0] - r], y = [r, size[1] - r]) translate([x, y, 0]) {
    cylinder(r = r - ch, h = ch + eps);
    translate([0, 0, ch]) cylinder(r = r, h = size[2] - ch - t);
    if (t > 0) translate([0, 0, size[2] - t]) cylinder(r1 = r, r2 = r - t, h = t);
  }
}
// ring standing on its bottom face with a 0.6 mm chamfer on the outer bottom edge
module chamfered_ring(od, id, h, ch = 0.6) {
  difference() {
    union() { cylinder(d1 = od - 2 * ch, d2 = od, h = ch + eps); translate([0, 0, ch]) cylinder(d = od, h = h - ch); }
    translate([0, 0, -1]) cylinder(d = id, h = h + 2);
  }
}
// lid screw boss at the top of a corner: blended into both walls, carried on a cone (prints without support)
boss_h = 16;            // M4 heat-set insert plus screw run; was full height (rev 2)
boss_bore = 14;         // blind bore depth from the rim
module corner_boss(c, corner, ztop) {
  difference() {
    hull() {
      translate([c[0], c[1], ztop - boss_h]) cylinder(d = 10, h = boss_h);
      translate([corner[0], corner[1], ztop - boss_h - 14]) cylinder(d = 2, h = boss_h + 14);
    }
    translate([c[0], c[1], ztop - boss_bore]) cylinder(d = 5.6, h = boss_bore + 1);
  }
}

module body(v) {
  i = inner(v);
  o = [i[0] + 2 * wall, i[1] + 2 * wall, i[2] + wall];
  difference() {
    union() {
      difference() {
        soft_box(o);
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
    translate([o[0] * p, o[1] / 2, -6]) chamfered_ring(window_d + 2 * wall + 2, window_d + 2, 6 + eps);
  if (v == "smart")   // thermal lip, wide enough for the film ring and a screwdriver
    translate([o[0] * thermal_x, o[1] / 2, -6]) chamfered_ring(thermal_lip_id + 2 * wall, thermal_lip_id, 6 + eps);
  // lid screw bosses (M4 heat-set inserts), now only at the rim, blended into the corners
  for (x = [0, 1], y = [0, 1])
    corner_boss([x ? o[0] - wall - 5 : wall + 5, y ? o[1] - wall - 5 : wall + 5],
                [x ? o[0] - wall : wall, y ? o[1] - wall : wall], o[2]);
}

// lug for the arm clamp: rounded, with a chamfered top
module lug(h = 8, w = 12, d = 30, r = 3, ch = 1) {
  hull() {
    linear_extrude(height = h - ch) rr2d(w, d, r);
    linear_extrude(height = h) rr2d(w - 2 * ch, d - 2 * ch, r - ch);
  }
}

module lid(v) {
  i = inner(v);
  o = [i[0] + 2 * wall, i[1] + 2 * wall, wall];
  difference() {
    soft_box(o, t = 0.8);
    for (x = [wall + 5, o[0] - wall - 5], y = [wall + 5, o[1] - wall - 5])
      translate([x, y, -1]) cylinder(d = 4.5, h = wall + 2);
  }
  // two lugs for the arm clamp
  for (x = [o[0] * 0.3, o[0] * 0.7]) translate([x, o[1] / 2, wall - eps]) lug(8 + eps);
}

// Sun hood: a raised roof with an air gap; keeps the box 10–15 °C cooler in direct sun.
module hood(v) {
  i = inner(v);
  o = [i[0] + 2 * wall + 40, i[1] + 2 * wall + 40];
  difference() {
    soft_box([o[0], o[1], 2.4], 8, t = 0.8);
    // slots for the lid lugs: same 14 x 32 opening, corners rounded to match the lugs (1 mm clearance all round)
    for (x = [20 + (i[0] + 2 * wall) * 0.3, 20 + (i[0] + 2 * wall) * 0.7]) translate([x, o[1] / 2, -1]) linear_extrude(height = 5) rr2d(14, 32, 4);   // over the lid lugs
  }
  // legs: 8 mm feet, flared into the roof
  for (x = [12, o[0] - 12], y = [12, o[1] - 12]) translate([x, y, -18]) {
    cylinder(d = 8, h = 18);
    translate([0, 0, 16.5]) cylinder(d1 = 8, d2 = 11, h = 1.5 + eps);
  }
}

// Ring that clamps the HDPE film over the thermal opening (outside the floor, inside its lip).
module film_ring() {
  difference() {
    hull() {   // chamfered on both outer edges
      cylinder(d = ring_od - 1.2, h = ring_t);
      translate([0, 0, 0.6]) cylinder(d = ring_od, h = ring_t - 1.2);
    }
    translate([0, 0, -1]) cylinder(d = lepton_d, h = ring_t + 2);
    // clearance holes for M3 pan-head screws (heads sit inside the drip lip)
    for (a = [45 : 90 : 315])
      translate([ring_screw_r * cos(a), ring_screw_r * sin(a), -1]) cylinder(d = 3.4, h = ring_t + 2);
  }
}

// Two-piece clamp for a round arm; bolt halves together with 2x M6.
// Revision 3: a saddle that follows the tube (4 mm round it) and two round bolt bosses;
// the split face (top), the bore and the bolt holes are unchanged.
clamp_h = arm_d / 2 + 8;
module clamp_profile() {   // drawn in (x, z): tube shell hulled down to a 30 mm foot
  intersection() {
    hull() { translate([0, clamp_h]) circle(r = arm_d / 2 + 0.3 + 4); translate([-15, 0]) square([30, 1]); }
    translate([-25, 0]) square([50, clamp_h]);
  }
}
module clamp() {
  difference() {
    intersection() {
      union() {
        translate([0, 15, 0]) rotate([90, 0, 0]) linear_extrude(height = 30) clamp_profile();
        for (s = [-1, 1]) hull() {   // bolt boss flaring into the saddle
          translate([s * 18, 0, 0]) cylinder(d = 14, h = clamp_h);
          translate([s * 11.5 - 0.5, -10, 0]) cube([1, 20, clamp_h]);
        }
      }
      hull() {   // 0.6 mm chamfer on the bed edge
        linear_extrude(height = eps) rr2d(48.8, 28.8, 2.4);
        translate([0, 0, 0.6]) linear_extrude(height = clamp_h) rr2d(50, 30, 3);
      }
    }
    translate([0, 16, clamp_h]) rotate([90, 0, 0]) cylinder(d = arm_d + 0.6 + 2*mat_fit, h = 32);
    for (x = [-18, 18]) translate([x, 0, -1]) cylinder(d = 6.6, h = 60);
  }
}

mat_scale() if (part == "smart" || part == "cheap") body(part);
else if (part == "lid") lid(variant);
else if (part == "hood") hood(variant);
else if (part == "clamp") clamp();
else if (part == "film_ring") film_ring();
