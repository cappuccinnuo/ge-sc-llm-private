pragma solidity ^0.4.24;
contract Ownable { address public owner; event OwnershipRenounced(address indexed previousOwner); event OwnershipTransferred( address indexed previousOwner, address indexed newOwner ); constructor() public { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner, "Permission denied"); _; } function renounceOwnership() public onlyOwner { emit OwnershipRenounced(owner); owner = address(0); } function transferOwnership(address _newOwner) public onlyOwner { _transferOwnership(_newOwner); } function _transferOwnership(address _newOwner) internal { require(_newOwner != address(0), "Can't transfer to 0x0"); emit OwnershipTransferred(owner, _newOwner); owner = _newOwner; } } contract ProjectWallet { function transfer(address _receiver, uint256 _amt) public returns (bool); }

contract ProjectWalletAuthoriser is Ownable {
    address private authoriser;
    modifier onlyAuthoriser() {
        require(msg.sender == authoriser, "Permission denied");
        _;
    }
    function setAuthoriser(address _authoriser) public onlyOwner returns (bool)
    {
        authoriser = _authoriser;
    }
    function transfer(
        address _sender, 
        address _receiver, 
        uint256 _amt
    )
    public onlyAuthoriser
    returns (bool)
    {
        ProjectWallet(_sender).transfer(_receiver, _amt);
    }
}