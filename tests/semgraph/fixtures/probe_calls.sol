pragma solidity 0.5.17;
// Fixture for layers.corrections: modifier bypass, super / inherited copies / virtual
// dispatch, internal and public library functions, an interface without a body.
library SafeM {
    function add(uint a, uint b) internal pure returns (uint) { uint c = a + b; require(c >= a); return c; }
    function mx(uint a, uint b) public pure returns (uint) { return a > b ? a : b; }
}
interface IToken { function transfer(address to, uint v) external returns (bool); }
contract Base {
    using SafeM for uint;
    uint public total;
    address payable owner;
    modifier onlyOwner() { require(msg.sender == owner); _; total = total + 0; }
    function f(uint x) public returns (uint) { total = total.add(x); return total; }
    function g(uint x) public onlyOwner returns (uint) { return f(x); }
}
contract Derived is Base {
    IToken t;
    function f(uint x) public returns (uint) {
        uint r = super.f(x);
        uint m = SafeM.mx(r, 1);
        t.transfer(owner, m);
        return m;
    }
    function h(uint x) public onlyOwner {
        (bool ok, ) = owner.call("");
        total = x;
    }
}
