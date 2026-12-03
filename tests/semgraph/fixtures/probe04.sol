pragma solidity ^0.4.24;
contract D {
    uint[] arr; uint total; address owner;
    enum E {A, B}
    function g(uint x, uint z) public returns (uint) {
        if (msg.sender != owner) throw;
        uint y = x + 1;
        if (y > z) { y = h(y); } else { y = 2; }
        total = total + y;
        arr.length--;
        E e = E(x);
        uint w = arr[x] / z;
        return y + total;
    }
    function h(uint a) internal returns (uint) { assert(a > 0); return a * 2; }
}
contract L {
    uint[] arr;
    function check(bytes m) internal pure returns (uint) { return m.length; }
    function cond(bytes m) public pure returns (uint) {
        if (m.length != 0) { return check(m); }
        return 0;
    }
    function resize(uint n) public returns (uint) { uint[] storage a = arr; a.length = n; return a.length; }
    function append(uint x) public returns (uint) { uint[] storage a = arr; a.push(x); return a[0]; }
}
