pragma solidity ^0.8.4;
interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b > a) return (false, 0); return (true, a - b); } } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b == 0) return (false, 0); return (true, a / b); } } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b == 0) return (false, 0); return (true, a % b); } } function add(uint256 a, uint256 b) internal pure returns (uint256) { return a + b; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { return a * b; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b <= a, errorMessage); return a - b; } } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b > 0, errorMessage); return a / b; } } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b > 0, errorMessage); return a % b; } } } interface IOKLGSpend { function spendOnProduct(address _payor, uint8 _product) external payable; } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } modifier onlyOwner() { _checkOwner(); _; } function owner() public view virtual returns (address) { return _owner; } function _checkOwner() internal view virtual { require(owner() == _msgSender(), "Ownable: caller is not the owner"); } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } contract OKLGWithdrawable is Ownable { function withdrawTokens(address _tokenAddy, uint256 _amount) external onlyOwner { IERC20 _token = IERC20(_tokenAddy); _amount = _amount > 0 ? _amount : _token.balanceOf(address(this)); require(_amount > 0, 'make sure there is a balance available to withdraw'); _token.transfer(owner(), _amount); } function withdrawETH() external onlyOwner { payable(owner()).call{ value: address(this).balance }(''); } } contract OKLGProduct is OKLGWithdrawable { IERC20 private _token; IOKLGSpend private _spend; uint8 public productID; constructor( uint8 _productID, address _tokenAddy, address _spendAddy ) { productID = _productID; _token = IERC20(_tokenAddy); _spend = IOKLGSpend(_spendAddy); } function setTokenAddy(address _tokenAddy) external onlyOwner { _token = IERC20(_tokenAddy); } function setSpendAddy(address _spendAddy) external onlyOwner { _spend = IOKLGSpend(_spendAddy); } function setProductID(uint8 _newId) external onlyOwner { productID = _newId; } function getTokenAddress() public view returns (address) { return address(_token); } function getSpendAddress() public view returns (address) { return address(_spend); } function _payForService(uint256 _weiToRemoveFromSpend) internal { _spend.spendOnProduct{ value: msg.value - _weiToRemoveFromSpend }( msg.sender, productID ); } }


contract OKLGPasswordManager is OKLGProduct {
  using SafeMath for uint256;
  struct AccountInfo {
    string id;
    uint256 timestamp;
    string iv;
    string ciphertext;
    bool isDeleted;
  }
  mapping(address => mapping(string => uint256)) public userAccountIdIndexes;
  mapping(address => AccountInfo[]) public userAccounts;
  constructor(address _tokenAddress, address _spendAddress)
    OKLGProduct(uint8(2), _tokenAddress, _spendAddress)
  {}
  function getAllAccounts(address _userAddy)
    external
    view
    returns (AccountInfo[] memory)
  {
    return userAccounts[_userAddy];
  }
  function getAccountById(string memory _id)
    external
    view
    returns (AccountInfo memory)
  {
    AccountInfo[] memory _userInfo = userAccounts[msg.sender];
    for (uint256 _i = 0; _i < _userInfo.length; _i++) {
      if (_compareStr(_userInfo[_i].id, _id)) {
        return _userInfo[_i];
      }
    }
    return
      AccountInfo({
        id: '',
        timestamp: 0,
        iv: '',
        ciphertext: '',
        isDeleted: false
      });
  }
  function updateAccountById(
    string memory _id,
    string memory _newIv,
    string memory _newAccountData
  ) external returns (bool) {
    AccountInfo[] memory _userInfo = userAccounts[msg.sender];
    uint256 _idx = userAccountIdIndexes[msg.sender][_id];
    require(
      _compareStr(_id, _userInfo[_idx].id),
      'the ID provided does not match the account stored.'
    );
    userAccounts[msg.sender][_idx].iv = _newIv;
    userAccounts[msg.sender][_idx].timestamp = block.timestamp;
    userAccounts[msg.sender][_idx].ciphertext = _newAccountData;
    return true;
  }
  function addAccount(
    string memory _id,
    string memory _iv,
    string memory _ciphertext
  ) external payable {
    _payForService(0);
    require(
      userAccountIdIndexes[msg.sender][_id] == 0,
      'this ID is already being used, the account should be updated instead'
    );
    userAccountIdIndexes[msg.sender][_id] = userAccounts[msg.sender].length;
    userAccounts[msg.sender].push(
      AccountInfo({
        id: _id,
        timestamp: block.timestamp,
        iv: _iv,
        ciphertext: _ciphertext,
        isDeleted: false
      })
    );
  }
  function bulkAddAccounts(AccountInfo[] memory accounts) external payable {
    require(
      accounts.length >= 5,
      'you need a minimum of 5 accounts to add in bulk at a 50% discount service cost'
    );
    _payForService(0);
    for (uint256 _i = 0; _i < accounts.length; _i++) {
      AccountInfo memory _account = accounts[_i];
      userAccounts[msg.sender].push(
        AccountInfo({
          id: _account.id,
          timestamp: block.timestamp,
          iv: _account.iv,
          ciphertext: _account.ciphertext,
          isDeleted: false
        })
      );
    }
  }
  function deleteAccount(string memory _id) external returns (bool) {
    AccountInfo[] memory _userInfo = userAccounts[msg.sender];
    uint256 _idx = userAccountIdIndexes[msg.sender][_id];
    require(
      _compareStr(_id, _userInfo[_idx].id),
      'the ID provided does not match the account stored.'
    );
    userAccounts[msg.sender][_idx].timestamp = block.timestamp;
    userAccounts[msg.sender][_idx].isDeleted = true;
    return true;
  }
  function _compareStr(string memory a, string memory b)
    private
    pure
    returns (bool)
  {
    return (keccak256(abi.encodePacked((a))) ==
      keccak256(abi.encodePacked((b))));
  }
}