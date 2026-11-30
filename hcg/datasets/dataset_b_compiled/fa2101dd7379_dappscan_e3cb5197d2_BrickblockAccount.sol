pragma solidity 0.4.23;
contract Ownable { address public owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function Ownable() public { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner); _; } function transferOwnership(address newOwner) public onlyOwner { require(newOwner != address(0)); emit OwnershipTransferred(owner, newOwner); owner = newOwner; } } interface IRegistry { function owner() external returns(address); function updateContractAddress( string _name, address _address ) external returns (address); function getContractAddress( string _name ) external view returns (address); } interface IBrickblockToken { function transfer( address _to, uint256 _value ) external returns (bool); function transferFrom( address from, address to, uint256 value ) external returns (bool); function balanceOf( address _address ) external view returns (uint256); function approve( address _spender, uint256 _value ) external returns (bool); } interface IFeeManager { function claimFee( uint256 _value ) external returns (bool); function payFee() external payable returns (bool); } interface IAccessToken { function lockBBK( uint256 _value ) external returns (bool); function unlockBBK( uint256 _value ) external returns (bool); function transfer( address _to, uint256 _value ) external returns (bool); function distribute( uint256 _amount ) external returns (bool); function burn( address _address, uint256 _value ) external returns (bool); }




contract BrickblockAccount is Ownable {
  uint8 public constant version = 1;
  uint256 public fundsReleaseBlock;
  IRegistry private registry;
  constructor
  (
    address _registryAddress,
    uint256 _fundsReleaseBlock
  )
    public
  {
    registry = IRegistry(_registryAddress);
    fundsReleaseBlock = _fundsReleaseBlock;
  }
  function pullFunds()
    external
    onlyOwner
    returns (bool)
  {
    IBrickblockToken bbk = IBrickblockToken(
      registry.getContractAddress("BrickblockToken")
    );
    uint256 _companyFunds = bbk.balanceOf(address(bbk));
    return bbk.transferFrom(address(bbk), this, _companyFunds);
  }
  function lockBBK
  (
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    IAccessToken act = IAccessToken(
      registry.getContractAddress("AccessToken")
    );
    IBrickblockToken bbk = IBrickblockToken(
      registry.getContractAddress("BrickblockToken")
    );
    require(bbk.approve(address(act), _value));
    return act.lockBBK(_value);
  }
  function unlockBBK(
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    IAccessToken act = IAccessToken(
      registry.getContractAddress("AccessToken")
    );
    return act.unlockBBK(_value);
  }
  function claimFee(
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    IFeeManager fmr = IFeeManager(
      registry.getContractAddress("FeeManager")
    );
    return fmr.claimFee(_value);
  }
  function withdrawEthFunds(
    address _address,
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    require(address(this).balance > 0);
    _address.transfer(_value);
    return true;
  }
  function withdrawActFunds(
    address _address,
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    IAccessToken act = IAccessToken(
      registry.getContractAddress("AccessToken")
    );
    return act.transfer(_address, _value);
  }
  function withdrawBbkFunds(
    address _address,
    uint256 _value
  )
    external
    onlyOwner
    returns (bool)
  {
    require(fundsReleaseBlock < block.number);
    IBrickblockToken bbk = IBrickblockToken(
      registry.getContractAddress("BrickblockToken")
    );
    return bbk.transfer(_address, _value);
  }
  function()
    public
    payable
  {}
}