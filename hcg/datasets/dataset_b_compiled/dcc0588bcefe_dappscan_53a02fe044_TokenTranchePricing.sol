pragma solidity ^0.4.15;
library SafeMath { function mul(uint a, uint b) internal constant returns (uint) { uint c = a * b; assert(a == 0 || c / a == b); return c; } function div(uint a, uint b) internal constant returns (uint) { uint c = a / b; return c; } function sub(uint a, uint b) internal constant returns (uint) { assert(b <= a); return a - b; } function add(uint a, uint b) internal constant returns (uint) { uint c = a + b; assert(c >= a); return c; } function max64(uint64 a, uint64 b) internal constant returns (uint64) { return a >= b ? a : b; } function min64(uint64 a, uint64 b) internal constant returns (uint64) { return a < b ? a : b; } function max256(uint a, uint b) internal constant returns (uint) { return a >= b ? a : b; } function min256(uint a, uint b) internal constant returns (uint) { return a < b ? a : b; } } contract Ownable { address public owner; function Ownable() internal { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner); _; } function transferOwnership(address newOwner) onlyOwner public { require(newOwner != address(0)); owner = newOwner; } }

contract TokenTranchePricing is Ownable {
  using SafeMath for uint;
  struct Tranche {
      uint amount;
      uint start;
      uint end;
      uint price;
  }
  uint private constant amount_offset = 0;
  uint private constant start_offset = 1;
  uint private constant end_offset = 2;
  uint private constant price_offset = 3;
  uint private constant tranche_size = 4;
  Tranche[] public tranches;
  function TokenTranchePricing(uint[] init_tranches) public {
    require(init_tranches.length % tranche_size == 0);
    require(init_tranches[amount_offset] > 0);
    tranches.length = init_tranches.length / tranche_size;
    for (uint i = 0; i < init_tranches.length / tranche_size; i++) {
      uint amount = init_tranches[i * tranche_size + amount_offset];
      uint start = init_tranches[i * tranche_size + start_offset];
      uint end = init_tranches[i * tranche_size + end_offset];
      require(block.number < start && start < end);
      require(i == 0 || (end >= tranches[i - 1].end && amount > tranches[i - 1].amount) ||
              (end > tranches[i - 1].end && amount >= tranches[i - 1].amount));
      tranches[i].amount = amount;
      tranches[i].price = init_tranches[i * tranche_size + price_offset];
      tranches[i].start = start;
      tranches[i].end = end;
    }
  }
  function getCurrentTranche(uint tokensSold) private constant returns (Tranche) {
    for (uint i = 0; i < tranches.length; i++) {
      if (tranches[i].start <= block.number && block.number < tranches[i].end && tokensSold < tranches[i].amount) {
        return tranches[i];
      }
    }
    revert();
  }
  function getCurrentPrice(uint tokensSold) public constant returns (uint result) {
    return getCurrentTranche(tokensSold).price;
  }
}