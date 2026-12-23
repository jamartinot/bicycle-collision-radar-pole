
/*
CAI (Crossing Awareness Indicator) – Concept Pole
Open this file in OpenSCAD, press F5 (Preview) or F6 (Render), then File -> Export -> Export as STL.
All dimensions are in millimeters.

This is a VISUAL CONCEPT model (not engineering-validated).
*/

// -------- Parameters (edit these) --------
pole_height = 2600;      // total pole height
pole_radius = 60;        // pole radius
wall_thickness = 6;      // optional (visual only)

// Base / footing
base_radius = 180;
base_height = 25;

// Light module (day-visible strobe / beam)
light_width = 120;
light_height = 220;
light_depth = 70;
light_mount_height = 1950;  // height from ground to bottom of light

// Sensor module (radar / lidar / PIR / camera placeholder)
sensor_width = 90;
sensor_height = 70;
sensor_depth = 55;
sensor_mount_height = 2100;

// Battery / controller box (optional)
box_width = 240;
box_height = 320;
box_depth = 120;
box_mount_height = 900;

// Cable channel (visual)
cable_channel_width = 22;
cable_channel_depth = 12;

// -------- Helpers --------
module rounded_box(w, h, d, r=6){
    // Rounded rectangular prism using minkowski sum
    minkowski(){
        cube([w-2*r, d-2*r, h-2*r], center=true);
        sphere(r=r, $fn=32);
    }
}

module module_mount_plate(w, h, t=6){
    translate([0, 0, h/2])
        cube([w, t, h], center=true);
}

// -------- Build --------
$fn = 96;

// Ground reference
// color([0.85,0.85,0.85]) translate([0,0,-1]) cube([2000,2000,2], center=true);

// Base
color([0.15,0.15,0.15])
cylinder(h=base_height, r=base_radius);

// Pole (solid cylinder for concept)
color([0.65,0.65,0.65])
translate([0,0,base_height])
cylinder(h=pole_height-base_height, r=pole_radius);

// Cable channel (visual groove)
color([0.45,0.45,0.45])
translate([pole_radius-4, 0, base_height + 50])
cube([cable_channel_depth, cable_channel_width, pole_height-base_height-100], center=false);

// Light module
color([1.0, 0.78, 0.0])  // amber concept
translate([pole_radius + light_depth/2 + 12, 0, light_mount_height])
rounded_box(light_width, light_height, light_depth, r=10);

// Light mount bracket
color([0.2,0.2,0.2])
translate([pole_radius + 8, 0, light_mount_height + light_height/2])
module_mount_plate(90, light_height, t=10);

// Sensor module (camera/radar placeholder)
color([0.1, 0.35, 0.8])  // blue concept
translate([pole_radius + sensor_depth/2 + 10, 0, sensor_mount_height])
rounded_box(sensor_width, sensor_height, sensor_depth, r=8);

// Sensor mount
color([0.2,0.2,0.2])
translate([pole_radius + 8, 0, sensor_mount_height + sensor_height/2])
module_mount_plate(70, sensor_height, t=10);

// Battery/controller box
color([0.18, 0.18, 0.18])
translate([pole_radius + box_depth/2 + 14, 0, box_mount_height])
rounded_box(box_width, box_height, box_depth, r=12);

// Box mount
color([0.2,0.2,0.2])
translate([pole_radius + 8, 0, box_mount_height + box_height/2])
module_mount_plate(110, box_height, t=10);

// Optional simple "crossing direction" arrow plate (concept signage)
color([1,1,1])
translate([0, -pole_radius - 5, 1500])
rotate([90,0,0])
linear_extrude(height=10)
text("CAI", size=120, halign="center", valign="center", font="Liberation Sans:style=Bold");
