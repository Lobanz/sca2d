/*This is a test documentation file written in OpenSCAD.

It is using the new SCA2D docstring features which are designed to:

* Automatically add signatures from source
* Be flexible and intuitive, allowing minimally structured documentation to render
* Hint when more documentation is needed.

It can do basic example image generation too.
*/

/*Not a docstring*/

FOOBAR = 12;
shout(repeat=3);


module foo(width=17, height=22){
    cube([width, width, height]);
}


/*This is a module that echos with an exclamation point following.

:param msg: The message to shout.
    This docstring can go on a new line as it is indented.

    This one is a new paragraph. But still attached to the parameter.
:param repeat: The number of times to repeat the message.

:assert repeat>0: Will error if repeat isn't greater than zero.

It would be good to add better examples.

#### Example

```scad
// This will shout
shout("OH NO IT WON'T", 3);
// Oh, yes it will.
```
*/
module shout(msg="ARRR", repeat=1){
    assert(repeat>0, "Must repeat at least once!");
    for (i = [0:repeat-1]) {
        echo(str(msg,"!"));
    }
}

/*This Function returns the global variable FOOBAR

FOOBAR is 12 is not overridden.

:return: Whatever the `FOOBAR` variable is. This is not overly helpful as a function.
*/
function bar() = FOOBAR;
