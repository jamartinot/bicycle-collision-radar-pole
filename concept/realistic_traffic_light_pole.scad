
/*
CAI – Realistic Traffic Light Pole Concept (OpenSCAD)
- Mast + outreach arm
- Traffic light head at end of arm
- Side-mounted camera just under the head
- Battery/controller box mid-mast
- Downward-facing crossing floodlight

Open in OpenSCAD: F5 Preview / F6 Render
Export STL: File -> Export -> STL
Units: mm
VISUAL CONCEPT ONLY
*/
$fn = 96;

// ---------- Helpers ----------
module rounded_box(w, h, d, r=6){
    minkowski(){
        cube([w-2*r, d-2*r, h-2*r], center=true);
        sphere(r=r, $fn=32);
    }
}

module hollow_cylinder(h, r_outer, wall){
    difference(){
        cylinder(h=h, r=r_outer);
        translate([0,0,-1]) cylinder(h=h+2, r=r_outer-wall);
    }
}

module lens_disc(r=52, t=6){
    rotate([90,0,0]) cylinder(h=t, r=r);
}

module traffic_light_head(){
    // 3-lens head as a visual placeholder
    head_w = 190; head_h = 560; head_d = 150;
    color([0.12,0.12,0.12]) rounded_box(head_w, head_h, head_d, r=14);

    // visors
    visor_r = 70;
    for (z=[-175, 0, 175]){
        translate([0, head_d/2 + 10, z])
        rotate([90,0,0])
        color([0.1,0.1,0.1])
        difference(){
            cylinder(h=22, r=visor_r);
            translate([0,0,-1]) cylinder(h=24, r=visor_r-10);
            translate([-200,-400,-2]) cube([400,400,40], center=false);
        }
    }

    // lenses
    for (z=[-175, 0, 175]){
        translate([0, head_d/2 + 2, z])
        color([0.2,0.2,0.2])
        lens_disc(r=52, t=6);
    }
}

module bracket_plate(w=80, h=120, t=10){
    color([0.18,0.18,0.18])
    cube([w, t, h], center=true);
}

module camera_module(){
    cam_w=115; cam_h=90; cam_d=85;
    color([0.05,0.2,0.5]) rounded_box(cam_w, cam_h, cam_d, r=10);

    translate([cam_w/2 + 14, 0, 0])
    rotate([0,90,0])
    color([0.05,0.05,0.05])
    cylinder(h=18, r=24);

    translate([cam_w/2 + 26, 0, 0])
    rotate([0,90,0])
    color([0.07,0.07,0.07])
    difference(){
        cylinder(h=16, r=28);
        translate([0,0,-1]) cylinder(h=18, r=24);
    }
}

module flood_light(){
    w=140; h=90; d=55;
    color([0.12,0.12,0.12]) rounded_box(w,h,d,r=8);

    translate([w/2 + 1, 0, 0])
    rotate([0,90,0])
    color([0.75,0.75,0.75, 0.6])
    cylinder(h=3, r=38);
}

// ---------- Main geometry ----------
mast_h = 5200;
mast_r = 75;
mast_wall = 6;

base_r = 260;
base_h = 40;

// Outreach arm along +Y
arm_len = 2600;
arm_r = 55;
arm_wall = 5;
arm_z = 4200;
arm_drop = 120;

// Head placement
head_offset_y = 250;
head_z = arm_z - arm_drop;

// Camera placement (under head, side)
cam_side = 1;         // 1 right, -1 left
cam_gap = 110;
cam_z_offset = -220;

// Battery box mid mast
bat_w = 320; bat_h = 260; bat_d = 160;
bat_z = 2200;

// Floodlight
flood_z = 3000;
flood_pitch = -35;
flood_y = 160;

// ---------- Build ----------
color([0.15,0.15,0.15]) cylinder(h=base_h, r=base_r);

// Mast (hollow)
color([0.58,0.58,0.58])
translate([0,0,base_h])
hollow_cylinder(h=mast_h-base_h, r_outer=mast_r, wall=mast_wall);

// Arm (hollow), oriented along Y
color([0.58,0.58,0.58])
translate([0,0,arm_z])
rotate([90,0,0])
hollow_cylinder(h=arm_len, r_outer=arm_r, wall=arm_wall);

// End cap
color([0.5,0.5,0.5])
translate([0, arm_len, arm_z])
rotate([90,0,0])
cylinder(h=8, r=arm_r+1);

// Traffic light head
translate([0, arm_len + head_offset_y, head_z])
traffic_light_head();

// Camera under head, side-mounted
translate([cam_side*(arm_r + cam_gap), arm_len + head_offset_y - 20, head_z + cam_z_offset])
rotate([0,0, cam_side==1 ? 10 : -10])
camera_module();

// Camera bracket
translate([cam_side*(arm_r + 35), arm_len + head_offset_y - 40, head_z + cam_z_offset + 10])
rotate([0,0, cam_side==1 ? 10 : -10])
bracket_plate(w=70, h=140, t=12);

// Battery/controller box
color([0.18,0.18,0.18])
translate([mast_r + bat_d/2 + 18, 0, bat_z])
rounded_box(bat_w, bat_h, bat_d, r=14);

// Straps
color([0.25,0.25,0.25])
for (z=[bat_z-80, bat_z+80]){
    translate([0,0,z])
    rotate([90,0,0])
    difference(){
        cylinder(h=14, r=mast_r+10);
        translate([0,0,-1]) cylinder(h=16, r=mast_r+6);
    }
}

// Floodlight aimed down-forward
translate([mast_r + 40, flood_y, flood_z])
rotate([0,flood_pitch,0])
flood_light();

// Floodlight bracket
translate([mast_r + 10, flood_y, flood_z])
rotate([0,flood_pitch,0])
color([0.18,0.18,0.18])
cube([18, 70, 18], center=true);

// Cable conduit down mast
color([0.45,0.45,0.45])
translate([mast_r-5, 0, base_h + 200])
cube([14, 26, mast_h - base_h - 400], center=false);

// Label
color([1,1,1])
translate([0, -mast_r - 7, 1600])
rotate([90,0,180])
linear_extrude(height=6)
text("CAI", size=110, halign="center", valign="center", font="Liberation Sans:style=Bold");
