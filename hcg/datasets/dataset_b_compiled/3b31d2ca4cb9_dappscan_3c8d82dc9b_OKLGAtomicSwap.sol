pragma solidity ^0.8.4;
interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } interface IOKLGSpend { function spendOnProduct(address _payor, uint8 _product) external payable; } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } modifier onlyOwner() { _checkOwner(); _; } function owner() public view virtual returns (address) { return _owner; } function _checkOwner() internal view virtual { require(owner() == _msgSender(), "Ownable: caller is not the owner"); } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } contract OKLGWithdrawable is Ownable { function withdrawTokens(address _tokenAddy, uint256 _amount) external onlyOwner { IERC20 _token = IERC20(_tokenAddy); _amount = _amount > 0 ? _amount : _token.balanceOf(address(this)); require(_amount > 0, 'make sure there is a balance available to withdraw'); _token.transfer(owner(), _amount); } function withdrawETH() external onlyOwner { payable(owner()).call{ value: address(this).balance }(''); } } contract OKLGProduct is OKLGWithdrawable { IERC20 private _token; IOKLGSpend private _spend; uint8 public productID; constructor( uint8 _productID, address _tokenAddy, address _spendAddy ) { productID = _productID; _token = IERC20(_tokenAddy); _spend = IOKLGSpend(_spendAddy); } function setTokenAddy(address _tokenAddy) external onlyOwner { _token = IERC20(_tokenAddy); } function setSpendAddy(address _spendAddy) external onlyOwner { _spend = IOKLGSpend(_spendAddy); } function setProductID(uint8 _newId) external onlyOwner { productID = _newId; } function getTokenAddress() public view returns (address) { return address(_token); } function getSpendAddress() public view returns (address) { return address(_spend); } function _payForService(uint256 _weiToRemoveFromSpend) internal { _spend.spendOnProduct{ value: msg.value - _weiToRemoveFromSpend }( msg.sender, productID ); } } interface IERC20Decimals is IERC20 { function decimals() external view returns (uint8); } contract OKLGAtomicSwapInstance is OKLGProduct { IERC20Decimals private _token; address public tokenOwner; address payable public oracleAddress; uint256 public maxSwapAmount; uint8 public targetTokenDecimals; uint256 public minimumGasForOperation = 2 * 10**15; bool public isActive = true; struct Swap { bytes32 id; uint256 origTimestamp; uint256 currentTimestamp; bool isOutbound; bool isComplete; bool isRefunded; bool isRefundable; bool isSendGasFunded; address swapAddress; uint256 amount; } mapping(bytes32 => Swap) public swaps; mapping(address => Swap) public lastUserSwap; event ReceiveTokensFromSource( bytes32 indexed id, uint256 origTimestamp, address sender, uint256 amount ); event SendTokensToDestination( bytes32 indexed id, address receiver, uint256 amount ); event RefundTokensToSource( bytes32 indexed id, address sender, uint256 amount ); event TokenOwnerUpdated(address previousOwner, address newOwner); constructor( address _costToken, address _spendAddress, address _oracleAddress, address _tokenOwner, address _tokenAddy, uint8 _targetTokenDecimals, uint256 _maxSwapAmount ) OKLGProduct(uint8(7), _costToken, _spendAddress) { oracleAddress = payable(_oracleAddress); tokenOwner = _tokenOwner; maxSwapAmount = _maxSwapAmount; targetTokenDecimals = _targetTokenDecimals; _token = IERC20Decimals(_tokenAddy); } function getSwapTokenAddress() external view returns (address) { return address(_token); } function setActiveState(bool _isActive) external { require( msg.sender == owner() || msg.sender == tokenOwner, 'setActiveState user must be contract creator' ); isActive = _isActive; } function setOracleAddress(address _oracleAddress) external onlyOwner { oracleAddress = payable(_oracleAddress); transferOwnership(oracleAddress); } function setTargetTokenDecimals(uint8 _decimals) external onlyOwner { targetTokenDecimals = _decimals; } function setTokenOwner(address newOwner) external { require( msg.sender == tokenOwner, 'user must be current token owner to change it' ); address previousOwner = tokenOwner; tokenOwner = newOwner; emit TokenOwnerUpdated(previousOwner, newOwner); } function withdrawTokens(uint256 _amount) external { require( msg.sender == tokenOwner, 'withdrawTokens user must be token owner' ); _token.transfer(msg.sender, _amount); } function setSwapCompletionStatus(bytes32 _id, bool _isComplete) external onlyOwner { swaps[_id].isComplete = _isComplete; } function setMinimumGasForOperation(uint256 _amountGas) external onlyOwner { minimumGasForOperation = _amountGas; } function receiveTokensFromSource(uint256 _amount) external payable returns (bytes32, uint256) { require(isActive, 'this atomic swap instance is not active'); require( msg.value >= minimumGasForOperation, 'you must also send enough gas to cover the target transaction' ); require( maxSwapAmount == 0 || _amount <= maxSwapAmount, 'trying to send more than maxSwapAmount' ); _payForService(minimumGasForOperation); if (minimumGasForOperation > 0) { oracleAddress.call{ value: minimumGasForOperation }(''); } _token.transferFrom(msg.sender, address(this), _amount); uint256 _ts = block.timestamp; bytes32 _id = sha256(abi.encodePacked(msg.sender, _ts, _amount)); swaps[_id] = Swap({ id: _id, origTimestamp: _ts, currentTimestamp: _ts, isOutbound: false, isComplete: false, isRefunded: false, isRefundable: true, isSendGasFunded: false, swapAddress: msg.sender, amount: _amount }); lastUserSwap[msg.sender] = swaps[_id]; emit ReceiveTokensFromSource(_id, _ts, msg.sender, _amount); return (_id, _ts); } function unsetLastUserSwap(address _addy) external onlyOwner { delete lastUserSwap[_addy]; } function fundSendToDestinationGas( bytes32 _id, uint256 _origTimestamp, uint256 _amount ) external payable { require( msg.value >= minimumGasForOperation, 'you must send enough gas to cover the send transaction' ); require( _id == sha256(abi.encodePacked(msg.sender, _origTimestamp, _amount)), 'we do not recognize this swap' ); require(!swaps[_id].isSendGasFunded, 'cannot fund swap again'); if (minimumGasForOperation > 0) { oracleAddress.call{ value: minimumGasForOperation }(''); } swaps[_id] = Swap({ id: _id, origTimestamp: _origTimestamp, currentTimestamp: block.timestamp, isOutbound: true, isComplete: swaps[_id].isComplete, isRefunded: swaps[_id].isRefunded, isRefundable: swaps[_id].isRefundable, isSendGasFunded: true, swapAddress: msg.sender, amount: _amount }); } function refundTokensFromSource(bytes32 _id) external { require(isActive, 'this atomic swap instance is not active'); Swap storage swap = swaps[_id]; require( swap.isRefundable, 'swap must have been initiated from this chain in order to refund' ); _confirmSwapExistsGasFundedAndSenderValid(swap); swap.isRefunded = true; _token.transfer(swap.swapAddress, swap.amount); emit RefundTokensToSource(_id, swap.swapAddress, swap.amount); } function sendTokensToDestination(bytes32 _id) external returns (bytes32) { require(isActive, 'this atomic swap instance is not active'); Swap storage swap = swaps[_id]; _confirmSwapExistsGasFundedAndSenderValid(swap); uint256 _swapAmount = swap.amount; if (targetTokenDecimals > 0) { _swapAmount = (_swapAmount * 10**_token.decimals()) / 10**targetTokenDecimals; } _token.transfer(swap.swapAddress, _swapAmount); swap.currentTimestamp = block.timestamp; swap.isComplete = true; emit SendTokensToDestination(_id, swap.swapAddress, _swapAmount); return _id; } function _confirmSwapExistsGasFundedAndSenderValid(Swap memory swap) private view onlyOwner { require( swap.origTimestamp > 0 && swap.amount > 0, 'swap does not exist yet.' ); require( !swap.isComplete && !swap.isRefunded && swap.isSendGasFunded, 'swap has already been completed, refunded, or gas has not been funded' ); } }


contract OKLGAtomicSwap is OKLGProduct {
  struct TargetSwapInfo {
    bytes32 id;
    uint256 timestamp;
    uint256 index;
    address creator;
    address sourceContract;
    string targetNetwork;
    address targetContract;
    uint8 targetDecimals;
    bool isActive;
  }
  uint256 public swapCreationGasLoadAmount = 1 * 10**16;  
  address payable public oracleAddress;
  TargetSwapInfo[] public targetSwapContracts;
  mapping(address => TargetSwapInfo) public targetSwapContractsIndexed;
  mapping(address => TargetSwapInfo) private lastUserCreatedContract;
  constructor(
    address _tokenAddress,
    address _spendAddress,
    address _oracleAddress
  ) OKLGProduct(uint8(6), _tokenAddress, _spendAddress) {
    oracleAddress = payable(_oracleAddress);
  }
  function updateSwapCreationGasLoadAmount(uint256 _amount) external onlyOwner {
    swapCreationGasLoadAmount = _amount;
  }
  function getLastCreatedContract(address _addy)
    external
    view
    returns (TargetSwapInfo memory)
  {
    return lastUserCreatedContract[_addy];
  }
  function setOracleAddress(
    address _oracleAddress,
    bool _changeAll,
    uint256 _start,
    uint256 _max
  ) external onlyOwner {
    oracleAddress = payable(_oracleAddress);
    if (_changeAll) {
      uint256 _index = 0;
      uint256 _numLoops = _max > 0 ? _max : 50;
      while (_index + _start < _start + _numLoops) {
        OKLGAtomicSwapInstance _contract = OKLGAtomicSwapInstance(
          targetSwapContracts[_start].sourceContract
        );
        _contract.setOracleAddress(oracleAddress);
        _index++;
      }
    }
  }
  function getAllSwapContracts()
    external
    view
    returns (TargetSwapInfo[] memory)
  {
    return targetSwapContracts;
  }
  function updateSwapContract(
    uint256 _createdBlockTimestamp,
    address _sourceContract,
    string memory _targetNetwork,
    address _targetContract,
    uint8 _targetDecimals,
    bool _isActive
  ) external {
    TargetSwapInfo storage swapContInd = targetSwapContractsIndexed[
      _sourceContract
    ];
    TargetSwapInfo storage swapCont = targetSwapContracts[swapContInd.index];
    require(
      msg.sender == owner() ||
        msg.sender == swapCont.creator ||
        msg.sender == oracleAddress,
      'updateSwapContract must be contract creator'
    );
    bytes32 _id = sha256(
      abi.encodePacked(swapCont.creator, _createdBlockTimestamp)
    );
    require(
      address(0) != _targetContract,
      'target contract cannot be 0 address'
    );
    require(
      swapCont.id == _id && swapContInd.id == _id,
      "we don't recognize the info you sent with the swap"
    );
    swapCont.targetNetwork = _targetNetwork;
    swapContInd.targetNetwork = swapCont.targetNetwork;
    swapCont.targetContract = _targetContract;
    swapContInd.targetContract = swapCont.targetContract;
    swapCont.targetDecimals = _targetDecimals;
    swapContInd.targetDecimals = swapCont.targetDecimals;
    swapCont.isActive = _isActive;
    swapContInd.isActive = swapCont.isActive;
  }
  function createNewAtomicSwapContract(
    address _tokenAddy,
    uint256 _tokenSupply,
    uint256 _maxSwapAmount,
    string memory _targetNetwork,
    address _targetContract,
    uint8 _targetDecimals
  ) external payable returns (uint256, address) {
    _payForService(swapCreationGasLoadAmount);
    oracleAddress.call{ value: swapCreationGasLoadAmount }('');
    IERC20 _token = IERC20(_tokenAddy);
    OKLGAtomicSwapInstance _contract = new OKLGAtomicSwapInstance(
      getTokenAddress(),
      getSpendAddress(),
      oracleAddress,
      msg.sender,
      _tokenAddy,
      _targetDecimals,
      _maxSwapAmount
    );
    if (_tokenSupply > 0) {
      _token.transferFrom(msg.sender, address(_contract), _tokenSupply);
    }
    _contract.transferOwnership(oracleAddress);
    uint256 _ts = block.timestamp;
    TargetSwapInfo memory newContract = TargetSwapInfo({
      id: sha256(abi.encodePacked(msg.sender, _ts)),
      timestamp: _ts,
      index: targetSwapContracts.length,
      creator: msg.sender,
      sourceContract: address(_contract),
      targetNetwork: _targetNetwork,
      targetContract: _targetContract,
      targetDecimals: _targetDecimals,
      isActive: true
    });
    targetSwapContracts.push(newContract);
    targetSwapContractsIndexed[address(_contract)] = newContract;
    lastUserCreatedContract[msg.sender] = newContract;
    return (_ts, address(_contract));
  }
}