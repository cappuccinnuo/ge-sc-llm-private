pragma solidity ^0.5.16;
contract Owned { address public owner; address public nominatedOwner; constructor(address _owner) public { require(_owner != address(0), "Owner address cannot be 0"); owner = _owner; emit OwnerChanged(address(0), _owner); } function nominateNewOwner(address _owner) external onlyOwner { nominatedOwner = _owner; emit OwnerNominated(_owner); } function acceptOwnership() external { require(msg.sender == nominatedOwner, "You must be nominated before you can accept ownership"); emit OwnerChanged(owner, nominatedOwner); owner = nominatedOwner; nominatedOwner = address(0); } modifier onlyOwner { _onlyOwner(); _; } function _onlyOwner() private view { require(msg.sender == owner, "Only the contract owner may perform this action"); } event OwnerNominated(address newOwner); event OwnerChanged(address oldOwner, address newOwner); } contract Proxy is Owned { Proxyable public target; constructor(address _owner) public Owned(_owner) {} function setTarget(Proxyable _target) external onlyOwner { target = _target; emit TargetUpdated(_target); } function _emit( bytes calldata callData, uint numTopics, bytes32 topic1, bytes32 topic2, bytes32 topic3, bytes32 topic4 ) external onlyTarget { uint size = callData.length; bytes memory _callData = callData; assembly { switch numTopics case 0 { log0(add(_callData, 32), size) } case 1 { log1(add(_callData, 32), size, topic1) } case 2 { log2(add(_callData, 32), size, topic1, topic2) } case 3 { log3(add(_callData, 32), size, topic1, topic2, topic3) } case 4 { log4(add(_callData, 32), size, topic1, topic2, topic3, topic4) } } } function() external payable { target.setMessageSender(msg.sender); assembly { let free_ptr := mload(0x40) calldatacopy(free_ptr, 0, calldatasize) let result := call(gas, sload(target_slot), callvalue, free_ptr, calldatasize, 0, 0) returndatacopy(free_ptr, 0, returndatasize) if iszero(result) { revert(free_ptr, returndatasize) } return(free_ptr, returndatasize) } } modifier onlyTarget { require(Proxyable(msg.sender) == target, "Must be proxy target"); _; } event TargetUpdated(Proxyable newTarget); } contract Proxyable is Owned { Proxy public proxy; Proxy public integrationProxy; address public messageSender; constructor(address payable _proxy) internal { require(owner != address(0), "Owner must be set"); proxy = Proxy(_proxy); emit ProxyUpdated(_proxy); } function setProxy(address payable _proxy) external onlyOwner { proxy = Proxy(_proxy); emit ProxyUpdated(_proxy); } function setIntegrationProxy(address payable _integrationProxy) external onlyOwner { integrationProxy = Proxy(_integrationProxy); } function setMessageSender(address sender) external onlyProxy { messageSender = sender; } modifier onlyProxy { _onlyProxy(); _; } function _onlyProxy() private view { require(Proxy(msg.sender) == proxy || Proxy(msg.sender) == integrationProxy, "Only the proxy can call"); } modifier optionalProxy { _optionalProxy(); _; } function _optionalProxy() private { if (Proxy(msg.sender) != proxy && Proxy(msg.sender) != integrationProxy && messageSender != msg.sender) { messageSender = msg.sender; } } modifier optionalProxy_onlyOwner { _optionalProxy_onlyOwner(); _; } function _optionalProxy_onlyOwner() private { if (Proxy(msg.sender) != proxy && Proxy(msg.sender) != integrationProxy && messageSender != msg.sender) { messageSender = msg.sender; } require(messageSender == owner, "Owner only function"); } event ProxyUpdated(address proxyAddress); } interface IAddressResolver { function getAddress(bytes32 name) external view returns (address); function getSynth(bytes32 key) external view returns (address); function requireAndGetAddress(bytes32 name, string calldata reason) external view returns (address); } interface ISynth { function currencyKey() external view returns (bytes32); function transferableSynths(address account) external view returns (uint); function transferAndSettle(address to, uint value) external returns (bool); function transferFromAndSettle( address from, address to, uint value ) external returns (bool); function burn(address account, uint amount) external; function issue(address account, uint amount) external; } interface IIssuer { function anySynthOrSNXRateIsInvalid() external view returns (bool anyRateInvalid); function availableCurrencyKeys() external view returns (bytes32[] memory); function availableSynthCount() external view returns (uint); function availableSynths(uint index) external view returns (ISynth); function canBurnSynths(address account) external view returns (bool); function collateral(address account) external view returns (uint); function collateralisationRatio(address issuer) external view returns (uint); function collateralisationRatioAndAnyRatesInvalid(address _issuer) external view returns (uint cratio, bool anyRateIsInvalid); function debtBalanceOf(address issuer, bytes32 currencyKey) external view returns (uint debtBalance); function issuanceRatio() external view returns (uint); function lastIssueEvent(address account) external view returns (uint); function maxIssuableSynths(address issuer) external view returns (uint maxIssuable); function minimumStakeTime() external view returns (uint); function remainingIssuableSynths(address issuer) external view returns ( uint maxIssuable, uint alreadyIssued, uint totalSystemDebt ); function synths(bytes32 currencyKey) external view returns (ISynth); function getSynths(bytes32[] calldata currencyKeys) external view returns (ISynth[] memory); function synthsByAddress(address synthAddress) external view returns (bytes32); function totalIssuedSynths(bytes32 currencyKey, bool excludeOtherCollateral) external view returns (uint); function transferableSynthetixAndAnyRateIsInvalid(address account, uint balance) external view returns (uint transferable, bool anyRateIsInvalid); function issueSynths(address from, uint amount) external; function issueSynthsOnBehalf( address issueFor, address from, uint amount ) external; function issueMaxSynths(address from) external; function issueMaxSynthsOnBehalf(address issueFor, address from) external; function burnSynths(address from, uint amount) external; function burnSynthsOnBehalf( address burnForAddress, address from, uint amount ) external; function burnSynthsToTarget(address from) external; function burnSynthsToTargetOnBehalf(address burnForAddress, address from) external; function burnForRedemption( address deprecatedSynthProxy, address account, uint balance ) external; function liquidateDelinquentAccount( address account, uint susdAmount, address liquidator ) external returns (uint totalRedeemed, uint amountToLiquidate); } contract AddressResolver is Owned, IAddressResolver { mapping(bytes32 => address) public repository; constructor(address _owner) public Owned(_owner) {} function importAddresses(bytes32[] calldata names, address[] calldata destinations) external onlyOwner { require(names.length == destinations.length, "Input lengths must match"); for (uint i = 0; i < names.length; i++) { bytes32 name = names[i]; address destination = destinations[i]; repository[name] = destination; emit AddressImported(name, destination); } } function rebuildCaches(MixinResolver[] calldata destinations) external { for (uint i = 0; i < destinations.length; i++) { destinations[i].rebuildCache(); } } function areAddressesImported(bytes32[] calldata names, address[] calldata destinations) external view returns (bool) { for (uint i = 0; i < names.length; i++) { if (repository[names[i]] != destinations[i]) { return false; } } return true; } function getAddress(bytes32 name) external view returns (address) { return repository[name]; } function requireAndGetAddress(bytes32 name, string calldata reason) external view returns (address) { address _foundAddress = repository[name]; require(_foundAddress != address(0), reason); return _foundAddress; } function getSynth(bytes32 key) external view returns (address) { IIssuer issuer = IIssuer(repository["Issuer"]); require(address(issuer) != address(0), "Cannot find Issuer address"); return address(issuer.synths(key)); } event AddressImported(bytes32 name, address destination); } contract MixinResolver { AddressResolver public resolver; mapping(bytes32 => address) private addressCache; constructor(address _resolver) internal { resolver = AddressResolver(_resolver); } function combineArrays(bytes32[] memory first, bytes32[] memory second) internal pure returns (bytes32[] memory combination) { combination = new bytes32[](first.length + second.length); for (uint i = 0; i < first.length; i++) { combination[i] = first[i]; } for (uint j = 0; j < second.length; j++) { combination[first.length + j] = second[j]; } } function resolverAddressesRequired() public view returns (bytes32[] memory addresses) {} function rebuildCache() public { bytes32[] memory requiredAddresses = resolverAddressesRequired(); for (uint i = 0; i < requiredAddresses.length; i++) { bytes32 name = requiredAddresses[i]; address destination = resolver.requireAndGetAddress(name, string(abi.encodePacked("Resolver missing target: ", name))); addressCache[name] = destination; emit CacheUpdated(name, destination); } } function isResolverCached() external view returns (bool) { bytes32[] memory requiredAddresses = resolverAddressesRequired(); for (uint i = 0; i < requiredAddresses.length; i++) { bytes32 name = requiredAddresses[i]; if (resolver.getAddress(name) != addressCache[name] || addressCache[name] == address(0)) { return false; } } return true; } function requireAndGetAddress(bytes32 name) internal view returns (address) { address _foundAddress = addressCache[name]; require(_foundAddress != address(0), string(abi.encodePacked("Missing address: ", name))); return _foundAddress; } event CacheUpdated(bytes32 name, address destination); } interface IFlexibleStorage { function getUIntValue(bytes32 contractName, bytes32 record) external view returns (uint); function getUIntValues(bytes32 contractName, bytes32[] calldata records) external view returns (uint[] memory); function getIntValue(bytes32 contractName, bytes32 record) external view returns (int); function getIntValues(bytes32 contractName, bytes32[] calldata records) external view returns (int[] memory); function getAddressValue(bytes32 contractName, bytes32 record) external view returns (address); function getAddressValues(bytes32 contractName, bytes32[] calldata records) external view returns (address[] memory); function getBoolValue(bytes32 contractName, bytes32 record) external view returns (bool); function getBoolValues(bytes32 contractName, bytes32[] calldata records) external view returns (bool[] memory); function getBytes32Value(bytes32 contractName, bytes32 record) external view returns (bytes32); function getBytes32Values(bytes32 contractName, bytes32[] calldata records) external view returns (bytes32[] memory); function deleteUIntValue(bytes32 contractName, bytes32 record) external; function deleteIntValue(bytes32 contractName, bytes32 record) external; function deleteAddressValue(bytes32 contractName, bytes32 record) external; function deleteBoolValue(bytes32 contractName, bytes32 record) external; function deleteBytes32Value(bytes32 contractName, bytes32 record) external; function setUIntValue( bytes32 contractName, bytes32 record, uint value ) external; function setUIntValues( bytes32 contractName, bytes32[] calldata records, uint[] calldata values ) external; function setIntValue( bytes32 contractName, bytes32 record, int value ) external; function setIntValues( bytes32 contractName, bytes32[] calldata records, int[] calldata values ) external; function setAddressValue( bytes32 contractName, bytes32 record, address value ) external; function setAddressValues( bytes32 contractName, bytes32[] calldata records, address[] calldata values ) external; function setBoolValue( bytes32 contractName, bytes32 record, bool value ) external; function setBoolValues( bytes32 contractName, bytes32[] calldata records, bool[] calldata values ) external; function setBytes32Value( bytes32 contractName, bytes32 record, bytes32 value ) external; function setBytes32Values( bytes32 contractName, bytes32[] calldata records, bytes32[] calldata values ) external; } contract MixinFuturesMarketSettings is MixinResolver { bytes32 internal constant SETTING_CONTRACT_NAME = "FuturesMarketSettings"; bytes32 internal constant PARAMETER_TAKER_FEE = "takerFee"; bytes32 internal constant PARAMETER_MAKER_FEE = "makerFee"; bytes32 internal constant PARAMETER_CLOSURE_FEE = "closureFee"; bytes32 internal constant PARAMETER_MAX_LEVERAGE = "maxLeverage"; bytes32 internal constant PARAMETER_MAX_MARKET_VALUE = "maxMarketValueUSD"; bytes32 internal constant PARAMETER_MAX_FUNDING_RATE = "maxFundingRate"; bytes32 internal constant PARAMETER_MIN_SKEW_SCALE = "skewScaleUSD"; bytes32 internal constant PARAMETER_MAX_FUNDING_RATE_DELTA = "maxFundingRateDelta"; bytes32 internal constant SETTING_MIN_LIQUIDATION_FEE = "futuresMinLiquidationFee"; bytes32 internal constant SETTING_LIQUIDATION_FEE_RATIO = "futuresLiquidationFeeRatio"; bytes32 internal constant SETTING_LIQUIDATION_BUFFER_RATIO = "futuresLiquidationBufferRatio"; bytes32 internal constant SETTING_MIN_INITIAL_MARGIN = "futuresMinInitialMargin"; bytes32 internal constant CONTRACT_FLEXIBLESTORAGE = "FlexibleStorage"; constructor(address _resolver) internal MixinResolver(_resolver) {} function resolverAddressesRequired() public view returns (bytes32[] memory addresses) { addresses = new bytes32[](1); addresses[0] = CONTRACT_FLEXIBLESTORAGE; } function _flexibleStorage() internal view returns (IFlexibleStorage) { return IFlexibleStorage(requireAndGetAddress(CONTRACT_FLEXIBLESTORAGE)); } function _parameter(bytes32 _baseAsset, bytes32 key) internal view returns (uint value) { return _flexibleStorage().getUIntValue(SETTING_CONTRACT_NAME, keccak256(abi.encodePacked(_baseAsset, key))); } function _takerFee(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_TAKER_FEE); } function _makerFee(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MAKER_FEE); } function _closureFee(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_CLOSURE_FEE); } function _maxLeverage(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MAX_LEVERAGE); } function _maxMarketValueUSD(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MAX_MARKET_VALUE); } function _skewScaleUSD(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MIN_SKEW_SCALE); } function _maxFundingRate(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MAX_FUNDING_RATE); } function _maxFundingRateDelta(bytes32 _baseAsset) internal view returns (uint) { return _parameter(_baseAsset, PARAMETER_MAX_FUNDING_RATE_DELTA); } function _parameters(bytes32 _baseAsset) internal view returns ( uint takerFee, uint makerFee, uint closureFee, uint maxLeverage, uint maxMarketValueUSD, uint maxFundingRate, uint skewScaleUSD, uint maxFundingRateDelta ) { takerFee = _takerFee(_baseAsset); makerFee = _makerFee(_baseAsset); closureFee = _closureFee(_baseAsset); maxLeverage = _maxLeverage(_baseAsset); maxMarketValueUSD = _maxMarketValueUSD(_baseAsset); maxFundingRate = _maxFundingRate(_baseAsset); skewScaleUSD = _skewScaleUSD(_baseAsset); maxFundingRateDelta = _maxFundingRateDelta(_baseAsset); } function _minLiquidationFee() internal view returns (uint) { return _flexibleStorage().getUIntValue(SETTING_CONTRACT_NAME, SETTING_MIN_LIQUIDATION_FEE); } function _liquidationFeeRatio() internal view returns (uint) { return _flexibleStorage().getUIntValue(SETTING_CONTRACT_NAME, SETTING_LIQUIDATION_FEE_RATIO); } function _liquidationBufferRatio() internal view returns (uint) { return _flexibleStorage().getUIntValue(SETTING_CONTRACT_NAME, SETTING_LIQUIDATION_BUFFER_RATIO); } function _minInitialMargin() internal view returns (uint) { return _flexibleStorage().getUIntValue(SETTING_CONTRACT_NAME, SETTING_MIN_INITIAL_MARGIN); } } interface IFuturesMarket { enum Status { Ok, InvalidPrice, PriceOutOfBounds, CanLiquidate, CannotLiquidate, MaxMarketSizeExceeded, MaxLeverageExceeded, InsufficientMargin, NotPermitted, NilOrder, NoPositionOpen } struct Position { uint id; uint margin; int size; uint lastPrice; uint fundingIndex; } function baseAsset() external view returns (bytes32 key); function marketSize() external view returns (uint size); function marketSkew() external view returns (int skew); function fundingLastRecomputed() external view returns (uint timestamp); function fundingSequence(uint index) external view returns (int netFunding); function positions(address account) external view returns ( uint id, uint margin, int size, uint lastPrice, uint fundingIndex ); function assetPrice() external view returns (uint price, bool invalid); function marketSizes() external view returns (uint long, uint short); function maxOrderSizes() external view returns ( uint long, uint short, bool invalid ); function marketDebt() external view returns (uint debt, bool isInvalid); function parameters() external view returns ( uint takerFee, uint makerFee, uint closureFee, uint maxLeverage, uint maxMarketValueUSD, uint maxFundingRate, uint skewScaleUSD, uint maxFundingRateDelta ); function currentFundingRate() external view returns (int fundingRate); function unrecordedFunding() external view returns (int funding, bool invalid); function netFundingPerUnit(uint startIndex, uint endIndex) external view returns (int funding, bool invalid); function fundingSequenceLength() external view returns (uint length); function notionalValue(address account) external view returns (int value, bool invalid); function profitLoss(address account) external view returns (int pnl, bool invalid); function accruedFunding(address account) external view returns (int funding, bool invalid); function remainingMargin(address account) external view returns (uint marginRemaining, bool invalid); function accessibleMargin(address account) external view returns (uint marginAccessible, bool invalid); function liquidationPrice(address account, bool includeFunding) external view returns (uint price, bool invalid); function liquidationMargin(address account) external view returns (uint lMargin); function liquidationFee(address account) external view returns (uint); function canLiquidate(address account) external view returns (bool); function currentLeverage(address account) external view returns (int leverage, bool invalid); function orderFee(address account, int sizeDelta) external view returns (uint fee, bool invalid); function postTradeDetails(int sizeDelta, address sender) external view returns ( uint margin, int size, uint price, uint liqPrice, uint fee, Status status ); function recomputeFunding() external returns (uint lastIndex); function transferMargin(int marginDelta) external; function withdrawAllMargin() external; function modifyPosition(int sizeDelta) external; function modifyPositionWithPriceBounds( int sizeDelta, uint minPrice, uint maxPrice ) external; function closePosition() external; function closePositionWithPriceBounds(uint minPrice, uint maxPrice) external; function liquidatePosition(address account) external; } library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "SafeMath: modulo by zero"); return a % b; } } library SignedSafeMath { int256 private constant _INT256_MIN = -2**255; function mul(int256 a, int256 b) internal pure returns (int256) { if (a == 0) { return 0; } require(!(a == -1 && b == _INT256_MIN), "SignedSafeMath: multiplication overflow"); int256 c = a * b; require(c / a == b, "SignedSafeMath: multiplication overflow"); return c; } function div(int256 a, int256 b) internal pure returns (int256) { require(b != 0, "SignedSafeMath: division by zero"); require(!(b == -1 && a == _INT256_MIN), "SignedSafeMath: division overflow"); int256 c = a / b; return c; } function sub(int256 a, int256 b) internal pure returns (int256) { int256 c = a - b; require((b >= 0 && c <= a) || (b < 0 && c > a), "SignedSafeMath: subtraction overflow"); return c; } function add(int256 a, int256 b) internal pure returns (int256) { int256 c = a + b; require((b >= 0 && c >= a) || (b < 0 && c < a), "SignedSafeMath: addition overflow"); return c; } } library SignedSafeDecimalMath { using SignedSafeMath for int; uint8 public constant decimals = 18; uint8 public constant highPrecisionDecimals = 27; int public constant UNIT = int(10**uint(decimals)); int public constant PRECISE_UNIT = int(10**uint(highPrecisionDecimals)); int private constant UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR = int(10**uint(highPrecisionDecimals - decimals)); function unit() external pure returns (int) { return UNIT; } function preciseUnit() external pure returns (int) { return PRECISE_UNIT; } function _roundDividingByTen(int valueTimesTen) private pure returns (int) { int increment; if (valueTimesTen % 10 >= 5) { increment = 10; } else if (valueTimesTen % 10 <= -5) { increment = -10; } return (valueTimesTen + increment) / 10; } function multiplyDecimal(int x, int y) internal pure returns (int) { return x.mul(y) / UNIT; } function _multiplyDecimalRound( int x, int y, int precisionUnit ) private pure returns (int) { int quotientTimesTen = x.mul(y) / (precisionUnit / 10); return _roundDividingByTen(quotientTimesTen); } function multiplyDecimalRoundPrecise(int x, int y) internal pure returns (int) { return _multiplyDecimalRound(x, y, PRECISE_UNIT); } function multiplyDecimalRound(int x, int y) internal pure returns (int) { return _multiplyDecimalRound(x, y, UNIT); } function divideDecimal(int x, int y) internal pure returns (int) { return x.mul(UNIT).div(y); } function _divideDecimalRound( int x, int y, int precisionUnit ) private pure returns (int) { int resultTimesTen = x.mul(precisionUnit * 10).div(y); return _roundDividingByTen(resultTimesTen); } function divideDecimalRound(int x, int y) internal pure returns (int) { return _divideDecimalRound(x, y, UNIT); } function divideDecimalRoundPrecise(int x, int y) internal pure returns (int) { return _divideDecimalRound(x, y, PRECISE_UNIT); } function decimalToPreciseDecimal(int i) internal pure returns (int) { return i.mul(UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR); } function preciseDecimalToDecimal(int i) internal pure returns (int) { int quotientTimesTen = i / (UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR / 10); return _roundDividingByTen(quotientTimesTen); } } library SafeDecimalMath { using SafeMath for uint; uint8 public constant decimals = 18; uint8 public constant highPrecisionDecimals = 27; uint public constant UNIT = 10**uint(decimals); uint public constant PRECISE_UNIT = 10**uint(highPrecisionDecimals); uint private constant UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR = 10**uint(highPrecisionDecimals - decimals); function unit() external pure returns (uint) { return UNIT; } function preciseUnit() external pure returns (uint) { return PRECISE_UNIT; } function multiplyDecimal(uint x, uint y) internal pure returns (uint) { return x.mul(y) / UNIT; } function _multiplyDecimalRound( uint x, uint y, uint precisionUnit ) private pure returns (uint) { uint quotientTimesTen = x.mul(y) / (precisionUnit / 10); if (quotientTimesTen % 10 >= 5) { quotientTimesTen += 10; } return quotientTimesTen / 10; } function multiplyDecimalRoundPrecise(uint x, uint y) internal pure returns (uint) { return _multiplyDecimalRound(x, y, PRECISE_UNIT); } function multiplyDecimalRound(uint x, uint y) internal pure returns (uint) { return _multiplyDecimalRound(x, y, UNIT); } function divideDecimal(uint x, uint y) internal pure returns (uint) { return x.mul(UNIT).div(y); } function _divideDecimalRound( uint x, uint y, uint precisionUnit ) private pure returns (uint) { uint resultTimesTen = x.mul(precisionUnit * 10).div(y); if (resultTimesTen % 10 >= 5) { resultTimesTen += 10; } return resultTimesTen / 10; } function divideDecimalRound(uint x, uint y) internal pure returns (uint) { return _divideDecimalRound(x, y, UNIT); } function divideDecimalRoundPrecise(uint x, uint y) internal pure returns (uint) { return _divideDecimalRound(x, y, PRECISE_UNIT); } function decimalToPreciseDecimal(uint i) internal pure returns (uint) { return i.mul(UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR); } function preciseDecimalToDecimal(uint i) internal pure returns (uint) { uint quotientTimesTen = i / (UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR / 10); if (quotientTimesTen % 10 >= 5) { quotientTimesTen += 10; } return quotientTimesTen / 10; } function floorsub(uint a, uint b) internal pure returns (uint) { return b >= a ? 0 : a - b; } } interface IExchangeRatesCircuitBreaker { function rateWithInvalid(bytes32 currencyKey) external view returns (uint, bool); function priceDeviationThresholdFactor() external view returns (uint); function isDeviationAboveThreshold(uint base, uint comparison) external view returns (bool); function lastExchangeRate(bytes32 currencyKey) external view returns (uint); function setLastExchangeRateForSynth(bytes32 currencyKey, uint rate) external; function resetLastExchangeRate(bytes32[] calldata currencyKeys) external; function rateWithBreakCircuit(bytes32 currencyKey) external returns (uint lastValidRate, bool circuitBroken); } interface ISystemStatus { struct Status { bool canSuspend; bool canResume; } struct Suspension { bool suspended; uint248 reason; } function accessControl(bytes32 section, address account) external view returns (bool canSuspend, bool canResume); function requireSystemActive() external view; function systemSuspended() external view returns (bool); function requireIssuanceActive() external view; function requireExchangeActive() external view; function requireExchangeBetweenSynthsAllowed(bytes32 sourceCurrencyKey, bytes32 destinationCurrencyKey) external view; function requireSynthActive(bytes32 currencyKey) external view; function synthSuspended(bytes32 currencyKey) external view returns (bool); function requireSynthsActive(bytes32 sourceCurrencyKey, bytes32 destinationCurrencyKey) external view; function systemSuspension() external view returns (bool suspended, uint248 reason); function issuanceSuspension() external view returns (bool suspended, uint248 reason); function exchangeSuspension() external view returns (bool suspended, uint248 reason); function synthExchangeSuspension(bytes32 currencyKey) external view returns (bool suspended, uint248 reason); function synthSuspension(bytes32 currencyKey) external view returns (bool suspended, uint248 reason); function getSynthExchangeSuspensions(bytes32[] calldata synths) external view returns (bool[] memory exchangeSuspensions, uint256[] memory reasons); function getSynthSuspensions(bytes32[] calldata synths) external view returns (bool[] memory suspensions, uint256[] memory reasons); function suspendSynth(bytes32 currencyKey, uint256 reason) external; function updateAccessControl( bytes32 section, address account, bool canSuspend, bool canResume ) external; } interface IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint); function balanceOf(address owner) external view returns (uint); function allowance(address owner, address spender) external view returns (uint); function transfer(address to, uint value) external returns (bool); function approve(address spender, uint value) external returns (bool); function transferFrom( address from, address to, uint value ) external returns (bool); event Transfer(address indexed from, address indexed to, uint value); event Approval(address indexed owner, address indexed spender, uint value); }










interface IFuturesMarketManagerInternal {
    function issueSUSD(address account, uint amount) external;
    function burnSUSD(address account, uint amount) external returns (uint postReclamationAmount);
    function payFee(uint amount) external;
}
contract FuturesMarket is Owned, Proxyable, MixinFuturesMarketSettings, IFuturesMarket {
    using SafeMath for uint;
    using SignedSafeMath for int;
    using SignedSafeDecimalMath for int;
    using SafeDecimalMath for uint;
    int private constant _UNIT = int(10**uint(18));
    bytes32 public baseAsset;
    uint public marketSize;
    int public marketSkew;
    uint public fundingLastRecomputed;
    int[] public fundingSequence;
    mapping(address => Position) public positions;
    int internal _entryDebtCorrection;
    uint internal _nextPositionId = 1;
    mapping(uint8 => string) internal _errorMessages;
    bytes32 internal constant CONTRACT_CIRCUIT_BREAKER = "ExchangeRatesCircuitBreaker";
    bytes32 internal constant CONTRACT_FUTURESMARKETMANAGER = "FuturesMarketManager";
    bytes32 internal constant CONTRACT_FUTURESMARKETSETTINGS = "FuturesMarketSettings";
    bytes32 internal constant CONTRACT_SYSTEMSTATUS = "SystemStatus";
    constructor(
        address payable _proxy,
        address _owner,
        address _resolver,
        bytes32 _baseAsset
    ) public Owned(_owner) Proxyable(_proxy) MixinFuturesMarketSettings(_resolver) {
        baseAsset = _baseAsset;
        fundingSequence.push(0);
        _errorMessages[uint8(Status.InvalidPrice)] = "Invalid price";
        _errorMessages[uint8(Status.PriceOutOfBounds)] = "Price out of acceptable range";
        _errorMessages[uint8(Status.CanLiquidate)] = "Position can be liquidated";
        _errorMessages[uint8(Status.CannotLiquidate)] = "Position cannot be liquidated";
        _errorMessages[uint8(Status.MaxMarketSizeExceeded)] = "Max market size exceeded";
        _errorMessages[uint8(Status.MaxLeverageExceeded)] = "Max leverage exceeded";
        _errorMessages[uint8(Status.InsufficientMargin)] = "Insufficient margin";
        _errorMessages[uint8(Status.NotPermitted)] = "Not permitted by this address";
        _errorMessages[uint8(Status.NilOrder)] = "Cannot submit empty order";
        _errorMessages[uint8(Status.NoPositionOpen)] = "No position open";
    }
    function resolverAddressesRequired() public view returns (bytes32[] memory addresses) {
        bytes32[] memory existingAddresses = MixinFuturesMarketSettings.resolverAddressesRequired();
        bytes32[] memory newAddresses = new bytes32[](4);
        newAddresses[0] = CONTRACT_CIRCUIT_BREAKER;
        newAddresses[1] = CONTRACT_FUTURESMARKETMANAGER;
        newAddresses[2] = CONTRACT_FUTURESMARKETSETTINGS;
        newAddresses[3] = CONTRACT_SYSTEMSTATUS;
        addresses = combineArrays(existingAddresses, newAddresses);
    }
    function _exchangeRatesCircuitBreaker() internal view returns (IExchangeRatesCircuitBreaker) {
        return IExchangeRatesCircuitBreaker(requireAndGetAddress(CONTRACT_CIRCUIT_BREAKER));
    }
    function _systemStatus() internal view returns (ISystemStatus) {
        return ISystemStatus(requireAndGetAddress(CONTRACT_SYSTEMSTATUS));
    }
    function systemStatus() internal view returns (ISystemStatus) {
        return ISystemStatus(requireAndGetAddress(CONTRACT_SYSTEMSTATUS));
    }
    function _manager() internal view returns (IFuturesMarketManagerInternal) {
        return IFuturesMarketManagerInternal(requireAndGetAddress(CONTRACT_FUTURESMARKETMANAGER));
    }
    function _settings() internal view returns (address) {
        return requireAndGetAddress(CONTRACT_FUTURESMARKETSETTINGS);
    }
    function _assetPrice() internal view returns (uint price, bool invalid) {
        (price, invalid) = _exchangeRatesCircuitBreaker().rateWithInvalid(baseAsset);
        invalid = invalid || price == 0 || _systemStatus().synthSuspended(baseAsset);
        return (price, invalid);
    }
    function assetPrice() external view returns (uint price, bool invalid) {
        return _assetPrice();
    }
    function _marketSizes() internal view returns (uint long, uint short) {
        int size = int(marketSize);
        int skew = marketSkew;
        return (_abs(size.add(skew).div(2)), _abs(size.sub(skew).div(2)));
    }
    function marketSizes() external view returns (uint long, uint short) {
        return _marketSizes();
    }
    function _maxOrderSizes(uint price) internal view returns (uint, uint) {
        (uint long, uint short) = _marketSizes();
        int sizeLimit = int(_maxMarketValueUSD(baseAsset)).divideDecimalRound(int(price));
        return (uint(sizeLimit.sub(_min(int(long), sizeLimit))), uint(sizeLimit.sub(_min(int(short), sizeLimit))));
    }
    function maxOrderSizes()
        external
        view
        returns (
            uint long,
            uint short,
            bool invalid
        )
    {
        (uint price, bool isInvalid) = _assetPrice();
        (uint longSize, uint shortSize) = _maxOrderSizes(price);
        return (longSize, shortSize, isInvalid);
    }
    function _marketDebt(uint price) internal view returns (uint) {
        int totalDebt =
            marketSkew.multiplyDecimalRound(int(price).add(_nextFundingEntry(fundingSequence.length, price))).add(
                _entryDebtCorrection
            );
        return uint(_max(totalDebt, 0));
    }
    function marketDebt() external view returns (uint debt, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_marketDebt(price), isInvalid);
    }
    function _proportionalSkew(uint price) internal view returns (int) {
        require(price > 0, "price can't be zero");
        uint skewScaleBaseAsset = _skewScaleUSD(baseAsset).divideDecimalRound(price);
        if (skewScaleBaseAsset == 0) {
            return 0;
        }
        return marketSkew.divideDecimalRound(int(skewScaleBaseAsset));
    }
    function parameters()
        external
        view
        returns (
            uint takerFee,
            uint makerFee,
            uint closureFee,
            uint maxLeverage,
            uint maxMarketValueUSD,
            uint maxFundingRate,
            uint skewScaleUSD,
            uint maxFundingRateDelta
        )
    {
        return _parameters(baseAsset);
    }
    function _currentFundingRate(uint price) internal view returns (int) {
        int maxFundingRate = int(_maxFundingRate(baseAsset));
        return _min(_max(-_UNIT, -_proportionalSkew(price)), _UNIT).multiplyDecimalRound(maxFundingRate);
    }
    function currentFundingRate() external view returns (int) {
        (uint price, ) = _assetPrice();
        return _currentFundingRate(price);
    }
    function _currentFundingRatePerSecond(uint price) internal view returns (int) {
        return _currentFundingRate(price) / 1 days;
    }
    function _unrecordedFunding(uint price) internal view returns (int funding) {
        int elapsed = int(block.timestamp.sub(fundingLastRecomputed));
        return _currentFundingRatePerSecond(price).multiplyDecimalRound(int(price)).mul(elapsed);
    }
    function unrecordedFunding() external view returns (int funding, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_unrecordedFunding(price), isInvalid);
    }
    function _nextFundingEntry(uint sequenceLength, uint price) internal view returns (int funding) {
        return fundingSequence[sequenceLength.sub(1)].add(_unrecordedFunding(price));
    }
    function _netFundingPerUnit(
        uint startIndex,
        uint endIndex,
        uint sequenceLength,
        uint price
    ) internal view returns (int) {
        int result;
        if (endIndex <= startIndex) {
            return 0;
        }
        if (endIndex == sequenceLength) {
            result = _nextFundingEntry(sequenceLength, price);
        } else {
            result = fundingSequence[endIndex];
        }
        return result.sub(fundingSequence[startIndex]);
    }
    function netFundingPerUnit(uint startIndex, uint endIndex) external view returns (int funding, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_netFundingPerUnit(startIndex, endIndex, fundingSequence.length, price), isInvalid);
    }
    function fundingSequenceLength() external view returns (uint) {
        return fundingSequence.length;
    }
    function _orderSizeTooLarge(
        uint maxSize,
        int oldSize,
        int newSize
    ) internal view returns (bool) {
        if (_sameSide(oldSize, newSize) && _abs(newSize) <= _abs(oldSize)) {
            return false;
        }
        int newSkew = marketSkew.sub(oldSize).add(newSize);
        int newMarketSize = int(marketSize).sub(_signedAbs(oldSize)).add(_signedAbs(newSize));
        int newSideSize;
        if (0 < newSize) {
            newSideSize = newMarketSize.add(newSkew);
        } else {
            newSideSize = newMarketSize.sub(newSkew);
        }
        if (maxSize < _abs(newSideSize.div(2))) {
            return true;
        }
        return false;
    }
    function _notionalValue(Position memory position, uint price) internal pure returns (int value) {
        return position.size.multiplyDecimalRound(int(price));
    }
    function notionalValue(address account) external view returns (int value, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_notionalValue(positions[account], price), isInvalid);
    }
    function _profitLoss(Position memory position, uint price) internal pure returns (int pnl) {
        int priceShift = int(price).sub(int(position.lastPrice));
        return position.size.multiplyDecimalRound(priceShift);
    }
    function profitLoss(address account) external view returns (int pnl, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_profitLoss(positions[account], price), isInvalid);
    }
    function _accruedFunding(
        Position memory position,
        uint endFundingIndex,
        uint price
    ) internal view returns (int funding) {
        uint lastModifiedIndex = position.fundingIndex;
        if (lastModifiedIndex == 0) {
            return 0;  
        }
        int net = _netFundingPerUnit(lastModifiedIndex, endFundingIndex, fundingSequence.length, price);
        return position.size.multiplyDecimalRound(net);
    }
    function accruedFunding(address account) external view returns (int funding, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_accruedFunding(positions[account], fundingSequence.length, price), isInvalid);
    }
    function _marginPlusProfitFunding(
        Position memory position,
        uint endFundingIndex,
        uint price
    ) internal view returns (int) {
        return int(position.margin).add(_profitLoss(position, price)).add(_accruedFunding(position, endFundingIndex, price));
    }
    function _realisedMargin(
        Position memory position,
        uint currentFundingIndex,
        uint price,
        int marginDelta
    ) internal view returns (uint margin, Status statusCode) {
        int newMargin = _marginPlusProfitFunding(position, currentFundingIndex, price).add(marginDelta);
        if (newMargin < 0) {
            return (0, Status.InsufficientMargin);
        }
        uint uMargin = uint(newMargin);
        int positionSize = position.size;
        uint lMargin = _liquidationMargin(positionSize, price);
        if (positionSize != 0 && uMargin <= lMargin) {
            return (uMargin, Status.CanLiquidate);
        }
        return (uMargin, Status.Ok);
    }
    function _remainingMargin(
        Position memory position,
        uint endFundingIndex,
        uint price
    ) internal view returns (uint) {
        int remaining = _marginPlusProfitFunding(position, endFundingIndex, price);
        return uint(_max(0, remaining));
    }
    function remainingMargin(address account) external view returns (uint marginRemaining, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_remainingMargin(positions[account], fundingSequence.length, price), isInvalid);
    }
    function _accessibleMargin(
        Position storage position,
        uint fundingIndex,
        uint price
    ) internal view returns (uint) {
        uint milli = uint(_UNIT / 1000);
        int maxLeverage = int(_maxLeverage(baseAsset).sub(milli));
        uint inaccessible = _abs(_notionalValue(position, price).divideDecimalRound(maxLeverage));
        if (0 < inaccessible) {
            uint minInitialMargin = _minInitialMargin();
            if (inaccessible < minInitialMargin) {
                inaccessible = minInitialMargin;
            }
            inaccessible = inaccessible.add(milli);
        }
        uint remaining = _remainingMargin(position, fundingIndex, price);
        if (remaining <= inaccessible) {
            return 0;
        }
        return remaining.sub(inaccessible);
    }
    function accessibleMargin(address account) external view returns (uint marginAccessible, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        return (_accessibleMargin(positions[account], fundingSequence.length, price), isInvalid);
    }
    function _liquidationPrice(
        Position memory position,
        bool includeFunding,
        uint currentPrice
    ) internal view returns (uint) {
        int positionSize = position.size;
        if (positionSize == 0) {
            return 0;
        }
        int fundingPerUnit = 0;
        if (includeFunding) {
            fundingPerUnit = _netFundingPerUnit(
                position.fundingIndex,
                fundingSequence.length,
                fundingSequence.length,
                currentPrice
            );
        }
        uint liqMargin = _liquidationMargin(position.size, currentPrice);
        int result =
            int(position.lastPrice).add(int(liqMargin).sub(int(position.margin)).divideDecimalRound(positionSize)).sub(
                fundingPerUnit
            );
        return uint(_max(0, result));
    }
    function _liquidationFee(int positionSize, uint price) internal view returns (uint lFee) {
        uint proportionalFee = _abs(positionSize).multiplyDecimalRound(price).multiplyDecimalRound(_liquidationFeeRatio());
        uint minFee = _minLiquidationFee();
        return proportionalFee > minFee ? proportionalFee : minFee;  
    }
    function _liquidationBuffer(int positionSize, uint price) internal view returns (uint lBuffer) {
        return _abs(positionSize).multiplyDecimalRound(price).multiplyDecimalRound(_liquidationBufferRatio());
    }
    function _liquidationMargin(int positionSize, uint price) internal view returns (uint lMargin) {
        return _liquidationBuffer(positionSize, price).add(_liquidationFee(positionSize, price));
    }
    function liquidationMargin(address account) external view returns (uint lMargin) {
        require(positions[account].size != 0, "0 size position");
        (uint price, ) = _assetPrice();
        return _liquidationMargin(positions[account].size, price);
    }
    function liquidationPrice(address account, bool includeFunding) external view returns (uint price, bool invalid) {
        (uint aPrice, bool isInvalid) = _assetPrice();
        uint liqPrice = _liquidationPrice(positions[account], includeFunding, aPrice);
        return (liqPrice, isInvalid);
    }
    function liquidationFee(address account) external view returns (uint) {
        (uint price, bool invalid) = _assetPrice();
        if (!invalid && _canLiquidate(positions[account], fundingSequence.length, price)) {
            return _liquidationFee(positions[account].size, price);
        } else {
            return 0;
        }
    }
    function _canLiquidate(
        Position memory position,
        uint fundingIndex,
        uint price
    ) internal view returns (bool) {
        if (position.size == 0) {
            return false;
        }
        return _remainingMargin(position, fundingIndex, price) <= _liquidationMargin(position.size, price);
    }
    function canLiquidate(address account) external view returns (bool) {
        (uint price, bool invalid) = _assetPrice();
        return !invalid && _canLiquidate(positions[account], fundingSequence.length, price);
    }
    function _currentLeverage(
        Position memory position,
        uint price,
        uint remainingMargin_
    ) internal pure returns (int leverage) {
        if (remainingMargin_ == 0) {
            return 0;
        }
        return _notionalValue(position, price).divideDecimalRound(int(remainingMargin_));
    }
    function currentLeverage(address account) external view returns (int leverage, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        Position storage position = positions[account];
        uint remainingMargin_ = _remainingMargin(position, fundingSequence.length, price);
        return (_currentLeverage(position, price, remainingMargin_), isInvalid);
    }
    function _orderFee(
        int newSize,
        int existingSize,
        uint price
    ) internal view returns (uint) {
        int existingNotional = existingSize.multiplyDecimalRound(int(price));
        if (newSize == 0) {
            return _abs(existingNotional.multiplyDecimalRound(int(_closureFee(baseAsset))));
        }
        int newNotional = newSize.multiplyDecimalRound(int(price));
        int notionalDiff = newNotional;
        if (_sameSide(newNotional, existingNotional)) {
            if (_abs(newNotional) <= _abs(existingNotional)) {
                return _abs(existingNotional.sub(newNotional).multiplyDecimalRound(int(_closureFee(baseAsset))));
            }
            notionalDiff = notionalDiff.sub(existingNotional);
        }
        int skew = marketSkew;
        if (_sameSide(newNotional, skew)) {
            return _abs(notionalDiff.multiplyDecimalRound(int(_takerFee(baseAsset))));
        }
        int makerFee = int(_makerFee(baseAsset));
        int fee = notionalDiff.multiplyDecimalRound(makerFee);
        int postSkewNotional = skew.multiplyDecimalRound(int(price)).sub(existingNotional).add(newNotional);
        if (_sameSide(newNotional, postSkewNotional)) {
            fee = fee.add(postSkewNotional.multiplyDecimalRound(int(_takerFee(baseAsset)).sub(makerFee)));
        }
        return _abs(fee);
    }
    function orderFee(address account, int sizeDelta) external view returns (uint fee, bool invalid) {
        (uint price, bool isInvalid) = _assetPrice();
        int positionSize = positions[account].size;
        return (_orderFee(positionSize.add(sizeDelta), positionSize, price), isInvalid);
    }
    function _postTradeDetails(
        Position memory oldPos,
        int sizeDelta,
        uint price,
        uint fundingIndex
    )
        internal
        view
        returns (
            Position memory newPosition,
            uint _fee,
            Status tradeStatus
        )
    {
        if (sizeDelta == 0) {
            return (oldPos, 0, Status.NilOrder);
        }
        if (_canLiquidate(oldPos, fundingIndex, price)) {
            return (oldPos, 0, Status.CanLiquidate);
        }
        int newSize = oldPos.size.add(sizeDelta);
        uint fee = _orderFee(newSize, oldPos.size, price);
        (uint newMargin, Status status) = _realisedMargin(oldPos, fundingIndex, price, -int(fee));
        if (_isError(status)) {
            return (oldPos, 0, status);
        }
        Position memory newPos = Position(oldPos.id, newMargin, newSize, price, fundingIndex);
        bool positionDecreasing = _sameSide(oldPos.size, newPos.size) && _abs(newPos.size) < _abs(oldPos.size);
        if (!positionDecreasing) {
            if (newPos.margin.add(fee) < _minInitialMargin()) {
                return (oldPos, 0, Status.InsufficientMargin);
            }
        }
        int leverage = newSize.multiplyDecimalRound(int(price)).divideDecimalRound(int(newMargin.add(fee)));
        if (_maxLeverage(baseAsset).add(uint(_UNIT) / 100) < _abs(leverage)) {
            return (oldPos, 0, Status.MaxLeverageExceeded);
        }
        if (
            _orderSizeTooLarge(
                uint(int(_maxMarketValueUSD(baseAsset).add(100 * uint(_UNIT))).divideDecimalRound(int(price))),
                oldPos.size,
                newPos.size
            )
        ) {
            return (oldPos, 0, Status.MaxMarketSizeExceeded);
        }
        return (newPos, fee, Status.Ok);
    }
    function postTradeDetails(int sizeDelta, address sender)
        external
        view
        returns (
            uint margin,
            int size,
            uint price,
            uint liqPrice,
            uint fee,
            Status status
        )
    {
        bool invalid;
        (price, invalid) = _assetPrice();
        if (invalid) {
            return (0, 0, 0, 0, 0, Status.InvalidPrice);
        }
        (Position memory newPosition, uint fee_, Status status_) =
            _postTradeDetails(positions[sender], sizeDelta, price, fundingSequence.length);
        liqPrice = _liquidationPrice(newPosition, true, newPosition.lastPrice);
        return (newPosition.margin, newPosition.size, newPosition.lastPrice, liqPrice, fee_, status_);
    }
    function _signedAbs(int x) internal pure returns (int) {
        return x < 0 ? -x : x;
    }
    function _abs(int x) internal pure returns (uint) {
        return uint(_signedAbs(x));
    }
    function _max(int x, int y) internal pure returns (int) {
        return x < y ? y : x;
    }
    function _min(int x, int y) internal pure returns (int) {
        return x < y ? x : y;
    }
    function _sameSide(int a, int b) internal pure returns (bool) {
        return 0 <= a * b;
    }
    function _isError(Status status) internal pure returns (bool) {
        return status != Status.Ok;
    }
    function _revertIfError(bool isError, Status status) internal view {
        if (isError) {
            revert(_errorMessages[uint8(status)]);
        }
    }
    function _revertIfError(Status status) internal view {
        if (_isError(status)) {
            revert(_errorMessages[uint8(status)]);
        }
    }
    function _assetPriceRequireChecks() internal returns (uint) {
        _systemStatus().requireSynthActive(baseAsset);
        (uint price, bool circuitBroken) = _exchangeRatesCircuitBreaker().rateWithBreakCircuit(baseAsset);
        _revertIfError(circuitBroken, Status.InvalidPrice);
        return price;
    }
    function _recomputeFunding(uint price) internal returns (uint lastIndex) {
        uint sequenceLength = fundingSequence.length;
        int funding = _nextFundingEntry(sequenceLength, price);
        fundingSequence.push(funding);
        fundingLastRecomputed = block.timestamp;
        emitFundingRecomputed(funding);
        return sequenceLength;
    }
    function recomputeFunding() external returns (uint lastIndex) {
        _revertIfError(msg.sender != _settings(), Status.NotPermitted);
        return _recomputeFunding(_assetPriceRequireChecks());
    }
    function _positionDebtCorrection(Position memory position) internal view returns (int) {
        return
            int(position.margin).sub(
                position.size.multiplyDecimalRound(int(position.lastPrice).add(fundingSequence[position.fundingIndex]))
            );
    }
    function _applyDebtCorrection(Position memory newPosition, Position memory oldPosition) internal {
        int newCorrection = _positionDebtCorrection(newPosition);
        int oldCorrection = _positionDebtCorrection(oldPosition);
        _entryDebtCorrection = _entryDebtCorrection.add(newCorrection).sub(oldCorrection);
    }
    function _transferMargin(
        int marginDelta,
        uint price,
        uint fundingIndex,
        address sender
    ) internal {
        uint absDelta = _abs(marginDelta);
        if (0 < marginDelta) {
            uint postReclamationAmount = _manager().burnSUSD(sender, absDelta);
            if (postReclamationAmount != absDelta) {
                marginDelta = int(postReclamationAmount);
            }
        } else if (marginDelta < 0) {
            _manager().issueSUSD(sender, absDelta);
        } else {
            return;
        }
        Position storage position = positions[sender];
        Position memory oldPosition = position;
        (uint margin, Status status) = _realisedMargin(oldPosition, fundingIndex, price, marginDelta);
        _revertIfError(status);
        int positionSize = position.size;
        _applyDebtCorrection(
            Position(0, margin, positionSize, price, fundingIndex),
            Position(0, position.margin, positionSize, position.lastPrice, position.fundingIndex)
        );
        position.margin = margin;
        if (positionSize != 0) {
            position.lastPrice = price;
            position.fundingIndex = fundingIndex;
            if (marginDelta < 0) {
                _revertIfError(
                    margin < _minInitialMargin() ||
                        _maxLeverage(baseAsset) < _abs(_currentLeverage(position, price, margin)),
                    Status.InsufficientMargin
                );
            }
        }
        if (marginDelta != 0) {
            emitMarginTransferred(sender, marginDelta);
        }
        emitPositionModified(position.id, sender, margin, positionSize, 0, price, fundingIndex, 0);
    }
    function transferMargin(int marginDelta) external optionalProxy {
        uint price = _assetPriceRequireChecks();
        uint fundingIndex = _recomputeFunding(price);
        _transferMargin(marginDelta, price, fundingIndex, messageSender);
    }
    function withdrawAllMargin() external optionalProxy {
        address sender = messageSender;
        uint price = _assetPriceRequireChecks();
        uint fundingIndex = _recomputeFunding(price);
        int marginDelta = -int(_accessibleMargin(positions[sender], fundingIndex, price));
        _transferMargin(marginDelta, price, fundingIndex, sender);
    }
    function _modifyPosition(
        int sizeDelta,
        uint price,
        uint fundingIndex,
        address sender
    ) internal {
        Position storage position = positions[sender];
        Position memory oldPosition = position;
        (Position memory newPosition, uint fee, Status status) =
            _postTradeDetails(oldPosition, sizeDelta, price, fundingIndex);
        _revertIfError(status);
        marketSkew = marketSkew.add(newPosition.size).sub(oldPosition.size);
        marketSize = marketSize.add(_abs(newPosition.size)).sub(_abs(oldPosition.size));
        if (0 < fee) {
            _manager().payFee(fee);
        }
        position.margin = newPosition.margin;
        _applyDebtCorrection(newPosition, oldPosition);
        uint id = oldPosition.id;
        if (newPosition.size == 0) {
            delete position.id;
            delete position.size;
            delete position.lastPrice;
            delete position.fundingIndex;
        } else {
            if (oldPosition.size == 0) {
                id = _nextPositionId;
                _nextPositionId += 1;
            }
            position.id = id;
            position.size = newPosition.size;
            position.lastPrice = price;
            position.fundingIndex = fundingIndex;
        }
        emitPositionModified(id, sender, position.margin, position.size, sizeDelta, price, fundingIndex, fee);
    }
    function modifyPosition(int sizeDelta) external optionalProxy {
        uint price = _assetPriceRequireChecks();
        uint fundingIndex = _recomputeFunding(price);
        _modifyPosition(sizeDelta, price, fundingIndex, messageSender);
    }
    function _revertIfPriceOutsideBounds(
        uint price,
        uint minPrice,
        uint maxPrice
    ) internal view {
        _revertIfError(price < minPrice || maxPrice < price, Status.PriceOutOfBounds);
    }
    function modifyPositionWithPriceBounds(
        int sizeDelta,
        uint minPrice,
        uint maxPrice
    ) external optionalProxy {
        uint price = _assetPriceRequireChecks();
        _revertIfPriceOutsideBounds(price, minPrice, maxPrice);
        uint fundingIndex = _recomputeFunding(price);
        _modifyPosition(sizeDelta, price, fundingIndex, messageSender);
    }
    function closePosition() external optionalProxy {
        int size = positions[messageSender].size;
        _revertIfError(size == 0, Status.NoPositionOpen);
        uint price = _assetPriceRequireChecks();
        _modifyPosition(-size, price, _recomputeFunding(price), messageSender);
    }
    function closePositionWithPriceBounds(uint minPrice, uint maxPrice) external optionalProxy {
        int size = positions[messageSender].size;
        _revertIfError(size == 0, Status.NoPositionOpen);
        uint price = _assetPriceRequireChecks();
        _revertIfPriceOutsideBounds(price, minPrice, maxPrice);
        _modifyPosition(-size, price, _recomputeFunding(price), messageSender);
    }
    function _liquidatePosition(
        address account,
        address liquidator,
        uint fundingIndex,
        uint price
    ) internal {
        Position storage position = positions[account];
        uint remMargin = _remainingMargin(position, fundingIndex, price);
        int positionSize = position.size;
        uint positionId = position.id;
        marketSkew = marketSkew.sub(positionSize);
        marketSize = marketSize.sub(_abs(positionSize));
        _applyDebtCorrection(
            Position(0, 0, 0, price, fundingIndex),
            Position(0, position.margin, positionSize, position.lastPrice, position.fundingIndex)
        );
        delete positions[account];
        uint liqFee = _liquidationFee(positionSize, price);
        _manager().issueSUSD(liquidator, liqFee);
        emitPositionModified(positionId, account, 0, 0, 0, price, fundingIndex, 0);
        emitPositionLiquidated(positionId, account, liquidator, positionSize, price, liqFee);
        if (remMargin > liqFee) {
            _manager().payFee(remMargin.sub(liqFee));
        }
    }
    function liquidatePosition(address account) external optionalProxy {
        uint price = _assetPriceRequireChecks();
        uint fundingIndex = _recomputeFunding(price);
        _revertIfError(!_canLiquidate(positions[account], fundingIndex, price), Status.CannotLiquidate);
        _liquidatePosition(account, messageSender, fundingIndex, price);
    }
    function addressToBytes32(address input) internal pure returns (bytes32) {
        return bytes32(uint256(uint160(input)));
    }
    event MarginTransferred(address indexed account, int marginDelta);
    bytes32 internal constant SIG_MARGINTRANSFERRED = keccak256("MarginTransferred(address,int256)");
    function emitMarginTransferred(address account, int marginDelta) internal {
        proxy._emit(abi.encode(marginDelta), 2, SIG_MARGINTRANSFERRED, addressToBytes32(account), 0, 0);
    }
    event PositionModified(
        uint indexed id,
        address indexed account,
        uint margin,
        int size,
        int tradeSize,
        uint lastPrice,
        uint fundingIndex,
        uint fee
    );
    bytes32 internal constant SIG_POSITIONMODIFIED =
        keccak256("PositionModified(uint256,address,uint256,int256,int256,uint256,uint256,uint256)");
    function emitPositionModified(
        uint id,
        address account,
        uint margin,
        int size,
        int tradeSize,
        uint lastPrice,
        uint fundingIndex,
        uint fee
    ) internal {
        proxy._emit(
            abi.encode(margin, size, tradeSize, lastPrice, fundingIndex, fee),
            3,
            SIG_POSITIONMODIFIED,
            bytes32(id),
            addressToBytes32(account),
            0
        );
    }
    event PositionLiquidated(
        uint indexed id,
        address indexed account,
        address indexed liquidator,
        int size,
        uint price,
        uint fee
    );
    bytes32 internal constant SIG_POSITIONLIQUIDATED =
        keccak256("PositionLiquidated(uint256,address,address,int256,uint256,uint256)");
    function emitPositionLiquidated(
        uint id,
        address account,
        address liquidator,
        int size,
        uint price,
        uint fee
    ) internal {
        proxy._emit(
            abi.encode(size, price, fee),
            4,
            SIG_POSITIONLIQUIDATED,
            bytes32(id),
            addressToBytes32(account),
            addressToBytes32(liquidator)
        );
    }
    event FundingRecomputed(int funding);
    bytes32 internal constant SIG_FUNDINGRECOMPUTED = keccak256("FundingRecomputed(int256)");
    function emitFundingRecomputed(int funding) internal {
        proxy._emit(abi.encode(funding), 1, SIG_FUNDINGRECOMPUTED, 0, 0, 0);
    }
}