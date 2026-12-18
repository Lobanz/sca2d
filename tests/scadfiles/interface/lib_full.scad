// A library with bodies, for checking that its stub keeps the same interface.
include <lib_inc.scad>
use <lib_use.scad>
size = [10, 20, 30];
half = size / 2;

module box(dims = size, center = false, label = "a;b") {
    cube(dims, center = center);
    echo(label);
}

module ring(r, h = 1, pts = [for (i = [0:2]) i], // a comment
            twist = -1) {
    for (i = [1:2]) cylinder(r = r, h = h);
}

function area(d = [1, 2]) = d.x * d.y;
function scaler(k = 2) = function (v) v * k;
