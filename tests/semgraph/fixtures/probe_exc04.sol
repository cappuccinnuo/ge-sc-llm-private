pragma solidity ^0.4.24;
contract T {
    uint total;
    function asmTop(uint x) public { assembly { revert(0, 0) } total = x; }
    function asmCond(uint x) public returns (uint) { assembly { if iszero(x) { revert(0, 0) } } return x; }
    function asmNone(uint x) public returns (uint y) { assembly { y := add(x, 1) } }
    function thrower(uint x) public { if (x == 0) throw; total = x; }
    function () public payable { total = 1; }
}
