/*
Redefines a builtin module, as BOSL2 does for cube, translate and others.
*/

/*
Builtin cube with a default size.
*/
module cube(size = 1, center = false) {
  linear_extrude(height = is_list(size) ? size[2] : size, center = center) {
    square(size = size, center = center);
  }
}
