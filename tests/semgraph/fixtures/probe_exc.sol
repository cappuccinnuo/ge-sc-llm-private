pragma solidity 0.8.4;
contract Callee {
    function ok() external pure returns (uint) { return 1; }
}
contract E {
    uint public total;
    address owner;
    Callee callee;

    constructor() { owner = msg.sender; }
    receive() external payable { total = total + msg.value; }

    modifier onlyOwner() { require(msg.sender == owner); _; total = total + 1; }

    function always() internal pure { revert("always"); }
    function mayFail(uint x) internal pure returns (uint) { require(x > 0); return x; }
    function noFail(uint x) internal pure returns (uint) { return x; }
    function selfBad() external pure returns (uint) { revert("self"); }

    function useAlways(uint x) public returns (uint) {
        total = x;
        always();
        return x;
    }
    function terminalRevert(uint x) public pure returns (uint) {
        if (x == 0) { return 1; }
        revert("terminal");
    }
    function modOnly() public onlyOwner returns (uint) {
        (bool ok, ) = owner.call("");
        return ok ? 1 : 0;
    }
    function tryExternal() public returns (uint r) {
        try callee.ok() returns (uint v) { r = v; } catch { r = 0; }
    }
    function trySelf() public returns (uint r) {
        try this.selfBad() returns (uint v) { r = v; } catch { r = 3; }
    }
    function tryNew() public returns (bool) {
        try new Callee() returns (Callee c) { callee = c; return true; } catch { return false; }
    }
    function rec(uint x) public returns (uint) {
        if (x == 0) { return mayFail(1); }
        return rec(x - 1);
    }
    function loop() public returns (uint) { return loop(); }
    function asmRevert(uint x) public pure returns (uint) {
        assembly { if iszero(x) { revert(0, 0) } }
        return x;
    }
    function asmInvalid() public pure { assembly { invalid() } }
    function decode(bytes memory b) public pure returns (uint) { return abi.decode(b, (uint)); }
    function kill() public { selfdestruct(payable(owner)); }
    function callers(uint x) public returns (uint) { return mayFail(x) + noFail(x); }
    function callsKill() public returns (uint) { kill(); return 1; }
}
