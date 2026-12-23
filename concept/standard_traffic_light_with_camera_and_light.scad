
/*
CAI – Standard Traffic Light Pole + Camera + CAI Warning Light (OpenSCAD)
Goal: Similar to a typical vertical traffic light head mounted to a roadside pole.
- Round steel pole
- Vertical traffic light head with 3 visors
- Small camera mounted above the head
- CAI auxiliary warning light (strobe/flood) attached to side of pole

OpenSCAD: F5 Preview / F6 Render
Export: File -> Export -> STL
Units: mm
VISUAL CONCEPT ONLY
*/
$fn = 120;

// ---------- Helpers ----------
module rounded_box(w, h, d, r=6){
    minkowski(){
        cube([w-2*r, d-2*r, h-2*r], center=true);
        sphere(r=r, $fn=48);
    }
}

module visor(outer_r=78, t=22, lip=10){
    // half-cylinder visor with inner cut
    difference(){
        cylinder(h=t, r=outer_r);
        translate([0,0,-1]) cylinder(h=t+2, r=outer_r-lip);
        // keep only front half
        translate([-200,-400,-2]) cube([400,400,60], center=false);
    }
}

module lens_disc(r=52, t=6){
    cylinder(h=t, r=r);
}

module traffic_light_head(){
    // Head body: tall rounded box
    head_w = 210;   // left-right
    head_h = 640;   // vertical (Z)
    head_d = 155;   // depth (Y)
    color([0.10,0.10,0.10]) rounded_box(head_w, head_h, head_d, r=16);

    // Visors + lenses (top/mid/bottom)
    lens_r = 54;
    visor_r = 80;
    z_positions = [ head_h/2 - 150, 0, -(head_h/2 - 150) ];

    for (z=z_positions){
        // visor protruding forward (+Y)
        translate([0, head_d/2 + 6, z])
        rotate([90,0,0])
        color([0.06,0.06,0.06])
        visor(outer_r=visor_r, t=22, lip=10);

        // lens slightly recessed
        translate([0, head_d/2 + 2, z])
        rotate([90,0,0])
        color([0.18,0.18,0.18])
        lens_disc(r=lens_r, t=6);
    }

    // subtle side frame like in photo
    frame_th = 10;
    color([0.70,0.70,0.70])
    difference(){
        translate([0,0,0]) rounded_box(head_w+2*frame_th, head_h+2*frame_th, head_d+2*frame_th, r=18);
        translate([0,0,0]) rounded_box(head_w, head_h, head_d, r=16);
    }
}

module camera_top(){
    // Small box camera on bracket, like a CCTV/ANPR unit
    cam_w=120; cam_h=70; cam_d=85;
    color([0.85,0.85,0.85]) rounded_box(cam_w, cam_h, cam_d, r=8);

    // lens hood
    translate([cam_w/2 + 16, 0, 0])
    rotate([0,90,0])
    color([0.08,0.08,0.08])
    difference(){
        cylinder(h=18, r=26);
        translate([0,0,-1]) cylinder(h=20, r=21);
    }

    // simple mounting foot
    color([0.12,0.12,0.12])
    translate([0, 0, -(cam_h/2 + 10)])
    cube([80, 40, 18], center=true);
}

module cai_warning_light(){
    // Auxiliary CAI warning light (amber strobe / flood)
    w=150; h=110; d=70;
    color([0.12,0.12,0.12]) rounded_box(w,h,d,r=10);

    // amber "lens" front
    translate([w/2 + 1, 0, 0])
    rotate([0,90,0])
    color([1.0,0.78,0.0, 0.7])
    cylinder(h=3, r=44);

    // bracket plate
    color([0.20,0.20,0.20])
    translate([-(w/2 + 10), 0, 0])
    cube([20, 70, 16], center=true);
}

// ---------- Scene parameters ----------
pole_h = 5200;
pole_r = 85;

base_r = 300;
base_h = 45;

// Place head on pole (like photo: head centered slightly left of pole axis)
head_center_z = 3200;     // height of head center
head_side_x = -110;       // offset so head looks attached beside the pole
head_forward_y = 0;       // keep aligned

// Camera on top of head
cam_z = head_center_z + 420;
cam_x = head_side_x + 10;
cam_y = 40;

// CAI warning light mounted to pole below the head, facing toward road
cai_z = 2350;
cai_x = pole_r + 95;
cai_y = 0;

// ---------- Build ----------
color([0.15,0.15,0.15]) cylinder(h=base_h, r=base_r);

// Pole
color([0.62,0.62,0.62])
translate([0,0,base_h])
cylinder(h=pole_h-base_h, r=pole_r);

// Traffic light head (rotate so depth points toward +Y)
translate([head_side_x, head_forward_y, head_center_z])
traffic_light_head();

// Mounting bracket connecting head to pole
color([0.18,0.18,0.18])
translate([head_side_x + 120, 0, head_center_z])
cube([140, 40, 520], center=true);

// Two clamp rings around pole (visual)
for (z=[head_center_z-160, head_center_z+160]){
    color([0.25,0.25,0.25])
    translate([0,0,z])
    rotate([90,0,0])
    difference(){
        cylinder(h=18, r=pole_r+14);
        translate([0,0,-1]) cylinder(h=20, r=pole_r+8);
    }
}

// Camera unit on top
translate([cam_x, cam_y, cam_z])
rotate([0,0,8])
camera_top();

// Camera bracket post
color([0.12,0.12,0.12])
translate([cam_x, cam_y, cam_z-95])
cube([30, 30, 120], center=true);

// CAI warning light module on side of pole
translate([cai_x, cai_y, cai_z])
rotate([0,0,0])
cai_warning_light();

// Cable conduit (visual) from camera/head down to CAI light
color([0.45,0.45,0.45])
translate([pole_r-6, 0, base_h+200])
cube([16, 28, pole_h-base_h-400], center=false);

// Label plate (optional)
color([1,1,1])
translate([0, -(pole_r+8), 1500])
rotate([90,0,180])
linear_extrude(height=6)
text("CAI", size=110, halign="center", valign="center", font="Liberation Sans:style=Bold");
