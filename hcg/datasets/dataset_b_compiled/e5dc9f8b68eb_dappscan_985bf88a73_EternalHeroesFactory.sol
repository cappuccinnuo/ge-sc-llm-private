pragma solidity ^0.5.16;
pragma experimental ABIEncoderV2;
  contract Ownable { address internal owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { owner = msg.sender; emit OwnershipTransferred(address(0), owner); } modifier onlyOwner() { require(msg.sender == owner, "Ownable#onlyOwner: SENDER_IS_NOT_OWNER"); _; } function transferOwnership(address _newOwner) public onlyOwner { require(_newOwner != address(0), "Ownable#transferOwnership: INVALID_ADDRESS"); owner = _newOwner; emit OwnershipTransferred(owner, _newOwner); } function getOwner() public view returns (address) { return owner; } }   interface ISWSupplyManager { event FactoryActivation(address indexed factory); event FactoryShutdown(address indexed factory); event MintPermissionAdded(address indexed factory, AssetRange new_range); event MintPermissionRemoved(address indexed factory, AssetRange deleted_range); struct AssetRange { uint256 minID; uint256 maxID; } function setMaxSupplies(uint256[] calldata _ids, uint256[] calldata _supplies) external; function addMintPermission(address _factory, uint256 _minRange, uint256 _maxRange) external; function removeMintPermission(address _factory, uint256 _rangeIndex) external; function activateFactory(address _factory) external; function shutdownFactory(address _factory) external; function lockRangeMintPermissions(AssetRange calldata _range) external; function batchMint(address _to, uint256[] calldata _ids, uint256[] calldata _amounts, bytes calldata _data) external; function mint(address _to, uint256 _id, uint256 _amount, bytes calldata _data) external; function getFactoryStatus(address _factory) external view returns (bool); function getFactoryAccessRanges(address _factory) external view returns ( AssetRange[] memory); function getMaxSupplies(uint256[] calldata _ids) external view returns (uint256[] memory); function getCurrentSupplies(uint256[] calldata _ids) external view returns (uint256[] memory); } interface IERC1155 { event TransferSingle(address indexed _operator, address indexed _from, address indexed _to, uint256 _id, uint256 _amount); event TransferBatch(address indexed _operator, address indexed _from, address indexed _to, uint256[] _ids, uint256[] _amounts); event ApprovalForAll(address indexed _owner, address indexed _operator, bool _approved); event URI(string _amount, uint256 indexed _id); function safeTransferFrom(address _from, address _to, uint256 _id, uint256 _amount, bytes calldata _data) external; function safeBatchTransferFrom(address _from, address _to, uint256[] calldata _ids, uint256[] calldata _amounts, bytes calldata _data) external; function balanceOf(address _owner, uint256 _id) external view returns (uint256); function balanceOfBatch(address[] calldata _owners, uint256[] calldata _ids) external view returns (uint256[] memory); function setApprovalForAll(address _operator, bool _approved) external; function isApprovedForAll(address _owner, address _operator) external view returns (bool isOperator); } library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath#mul: OVERFLOW"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath#div: DIVISION_BY_ZERO"); uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath#sub: UNDERFLOW"); uint256 c = a - b; return c; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath#add: OVERFLOW"); return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "SafeMath#mod: DIVISION_BY_ZERO"); return a % b; } }



contract EternalHeroesFactory is Ownable {
  using SafeMath for uint256;
  uint256 constant internal decimals = 2;  
  ISWSupplyManager internal factoryManager;   
  IERC1155 internal arcadeumCoin;             
  uint256 internal arcadeumCoinID;            
  struct Order {
    address recipient;              
    uint256[] tokensBoughtIDs;      
    uint256[] tokensBoughtAmounts;  
    uint256[] expectedTiers;        
  }
  mapping(uint256 => bool) internal isPurchasable;   
  uint256 internal floorPrice;      
  uint256 internal tierSize;        
  uint256 internal priceIncrement;  
  event AssetsPurchased(address indexed recipient, uint256[] tokensBoughtIds, uint256[] tokensBoughtAmounts, uint256 totalCost);
  event IDsRegistration(uint256[] ids);
  event IDsDeregistration(uint256[] ids);
  constructor(
    address _factoryManagerAddr,
    address _arcadeumCoinAddr,
    uint256 _arcadeumCoinID,
    uint256 _floorPrice,
    uint256 _tierSize,
    uint256 _priceIncrement
  ) public {
    require(
      _factoryManagerAddr != address(0) &&
      _arcadeumCoinAddr != address(0) &&
      _floorPrice > 100000000 &&  
      _tierSize > 0 &&
      _priceIncrement > 0,
      "EternalHeroesFactory#constructor: INVALID_INPUT"
    );
    factoryManager = ISWSupplyManager(_factoryManagerAddr);
    arcadeumCoin = IERC1155(_arcadeumCoinAddr);
    arcadeumCoinID = _arcadeumCoinID;
    floorPrice = _floorPrice;
    tierSize = _tierSize;
    priceIncrement = _priceIncrement;
  }
  function registerIDs(uint256[] calldata _ids) external onlyOwner() {
    uint256[] memory maxSupplies = factoryManager.getMaxSupplies(_ids);
    for (uint256 i = 0; i < _ids.length; i++) {
      require(maxSupplies[i] > 0, "EternalHeroesFactory#registerIDs: UNCAPPED_SUPPLY");
      isPurchasable[_ids[i]] = true;
    }
    emit IDsRegistration(_ids);
  }
  function deregisterIDs(uint256[] calldata _ids) external onlyOwner() {
    for (uint256 i = 0; i < _ids.length; i++) {
      isPurchasable[_ids[i]] = false;
    }
    emit IDsDeregistration(_ids);
  }
  function withdraw(address _recipient) external onlyOwner() {
    require(_recipient != address(0x0), "EternalHeroesFactory#withdraw: INVALID_RECIPIENT");
    uint256 thisBalance = arcadeumCoin.balanceOf(address(this), arcadeumCoinID);
    arcadeumCoin.safeTransferFrom(address(this), _recipient, arcadeumCoinID, thisBalance, "");
  }
  bytes4 constant internal ERC1155_RECEIVED_VALUE = 0xf23a6e61;
  bytes4 constant internal ERC1155_BATCH_RECEIVED_VALUE = 0xbc197c81;
  function () external {
    revert("UNSUPPORTED_METHOD");
  }
  function onERC1155Received(address, address _from, uint256 _id, uint256 _amount, bytes memory _data)
    public returns(bytes4)
  {
    require(msg.sender == address(arcadeumCoin), "EternalHeroesFactory#onERC1155Received: INVALID_ARC_ADDRESS");
    require(_id == arcadeumCoinID, "EternalHeroesFactory#onERC1155Received: INVALID_ARC_ID");
    Order memory order = abi.decode(_data, (Order));
    address recipient = order.recipient == address(0x0) ? _from : order.recipient;
    _buy(order.tokensBoughtIDs, order.tokensBoughtAmounts, order.expectedTiers, _amount, recipient);
    return ERC1155_RECEIVED_VALUE;
  }
  function onERC1155BatchReceived(
    address _operator,
    address _from,
    uint256[] memory _ids,
    uint256[] memory _amounts,
    bytes memory _data)
    public returns(bytes4)
  {
    require(_ids.length == 1, "EternalHeroesFactory#onERC1155BatchReceived: INVALID_BATCH_TRANSFER");
    require(
      ERC1155_RECEIVED_VALUE == onERC1155Received(_operator, _from, _ids[0], _amounts[0], _data),
      "EternalHeroesFactory#onERC1155BatchReceived: INVALID_ONRECEIVED_MESSAGE"
    );
    return ERC1155_BATCH_RECEIVED_VALUE;
  }
  function _buy(
    uint256[] memory _ids,
    uint256[] memory _amounts,
    uint256[] memory _expectedTiers,
    uint256 _arcAmount,
    address _recipient)
    internal
  {
    uint256 nTokens = _ids.length;
    uint256 tier_size = tierSize;
    uint256[] memory current_supplies = factoryManager.getCurrentSupplies(_ids);
    uint256 total_cost = 0;
    uint256[] memory amounts_to_mint = new uint256[](nTokens);
    for (uint256 i = 0; i < nTokens; i++) {
      uint256 id = _ids[i];
      uint256 supply = current_supplies[i];
      uint256 to_mint = 0;
      uint256 amount = _amounts[i];
      require(isPurchasable[id], "EternalHeroesFactory#_buy: ID_NOT_PURCHASABLE");
      if (i > 0) {
        require(_ids[i-1] < id, "EternalHeroesFactory#_buy: UNSORTED_OR_DUPLICATE_TOKEN_IDS");
      }
      uint256 current_tier = supply.div(tier_size);
      if (_expectedTiers[i] != current_tier) {
        amounts_to_mint[i] = 0;  
        continue;
      }
      uint256 current_price = floorPrice.add(current_tier.mul(priceIncrement));
      uint256 amount_left = tier_size.sub(supply.mod(tier_size));
      to_mint = amount < amount_left ? amount : amount_left;
      total_cost = total_cost.add(to_mint.mul(current_price));
      amounts_to_mint[i] = to_mint;
    }
    uint256 refundAmount = _arcAmount.sub(total_cost);
    if (refundAmount > 0) {
      arcadeumCoin.safeTransferFrom(address(this), _recipient, arcadeumCoinID, refundAmount, "");
    }
    factoryManager.batchMint(_recipient, _ids, amounts_to_mint, "");
    emit AssetsPurchased(_recipient, _ids, amounts_to_mint, total_cost);
  }
  function getPurchasableStatus(uint256[] calldata _ids) external view returns (bool[] memory) {
    uint256 nIds = _ids.length;
    bool[] memory purchasableStatus = new bool[](nIds);
    for (uint256 i = 0; i < nIds; i++) {
      purchasableStatus[i] = isPurchasable[_ids[i]];
    }
    return purchasableStatus;
  }
  function getFactoryManager() external view returns (address) {
    return address(factoryManager);
  }
  function getArcadeumCoin() external view returns (address) {
    return address(arcadeumCoin);
  }
  function getArcadeumCoinID() external view returns (uint256) {
    return arcadeumCoinID;
  }
  function getPrices(uint256[] calldata _ids) external view returns (uint256[] memory) {
    uint256[] memory current_prices = new uint256[](_ids.length);
    uint256[] memory current_supplies = factoryManager.getCurrentSupplies(_ids);
    for (uint256 i = 0;  i < _ids.length; i++) {
      uint256 current_tier = current_supplies[i].div(tierSize);
      current_prices[i] = floorPrice.add(current_tier.mul(priceIncrement));
    }
    return current_prices;
  }
  function getPriceTiers(uint256[] calldata _ids) external view returns (uint256[] memory) {
    uint256[] memory current_tiers = new uint256[](_ids.length);
    uint256[] memory current_supplies = factoryManager.getCurrentSupplies(_ids);
    for (uint256 i = 0;  i < _ids.length; i++) {
      current_tiers[i] = current_supplies[i].div(tierSize);
    }
    return current_tiers;
  }
  function getSuppliesCurrentTier(uint256[] calldata _ids) external view returns (uint256[] memory tiers, uint256[] memory supplies) {
    tiers = new uint256[](_ids.length);
    supplies = new uint256[](_ids.length);
    uint256[] memory current_supplies = factoryManager.getCurrentSupplies(_ids);
    uint256 tier_size = tierSize;
    for (uint256 i = 0;  i < _ids.length; i++) {
      tiers[i] = current_supplies[i].div(tier_size);
      supplies[i] = tier_size.sub(current_supplies[i].mod(tier_size));
    }
    return (tiers, supplies);
  }
  function getFloorPrice() external view returns (uint256) {
    return floorPrice;
  }
  function getTierSize() external view returns (uint256) {
    return tierSize;
  }
  function getPriceIncrement() external view returns (uint256) {
    return priceIncrement;
  }
  function supportsInterface(bytes4 interfaceID) external view returns (bool) {
    return  interfaceID == 0x01ffc9a7 ||  
      interfaceID == 0x4e2312e0;          
  }
}