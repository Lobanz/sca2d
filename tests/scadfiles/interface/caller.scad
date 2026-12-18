// Calls into lib_full.scad's interface, right and wrong.
include <lib_full.scad>
include <lib_unused.scad>

box([1, 2, 3]);
ring();
echo(area([1, 2], 3));
echo(inc_value);
inc_mod(1);
boxx();
echo(use_func(1));
echo(use_func(1, 2, 3));
