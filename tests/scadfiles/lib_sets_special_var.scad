/*
Sets a top-level special variable, as BOSL2's std.scad does.
*/
$lib_tag = "all";

/*
Reads the special variable from whichever context calls it.
*/
module lib_tagged_cube() {
  echo($lib_tag);
  cube(size = 1);
}
