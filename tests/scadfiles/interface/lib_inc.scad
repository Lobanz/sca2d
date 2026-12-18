// Included by lib_full.scad, so its definitions reach files including that.
inc_value = 3;
module inc_mod(a) cube(a + undefined_in_body);
