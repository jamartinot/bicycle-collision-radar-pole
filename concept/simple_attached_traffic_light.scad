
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
rotate([0,0,0])
traffic_light_head();

// -------- CAI simple add-on (sensor + light only) --------
light_w = 120; light_h = 220; light_d = 70;
sensor_w = 90; sensor_h = 70; sensor_d = 55;

light_z = 2200;
sensor_z = 2450;

// Light module mounted to traffic light pole
color([1.0,0.78,0.0])
translate([tl_pole_radius + light_d/2 + 10, 0, light_z])
rounded_box(light_w, light_h, light_d, r=10);

color([0.2,0.2,0.2])
translate([tl_pole_radius + 8, 0, light_z + light_h/2])
module_mount_plate(90, light_h, t=10);

// Sensor module mounted above light
color([0.1,0.35,0.8])
translate([tl_pole_radius + sensor_d/2 + 10, 0, sensor_z])
rounded_box(sensor_w, sensor_h, sensor_d, r=8);

color([0.2,0.2,0.2])
translate([tl_pole_radius + 8, 0, sensor_z + sensor_h/2])
module_mount_plate(70, sensor_h, t=10);

// Minimal wiring hint (a thin conduit down the pole)
color([0.45,0.45,0.45])
translate([tl_pole_radius-5, 0, tl_base_height + 200])
cube([14, 24, tl_pole_height - tl_base_height - 400], center=false);

// label
color([1,1,1])
translate([0, tl_pole_radius + 6, 1500])
rotate([90,0,180])
linear_extrude(height=6)
text("CAI", size=110, halign="center", valign="center", font="Liberation Sans:style=Bold");
