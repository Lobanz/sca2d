/*
A library that relies on lib_sets_special_var being included by its caller.
*/
include <lib_sets_special_var.scad>

/*
Calls into the special-variable library.
*/
module lib_wrapper() {
  lib_tagged_cube();
}
