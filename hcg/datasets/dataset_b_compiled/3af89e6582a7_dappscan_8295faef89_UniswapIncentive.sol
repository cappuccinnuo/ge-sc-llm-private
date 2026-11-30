pragma solidity 0.6.2;
pragma experimental ABIEncoderV2;
library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } function toUint256(int256 value) internal pure returns (uint256) { require(value >= 0, "SafeCast: value must be positive"); return uint256(value); } function toInt128(int256 value) internal pure returns (int128) { require(value >= -2**127 && value < 2**127, "SafeCast: value doesn\'t fit in 128 bits"); return int128(value); } function toInt64(int256 value) internal pure returns (int64) { require(value >= -2**63 && value < 2**63, "SafeCast: value doesn\'t fit in 64 bits"); return int64(value); } function toInt32(int256 value) internal pure returns (int32) { require(value >= -2**31 && value < 2**31, "SafeCast: value doesn\'t fit in 32 bits"); return int32(value); } function toInt16(int256 value) internal pure returns (int16) { require(value >= -2**15 && value < 2**15, "SafeCast: value doesn\'t fit in 16 bits"); return int16(value); } function toInt8(int256 value) internal pure returns (int8) { require(value >= -2**7 && value < 2**7, "SafeCast: value doesn\'t fit in 8 bits"); return int8(value); } function toInt256(uint256 value) internal pure returns (int256) { require(value < 2**255, "SafeCast: value doesn't fit in an int256"); return int256(value); } } library Math { function max(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function average(uint256 a, uint256 b) internal pure returns (uint256) { return (a / 2) + (b / 2) + ((a % 2 + b % 2) / 2); } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } interface IIncentive { function incentivize( address sender, address receiver, address operator, uint amount ) external; } library SafeMathCopy { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } }   library Decimal { using SafeMathCopy for uint256; uint256 private constant BASE = 10**18; struct D256 { uint256 value; } function zero() internal pure returns (D256 memory) { return D256({ value: 0 }); } function one() internal pure returns (D256 memory) { return D256({ value: BASE }); } function from( uint256 a ) internal pure returns (D256 memory) { return D256({ value: a.mul(BASE) }); } function ratio( uint256 a, uint256 b ) internal pure returns (D256 memory) { return D256({ value: getPartial(a, BASE, b) }); } function add( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.add(b.mul(BASE)) }); } function sub( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.mul(BASE)) }); } function sub( D256 memory self, uint256 b, string memory reason ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.mul(BASE), reason) }); } function mul( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.mul(b) }); } function div( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.div(b) }); } function pow( D256 memory self, uint256 b ) internal pure returns (D256 memory) { if (b == 0) { return from(1); } D256 memory temp = D256({ value: self.value }); for (uint256 i = 1; i < b; i++) { temp = mul(temp, self); } return temp; } function add( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: self.value.add(b.value) }); } function sub( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.value) }); } function sub( D256 memory self, D256 memory b, string memory reason ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.value, reason) }); } function mul( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: getPartial(self.value, b.value, BASE) }); } function div( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: getPartial(self.value, BASE, b.value) }); } function equals(D256 memory self, D256 memory b) internal pure returns (bool) { return self.value == b.value; } function greaterThan(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) == 2; } function lessThan(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) == 0; } function greaterThanOrEqualTo(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) > 0; } function lessThanOrEqualTo(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) < 2; } function isZero(D256 memory self) internal pure returns (bool) { return self.value == 0; } function asUint256(D256 memory self) internal pure returns (uint256) { return self.value.div(BASE); } function getPartial( uint256 target, uint256 numerator, uint256 denominator ) private pure returns (uint256) { return target.mul(numerator).div(denominator); } function compareTo( D256 memory a, D256 memory b ) private pure returns (uint256) { if (a.value == b.value) { return 1; } return a.value > b.value ? 2 : 0; } }   interface IUniswapIncentive is IIncentive { event TimeWeightUpdate(uint _weight, bool _active); event GrowthRateUpdate(uint _growthRate); event ExemptAddressUpdate(address indexed _account, bool _isExempt); event SellAllowedAddressUpdate(address indexed _account, bool _isSellAllowed); function setExemptAddress(address account, bool isExempt) external; function setSellAllowlisted(address account, bool isAllowed) external; function setTimeWeightGrowth(uint32 growthRate) external; function setTimeWeight(uint32 weight, uint32 growth, bool active) external; function isIncentiveParity() external view returns (bool); function isExemptAddress(address account) external view returns (bool); function isSellAllowlisted(address account) external view returns (bool); function TIME_WEIGHT_GRANULARITY() external view returns(uint32); function getGrowthRate() external view returns (uint32); function getTimeWeight() external view returns (uint32); function isTimeWeightActive() external view returns (bool); function getBuyIncentive(uint amount) external view returns( uint incentive, uint32 weight, Decimal.D256 memory initialDeviation, Decimal.D256 memory finalDeviation ); function getSellPenalty(uint amount) external view returns( uint penalty, Decimal.D256 memory initialDeviation, Decimal.D256 memory finalDeviation ); } library SafeMath32 { function add(uint32 a, uint32 b) internal pure returns (uint32) { uint32 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint32 a, uint32 b) internal pure returns (uint32) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint32 a, uint32 b, string memory errorMessage) internal pure returns (uint32) { require(b <= a, errorMessage); uint32 c = a - b; return c; } } library Babylonian { function sqrt(uint y) internal pure returns (uint z) { if (y > 3) { z = y; uint x = y / 2 + 1; while (x < z) { z = x; x = (y / x + x) / 2; } } else if (y != 0) { z = 1; } } }   interface IOracle { event KillSwitchUpdate(bool _killSwitch); event Update(uint _peg); function update() external returns (bool); function setKillSwitch(bool _killSwitch) external; function read() external view returns (Decimal.D256 memory, bool); function killSwitch() external view returns (bool); }   interface IOracleRef { event OracleUpdate(address indexed _oracle); function updateOracle() external returns(bool); function setOracle(address _oracle) external; function oracle() external view returns(IOracle); function peg() external view returns(Decimal.D256 memory); function invert(Decimal.D256 calldata price) external pure returns(Decimal.D256 memory); } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IFei is IERC20 { event Minting(address indexed _to, address indexed _minter, uint _amount); event Burning(address indexed _to, address indexed _burner, uint _amount); event IncentiveContractUpdate(address indexed _incentivized, address indexed _incentiveContract); function burn(uint amount) external; function burnFrom(address account, uint amount) external; function mint(address account, uint amount) external; function setIncentiveContract(address account, address incentive) external; function incentiveContract(address account) external view returns(address); }   interface IPermissions { function createRole(bytes32 role, bytes32 adminRole) external; function grantMinter(address minter) external; function grantBurner(address burner) external; function grantPCVController(address pcvController) external; function grantGovernor(address governor) external; function grantRevoker(address revoker) external; function revokeMinter(address minter) external; function revokeBurner(address burner) external; function revokePCVController(address pcvController) external; function revokeGovernor(address governor) external; function revokeRevoker(address revoker) external; function revokeOverride(bytes32 role, address account) external; function isBurner(address _address) external view returns (bool); function isMinter(address _address) external view returns (bool); function isGovernor(address _address) external view returns (bool); function isRevoker(address _address) external view returns (bool); function isPCVController(address _address) external view returns (bool); }   interface ICore is IPermissions { event FeiUpdate(address indexed _fei); event TribeAllocation(address indexed _to, uint _amount); event GenesisPeriodComplete(uint _timestamp); function setFei(address token) external; function setGenesisGroup(address _genesisGroup) external; function allocateTribe(address to, uint amount) external; function completeGenesisGroup() external; function fei() external view returns (IFei); function tribe() external view returns (IERC20); function genesisGroup() external view returns(address); function hasGenesisGroupCompleted() external view returns(bool); }   interface ICoreRef { event CoreUpdate(address indexed _core); function setCore(address core) external; function core() external view returns (ICore); function fei() external view returns (IFei); function tribe() external view returns (IERC20); function feiBalance() external view returns(uint); function tribeBalance() external view returns(uint); }   abstract contract CoreRef is ICoreRef { ICore private _core; constructor(address core) public { _core = ICore(core); } modifier ifMinterSelf() { if (_core.isMinter(address(this))) { _; } } modifier ifBurnerSelf() { if (_core.isBurner(address(this))) { _; } } modifier onlyMinter() { require(_core.isMinter(msg.sender), "CoreRef: Caller is not a minter"); _; } modifier onlyBurner() { require(_core.isBurner(msg.sender), "CoreRef: Caller is not a burner"); _; } modifier onlyPCVController() { require(_core.isPCVController(msg.sender), "CoreRef: Caller is not a PCV controller"); _; } modifier onlyGovernor() { require(_core.isGovernor(msg.sender), "CoreRef: Caller is not a governor"); _; } modifier onlyFei() { require(msg.sender == address(fei()), "CoreRef: Caller is not FEI"); _; } modifier onlyGenesisGroup() { require(msg.sender == _core.genesisGroup(), "CoreRef: Caller is not GenesisGroup"); _; } modifier postGenesis() { require(_core.hasGenesisGroupCompleted(), "CoreRef: Still in Genesis Period"); _; } function setCore(address core) external override onlyGovernor { _core = ICore(core); emit CoreUpdate(core); } function core() public view override returns(ICore) { return _core; } function fei() public view override returns(IFei) { return _core.fei(); } function tribe() public view override returns(IERC20) { return _core.tribe(); } function feiBalance() public view override returns (uint) { return fei().balanceOf(address(this)); } function tribeBalance() public view override returns (uint) { return tribe().balanceOf(address(this)); } function _burnFeiHeld() internal { fei().burn(feiBalance()); } function _mintFei(uint amount) internal { fei().mint(address(this), amount); } }   abstract contract OracleRef is IOracleRef, CoreRef { using Decimal for Decimal.D256; IOracle public override oracle; constructor(address _core, address _oracle) public CoreRef(_core) { _setOracle(_oracle); } function setOracle(address _oracle) external override onlyGovernor { _setOracle(_oracle); emit OracleUpdate(_oracle); } function invert(Decimal.D256 memory price) public override pure returns(Decimal.D256 memory) { return Decimal.one().div(price); } function updateOracle() public override returns(bool) { return oracle.update(); } function peg() public override view returns(Decimal.D256 memory) { (Decimal.D256 memory _peg, bool valid) = oracle.read(); require(valid, "OracleRef: oracle invalid"); return _peg; } function _setOracle(address _oracle) internal { oracle = IOracle(_oracle); } } interface IUniswapV2Router01 { function factory() external pure returns (address); function WETH() external pure returns (address); function addLiquidity( address tokenA, address tokenB, uint amountADesired, uint amountBDesired, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB, uint liquidity); function addLiquidityETH( address token, uint amountTokenDesired, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external payable returns (uint amountToken, uint amountETH, uint liquidity); function removeLiquidity( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB); function removeLiquidityETH( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountToken, uint amountETH); function removeLiquidityWithPermit( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountA, uint amountB); function removeLiquidityETHWithPermit( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountToken, uint amountETH); function swapExactTokensForTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapTokensForExactTokens( uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapExactETHForTokens(uint amountOutMin, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function swapTokensForExactETH(uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapExactTokensForETH(uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapETHForExactTokens(uint amountOut, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function quote(uint amountA, uint reserveA, uint reserveB) external pure returns (uint amountB); function getAmountOut(uint amountIn, uint reserveIn, uint reserveOut) external pure returns (uint amountOut); function getAmountIn(uint amountOut, uint reserveIn, uint reserveOut) external pure returns (uint amountIn); function getAmountsOut(uint amountIn, address[] calldata path) external view returns (uint[] memory amounts); function getAmountsIn(uint amountOut, address[] calldata path) external view returns (uint[] memory amounts); } interface IUniswapV2Router02 is IUniswapV2Router01 { function removeLiquidityETHSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountETH); function removeLiquidityETHWithPermitSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountETH); function swapExactTokensForTokensSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; function swapExactETHForTokensSupportingFeeOnTransferTokens( uint amountOutMin, address[] calldata path, address to, uint deadline ) external payable; function swapExactTokensForETHSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; } interface IUniswapV2Pair { event Approval(address indexed owner, address indexed spender, uint value); event Transfer(address indexed from, address indexed to, uint value); function name() external pure returns (string memory); function symbol() external pure returns (string memory); function decimals() external pure returns (uint8); function totalSupply() external view returns (uint); function balanceOf(address owner) external view returns (uint); function allowance(address owner, address spender) external view returns (uint); function approve(address spender, uint value) external returns (bool); function transfer(address to, uint value) external returns (bool); function transferFrom(address from, address to, uint value) external returns (bool); function DOMAIN_SEPARATOR() external view returns (bytes32); function PERMIT_TYPEHASH() external pure returns (bytes32); function nonces(address owner) external view returns (uint); function permit(address owner, address spender, uint value, uint deadline, uint8 v, bytes32 r, bytes32 s) external; event Mint(address indexed sender, uint amount0, uint amount1); event Burn(address indexed sender, uint amount0, uint amount1, address indexed to); event Swap( address indexed sender, uint amount0In, uint amount1In, uint amount0Out, uint amount1Out, address indexed to ); event Sync(uint112 reserve0, uint112 reserve1); function MINIMUM_LIQUIDITY() external pure returns (uint); function factory() external view returns (address); function token0() external view returns (address); function token1() external view returns (address); function getReserves() external view returns (uint112 reserve0, uint112 reserve1, uint32 blockTimestampLast); function price0CumulativeLast() external view returns (uint); function price1CumulativeLast() external view returns (uint); function kLast() external view returns (uint); function mint(address to) external returns (uint liquidity); function burn(address to) external returns (uint amount0, uint amount1); function swap(uint amount0Out, uint amount1Out, address to, bytes calldata data) external; function skim(address to) external; function sync() external; function initialize(address, address) external; }   interface IUniRef { event PairUpdate(address indexed _pair); function setPair(address _pair) external; function router() external view returns(IUniswapV2Router02); function pair() external view returns(IUniswapV2Pair); function token() external view returns(address); function getReserves() external view returns (uint feiReserves, uint tokenReserves); function liquidityOwned() external view returns (uint); }   abstract contract UniRef is IUniRef, OracleRef { using Decimal for Decimal.D256; using Babylonian for uint; IUniswapV2Router02 public override router; IUniswapV2Pair public override pair; constructor(address _core, address _pair, address _router, address _oracle) public OracleRef(_core, _oracle) { setupPair(_pair); router = IUniswapV2Router02(_router); approveToken(address(fei())); approveToken(token()); approveToken(_pair); } function setPair(address _pair) external override onlyGovernor { setupPair(_pair); approveToken(token()); approveToken(_pair); } function token() public override view returns (address) { address token0 = pair.token0(); if (address(fei()) == token0) { return pair.token1(); } return token0; } function getReserves() public override view returns (uint feiReserves, uint tokenReserves) { address token0 = pair.token0(); (uint reserve0, uint reserve1,) = pair.getReserves(); (feiReserves, tokenReserves) = address(fei()) == token0 ? (reserve0, reserve1) : (reserve1, reserve0); uint feiBalance = fei().balanceOf(address(pair)); if(feiBalance > feiReserves) { feiReserves = feiBalance; } return (feiReserves, tokenReserves); } function liquidityOwned() public override view returns (uint) { return pair.balanceOf(address(this)); } function ratioOwned() internal view returns (Decimal.D256 memory) { uint balance = liquidityOwned(); uint total = pair.totalSupply(); return Decimal.ratio(balance, total); } function isBelowPeg(Decimal.D256 memory peg) internal view returns (bool) { (Decimal.D256 memory price,,) = getUniswapPrice(); return peg.lessThan(price); } function approveToken(address _token) internal { IERC20(_token).approve(address(router), uint(-1)); } function setupPair(address _pair) internal { pair = IUniswapV2Pair(_pair); emit PairUpdate(_pair); } function isPair(address account) internal view returns(bool) { return address(pair) == account; } function getAmountToPeg( uint reserveTarget, uint reserveOther, Decimal.D256 memory peg ) internal pure returns (uint) { uint radicand = peg.mul(reserveTarget).mul(reserveOther).asUint256(); uint root = radicand.sqrt(); if (root > reserveTarget) { return root - reserveTarget; } return reserveTarget - root; } function getAmountToPegFei() internal view returns (uint) { (uint feiReserves, uint tokenReserves) = getReserves(); return getAmountToPeg(feiReserves, tokenReserves, peg()); } function getAmountToPegOther() internal view returns (uint) { (uint feiReserves, uint tokenReserves) = getReserves(); return getAmountToPeg(tokenReserves, feiReserves, invert(peg())); } function getUniswapPrice() internal view returns( Decimal.D256 memory, uint reserveFei, uint reserveOther ) { (reserveFei, reserveOther) = getReserves(); return (Decimal.ratio(reserveFei, reserveOther), reserveFei, reserveOther); } function getFinalPrice( int256 amountFei, uint reserveFei, uint reserveOther ) internal pure returns (Decimal.D256 memory) { uint k = reserveFei * reserveOther; uint adjustedReserveFei = uint(int256(reserveFei) + amountFei); uint adjustedReserveOther = k / adjustedReserveFei; return Decimal.ratio(adjustedReserveFei, adjustedReserveOther); } function getPriceDeviations(int256 amountIn) internal view returns ( Decimal.D256 memory initialDeviation, Decimal.D256 memory finalDeviation ) { (Decimal.D256 memory price, uint reserveFei, uint reserveOther) = getUniswapPrice(); initialDeviation = calculateDeviation(price, peg()); Decimal.D256 memory finalPrice = getFinalPrice(amountIn, reserveFei, reserveOther); finalDeviation = calculateDeviation(finalPrice, peg()); return (initialDeviation, finalDeviation); } function getDistanceToPeg() internal view returns(Decimal.D256 memory distance) { (Decimal.D256 memory price, , ) = getUniswapPrice(); return calculateDeviation(price, peg()); } function calculateDeviation( Decimal.D256 memory price, Decimal.D256 memory peg ) internal pure returns (Decimal.D256 memory) { if (price.lessThanOrEqualTo(peg)) { return Decimal.zero(); } Decimal.D256 memory delta = price.sub(peg, "UniRef: price exceeds peg"); return delta.div(peg); } }






contract UniswapIncentive is IUniswapIncentive, UniRef {
	using Decimal for Decimal.D256;
    using SafeMath32 for uint32;
    using SafeMath for uint;
    using SafeCast for uint;
    struct TimeWeightInfo {
        uint32 blockNo;
        uint32 weight;
        uint32 growthRate;
        bool active;
    }
    TimeWeightInfo private timeWeightInfo;
    uint32 public constant override TIME_WEIGHT_GRANULARITY = 100_000;
    mapping(address => bool) private _exempt;
    mapping(address => bool) private _allowlist;
	constructor(
        address _core, 
        address _oracle, 
        address _pair, 
        address _router,
        uint32 _growthRate
    ) public UniRef(_core, _pair, _router, _oracle) {
        _setTimeWeight(0, _growthRate, false);    
    }
    function incentivize(
    	address sender, 
    	address receiver, 
    	address operator, 
    	uint amountIn
    ) external override onlyFei {
        updateOracle();
    	if (isPair(sender)) {
    		incentivizeBuy(receiver, amountIn);
    	}
    	if (isPair(receiver)) {
            require(isSellAllowlisted(sender) || isSellAllowlisted(operator), "UniswapIncentive: Blocked Fei sender or operator");
    		incentivizeSell(sender, amountIn);
    	}
    }
    function setExemptAddress(address account, bool isExempt) external override onlyGovernor {
    	_exempt[account] = isExempt;
        emit ExemptAddressUpdate(account, isExempt);
    }
    function setSellAllowlisted(address account, bool isAllowed) external override onlyGovernor {
        _allowlist[account] = isAllowed;
        emit SellAllowedAddressUpdate(account, isAllowed);
    }
    function setTimeWeightGrowth(uint32 growthRate) external override onlyGovernor {
        TimeWeightInfo memory tw = timeWeightInfo;
        timeWeightInfo = TimeWeightInfo(tw.blockNo, tw.weight, growthRate, tw.active);
        emit GrowthRateUpdate(growthRate);
    }
    function setTimeWeight(uint32 weight, uint32 growth, bool active) external override onlyGovernor {
        _setTimeWeight(weight, growth, active);
    }
    function getGrowthRate() public view override returns (uint32) {
        return timeWeightInfo.growthRate;
    }
    function getTimeWeight() public view override returns (uint32) {
        TimeWeightInfo memory tw = timeWeightInfo;
        if (!tw.active) {
            return 0;
        }
        uint32 blockDelta = block.number.toUint32().sub(tw.blockNo);
        return tw.weight.add(blockDelta * tw.growthRate);
    }
    function isTimeWeightActive() public view override returns (bool) {
    	return timeWeightInfo.active;
    }
    function isExemptAddress(address account) public view override returns (bool) {
    	return _exempt[account];
    }
    function isSellAllowlisted(address account) public view override returns(bool) {
        return _allowlist[account];
    }
    function isIncentiveParity() public view override returns (bool) {
        uint32 weight = getTimeWeight();
        require(weight != 0, "UniswapIncentive: Incentive zero or not active");
        (Decimal.D256 memory price,,) = getUniswapPrice();
        Decimal.D256 memory deviation = calculateDeviation(price, peg());
        require(!deviation.equals(Decimal.zero()), "UniswapIncentive: Price already at or above peg");
        Decimal.D256 memory incentive = calculateBuyIncentiveMultiplier(deviation, weight);
        Decimal.D256 memory penalty = calculateSellPenaltyMultiplier(deviation);
        return incentive.equals(penalty);
    }
    function getBuyIncentive(uint amount) public view override returns(
        uint incentive, 
        uint32 weight,
        Decimal.D256 memory initialDeviation,
        Decimal.D256 memory finalDeviation
    ) {
        (initialDeviation, finalDeviation) = getPriceDeviations(-1 * int256(amount));
        weight = getTimeWeight();
        if (initialDeviation.equals(Decimal.zero())) {
            return (0, weight, initialDeviation, finalDeviation);
        }
        uint incentivizedAmount = amount;
        if (finalDeviation.equals(Decimal.zero())) {
            incentivizedAmount = getAmountToPegFei();
        }
        Decimal.D256 memory multiplier = calculateBuyIncentiveMultiplier(initialDeviation, weight);
        incentive = multiplier.mul(incentivizedAmount).asUint256();
        return (incentive, weight, initialDeviation, finalDeviation);
    }
    function getSellPenalty(uint amount) public view override returns(
        uint penalty, 
        Decimal.D256 memory initialDeviation,
        Decimal.D256 memory finalDeviation
    ) {
        (initialDeviation, finalDeviation) = getPriceDeviations(int256(amount));
        if (finalDeviation.equals(Decimal.zero())) {
            return (0, initialDeviation, finalDeviation);
        }
        uint incentivizedAmount = amount;
        if (initialDeviation.equals(Decimal.zero())) {
            uint amountToPeg = getAmountToPegFei();
            incentivizedAmount = amount.sub(amountToPeg, "UniswapIncentive: Underflow");
        }
        Decimal.D256 memory multiplier = calculateSellPenaltyMultiplier(finalDeviation); 
        penalty = multiplier.mul(incentivizedAmount).asUint256(); 
        return (penalty, initialDeviation, finalDeviation);   
    }
    function incentivizeBuy(address target, uint amountIn) internal ifMinterSelf {
    	if (isExemptAddress(target)) {
    		return;
    	}
        (uint incentive, uint32 weight,
        Decimal.D256 memory initialDeviation, 
        Decimal.D256 memory finalDeviation) = getBuyIncentive(amountIn);
        updateTimeWeight(initialDeviation, finalDeviation, weight);
        if (incentive != 0) {
            fei().mint(target, incentive);         
        }
    }
    function incentivizeSell(address target, uint amount) internal ifBurnerSelf {
    	if (isExemptAddress(target)) {
    		return;
    	}
        (uint penalty, Decimal.D256 memory initialDeviation,
        Decimal.D256 memory finalDeviation) = getSellPenalty(amount);
        uint32 weight = getTimeWeight();
        updateTimeWeight(initialDeviation, finalDeviation, weight);
        if (penalty != 0) {
            fei().burnFrom(target, penalty);
        }
    }
    function calculateBuyIncentiveMultiplier(
        Decimal.D256 memory deviation,
        uint32 weight
    ) internal pure returns (Decimal.D256 memory) {
        Decimal.D256 memory correspondingPenalty = calculateSellPenaltyMultiplier(deviation);
        Decimal.D256 memory buyMultiplier = deviation.mul(uint(weight)).div(uint(TIME_WEIGHT_GRANULARITY));
        if (correspondingPenalty.lessThan(buyMultiplier)) {
            return correspondingPenalty;
        }
        return buyMultiplier;
    }
    function calculateSellPenaltyMultiplier(
        Decimal.D256 memory deviation
    ) internal pure returns (Decimal.D256 memory) {
        return deviation.mul(deviation).mul(100);  
    }
    function updateTimeWeight (
        Decimal.D256 memory initialDeviation, 
        Decimal.D256 memory finalDeviation, 
        uint32 currentWeight
    ) internal {
        if (finalDeviation.equals(Decimal.zero())) {
            _setTimeWeight(0, getGrowthRate(), false);
            return;
        } 
        if (initialDeviation.equals(Decimal.zero())) {
            _setTimeWeight(0, getGrowthRate(), true);
            return;
        }
        uint updatedWeight = uint(currentWeight);
        if (initialDeviation.greaterThan(finalDeviation)) {
            Decimal.D256 memory remainingRatio = finalDeviation.div(initialDeviation);
            updatedWeight = remainingRatio.mul(uint(currentWeight)).asUint256();
        }
        uint maxWeight = finalDeviation.mul(100).mul(uint(TIME_WEIGHT_GRANULARITY)).asUint256();  
        updatedWeight = Math.min(updatedWeight, maxWeight);
        _setTimeWeight(updatedWeight.toUint32(), getGrowthRate(), true);
    }
    function _setTimeWeight(uint32 weight, uint32 growthRate, bool active) internal {
        uint32 currentGrowth = getGrowthRate();
        uint32 blockNo = block.number.toUint32();
        timeWeightInfo = TimeWeightInfo(blockNo, weight, growthRate, active);
        emit TimeWeightUpdate(weight, active);   
        if (currentGrowth != growthRate) {
            emit GrowthRateUpdate(growthRate);
        }
    }
}