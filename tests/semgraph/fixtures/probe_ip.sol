pragma solidity 0.8.4;
library L { function twice(uint x) internal pure returns (uint) { return 2 * x; } }
contract Token { mapping(address => uint) public bal;
  function pay(address to, uint v) external returns (bool) { require(bal[msg.sender] >= v); bal[msg.sender] -= v; bal[to] += v; return true; } }
contract Base {
  uint public total; address owner;
  constructor(address o) { owner = o; }
  modifier onlyOwner(address who) { require(who == owner); _; }
  function hook(uint a) internal virtual returns (uint) { return a + 1; }
  function bump(uint a) internal { total = total + a; }
  function run(uint a) public returns (uint) { uint r = hook(a); return r; }
}
contract Derived is Base {
  using L for uint;
  Token token;
  constructor(Token t) Base(msg.sender) { token = t; }
  function hook(uint a) internal override returns (uint) { uint b = super.hook(a); return b.twice(); }
  function deposit(uint a) public onlyOwner(msg.sender) {
    total = a;                 // caller writes storage ...
    bump(3);                   // ... callee reads and writes it
    uint t = total;            // ... caller reads what the callee wrote
    if (t > 10) { token.pay(msg.sender, t); }
  }
}
contract Loops {
  function fill(uint n) public pure returns (bytes memory) {
    bytes memory out = new bytes(n);
    for (uint i = 0; i < n; i++) { out[i] = 0x01; }
    return out;
  }
  function named(uint a) internal pure returns (uint c) { c = a + 1; }
  function useNamed() public pure returns (uint) { uint r = named(2); return r; }
}
