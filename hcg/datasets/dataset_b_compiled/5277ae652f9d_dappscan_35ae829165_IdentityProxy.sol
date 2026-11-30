pragma solidity ^0.5.13;
library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } function toPayable(address account) internal pure returns (address payable) { return address(uint160(account)); } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call.value(amount)(""); require(success, "Address: unable to send value, recipient may have reverted"); } } library ExternalCall { function execute(address destination, uint256 value, bytes memory data) internal returns (bytes memory) { if (data.length > 0) require(Address.isContract(destination), "Invalid contract address"); bool success; bytes memory returnData; (success, returnData) = destination.call.value(value)(data); require(success, "Transaction execution failed."); return returnData; } }
contract IdentityProxy {
  address public deployer;
  constructor() public {
    deployer = msg.sender;
  }
  modifier onlyDeployer() {
    require(msg.sender == deployer, "Only callable by original deployer");
    _;
  }
  function makeCall(address destination, bytes calldata data) external payable onlyDeployer {
    ExternalCall.execute(destination, msg.value, data);
  }
}