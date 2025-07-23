/*Make a block of cheese*/

$fn=24;
color("yellow"){
    cheese();
}

/*Create a hunk of cheese.

The cheese has random holes. Sometimes it is more cheesy than others.

:param r: The radius of the full wheel
:param h: The height of the wheel.

```example
cheese();
```
*/
module cheese(r=100, h=50){
    difference(){
        cylinder(r=r, h=h);
        for (theta=[-60, 60]){
            rotate(theta){
                translate([-r, 0, 0]){
                    cube([2*r, 2*r, 3*h], center=true);
                }
            }
        }
        cheese_holes(domain=max(r,h));
    }
}

module cheese_holes(domain, size=[12,30], n=300, seed=42){
    for (i = [0:n-1]){
        translate(rands(-domain, domain, 3)){
            sphere(d=rands(size[0], size[1], 1)[0]);
        }
    }
}