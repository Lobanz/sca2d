/*File docstring

*/

/*Not a docstring*/

FOOBAR = 12;
shout();


module foo(width=17, height=22){
    cube([width, width, height]);
}


/*Module docstring*/
module shout(msg="ARRR"){
    echo(str(msg,"!"));
}

/*Function docstring*/
function bar() = FOOBAR;
