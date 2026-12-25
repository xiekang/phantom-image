
function foo(){
    console.log("run foo");
}

function bar(){
    console.log("run bar");
}

/*phantom image
    path: ./example.png
    width: 350
    height: 150
*/
function example2(p) {
    
    if (p) {
        foo();
    } else {
        bar();
    }
}


function example(p) {
    //phantom image ./example.png
    if (p) {
        foo();
    } else {
        bar();
    }
}