
/*
CAI – Concept Models (OpenSCAD)
Open in OpenSCAD: F5 Preview, F6 Render
Export: File -> Export -> STL
Units: millimeters
VISUAL CONCEPT ONLY (not engineering-validated)
*/
$fn = 96;

module rounded_box(w, h, d, r=6){
    minkowski(){
        cube([w-2*r, d-2*r, h-2*r], center=true);
        sphere(r=r, $fn=32);
    }
}

module module_mount_plate(w, h, t=6){
    translate([0, 0, h/2])
        cube([w, t, h], center=true);
}

module traffic_light_head(){
    // simple traffic light head (3 lenses) as a visual placeholder
    head_w = 180; head_h = 520; head_d = 140;
    color([0.12,0.12,0.12]) rounded_box(head_w, head_h, head_d, r=12);

    // lenses
    lens_r = 55;
    for (i=[-160, 0, 160]){
        translate([0, head_d/2 + 2, i])
        rotate([90,0,0])
        color([0.2,0.2,0.2])
        cylinder(h=6, r=lens_r);
    }
}

module cable_tie_ring(r=10, t=4, w=18){
    // simple ring to suggest cable ties/clamps
    difference(){
        rotate_extrude(angle=360) translate([r,0,0]) square([t,w], center=true);
        rotate_extrude(angle=360) translate([r,0,0]) square([t-1.5,w-3], center=true);
    }
}

// -------- Standalone pole --------
pole_height = 3000;
pole_radius = 60;

base_radius = 190;
base_height = 28;

color([0.15,0.15,0.15]) cylinder(h=base_height, r=base_radius);
color([0.65,0.65,0.65]) translate([0,0,base_height]) cylinder(h=pole_height-base_height, r=pole_radius);

// -------- CAI advanced modules --------
light_w = 150; light_h = 260; light_d = 85;
light_z = 2000;

cam_w = 110; cam_h = 85; cam_d = 80;
cam_z = 2350;

comp_w = 260; comp_h = 220; comp_d = 140;
comp_z = 1200;

battery_w = 240; battery_h = 280; battery_d = 130;
battery_z = 850;

// Warning light
color([1.0,0.78,0.0])
translate([pole_radius + light_d/2 + 12, 0, light_z])
rounded_box(light_w, light_h, light_d, r=12);

color([0.2,0.2,0.2])
translate([pole_radius + 10, 0, light_z + light_h/2])
module_mount_plate(105, light_h, t=12);

// Camera
color([0.05,0.2,0.5])
translate([pole_radius + cam_d/2 + 12, 0, cam_z])
rounded_box(cam_w, cam_h, cam_d, r=10);

translate([pole_radius + cam_d + 18, 0, cam_z + 5])
rotate([0,90,0])
color([0.05,0.05,0.05])
cylinder(h=10, r=22);

// Compute box
color([0.18,0.18,0.18])
translate([pole_radius + comp_d/2 + 14, 0, comp_z])
rounded_box(comp_w, comp_h, comp_d, r=14);

color([0.2,0.2,0.2])
translate([pole_radius + 10, 0, comp_z + comp_h/2])
module_mount_plate(120, comp_h, t=12);

// Battery box
color([0.12,0.12,0.12])
translate([pole_radius + battery_d/2 + 14, 0, battery_z])
rounded_box(battery_w, battery_h, battery_d, r=14);

// Wiring groove (visual)
color([0.45,0.45,0.45])
translate([pole_radius-4, 0, base_height + 150])
cube([14, 22, pole_height - base_height - 300], center=false);

// label both sides
for (side=[1,-1]){
    color([1,1,1])
    translate([0, side*(pole_radius + 6), 1500])
    rotate([90,0, side==1 ? 0 : 180])
    linear_extrude(height=6)
    text("CAI ADV", size=95, halign="center", valign="center", font="Liberation Sans:style=Bold");
}
