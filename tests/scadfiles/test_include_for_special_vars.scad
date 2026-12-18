/*
Includes a library only for the special variables it sets: the used
wrapper's calls read them through dynamic scope.
*/
include <lib_sets_special_var.scad>
use <lib_uses_special_var_lib.scad>

lib_wrapper();
