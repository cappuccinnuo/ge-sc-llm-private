pragma solidity 0.8.4;
contract Store {
    uint public total;
    uint public limit = 100;
    uint public never;
    uint public constant CAP = 1000;
    uint public immutable born;
    address owner;
    mapping(address => uint) bal;
    struct S { uint a; uint b; }
    S s;
    uint[] arr;

    constructor() { owner = msg.sender; born = block.timestamp; }

    modifier onlyOwner() { require(msg.sender == owner); _; }

    function always() internal pure { revert("no"); }
    function setAndFail(uint x) public { total = x; always(); }
    function setThenCheck(uint x) public { total = x; require(x < limit); }
    function deposit(uint x) public onlyOwner { bal[msg.sender] += x; total = total + x; }
    function overwrite(uint x) public { total = 1; total = x; }
    function viaPointer(uint x) public { S storage p = s; p.a = x; }
    function push(uint x) public { arr.push(x); }
    function readAll() public view returns (uint) { return total + never + CAP + born + s.a + arr.length + bal[owner]; }
    function selfMaybe(uint x) external { total = x; require(x > 0); }
    function tryIt(uint x) public returns (uint) {
        try this.selfMaybe(x) { return total; } catch { return total + 1; }
    }
    function helper(uint x) internal { total = x; }
    function viaHelper(uint x) public { helper(x); }
    function unreached() internal view returns (uint) { return never; }
}
contract Child is Store {
    function childSet(uint x) public { total = x; }
}
