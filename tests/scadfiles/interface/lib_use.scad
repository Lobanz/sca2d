// Used by lib_full.scad. A file including lib_full.scad inherits this use,
// so use_func is visible there too.
function use_func(x, y = 1) = x + y;
