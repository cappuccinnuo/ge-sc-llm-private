pragma solidity 0.6.4;
pragma experimental ABIEncoderV2;
library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "UINT256_ADDITION_OVERFLOW"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "UINT256_SUBTRACTION_UNDERFLOW"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "UINT256_MULTIPLICATION_OVERFLOW"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "UINT256_DIVIDE_BY_ZERO"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "UINT256_MODULO_BY_ZERO"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } }   library Common { using SafeMath for uint256; bytes1 internal constant MASK_POOL = 0x01; bytes1 internal constant MASK_NET = 0x02; bytes1 internal constant MASK_ORDER = 0x04; bytes1 internal constant MASK_CASH = 0x08; bytes1 internal constant MASK_PAYER = 0x10; bytes1 internal constant MASK_RECEIVER = 0x20; bytes1 internal constant MASK_PERIODIC = 0x80; int256 internal constant RATE_DECIMALS = 1e9; uint128 internal constant DECIMALS = 1e18; uint128 internal constant MAX_UINT_128 = (2**128) - 1; uint32 internal constant MAX_UINT_32 = (2**32) - 1; uint32 internal constant SECONDS_IN_YEAR = 31536000; struct Requirement { uint16 currency; int256 netfCashValue; int256 cashClaim; } struct Asset { uint8 cashGroupId; uint16 instrumentId; uint32 maturity; bytes1 assetType; uint32 rate; uint128 notional; } struct FreeCollateralFactors { int256 aggregate; int256 localNetAvailable; int256 collateralNetAvailable; int256 localCashClaim; int256 collateralCashClaim; } struct CashGroup { uint32 numMaturities; uint32 maturityLength; uint32 precision; address cashMarket; uint16 currency; } struct Deposit { uint16 currencyId; uint128 amount; } struct Withdraw { address to; uint16 currencyId; uint128 amount; } enum TradeType { TakeCurrentCash, TakefCash, AddLiquidity, RemoveLiquidity } struct Trade { TradeType tradeType; uint8 cashGroup; uint32 maturity; uint128 amount; bytes slippageData; } function isPeriodic(bytes1 assetType) internal pure returns (bool) { return ((assetType & MASK_PERIODIC) == MASK_PERIODIC); } function isPayer(bytes1 assetType) internal pure returns (bool) { return ((assetType & MASK_PAYER) == MASK_PAYER); } function isReceiver(bytes1 assetType) internal pure returns (bool) { return ((assetType & MASK_RECEIVER) == MASK_RECEIVER); } function isLiquidityToken(bytes1 assetType) internal pure returns (bool) { return ((assetType & MASK_ORDER) == MASK_ORDER && (assetType & MASK_CASH) == MASK_CASH); } function isCash(bytes1 assetType) internal pure returns (bool) { return ((assetType & MASK_ORDER) == 0x00 && (assetType & MASK_CASH) == MASK_CASH); } function isCashPayer(bytes1 assetType) internal pure returns (bool) { return isCash(assetType) && isPayer(assetType); } function isCashReceiver(bytes1 assetType) internal pure returns (bool) { return isCash(assetType) && isReceiver(assetType) && !isLiquidityToken(assetType); } function makeCounterparty(bytes1 assetType) internal pure returns (bytes1) { if (isPayer(assetType)) { return ((assetType & ~(MASK_PAYER)) | MASK_RECEIVER); } else { return ((assetType & ~(MASK_RECEIVER)) | MASK_PAYER); } } function getLiquidityToken() internal pure returns (bytes1) { return MASK_RECEIVER | MASK_CASH | MASK_PERIODIC | MASK_ORDER; } function getCashPayer() internal pure returns (bytes1) { return MASK_PAYER | MASK_CASH | MASK_PERIODIC; } function getCashReceiver() internal pure returns (bytes1) { return MASK_RECEIVER | MASK_CASH | MASK_PERIODIC; } function getAssetType(uint256 id) internal pure returns (bytes1) { return bytes1(bytes32(id) << 248); } function encodeAssetId(Asset memory asset) internal pure returns (uint256) { bytes8 id = (bytes8(bytes1(asset.cashGroupId)) & 0xFF00000000000000) | ((bytes8(bytes2(asset.instrumentId)) >> 8) & 0x00FFFF0000000000) | ((bytes8(bytes4(asset.maturity)) >> 24) & 0x000000FFFFFFFF00) | ((bytes8(asset.assetType) >> 56) & 0x00000000000000FF); return uint256(bytes32(id) >> 192); } function decodeAssetId(uint256 _id) internal pure returns (uint8, uint16, uint32) { bytes32 id = bytes32(_id); return ( uint8(bytes1((id & 0x000000000000000000000000000000000000000000000000FF00000000000000) << 192)), uint16(bytes2((id & 0x00000000000000000000000000000000000000000000000000FFFF0000000000) << 200)), uint32(bytes4((id & 0x000000000000000000000000000000000000000000000000000000FFFFFFFF00) << 216)) ); } function _sortPortfolio(Asset[] memory data) internal pure returns (Asset[] memory) { if (data.length > 0) { _quickSort(data, int256(0), int256(data.length - 1)); } return data; } function _quickSort( Asset[] memory data, int256 left, int256 right ) internal pure { if (left == right) return; int256 i = left; int256 j = right; uint256 pivot = encodeAssetId(data[uint256(left + (right - left) / 2)]); while (i <= j) { while (encodeAssetId(data[uint256(i)]) < pivot) i++; while (pivot < encodeAssetId(data[uint256(j)])) j--; if (i <= j) { (data[uint256(i)], data[uint256(j)]) = (data[uint256(j)], data[uint256(i)]); i++; j--; } } if (left < j) _quickSort(data, left, j); if (i < right) _quickSort(data, i, right); } }   interface IEscrowCallable { function setLiquidityHaircut(uint128 haircut) external; function isValidCurrency(uint16 currency) external view returns (bool); function getBalances(address account) external view returns (int256[] memory); function convertBalancesToETH(int256[] calldata amounts) external view returns (int256[] memory); function portfolioSettleCash(address account, int256[] calldata settledCash) external; function unlockCurrentCash(uint16 currency, address cashMarket, int256 amount) external; function depositsOnBehalf(address account, Common.Deposit[] calldata deposits) external payable; function withdrawsOnBehalf(address account, Common.Withdraw[] calldata withdraws) external; function depositIntoMarket( address account, uint8 cashGroupId, uint128 value, uint128 fee ) external; function withdrawFromMarket( address account, uint8 cashGroupId, uint128 value, uint128 fee ) external; }   interface IPortfoliosCallable { function getAssets(address account) external view returns (Common.Asset[] memory); function getCashGroup(uint8 cashGroupId) external view returns (Common.CashGroup memory); function getCashGroups(uint8[] calldata groupIds) external view returns (Common.CashGroup[] memory); function settleMaturedAssets(address account) external; function settleMaturedAssetsBatch(address[] calldata account) external; function upsertAccountAsset(address account, Common.Asset calldata assets, bool checkFreeCollateral) external; function upsertAccountAssetBatch(address account, Common.Asset[] calldata assets, bool checkFreeCollateral) external; function mintfCashPair(address payer, address receiver, uint8 cashGroupId, uint32 maturity, uint128 notional) external; function freeCollateral(address account) external returns (int256, int256[] memory, int256[] memory); function freeCollateralView(address account) external view returns (int256, int256[] memory, int256[] memory); function freeCollateralAggregateOnly(address account) external returns (int256); function freeCollateralFactors( address account, uint256 localCurrency, uint256 collateralCurrency ) external returns (Common.FreeCollateralFactors memory); function setNumCurrencies(uint16 numCurrencies) external; function transferAccountAsset( address from, address to, bytes1 assetType, uint8 cashGroupId, uint16 instrumentId, uint32 maturity, uint128 value ) external; function searchAccountAsset( address account, bytes1 assetType, uint8 cashGroupId, uint16 instrumentId, uint32 maturity ) external view returns (Common.Asset memory, uint256); function raiseCurrentCashViaLiquidityToken( address account, uint16 currency, uint128 amount ) external returns (uint128); function raiseCurrentCashViaCashReceiver( address account, address liquidator, uint16 currency, uint128 amount ) external returns (uint128, uint128); } contract OpenZeppelinUpgradesOwnable { address internal _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { _owner = msg.sender; emit OwnershipTransferred(address(0), _owner); } function owner() public view returns (address) { return _owner; } modifier onlyOwner() { require(isOwner()); _; } function isOwner() public view returns (bool) { return msg.sender == _owner; } function renounceOwnership() public onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public onlyOwner { _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal { require(newOwner != address(0)); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } contract Initializable { bool private initialized; bool private initializing; modifier initializer() { require(initializing || isConstructor() || !initialized, "Contract instance has already been initialized"); bool isTopLevelCall = !initializing; if (isTopLevelCall) { initializing = true; initialized = true; } _; if (isTopLevelCall) { initializing = false; } } function isConstructor() private view returns (bool) { address self = address(this); uint256 cs; assembly { cs := extcodesize(self) } return cs == 0; } uint256[50] private ______gap; }   contract Directory is OpenZeppelinUpgradesOwnable, Initializable { mapping(uint256 => address) public contracts; event SetContract(Governed.CoreContracts name, address contractAddress); function initialize(address owner) external initializer { _owner = owner; } function setDependencies( Governed.CoreContracts name, Governed.CoreContracts[] calldata dependencies ) external onlyOwner { address contractAddress = contracts[uint256(name)]; for (uint256 i; i < dependencies.length; i++) { Governed(contracts[uint256(dependencies[i])]).setContract(name, contractAddress); } } function getContracts(Governed.CoreContracts[] calldata dependencies) external view returns (address[] memory) { address[] memory contractAddresses = new address[](dependencies.length); for (uint256 i; i < contractAddresses.length; i++) { contractAddresses[i] = contracts[uint256(dependencies[i])]; } return contractAddresses; } function setContract(Governed.CoreContracts name, address contractAddress) external onlyOwner { contracts[uint256(name)] = contractAddress; emit SetContract(name, contractAddress); } }   contract Governed is OpenZeppelinUpgradesOwnable, Initializable { address public DIRECTORY; mapping(uint256 => address) private contracts; function initialize(address directory, address owner) public initializer { _owner = owner; DIRECTORY = directory; } enum CoreContracts { Escrow, Portfolios, ERC1155Token, ERC1155Trade } function setContract(CoreContracts name, address contractAddress) public { require(msg.sender == DIRECTORY, "UNAUTHORIZED_CALLER"); contracts[uint256(name)] = contractAddress; } function _setDependencies(CoreContracts[] memory dependencies) internal { address[] memory _contracts = Directory(DIRECTORY).getContracts(dependencies); for (uint256 i; i < _contracts.length; i++) { contracts[uint256(dependencies[i])] = _contracts[i]; } } function Escrow() internal view returns (IEscrowCallable) { return IEscrowCallable(contracts[uint256(CoreContracts.Escrow)]); } function Portfolios() internal view returns (IPortfoliosCallable) { return IPortfoliosCallable(contracts[uint256(CoreContracts.Portfolios)]); } function calledByEscrow() internal view returns (bool) { return msg.sender == contracts[(uint256(CoreContracts.Escrow))]; } function calledByPortfolios() internal view returns (bool) { return msg.sender == contracts[(uint256(CoreContracts.Portfolios))]; } function calledByERC1155Token() internal view returns (bool) { return msg.sender == contracts[(uint256(CoreContracts.ERC1155Token))]; } function calledByERC1155Trade() internal view returns (bool) { return msg.sender == contracts[(uint256(CoreContracts.ERC1155Trade))]; } } library SafeInt256 { int256 constant private _INT256_MIN = -2**255; function mul(int256 a, int256 b) internal pure returns (int256) { if (a == 0) { return 0; } require(!(a == -1 && b == _INT256_MIN), "SignedSafeMath: multiplication overflow"); int256 c = a * b; require(c / a == b, "SignedSafeMath: multiplication overflow"); return c; } function div(int256 a, int256 b) internal pure returns (int256) { require(b != 0, "SignedSafeMath: division by zero"); require(!(b == -1 && a == _INT256_MIN), "SignedSafeMath: division overflow"); int256 c = a / b; return c; } function sub(int256 a, int256 b) internal pure returns (int256) { int256 c = a - b; require((b >= 0 && c <= a) || (b < 0 && c > a), "SignedSafeMath: subtraction overflow"); return c; } function add(int256 a, int256 b) internal pure returns (int256) { int256 c = a + b; require((b >= 0 && c >= a) || (b < 0 && c < a), "SignedSafeMath: addition overflow"); return c; } function abs(int256 x) internal pure returns (int256) { if (x < 0) return neg(x); else return x; } function neg(int256 x) internal pure returns (int256) { return mul(x, -1); } function subNoNeg(int256 x, int256 y) internal pure returns (int256) { int256 z = sub(x, y); require(z >= 0, "INSUFFICIENT_BALANCE"); return z; } } interface IAggregator { function latestAnswer() external view returns (int256); function latestTimestamp() external view returns (uint256); function latestRound() external view returns (uint256); function getAnswer(uint256 roundId) external view returns (int256); function getTimestamp(uint256 roundId) external view returns (uint256); event AnswerUpdated(int256 indexed current, uint256 indexed roundId, uint256 timestamp); event NewRound(uint256 indexed roundId, address indexed startedBy); } library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } function toUint256(int256 value) internal pure returns (uint256) { require(value >= 0, "SafeCast: value must be positive"); return uint256(value); } function toInt128(int256 value) internal pure returns (int128) { require(value >= -2**127 && value < 2**127, "SafeCast: value doesn\'t fit in 128 bits"); return int128(value); } function toInt64(int256 value) internal pure returns (int64) { require(value >= -2**63 && value < 2**63, "SafeCast: value doesn\'t fit in 64 bits"); return int64(value); } function toInt32(int256 value) internal pure returns (int32) { require(value >= -2**31 && value < 2**31, "SafeCast: value doesn\'t fit in 32 bits"); return int32(value); } function toInt16(int256 value) internal pure returns (int16) { require(value >= -2**15 && value < 2**15, "SafeCast: value doesn\'t fit in 16 bits"); return int16(value); } function toInt8(int256 value) internal pure returns (int8) { require(value >= -2**7 && value < 2**7, "SafeCast: value doesn\'t fit in 8 bits"); return int8(value); } function toInt256(uint256 value) internal pure returns (int256) { require(value < 2**255, "SafeCast: value doesn't fit in an int256"); return int256(value); } }   library ExchangeRate { using SafeInt256 for int256; using SafeMath for uint256; struct Rate { address rateOracle; uint128 rateDecimals; bool mustInvert; uint128 buffer; } function _convertToETH( Rate memory er, uint256 baseDecimals, int256 balance, bool buffer ) internal view returns (int256) { uint256 rate = _fetchExchangeRate(er, false); uint128 absBalance = uint128(balance.abs()); int256 result = int256( SafeCast.toUint128(rate .mul(absBalance) .mul(buffer ? er.buffer : Common.DECIMALS) .div(er.rateDecimals) .div(baseDecimals) ) ); return balance > 0 ? result : result.neg(); } function _convertETHTo( Rate memory er, uint256 baseDecimals, int256 balance ) internal view returns (int256) { uint256 rate = _fetchExchangeRate(er, true); uint128 absBalance = uint128(balance.abs()); int256 result = int256( SafeCast.toUint128(rate .mul(absBalance) .mul(baseDecimals) .div(Common.DECIMALS) .div(er.rateDecimals) ) ); return balance > 0 ? result : result.neg(); } function _fetchExchangeRate(Rate memory er, bool invert) internal view returns (uint256) { int256 rate = IAggregator(er.rateOracle).latestAnswer(); require(rate > 0, "INVALID_EXCHANGE_RATE"); if (invert || (er.mustInvert && !invert)) { return uint256(er.rateDecimals).mul(er.rateDecimals).div(uint256(rate)); } return uint256(rate); } function _exchangeRate(Rate memory baseER, Rate memory quoteER, uint16 quote) internal view returns (uint256) { uint256 rate = _fetchExchangeRate(baseER, false); if (quote != 0) { uint256 quoteRate = _fetchExchangeRate(quoteER, false); rate = rate.mul(quoteER.rateDecimals).div(quoteRate); } return rate; } } library SafeUInt128 { function add(uint128 a, uint128 b) internal pure returns (uint128) { uint128 c = a + b; require(c >= a, "UINT128_ADDITION_OVERFLOW"); return c; } function sub(uint128 a, uint128 b) internal pure returns (uint128) { uint128 c = a - b; require(c <= a, "UINT128_SUBTRACTION_UNDERFLOW"); return c; } function mul(uint128 x, uint128 y) internal pure returns (uint128) { if (x == 0) { return 0; } uint128 z = x * y; require(z / x == y, "UINT128_MULTIPLICATION_OVERFLOW"); return z; } function div(uint128 x, uint128 y) internal pure returns (uint128) { require(y > 0, "UINT128_DIVIDE_BY_ZERO"); return x / y; } } library StorageSlot { function _setStorageUint(bytes32 slot, uint256 data) internal { assembly { sstore(slot, data) } } function _getStorageUint(bytes32 slot) internal view returns (uint256) { uint256 result; assembly { result := sload(slot) } return result; } } library EscrowStorageSlot { bytes32 internal constant S_LIQUIDTION_DISCOUNT = keccak256('notional.escrow.liquidationDiscount'); bytes32 internal constant S_SETTLEMENT_DISCOUNT = keccak256('notional.escrow.settlementDiscount'); bytes32 internal constant S_LIQUIDITY_TOKEN_REPO_INCENTIVE = keccak256('notional.escrow.liquidityTokenRepoIncentive'); bytes32 internal constant S_LIQUIDITY_HAIRCUT = keccak256('notional.escrow.liquidityHaircut'); function _liquidationDiscount() internal view returns (uint128) { return uint128(StorageSlot._getStorageUint(S_LIQUIDTION_DISCOUNT)); } function _settlementDiscount() internal view returns (uint128) { return uint128(StorageSlot._getStorageUint(S_SETTLEMENT_DISCOUNT)); } function _liquidityTokenRepoIncentive() internal view returns (uint128) { return uint128(StorageSlot._getStorageUint(S_LIQUIDITY_TOKEN_REPO_INCENTIVE)); } function _liquidityHaircut() internal view returns (uint128) { return uint128(StorageSlot._getStorageUint(S_LIQUIDITY_HAIRCUT)); } function _setLiquidationDiscount(uint128 liquidationDiscount) internal { StorageSlot._setStorageUint(S_LIQUIDTION_DISCOUNT, liquidationDiscount); } function _setSettlementDiscount(uint128 settlementDiscount) internal { StorageSlot._setStorageUint(S_SETTLEMENT_DISCOUNT, settlementDiscount); } function _setLiquidityTokenRepoIncentive(uint128 liquidityTokenRepoIncentive) internal { StorageSlot._setStorageUint(S_LIQUIDITY_TOKEN_REPO_INCENTIVE, liquidityTokenRepoIncentive); } function _setLiquidityHaircut(uint128 liquidityHaircut) internal { StorageSlot._setStorageUint(S_LIQUIDITY_HAIRCUT, liquidityHaircut); } } contract EscrowStorage { bytes32 internal constant TOKENS_RECIPIENT_INTERFACE_HASH = 0xb281fc8c12954d22544db45de3159a39272895b169a852b314f9cc762e44c53b; address public WETH; struct TokenOptions { bool isERC777; bool hasTransferFee; } uint16 public maxCurrencyId; mapping(uint16 => address) public currencyIdToAddress; mapping(uint16 => uint256) public currencyIdToDecimals; mapping(address => uint16) public addressToCurrencyId; mapping(address => TokenOptions) public tokenOptions; mapping(uint16 => mapping(uint16 => ExchangeRate.Rate)) public exchangeRateOracles; mapping(uint16 => mapping(address => int256)) public cashBalances; address public G_RESERVE_ACCOUNT; function G_LIQUIDATION_DISCOUNT() public view returns (uint128) { return EscrowStorageSlot._liquidationDiscount(); } function G_SETTLEMENT_DISCOUNT() public view returns (uint128) { return EscrowStorageSlot._settlementDiscount(); } function G_LIQUIDITY_TOKEN_REPO_INCENTIVE() public view returns (uint128) { return EscrowStorageSlot._liquidityTokenRepoIncentive(); } function G_LIQUIDITY_HAIRCUT() public view returns (uint128) { return EscrowStorageSlot._liquidityHaircut(); } }   library Liquidation { using SafeMath for uint256; using SafeInt256 for int256; using SafeUInt128 for uint128; int256 public constant LIQUIDATION_BUFFER = 1.01e18; struct TransferAmounts { int256 netLocalCurrencyLiquidator; uint128 netLocalCurrencyPayer; uint128 collateralTransfer; int256 payerCollateralBalance; } struct CollateralCurrencyParameters { uint128 localCurrencyRequired; int256 localCurrencyAvailable; uint16 collateralCurrency; int256 collateralCurrencyCashClaim; int256 collateralCurrencyAvailable; uint128 discountFactor; uint128 liquidityHaircut; IPortfoliosCallable Portfolios; } struct RateParameters { uint256 rate; uint16 localCurrency; uint16 collateralCurrency; uint256 localDecimals; uint256 collateralDecimals; ExchangeRate.Rate localToETH; } function _liquidateLocalLiquidityTokens( address payer, uint16 localCurrency, uint128 localCurrencyRequired, uint128 liquidityHaircut, int256 localCurrencyNetAvailable, IPortfoliosCallable Portfolios ) internal returns (int256, uint128, int256, uint128) { (uint128 cashClaimWithdrawn, uint128 localCurrencyRaised) = Liquidation._localLiquidityTokenTrade( payer, localCurrency, localCurrencyRequired, liquidityHaircut, Portfolios ); return _calculatePostTradeFactors( cashClaimWithdrawn, localCurrencyNetAvailable, localCurrencyRequired, localCurrencyRaised, liquidityHaircut ); } function _localLiquidityTokenTrade( address account, uint16 currency, uint128 localCurrencyRequired, uint128 liquidityHaircut, IPortfoliosCallable Portfolios ) internal returns (uint128, uint128) { uint128 liquidityRepoIncentive = EscrowStorageSlot._liquidityTokenRepoIncentive(); uint128 cashClaimsToTrade = SafeCast.toUint128( uint256(localCurrencyRequired) .mul(liquidityRepoIncentive) .div(Common.DECIMALS.sub(liquidityHaircut)) ); uint128 remainder = Portfolios.raiseCurrentCashViaLiquidityToken( account, currency, cashClaimsToTrade ); uint128 localCurrencyRaised; uint128 cashClaimWithdrawn = cashClaimsToTrade.sub(remainder); if (remainder > 0) { localCurrencyRaised = SafeCast.toUint128( uint256(cashClaimWithdrawn) .mul(Common.DECIMALS.sub(liquidityHaircut)) .div(liquidityRepoIncentive) ); } else { localCurrencyRaised = localCurrencyRequired; } return (cashClaimWithdrawn, localCurrencyRaised); } function _calculatePostTradeFactors( uint128 cashClaimWithdrawn, int256 netCurrencyAvailable, uint128 localCurrencyRequired, uint128 localCurrencyRaised, uint128 liquidityHaircut ) internal pure returns (int256, uint128, int256, uint128) { uint128 haircutClaimAmount = SafeCast.toUint128( uint256(cashClaimWithdrawn) .mul(Common.DECIMALS.sub(liquidityHaircut)) .div(Common.DECIMALS) ); uint128 incentive = haircutClaimAmount.sub(localCurrencyRaised); return ( int256(incentive).neg(), cashClaimWithdrawn.sub(incentive), netCurrencyAvailable.add(haircutClaimAmount).sub(incentive), localCurrencyRequired.add(incentive).sub(haircutClaimAmount) ); } function liquidate( address payer, int256 payerCollateralBalance, Common.FreeCollateralFactors memory fc, RateParameters memory rateParam, address Portfolios ) public returns (TransferAmounts memory) { uint128 localCurrencyRequired = _fcAggregateToLocal(fc.aggregate, rateParam); TransferAmounts memory transfer = TransferAmounts(0, 0, 0, payerCollateralBalance); uint128 liquidityHaircut = EscrowStorageSlot._liquidityHaircut(); if (fc.localCashClaim > 0) { ( transfer.netLocalCurrencyLiquidator, transfer.netLocalCurrencyPayer, fc.localNetAvailable, localCurrencyRequired ) = _liquidateLocalLiquidityTokens( payer, rateParam.localCurrency, localCurrencyRequired, liquidityHaircut, fc.localNetAvailable, IPortfoliosCallable(Portfolios) ); } if (localCurrencyRequired > 0 && fc.localNetAvailable < 0) { _liquidateCollateralCurrency( payer, localCurrencyRequired, liquidityHaircut, transfer, fc, rateParam, Portfolios ); } return transfer; } function _fcAggregateToLocal( int256 fcAggregate, RateParameters memory rateParam ) internal view returns (uint128) { require(fcAggregate < 0); return uint128( ExchangeRate._convertETHTo( rateParam.localToETH, rateParam.localDecimals, fcAggregate.mul(LIQUIDATION_BUFFER).div(Common.DECIMALS).neg() ) ); } function settle( address payer, int256 payerCollateralBalance, uint128 valueToSettle, Common.FreeCollateralFactors memory fc, RateParameters memory rateParam, address Portfolios ) public returns (TransferAmounts memory) { TransferAmounts memory transfer = TransferAmounts(0, 0, 0, payerCollateralBalance); if (fc.localCashClaim > 0) { uint128 remainder = IPortfoliosCallable(Portfolios).raiseCurrentCashViaLiquidityToken( payer, rateParam.localCurrency, valueToSettle ); transfer.netLocalCurrencyPayer = valueToSettle.sub(remainder); if (transfer.netLocalCurrencyPayer > fc.localCashClaim) { uint128 haircutAmount = transfer.netLocalCurrencyPayer.sub(uint128(fc.localCashClaim)); int256 netFC = ExchangeRate._convertToETH( rateParam.localToETH, rateParam.localDecimals, haircutAmount, fc.localNetAvailable < 0 ); fc.aggregate = fc.aggregate.add(netFC); } } if (valueToSettle > transfer.netLocalCurrencyPayer && fc.aggregate >= 0) { uint128 liquidityHaircut = EscrowStorageSlot._liquidityHaircut(); uint128 settlementDiscount = EscrowStorageSlot._settlementDiscount(); uint128 localCurrencyRequired = valueToSettle.sub(transfer.netLocalCurrencyPayer); _tradeCollateralCurrency( payer, localCurrencyRequired, liquidityHaircut, settlementDiscount, transfer, fc, rateParam, Portfolios ); } return transfer; } function _calculateLocalCurrencyToTrade( uint128 localCurrencyRequired, uint128 liquidationDiscount, uint128 localCurrencyBuffer, uint128 maxLocalCurrencyDebt ) internal pure returns (uint128) { uint128 localCurrencyToTrade = SafeCast.toUint128( uint256(localCurrencyRequired) .mul(Common.DECIMALS) .div(localCurrencyBuffer.sub(liquidationDiscount)) ); localCurrencyToTrade = maxLocalCurrencyDebt < localCurrencyToTrade ? maxLocalCurrencyDebt : localCurrencyToTrade; return localCurrencyToTrade; } function _liquidateCollateralCurrency( address payer, uint128 localCurrencyRequired, uint128 liquidityHaircut, TransferAmounts memory transfer, Common.FreeCollateralFactors memory fc, RateParameters memory rateParam, address Portfolios ) internal { uint128 discountFactor = EscrowStorageSlot._liquidationDiscount(); localCurrencyRequired = _calculateLocalCurrencyToTrade( localCurrencyRequired, discountFactor, rateParam.localToETH.buffer, uint128(fc.localNetAvailable.neg()) ); _tradeCollateralCurrency( payer, localCurrencyRequired, liquidityHaircut, discountFactor, transfer, fc, rateParam, Portfolios ); } function _tradeCollateralCurrency( address payer, uint128 localCurrencyRequired, uint128 liquidityHaircut, uint128 discountFactor, TransferAmounts memory transfer, Common.FreeCollateralFactors memory fc, RateParameters memory rateParam, address Portfolios ) internal { uint128 amountToRaise; uint128 localToPurchase; uint128 haircutClaim = _calculateLiquidityTokenHaircut( fc.collateralCashClaim, liquidityHaircut ); int256 collateralToSell = _calculateCollateralToSell( discountFactor, localCurrencyRequired, rateParam ); if (collateralToSell == 0) return; int256 balanceAdjustment; (fc.collateralNetAvailable, balanceAdjustment) = _calculatePostfCashValue(fc, transfer); require(fc.collateralNetAvailable > 0, "INSUFFICIENT_BALANCE"); (amountToRaise, localToPurchase, transfer.collateralTransfer) = _calculatePurchaseAmounts( localCurrencyRequired, discountFactor, liquidityHaircut, haircutClaim, collateralToSell, fc, rateParam ); transfer.payerCollateralBalance = _calculateCollateralBalances( payer, transfer.payerCollateralBalance.add(balanceAdjustment), rateParam.collateralCurrency, transfer.collateralTransfer, amountToRaise, IPortfoliosCallable(Portfolios) ); transfer.payerCollateralBalance = transfer.payerCollateralBalance.sub(balanceAdjustment); transfer.netLocalCurrencyPayer = transfer.netLocalCurrencyPayer.add(localToPurchase); transfer.netLocalCurrencyLiquidator = transfer.netLocalCurrencyLiquidator.add(localToPurchase); } function _calculatePostfCashValue( Common.FreeCollateralFactors memory fc, TransferAmounts memory transfer ) internal pure returns (int256, int256) { int256 fCashValue = fc.collateralNetAvailable .sub(transfer.payerCollateralBalance) .sub(fc.collateralCashClaim); if (fCashValue <= 0) { return (fc.collateralNetAvailable, 0); } if (transfer.payerCollateralBalance >= 0) { return (fc.collateralNetAvailable.sub(fCashValue), 0); } int256 netBalanceWithfCashValue = transfer.payerCollateralBalance.add(fCashValue); if (netBalanceWithfCashValue > 0) { return (fc.collateralNetAvailable.sub(netBalanceWithfCashValue), transfer.payerCollateralBalance.neg()); } else { return (fc.collateralNetAvailable, fCashValue); } } function _calculateLiquidityTokenHaircut( int256 postHaircutCashClaim, uint128 liquidityHaircut ) internal pure returns (uint128) { require(postHaircutCashClaim >= 0); uint256 x = uint256(postHaircutCashClaim); return SafeCast.toUint128( uint256(x) .mul(Common.DECIMALS) .div(liquidityHaircut) .sub(x) ); } function _calculatePurchaseAmounts( uint128 localCurrencyRequired, uint128 discountFactor, uint128 liquidityHaircut, uint128 haircutClaim, int256 collateralToSell, Common.FreeCollateralFactors memory fc, RateParameters memory rateParam ) internal pure returns (uint128, uint128, uint128) { require(fc.collateralNetAvailable > 0, "INSUFFICIENT_BALANCE"); uint128 localToPurchase; uint128 amountToRaise; if (fc.collateralNetAvailable >= collateralToSell) { localToPurchase = localCurrencyRequired; } else if (fc.collateralNetAvailable.add(haircutClaim) >= collateralToSell) { amountToRaise = SafeCast.toUint128( uint256(collateralToSell.sub(fc.collateralNetAvailable)) .mul(Common.DECIMALS) .div(Common.DECIMALS.sub(liquidityHaircut)) ); localToPurchase = localCurrencyRequired; } else if (collateralToSell > fc.collateralNetAvailable.add(haircutClaim)) { collateralToSell = fc.collateralNetAvailable.add(haircutClaim); uint256 x = haircutClaim.mul(Common.DECIMALS); x = x.div(Common.DECIMALS.sub(liquidityHaircut)); amountToRaise = SafeCast.toUint128(x); require(collateralToSell > 0); localToPurchase = _calculateLocalCurrencyAmount(discountFactor, uint128(collateralToSell), rateParam); } require(collateralToSell > 0); return (amountToRaise, localToPurchase, uint128(collateralToSell)); } function _calculateLocalCurrencyAmount( uint128 discountFactor, uint128 collateralToSell, RateParameters memory rateParam ) internal pure returns (uint128) { uint256 x = uint256(collateralToSell) .mul(rateParam.localToETH.rateDecimals) .mul(Common.DECIMALS); x = x .mul(rateParam.localDecimals) .div(rateParam.rate); return SafeCast.toUint128(x .div(discountFactor) .div(rateParam.collateralDecimals) ); } function _calculateCollateralToSell( uint128 discountFactor, uint128 localCurrencyRequired, RateParameters memory rateParam ) internal pure returns (uint128) { uint256 x = rateParam.rate .mul(localCurrencyRequired) .mul(discountFactor); x = x .div(rateParam.localToETH.rateDecimals) .div(rateParam.localDecimals); return SafeCast.toUint128(x .mul(rateParam.collateralDecimals) .div(Common.DECIMALS) ); } function _calculateCollateralBalances( address payer, int256 payerBalance, uint16 collateralCurrency, uint128 collateralToSell, uint128 amountToRaise, IPortfoliosCallable Portfolios ) internal returns (int256) { int256 balance = payerBalance; bool creditBalance; if (balance >= collateralToSell) { balance = balance.sub(collateralToSell); creditBalance = true; } else { int256 x = int256(collateralToSell).sub(balance); require(x > 0); uint128 tmp = uint128(x); if (amountToRaise > tmp) { balance = int256(amountToRaise).sub(tmp); } else { amountToRaise = tmp; balance = 0; } creditBalance = false; } if (amountToRaise > 0) { uint128 remainder = Portfolios.raiseCurrentCashViaLiquidityToken( payer, collateralCurrency, amountToRaise ); if (creditBalance) { balance = balance.add(amountToRaise).sub(remainder); } else { require(remainder <= 1, "RAISING_LIQUIDITY_TOKEN_BALANCE_ERROR"); balance = balance.sub(remainder); } } return balance; } function settlefCash( address payer, address liquidator, uint128 valueToSettle, int256 collateralNetAvailable, RateParameters memory rateParam, address Portfolios ) public returns (int256, uint128) { uint128 discountFactor = EscrowStorageSlot._settlementDiscount(); return _tradefCash( payer, liquidator, valueToSettle, collateralNetAvailable, discountFactor, rateParam, Portfolios ); } function liquidatefCash( address payer, address liquidator, int256 fcAggregate, int256 localNetAvailable, int256 collateralNetAvailable, RateParameters memory rateParam, address Portfolios ) public returns (int256, uint128) { uint128 localCurrencyRequired = _fcAggregateToLocal(fcAggregate, rateParam); uint128 discountFactor = EscrowStorageSlot._liquidationDiscount(); require (localNetAvailable < 0, "INSUFFICIENT_LOCAL_CURRENCY_DEBT"); localCurrencyRequired = _calculateLocalCurrencyToTrade( localCurrencyRequired, discountFactor, rateParam.localToETH.buffer, uint128(localNetAvailable.neg()) ); return _tradefCash( payer, liquidator, localCurrencyRequired, collateralNetAvailable, discountFactor, rateParam, Portfolios ); } function _tradefCash( address payer, address liquidator, uint128 localCurrencyRequired, int256 collateralNetAvailable, uint128 discountFactor, RateParameters memory rateParam, address Portfolios ) internal returns (int256, uint128) { require(collateralNetAvailable > 0, "MUST_HAVE_NET_POSITIVE_COLLATERAL"); uint128 collateralCurrencyRequired = _calculateCollateralToSell(discountFactor, localCurrencyRequired, rateParam); if (collateralCurrencyRequired > collateralNetAvailable) { collateralCurrencyRequired = uint128(collateralNetAvailable); localCurrencyRequired = _calculateLocalCurrencyAmount( discountFactor, collateralCurrencyRequired, rateParam ); } (uint128 shortfall, uint128 liquidatorPayment) = IPortfoliosCallable(Portfolios).raiseCurrentCashViaCashReceiver( payer, liquidator, rateParam.collateralCurrency, collateralCurrencyRequired ); int256 netCollateralCurrencyLiquidator = int256(liquidatorPayment).sub(collateralCurrencyRequired.sub(shortfall)); uint128 netLocalCurrencyPayer = localCurrencyRequired; if (shortfall > 0) { uint128 localCurrencyShortfall = _calculateLocalCurrencyAmount( discountFactor, shortfall, rateParam ); netLocalCurrencyPayer = netLocalCurrencyPayer.sub(localCurrencyShortfall); } return (netCollateralCurrencyLiquidator, netLocalCurrencyPayer); } } interface IERC20 { function name() external view returns (string memory); function decimals() external view returns (uint8); function symbol() external view returns (string memory); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return _functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); return _functionCallWithValue(target, data, value, errorMessage); } function _functionCallWithValue(address target, bytes memory data, uint256 weiValue, string memory errorMessage) private returns (bytes memory) { require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: weiValue }(data); if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } interface IERC777 { function name() external view returns (string memory); function symbol() external view returns (string memory); function granularity() external view returns (uint256); function totalSupply() external view returns (uint256); function balanceOf(address owner) external view returns (uint256); function send(address recipient, uint256 amount, bytes calldata data) external; function burn(uint256 amount, bytes calldata data) external; function isOperatorFor(address operator, address tokenHolder) external view returns (bool); function authorizeOperator(address operator) external; function revokeOperator(address operator) external; function defaultOperators() external view returns (address[] memory); function operatorSend( address sender, address recipient, uint256 amount, bytes calldata data, bytes calldata operatorData ) external; function operatorBurn( address account, uint256 amount, bytes calldata data, bytes calldata operatorData ) external; event Sent( address indexed operator, address indexed from, address indexed to, uint256 amount, bytes data, bytes operatorData ); event Minted(address indexed operator, address indexed to, uint256 amount, bytes data, bytes operatorData); event Burned(address indexed operator, address indexed from, uint256 amount, bytes data, bytes operatorData); event AuthorizedOperator(address indexed operator, address indexed tokenHolder); event RevokedOperator(address indexed operator, address indexed tokenHolder); } interface IERC777Recipient { function tokensReceived( address operator, address from, address to, uint256 amount, bytes calldata userData, bytes calldata operatorData ) external; } interface IERC1820Registry { function setManager(address account, address newManager) external; function getManager(address account) external view returns (address); function setInterfaceImplementer(address account, bytes32 interfaceHash, address implementer) external; function getInterfaceImplementer(address account, bytes32 interfaceHash) external view returns (address); function interfaceHash(string calldata interfaceName) external pure returns (bytes32); function updateERC165Cache(address account, bytes4 interfaceId) external; function implementsERC165Interface(address account, bytes4 interfaceId) external view returns (bool); function implementsERC165InterfaceNoCache(address account, bytes4 interfaceId) external view returns (bool); event InterfaceImplementerSet(address indexed account, bytes32 indexed interfaceHash, address indexed implementer); event ManagerChanged(address indexed account, address indexed newManager); } interface IWETH { function deposit() external payable; function transfer(address to, uint256 value) external returns (bool); function withdraw(uint256) external; function approve(address guy, uint wad) external returns (bool); }














contract Escrow is EscrowStorage, Governed, IERC777Recipient, IEscrowCallable {
    using SafeUInt128 for uint128;
    using SafeMath for uint256;
    using SafeInt256 for int256;
    uint256 private constant UINT256_MAX = 2**256 - 1;
    function initialize(
        address directory,
        address owner,
        address registry,
        address weth
    ) external initializer {
        Governed.initialize(directory, owner);
        IERC1820Registry(registry).setInterfaceImplementer(address(0), TOKENS_RECIPIENT_INTERFACE_HASH, address(this));
        WETH = weth;
        currencyIdToAddress[0] = WETH;
        addressToCurrencyId[WETH] = 0;
        currencyIdToDecimals[0] = Common.DECIMALS;
        emit NewCurrency(WETH);
    }
    event NewCurrency(address indexed token);
    event UpdateExchangeRate(uint16 indexed base, uint16 indexed quote);
    event Deposit(uint16 indexed currency, address account, uint256 value);
    event Withdraw(uint16 indexed currency, address account, uint256 value);
    event Liquidate(uint16 indexed localCurrency, uint16 collateralCurrency, address account, uint128 amountRecollateralized);
    event LiquidateBatch(
        uint16 indexed localCurrency,
        uint16 collateralCurrency,
        address[] accounts,
        uint128[] amountRecollateralized
    );
    event SettleCash(
        uint16 localCurrency,
        uint16 collateralCurrency,
        address indexed payer,
        uint128 settledAmount
    );
    event SettleCashBatch(
        uint16 localCurrency,
        uint16 collateralCurrency,
        address[] payers,
        uint128[] settledAmounts
    );
    event SetDiscounts(uint128 liquidationDiscount, uint128 settlementDiscount, uint128 repoIncentive);
    event SetReserve(address reserveAccount);
    function setLiquidityHaircut(uint128 haircut) external override {
        require(calledByPortfolios(), "UNAUTHORIZED_CALLER");
        EscrowStorageSlot._setLiquidityHaircut(haircut);
    }
    function setDiscounts(uint128 liquidation, uint128 settlement, uint128 repoIncentive) external onlyOwner {
        EscrowStorageSlot._setLiquidationDiscount(liquidation);
        EscrowStorageSlot._setSettlementDiscount(settlement);
        EscrowStorageSlot._setLiquidityTokenRepoIncentive(repoIncentive);
        emit SetDiscounts(liquidation, settlement, repoIncentive);
    }
    function setReserveAccount(address account) external onlyOwner {
        G_RESERVE_ACCOUNT = account;
        emit SetReserve(account);
    }
    function listCurrency(address token, TokenOptions memory options) public onlyOwner {
        require(addressToCurrencyId[token] == 0 && token != WETH, "INVALID_CURRENCY");
        maxCurrencyId++;
        currencyIdToAddress[maxCurrencyId] = token;
        addressToCurrencyId[token] = maxCurrencyId;
        tokenOptions[token] = options;
        uint256 decimals = IERC20(token).decimals();
        currencyIdToDecimals[maxCurrencyId] = 10**(decimals);
        Portfolios().setNumCurrencies(maxCurrencyId);
        emit NewCurrency(token);
    }
    function addExchangeRate(
        uint16 base,
        uint16 quote,
        address rateOracle,
        uint128 buffer,
        uint128 rateDecimals,
        bool mustInvert
    ) external onlyOwner {
        require(buffer > G_SETTLEMENT_DISCOUNT(), "INVALID_HAIRCUT_SIZE");
        exchangeRateOracles[base][quote] = ExchangeRate.Rate(
            rateOracle,
            rateDecimals,
            mustInvert,
            buffer
        );
        emit UpdateExchangeRate(base, quote);
    }
    function isValidCurrency(uint16 currency) public override view returns (bool) {
        return currency <= maxCurrencyId;
    }
    function getExchangeRate(uint16 base, uint16 quote) external view returns (ExchangeRate.Rate memory) {
        return exchangeRateOracles[base][quote];
    }
    function getBalances(address account) external override view returns (int256[] memory) {
        int256[] memory balances = new int256[](maxCurrencyId + 1);
        for (uint256 i; i < balances.length; i++) {
            balances[i] = cashBalances[uint16(i)][account];
        }
        return balances;
    }
    function convertBalancesToETH(int256[] memory amounts) public override view returns (int256[] memory) {
        require(amounts.length == maxCurrencyId + 1, "INVALID_CURRENCY");
        int256[] memory results = new int256[](amounts.length);
        if (amounts[0] < 0) {
            uint128 buffer = exchangeRateOracles[0][0].buffer;
            results[0] = amounts[0].mul(buffer).div(Common.DECIMALS);
        } else {
            results[0] = amounts[0];
        }
        for (uint256 i = 1; i < amounts.length; i++) {
            if (amounts[i] == 0) continue;
            ExchangeRate.Rate memory er = exchangeRateOracles[uint16(i)][0];
            uint256 baseDecimals = currencyIdToDecimals[uint16(i)];
            if (amounts[i] < 0) {
                results[i] = ExchangeRate._convertToETH(er, baseDecimals, amounts[i], true);
            } else {
                results[i] = ExchangeRate._convertToETH(er, baseDecimals, amounts[i], false);
            }
        }
        return results;
    }
    receive() external payable {
        assert(msg.sender == WETH);  
    }
    function depositEth() external payable {
        _depositEth(msg.sender);
    }
    function _depositEth(address to) internal {
        require(msg.value <= Common.MAX_UINT_128, "OVER_MAX_ETH_BALANCE");
        IWETH(WETH).deposit{value: msg.value}();
        cashBalances[0][to] = cashBalances[0][to].add(
            uint128(msg.value)
        );
        emit Deposit(0, to, msg.value);
    }
    function withdrawEth(uint128 amount) external {
        _withdrawEth(msg.sender, amount);
    }
    function _withdrawEth(address to, uint128 amount) internal {
        int256 balance = cashBalances[0][to];
        cashBalances[0][to] = balance.subNoNeg(amount);
        require(_freeCollateral(to) >= 0, "INSUFFICIENT_FREE_COLLATERAL");
        IWETH(WETH).withdraw(uint256(amount));
        (bool success, ) = to.call{value: amount}("");
        require(success, "TRANSFER_FAILED");
        emit Withdraw(0, to, amount);
    }
    function deposit(address token, uint128 amount) external {
        _deposit(msg.sender, token, amount);
    }
    function _deposit(address from, address token, uint128 amount) internal {
        uint16 currencyId = addressToCurrencyId[token];
        if ((currencyId == 0 && token != WETH)) {
            revert("INVALID_CURRENCY");
        }
        TokenOptions memory options = tokenOptions[token];
        amount = _tokenDeposit(token, from, amount, options);
        if (!options.isERC777) cashBalances[currencyId][from] = cashBalances[currencyId][from].add(amount);
        emit Deposit(currencyId, from, amount);
    }
    function _tokenDeposit(
        address token,
        address from,
        uint128 amount,
        TokenOptions memory options
    ) internal returns (uint128) {
        if (options.hasTransferFee) {
            uint256 preTransferBalance = IERC20(token).balanceOf(address(this));
            SafeERC20.safeTransferFrom(IERC20(token), from, address(this), amount);
            uint256 postTransferBalance = IERC20(token).balanceOf(address(this));
            amount = SafeCast.toUint128(postTransferBalance.sub(preTransferBalance));
        } else if (options.isERC777) {
            IERC777(token).operatorSend(from, address(this), amount, "0x", "0x");
        }else {
            SafeERC20.safeTransferFrom(IERC20(token), from, address(this), amount);
        }
        return amount;
    }
    function withdraw(address token, uint128 amount) external {
       _withdraw(msg.sender, msg.sender, token, amount, true);
    }
    function _withdraw(
        address from,
        address to,
        address token,
        uint128 amount,
        bool checkFC
    ) internal {
        uint16 currencyId = addressToCurrencyId[token];
        require(token != address(0), "INVALID_CURRENCY");
        if (checkFC) Portfolios().settleMaturedAssets(from);
        int256 balance = cashBalances[currencyId][from];
        cashBalances[currencyId][from] = balance.subNoNeg(amount);
        if (checkFC) {
            (int256 fc,  ,  ) = Portfolios().freeCollateralView(from);
            require(fc >= 0, "INSUFFICIENT_FREE_COLLATERAL");
        }
        _tokenWithdraw(token, to, amount);
        emit Withdraw(currencyId, to, amount);
    }
    function _tokenWithdraw(
        address token,
        address to,
        uint128 amount
    ) internal {
        if (tokenOptions[token].isERC777) {
            IERC777(token).send(to, amount, "0x");
        } else {
            SafeERC20.safeTransfer(IERC20(token), to, amount);
        }
    }
    function depositsOnBehalf(address account, Common.Deposit[] memory deposits) public payable override {
        require(calledByERC1155Trade(), "UNAUTHORIZED_CALLER");
        if (msg.value != 0) {
            _depositEth(account);
        }
        for (uint256 i; i < deposits.length; i++) {
            address tokenAddress = currencyIdToAddress[deposits[i].currencyId];
            _deposit(account, tokenAddress, deposits[i].amount);
        }
    }
    function withdrawsOnBehalf(address account, Common.Withdraw[] memory withdraws) public override {
        require(calledByERC1155Trade(), "UNAUTHORIZED_CALLER");
        for (uint256 i; i < withdraws.length; i++) {
            address tokenAddress = currencyIdToAddress[withdraws[i].currencyId];
            uint128 amount;
            if (withdraws[i].amount == 0) {
                continue;
            } else {
                amount = withdraws[i].amount;
            }
            _withdraw(account, withdraws[i].to, tokenAddress, amount, false);
        }
    }
    function tokensReceived(
        address,  
        address from,
        address,  
        uint256 amount,
        bytes calldata,  
        bytes calldata  
    ) external override {
        uint16 currencyId = addressToCurrencyId[msg.sender];
        require(currencyId != 0, "INVALID_CURRENCY");
        cashBalances[currencyId][from] = cashBalances[currencyId][from].add(SafeCast.toUint128(amount));
        emit Deposit(currencyId, from, amount);
    }
    function depositIntoMarket(
        address account,
        uint8 cashGroupId,
        uint128 value,
        uint128 fee
    ) external override {
        Common.CashGroup memory cg = Portfolios().getCashGroup(cashGroupId);
        require(msg.sender == cg.cashMarket, "UNAUTHORIZED_CALLER");
        if (fee > 0) {
            cashBalances[cg.currency][G_RESERVE_ACCOUNT] = cashBalances[cg.currency][G_RESERVE_ACCOUNT]
                .add(fee);
        }
        cashBalances[cg.currency][msg.sender] = cashBalances[cg.currency][msg.sender].add(value);
        int256 balance = cashBalances[cg.currency][account];
        cashBalances[cg.currency][account] = balance.subNoNeg(value.add(fee));
    }
    function withdrawFromMarket(
        address account,
        uint8 cashGroupId,
        uint128 value,
        uint128 fee
    ) external override {
        Common.CashGroup memory cg = Portfolios().getCashGroup(cashGroupId);
        require(msg.sender == cg.cashMarket, "UNAUTHORIZED_CALLER");
        if (fee > 0) {
            cashBalances[cg.currency][G_RESERVE_ACCOUNT] = cashBalances[cg.currency][G_RESERVE_ACCOUNT]
                .add(fee);
        }
        cashBalances[cg.currency][account] = cashBalances[cg.currency][account].add(value.sub(fee));
        int256 balance = cashBalances[cg.currency][msg.sender];
        cashBalances[cg.currency][msg.sender] = balance.subNoNeg(value);
    }
    function unlockCurrentCash(
        uint16 currency,
        address cashMarket,
        int256 amount
    ) external override {
        require(calledByPortfolios(), "UNAUTHORIZED_CALLER");
        int256 balance = cashBalances[currency][cashMarket];
        cashBalances[currency][cashMarket] = balance.subNoNeg(amount);
    }
    function portfolioSettleCash(address account, int256[] calldata settledCash) external override {
        require(calledByPortfolios(), "UNAUTHORIZED_CALLER");
        require(settledCash.length == maxCurrencyId + 1, "INVALID_CURRENCY");
        for (uint256 i = 0; i < settledCash.length; i++) {
            if (settledCash[i] != 0) {
                cashBalances[uint16(i)][account] = cashBalances[uint16(i)][account].add(settledCash[i]);
            }
        }
    }
    function settleCashBalanceBatch(
        uint16 localCurrency,
        uint16 collateralCurrency,
        address[] calldata payers,
        uint128[] calldata values
    ) external {
        Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
        uint128[] memory settledAmounts = new uint128[](values.length);
        uint128 totalCollateral;
        uint128 totalLocal;
        for (uint256 i; i < payers.length; i++) {
            uint128 local;
            uint128 collateral;
            (settledAmounts[i], local, collateral) = _settleCashBalance(
                payers[i],
                values[i],
                rateParam
            );
            totalCollateral = totalCollateral.add(collateral);
            totalLocal = totalLocal.add(local);
        }
        _finishLiquidateSettle(localCurrency, totalLocal);
        _finishLiquidateSettle(collateralCurrency, int256(totalCollateral).neg());
        emit SettleCashBatch(localCurrency, collateralCurrency, payers, settledAmounts);
    }
    function settleCashBalance(
        uint16 localCurrency,
        uint16 collateralCurrency,
        address payer,
        uint128 value
    ) external {
        Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
        (uint128 settledAmount, uint128 totalLocal, uint128 totalCollateral) = _settleCashBalance(payer, value, rateParam);
        _finishLiquidateSettle(localCurrency, totalLocal);
        _finishLiquidateSettle(collateralCurrency, int256(totalCollateral).neg());
        emit SettleCash(localCurrency, collateralCurrency, payer, settledAmount);
    }
    function _settleCashBalance(
        address payer,
        uint128 valueToSettle,
        Liquidation.RateParameters memory rateParam
    ) internal returns (uint128, uint128, uint128) {
        require(payer != msg.sender, "CANNOT_SETTLE_SELF");
        if (valueToSettle == 0) return (0, 0, 0);
        Common.FreeCollateralFactors memory fc = _freeCollateralFactors(
            payer, 
            rateParam.localCurrency,
            rateParam.collateralCurrency
        );
        int256 payerLocalBalance = cashBalances[rateParam.localCurrency][payer];
        int256 payerCollateralBalance = cashBalances[rateParam.collateralCurrency][payer];
        require(payerLocalBalance <= int256(valueToSettle).neg(), "INCORRECT_CASH_BALANCE");
        Liquidation.TransferAmounts memory transfer = Liquidation.settle(
            payer,
            payerCollateralBalance,
            valueToSettle,
            fc,
            rateParam,
            address(Portfolios())
        );
        if (payerCollateralBalance != transfer.payerCollateralBalance) {
            cashBalances[rateParam.collateralCurrency][payer] = transfer.payerCollateralBalance;
        }
        if (transfer.netLocalCurrencyPayer > 0) {
            cashBalances[rateParam.localCurrency][payer] = payerLocalBalance.add(transfer.netLocalCurrencyPayer);
        }
        require(transfer.netLocalCurrencyLiquidator >= 0);
        return (
            transfer.netLocalCurrencyPayer,
            uint128(transfer.netLocalCurrencyLiquidator),
            transfer.collateralTransfer
        );
    }
    function liquidateBatch(
        address[] calldata accounts,
        uint16 localCurrency,
        uint16 collateralCurrency
    ) external {
        Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
        uint128[] memory amountRecollateralized = new uint128[](accounts.length);
        int256 totalLocal;
        uint128 totalCollateral;
        for (uint256 i; i < accounts.length; i++) {
            int256 local;
            uint128 collateral;
            (amountRecollateralized[i], local, collateral) = _liquidate(accounts[i], rateParam);
            totalLocal = totalLocal.add(local);
            totalCollateral = totalCollateral.add(collateral);
        }
        _finishLiquidateSettle(localCurrency, totalLocal);
        _finishLiquidateSettle(collateralCurrency, int256(totalCollateral).neg());
        emit LiquidateBatch(localCurrency, collateralCurrency, accounts, amountRecollateralized);
    }
    function liquidate(
        address account,
        uint16 localCurrency,
        uint16 collateralCurrency
    ) external {
        Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
        (uint128 amountRecollateralized, int256 totalLocal, uint128 totalCollateral) = _liquidate(account, rateParam);
        _finishLiquidateSettle(localCurrency, totalLocal);
        _finishLiquidateSettle(collateralCurrency, int256(totalCollateral).neg());
        emit Liquidate(localCurrency, collateralCurrency, account, amountRecollateralized);
    }
    function _liquidate(
        address payer,
        Liquidation.RateParameters memory rateParam
    ) internal returns (uint128, int256, uint128) {
        require(payer != msg.sender, "CANNOT_LIQUIDATE_SELF");
        Common.FreeCollateralFactors memory fc = _freeCollateralFactors(
            payer, 
            rateParam.localCurrency,
            rateParam.collateralCurrency
        );
        require(fc.aggregate < 0,  "CANNOT_LIQUIDATE_SUFFICIENT_COLLATERAL");
        int256 balance = cashBalances[rateParam.collateralCurrency][payer];
        Liquidation.TransferAmounts memory transfer = Liquidation.liquidate(
            payer,
            balance,
            fc,
            rateParam,
            address(Portfolios())
        );
        if (balance != transfer.payerCollateralBalance) {
            cashBalances[rateParam.collateralCurrency][payer] = transfer.payerCollateralBalance;
        }
        if (transfer.netLocalCurrencyPayer > 0) {
            cashBalances[rateParam.localCurrency][payer] = cashBalances[rateParam.localCurrency][payer].add(transfer.netLocalCurrencyPayer);
        }
        return (
            transfer.netLocalCurrencyPayer,
            transfer.netLocalCurrencyLiquidator,
            transfer.collateralTransfer
        );
    }
    function settlefCash(
        address payer,
        uint16 localCurrency,
        uint16 collateralCurrency,
        uint128 valueToSettle
    ) external {
        Common.FreeCollateralFactors memory fc = _freeCollateralFactors(payer, localCurrency, collateralCurrency);
        require(fc.aggregate >= 0, "INSUFFICIENT_FREE_COLLATERAL");
        if (valueToSettle == 0) return;
        int256 payerLocalBalance = cashBalances[localCurrency][payer];
        require(payerLocalBalance <= int256(valueToSettle).neg(), "INCORRECT_CASH_BALANCE");
        require(!_hasCollateral(payer), "ACCOUNT_HAS_COLLATERAL");
        int256 netCollateralCurrencyLiquidator;
        uint128 netLocalCurrencyPayer;
        if (localCurrency == collateralCurrency) {
            require(isValidCurrency(localCurrency), "INVALID_CURRENCY");
            (uint128 shortfall, uint128 liquidatorPayment) = Portfolios().raiseCurrentCashViaCashReceiver(
                payer,
                msg.sender,
                localCurrency,
                valueToSettle
            );
            netLocalCurrencyPayer = valueToSettle.sub(shortfall);
            cashBalances[localCurrency][payer] = cashBalances[localCurrency][payer].add(netLocalCurrencyPayer);
            _finishLiquidateSettle(localCurrency, liquidatorPayment);
        } else {
            Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
            (netCollateralCurrencyLiquidator, netLocalCurrencyPayer) = Liquidation.settlefCash(
                payer,
                msg.sender,
                valueToSettle,
                fc.collateralNetAvailable,
                rateParam,
                address(Portfolios())
            );
            cashBalances[localCurrency][payer] = cashBalances[localCurrency][payer].add(netLocalCurrencyPayer);
            _finishLiquidateSettle(localCurrency, netLocalCurrencyPayer);
            _finishLiquidateSettle(collateralCurrency, netCollateralCurrencyLiquidator);
        }
        emit SettleCash(localCurrency, collateralCurrency, payer, netLocalCurrencyPayer);
    }
    function liquidatefCash(
        address payer,
        uint16 localCurrency,
        uint16 collateralCurrency
    ) external {
        Common.FreeCollateralFactors memory fc = _freeCollateralFactors(payer, localCurrency, collateralCurrency);
        require(!_hasCollateral(payer), "ACCOUNT_HAS_COLLATERAL");
        require(fc.aggregate < 0, "CANNOT_LIQUIDATE_SUFFICIENT_COLLATERAL");
        Liquidation.RateParameters memory rateParam = _validateCurrencies(localCurrency, collateralCurrency);
        (int256 netCollateralCurrencyLiquidator, uint128 netLocalCurrencyPayer) = Liquidation.liquidatefCash(
            payer,
            msg.sender,
            fc.aggregate,
            fc.localNetAvailable,
            fc.collateralNetAvailable,
            rateParam,
            address(Portfolios())
        );
        int256 payerLocalBalance = cashBalances[localCurrency][payer];
        cashBalances[localCurrency][payer] = payerLocalBalance.add(netLocalCurrencyPayer);
        _finishLiquidateSettle(localCurrency, netLocalCurrencyPayer);
        _finishLiquidateSettle(collateralCurrency, netCollateralCurrencyLiquidator);
        emit Liquidate(localCurrency, collateralCurrency, payer, netLocalCurrencyPayer);
    }
    function settleReserve(
        address account,
        uint16 localCurrency
    ) external {
        require(!_hasCollateral(account), "ACCOUNT_HAS_COLLATERAL");
        require(_hasNoAssets(account), "ACCOUNT_HAS_COLLATERAL");
        int256 accountLocalBalance = cashBalances[localCurrency][account];
        int256 reserveLocalBalance = cashBalances[localCurrency][G_RESERVE_ACCOUNT];
        require(accountLocalBalance < 0, "INCORRECT_CASH_BALANCE");
        if (accountLocalBalance.neg() < reserveLocalBalance) {
            cashBalances[localCurrency][account] = 0;
            cashBalances[localCurrency][G_RESERVE_ACCOUNT] = reserveLocalBalance.subNoNeg(accountLocalBalance.neg());
        } else {
            cashBalances[localCurrency][account] = accountLocalBalance.add(reserveLocalBalance);
            cashBalances[localCurrency][G_RESERVE_ACCOUNT] = 0;
        }
    }
    function _validateCurrencies(
        uint16 localCurrency,
        uint16 collateralCurrency
    ) internal view returns (Liquidation.RateParameters memory) {
        require(isValidCurrency(localCurrency), "INVALID_CURRENCY");
        require(isValidCurrency(collateralCurrency), "INVALID_CURRENCY");
        require(localCurrency != collateralCurrency, "INVALID_CURRENCY");
        ExchangeRate.Rate memory baseER = exchangeRateOracles[localCurrency][0];
        ExchangeRate.Rate memory quoteER;
        if (collateralCurrency != 0) {
            quoteER = exchangeRateOracles[collateralCurrency][0];
        }
        uint256 rate = ExchangeRate._exchangeRate(baseER, quoteER, collateralCurrency);
        return Liquidation.RateParameters(
            rate,
            localCurrency,
            collateralCurrency,
            currencyIdToDecimals[localCurrency],
            currencyIdToDecimals[collateralCurrency],
            baseER
        );
    }
    function _finishLiquidateSettle(
        uint16 currency,
        int256 netAmount
    ) internal {
        address token = currencyIdToAddress[currency];
        if (netAmount > 0) {
            TokenOptions memory options = tokenOptions[token];
            if (options.hasTransferFee) {
                cashBalances[currency][msg.sender] = cashBalances[currency][msg.sender].subNoNeg(netAmount);
                require(_freeCollateral(msg.sender) >= 0, "INSUFFICIENT_FREE_COLLATERAL");
            } else {
                _tokenDeposit(token, msg.sender, uint128(netAmount), options);
            }
        } else if (netAmount < 0) {
            _tokenWithdraw(token, msg.sender, uint128(netAmount.neg()));
        }
    }
    function _freeCollateral(address account) internal returns (int256) {
        return Portfolios().freeCollateralAggregateOnly(account);
    }
    function _freeCollateralFactors(
        address account,
        uint16 localCurrency,
        uint16 collateralCurrency
    ) internal returns (Common.FreeCollateralFactors memory) {
        return Portfolios().freeCollateralFactors(account, localCurrency, collateralCurrency);
    }
    function _hasCollateral(address account) internal view returns (bool) {
        for (uint256 i; i <= maxCurrencyId; i++) {
            if (cashBalances[uint16(i)][account] > 0) {
                return true;
            }
        }
        return false;
    }
    function _hasNoAssets(address account) internal view returns (bool) {
        Common.Asset[] memory portfolio = Portfolios().getAssets(account);
        for (uint256 i; i < portfolio.length; i++) {
            if (Common.isReceiver(portfolio[i].assetType)) {
                return false;
            }
        }
        return true;
    }
}