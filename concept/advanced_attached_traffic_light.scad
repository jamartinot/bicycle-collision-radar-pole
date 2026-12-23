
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

// -------- Traffic light pole --------
tl_pole_height = 4200;
tl_pole_radius = 70;
tl_base_radius = 220;
tl_base_height = 30;

color([0.15,0.15,0.15]) cylinder(h=tl_base_height, r=tl_base_radius);
color([0.55,0.55,0.55]) translate([0,0,tl_base_height]) cylinder(h=tl_pole_height-tl_base_height, r=tl_pole_radius);

// Traffic light head
translate([0, tl_pole_radius + 110, 2800])
traffic_light_head();

// -------- CAI advanced add-on --------
// Warning light (higher visibility)
light_w = 150; light_h = 260; light_d = 85;
light_z = 2150;

// Camera module
cam_w = 110; cam_h = 85; cam_d = 80;
cam_z = 2520;

// Compute / ML module box
comp_w = 260; comp_h = 180; comp_d = 140;
comp_z = 1400;

// Junction box (power/IO)
jbox_w = 180; jbox_h = 140; jbox_d = 90;
jbox_z = 1050;

// Warning light
color([1.0,0.78,0.0])
translate([tl_pole_radius + light_d/2 + 12, 0, light_z])
rounded_box(light_w, light_h, light_d, r=12);

color([0.2,0.2,0.2])
translate([tl_pole_radius + 10, 0, light_z + light_h/2])
module_mount_plate(105, light_h, t=12);

// Camera
color([0.05,0.2,0.5])
translate([tl_pole_radius + cam_d/2 + 12, 0, cam_z])
rounded_box(cam_w, cam_h, cam_d, r=10);

// camera "lens"
translate([tl_pole_radius + cam_d + 18, 0, cam_z + 5])
rotate([0,90,0])
color([0.05,0.05,0.05])
cylinder(h=10, r=22);

// Compute box
color([0.18,0.18,0.18])
translate([tl_pole_radius + comp_d/2 + 14, 0, comp_z])
rounded_box(comp_w, comp_h, comp_d, r=14);

color([0.2,0.2,0.2])
translate([tl_pole_radius + 10, 0, comp_z + comp_h/2])
module_mount_plate(120, comp_h, t=12);

// Junction box
color([0.22,0.22,0.22])
translate([tl_pole_radius + jbox_d/2 + 12, 0, jbox_z])
rounded_box(jbox_w, jbox_h, jbox_d, r=12);

// Wiring conduit + cable ties
conduit_w = 18; conduit_d = 10;
color([0.45,0.45,0.45])
translate([tl_pole_radius-4, 0, tl_base_height + 150])
cube([conduit_d, conduit_w, tl_pole_height - tl_base_height - 300], center=false);

for (z=[700:400:3000]){
    color([0.25,0.25,0.25])
    translate([tl_pole_radius-1, 0, z])
    rotate([90,0,0])
    cable_tie_ring(r=tl_pole_radius-6, t=3, w=14);
}

// label
color([1,1,1])
translate([0, -tl_pole_radius - 6, 1500])
rotate([90,0,180])
linear_extrude(height=6)
text("CAI ADV", size=90, halign="center", valign="center", font="Liberation Sans:style=Bold");
