pragma solidity 0.8.4;
interface IToken { function transfer(address to, uint v) external returns (bool); }
contract Base {
    address owner; uint public total; uint[] arr;
    modifier onlyOwner() { require(msg.sender == owner, "no"); _; total += 1; }
    function inc(uint a) internal returns (uint) { require(a < 10); return a + 1; }
    function f(uint x) public virtual onlyOwner returns (uint) {
        uint y = inc(x);
        unchecked { y = y * 2; }
        total = total + y;
        if (y > 3) { revert("big"); }
        return y;
    }
}
contract C is Base {
    IToken t;
    function f(uint x) public override returns (uint) {
        uint r = super.f(x);
        (bool ok, ) = owner.call{value: 1}("");
        bool s = payable(owner).send(1);
        payable(owner).transfer(1);
        try t.transfer(owner, r) returns (bool b) { total = 1; } catch { total = 2; }
        t.transfer(owner, arr[x]);
        return r / x;
    }
}
