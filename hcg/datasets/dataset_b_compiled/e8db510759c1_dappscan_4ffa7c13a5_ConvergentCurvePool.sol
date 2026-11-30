pragma solidity ^0.7.0;
pragma experimental ABIEncoderV2;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IERC20Decimals is IERC20 { function decimals() external view returns (uint8); } library LogExpMath { int256 constant DECIMALS = 1e18; int256 constant DOUBLE_DECIMALS = DECIMALS * DECIMALS; int256 constant PRECISION = 10**20; int256 constant DOUBLE_PRECISION = PRECISION * PRECISION; int256 constant PRECISION_LOG_UNDER_BOUND = DECIMALS - 10**17; int256 constant PRECISION_LOG_UPPER_BOUND = DECIMALS + 10**17; int256 constant EXPONENT_LB = -41446531673892822312; int256 constant EXPONENT_UB = 130700829182905140221; uint256 constant MILD_EXPONENT_BOUND = 2**254 / uint256(PRECISION); int256 constant x0 = 128000000000000000000; int256 constant a0 = 38877084059945950922200000000000000000000000000000000000; int256 constant x1 = 64000000000000000000; int256 constant a1 = 6235149080811616882910000000; int256 constant x2 = 3200000000000000000000; int256 constant a2 = 7896296018268069516100000000000000; int256 constant x3 = 1600000000000000000000; int256 constant a3 = 888611052050787263676000000; int256 constant x4 = 800000000000000000000; int256 constant a4 = 298095798704172827474000; int256 constant x5 = 400000000000000000000; int256 constant a5 = 5459815003314423907810; int256 constant x6 = 200000000000000000000; int256 constant a6 = 738905609893065022723; int256 constant x7 = 100000000000000000000; int256 constant a7 = 271828182845904523536; int256 constant x8 = 50000000000000000000; int256 constant a8 = 164872127070012814685; int256 constant x9 = 25000000000000000000; int256 constant a9 = 128402541668774148407; int256 constant x10 = 12500000000000000000; int256 constant a10 = 113314845306682631683; int256 constant x11 = 6250000000000000000; int256 constant a11 = 106449445891785942956; function n_exp(int256 x) internal pure returns (int256) { require(x >= EXPONENT_LB && x <= EXPONENT_UB, "OUT_OF_BOUNDS"); if (x < 0) return (DOUBLE_DECIMALS / n_exp(-x)); int256 ans = PRECISION; int256 last = 1; if (x >= x0) { last = a0; x -= x0; } if (x >= x1) { last *= a1; x -= x1; } x *= 100; if (x >= x2) { ans = (ans * a2) / PRECISION; x -= x2; } if (x >= x3) { ans = (ans * a3) / PRECISION; x -= x3; } if (x >= x4) { ans = (ans * a4) / PRECISION; x -= x4; } if (x >= x5) { ans = (ans * a5) / PRECISION; x -= x5; } if (x >= x6) { ans = (ans * a6) / PRECISION; x -= x6; } if (x >= x7) { ans = (ans * a7) / PRECISION; x -= x7; } if (x >= x8) { ans = (ans * a8) / PRECISION; x -= x8; } if (x >= x9) { ans = (ans * a9) / PRECISION; x -= x9; } int256 s = PRECISION; int256 t = x; s += t; t = ((t * x) / 2) / PRECISION; s += t; t = ((t * x) / 3) / PRECISION; s += t; t = ((t * x) / 4) / PRECISION; s += t; t = ((t * x) / 5) / PRECISION; s += t; t = ((t * x) / 6) / PRECISION; s += t; t = ((t * x) / 7) / PRECISION; s += t; t = ((t * x) / 8) / PRECISION; s += t; t = ((t * x) / 9) / PRECISION; s += t; t = ((t * x) / 10) / PRECISION; s += t; t = ((t * x) / 11) / PRECISION; s += t; t = ((t * x) / 12) / PRECISION; s += t; return (((ans * s) / PRECISION) * last) / 100; } function n_log(int256 a) internal pure returns (int256) { require(a > 0, "OUT_OF_BOUNDS"); if (a < DECIMALS) return (-n_log(DOUBLE_DECIMALS / a)); int256 ans = 0; if (a >= a0 * DECIMALS) { ans += x0; a /= a0; } if (a >= a1 * DECIMALS) { ans += x1; a /= a1; } a *= 100; ans *= 100; if (a >= a2) { ans += x2; a = (a * PRECISION) / a2; } if (a >= a3) { ans += x3; a = (a * PRECISION) / a3; } if (a >= a4) { ans += x4; a = (a * PRECISION) / a4; } if (a >= a5) { ans += x5; a = (a * PRECISION) / a5; } if (a >= a6) { ans += x6; a = (a * PRECISION) / a6; } if (a >= a7) { ans += x7; a = (a * PRECISION) / a7; } if (a >= a8) { ans += x8; a = (a * PRECISION) / a8; } if (a >= a9) { ans += x9; a = (a * PRECISION) / a9; } if (a >= a10) { ans += x10; a = (a * PRECISION) / a10; } if (a >= a11) { ans += x11; a = (a * PRECISION) / a11; } int256 z = (PRECISION * (a - PRECISION)) / (a + PRECISION); int256 s = z; int256 z_squared = (z * z) / PRECISION; int256 t = (z * z_squared) / PRECISION; s += t / 3; t = (t * z_squared) / PRECISION; s += t / 5; t = (t * z_squared) / PRECISION; s += t / 7; t = (t * z_squared) / PRECISION; s += t / 9; t = (t * z_squared) / PRECISION; s += t / 11; return (ans + 2 * s) / 100; } function pow(uint256 x, uint256 y) internal pure returns (uint256) { if (y == 0) { return uint256(DECIMALS); } if (x == 0) { return 0; } require(x < 2**255, "X_OUT_OF_BOUNDS"); require(y < MILD_EXPONENT_BOUND, "Y_OUT_OF_BOUNDS"); int256 x_int256 = int256(x); int256 y_int256 = int256(y); int256 logx_times_y; if (PRECISION_LOG_UNDER_BOUND < x_int256 && x_int256 < PRECISION_LOG_UPPER_BOUND) { int256 logbase = n_log_36(x_int256); logx_times_y = ((logbase / DECIMALS) * y_int256 + ((logbase % DECIMALS) * y_int256) / DECIMALS); } else { logx_times_y = n_log(x_int256) * y_int256; } require( EXPONENT_LB * DECIMALS <= logx_times_y && logx_times_y <= EXPONENT_UB * DECIMALS, "PRODUCT_OUT_OF_BOUNDS" ); logx_times_y /= DECIMALS; return uint256(n_exp(logx_times_y)); } function log(int256 arg, int256 base) internal pure returns (int256) { int256 logbase; if (PRECISION_LOG_UNDER_BOUND < base && base < PRECISION_LOG_UPPER_BOUND) { logbase = n_log_36(base); } else { logbase = n_log(base) * DECIMALS; } int256 logarg; if (PRECISION_LOG_UNDER_BOUND < arg && arg < PRECISION_LOG_UPPER_BOUND) { logarg = n_log_36(arg); } else { logarg = n_log(arg) * DECIMALS; } return (logarg * DECIMALS) / logbase; } function n_log_36(int256 a) private pure returns (int256) { a *= DECIMALS; int256 z = (DOUBLE_DECIMALS * (a - DOUBLE_DECIMALS)) / (a + DOUBLE_DECIMALS); int256 s = z; int256 z_squared = (z * z) / DOUBLE_DECIMALS; int256 t = (z * z_squared) / DOUBLE_DECIMALS; s += t / 3; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 5; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 7; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 9; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 11; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 13; t = (t * z_squared) / DOUBLE_DECIMALS; s += t / 15; return 2 * s; } } library FixedPoint { uint256 internal constant ONE = 1e18; uint256 internal constant MAX_POW_RELATIVE_ERROR = 10000; function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "ADD_OVERFLOW"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SUB_OVERFLOW"); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c0 = a * b; require(a == 0 || c0 / a == b, "MUL_OVERFLOW"); uint256 c1 = c0 + (ONE / 2); require(c1 >= c0, "MUL_OVERFLOW"); uint256 c2 = c1 / ONE; return c2; } function mulDown(uint256 a, uint256 b) internal pure returns (uint256) { uint256 product = a * b; require(a == 0 || product / a == b, "MUL_OVERFLOW"); return product / ONE; } function mulUp(uint256 a, uint256 b) internal pure returns (uint256) { uint256 product = a * b; require(a == 0 || product / a == b, "MUL_OVERFLOW"); if (product == 0) { return 0; } else { return ((product - 1) / ONE) + 1; } } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "ZERO_DIVISION"); uint256 c0 = a * ONE; require(a == 0 || c0 / a == ONE, "DIV_INTERNAL"); uint256 c1 = c0 + (b / 2); require(c1 >= c0, "DIV_INTERNAL"); uint256 c2 = c1 / b; return c2; } function divDown(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "ZERO_DIVISION"); if (a == 0) { return 0; } else { uint256 aInflated = a * ONE; require(aInflated / a == ONE, "DIV_INTERNAL"); return aInflated / b; } } function divUp(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "ZERO_DIVISION"); if (a == 0) { return 0; } else { uint256 aInflated = a * ONE; require(aInflated / a == ONE, "DIV_INTERNAL"); return ((aInflated - 1) / b) + 1; } } function pow(uint256 x, uint256 y) internal pure returns (uint256) { return LogExpMath.pow(x, y); } function powDown(uint256 x, uint256 y) internal pure returns (uint256) { uint256 result = LogExpMath.pow(x, y); if (result == 0) { return 0; } return sub(sub(result, mulDown(result, MAX_POW_RELATIVE_ERROR)), 1); } function powUp(uint256 x, uint256 y) internal pure returns (uint256) { uint256 result = LogExpMath.pow(x, y); return add(add(result, mulUp(result, MAX_POW_RELATIVE_ERROR)), 1); } function complement(uint256 x) internal pure returns (uint256) { return x >= ONE ? 0 : sub(ONE, x); } } interface IAuthorizer { function hasRole(bytes32 role, address account) external view returns (bool); } interface IFlashLoanReceiver { function receiveFlashLoan( IERC20[] calldata tokens, uint256[] calldata amounts, uint256[] calldata feeAmounts, bytes calldata receiverData ) external; } interface IAsset { }   interface IVault { function getAuthorizer() external view returns (IAuthorizer); function changeAuthorizer(IAuthorizer newAuthorizer) external; function hasAllowedRelayer(address user, address relayer) external view returns (bool); function changeRelayerAllowance(address relayer, bool allowed) external; struct AssetBalanceTransfer { IAsset asset; uint256 amount; address sender; address payable recipient; } struct TokenBalanceTransfer { IERC20 token; uint256 amount; address sender; address payable recipient; } function getInternalBalance(address user, IERC20[] memory tokens) external view returns (uint256[] memory); function depositToInternalBalance(AssetBalanceTransfer[] memory transfers) external payable; function withdrawFromInternalBalance(AssetBalanceTransfer[] memory transfers) external; function transferInternalBalance(TokenBalanceTransfer[] memory transfers) external; function transferToExternalBalance(TokenBalanceTransfer[] memory transfers) external; event InternalBalanceChanged(address indexed user, IERC20 indexed token, int256 delta); enum PoolSpecialization { GENERAL, MINIMAL_SWAP_INFO, TWO_TOKEN } function registerPool(PoolSpecialization specialization) external returns (bytes32); event PoolRegistered(bytes32 poolId); function getPool(bytes32 poolId) external view returns (address, PoolSpecialization); function registerTokens( bytes32 poolId, IERC20[] calldata tokens, address[] calldata assetManagers ) external; event TokensRegistered(bytes32 poolId, IERC20[] tokens, address[] assetManagers); function deregisterTokens(bytes32 poolId, IERC20[] calldata tokens) external; event TokensDeregistered(bytes32 poolId, IERC20[] tokens); function getPoolTokens(bytes32 poolId) external view returns (IERC20[] memory tokens, uint256[] memory balances); function getPoolTokenInfo(bytes32 poolId, IERC20 token) external view returns ( uint256 cash, uint256 managed, uint256 blockNumber, address assetManager ); function joinPool( bytes32 poolId, address sender, address recipient, IAsset[] memory assets, uint256[] memory maxAmountsIn, bool fromInternalBalance, bytes memory userData ) external payable; event PoolJoined( bytes32 indexed poolId, address indexed liquidityProvider, IERC20[] tokens, uint256[] amountsIn, uint256[] protocolFees ); function exitPool( bytes32 poolId, address sender, address payable recipient, IAsset[] memory assets, uint256[] memory minAmountsOut, bool toInternalBalance, bytes memory userData ) external; event PoolExited( bytes32 indexed poolId, address indexed liquidityProvider, IERC20[] tokens, uint256[] amountsOut, uint256[] protocolFees ); function batchSwapGivenIn( SwapIn[] calldata swaps, IAsset[] memory assets, FundManagement calldata funds, int256[] memory limits, uint256 deadline ) external payable returns (int256[] memory); struct SwapIn { bytes32 poolId; uint256 tokenInIndex; uint256 tokenOutIndex; uint256 amountIn; bytes userData; } function batchSwapGivenOut( SwapOut[] calldata swaps, IAsset[] memory assets, FundManagement calldata funds, int256[] memory limits, uint256 deadline ) external payable returns (int256[] memory); struct SwapOut { bytes32 poolId; uint256 tokenInIndex; uint256 tokenOutIndex; uint256 amountOut; bytes userData; } event Swap( bytes32 indexed poolId, IERC20 indexed tokenIn, IERC20 indexed tokenOut, uint256 tokensIn, uint256 tokensOut ); struct FundManagement { address sender; bool fromInternalBalance; address payable recipient; bool toInternalBalance; } function queryBatchSwap( SwapKind kind, SwapRequest[] memory swaps, IAsset[] memory assets, FundManagement memory funds ) external returns (int256[] memory assetDeltas); enum SwapKind { GIVEN_IN, GIVEN_OUT } struct SwapRequest { bytes32 poolId; uint256 tokenInIndex; uint256 tokenOutIndex; uint256 amount; bytes userData; } function flashLoan( IFlashLoanReceiver receiver, IERC20[] calldata tokens, uint256[] calldata amounts, bytes calldata receiverData ) external; struct AssetManagerTransfer { IERC20 token; uint256 amount; } function getPoolAssetManagers(bytes32 poolId, IERC20[] memory tokens) external view returns (address[] memory assetManagers); event PoolBalanceChanged(bytes32 indexed poolId, address indexed assetManager, IERC20 indexed token, int256 amount); function withdrawFromPoolBalance(bytes32 poolId, AssetManagerTransfer[] memory transfers) external; function depositToPoolBalance(bytes32 poolId, AssetManagerTransfer[] memory transfers) external; function updateManagedBalance(bytes32 poolId, AssetManagerTransfer[] memory transfers) external; function getProtocolFees() external view returns ( uint256 swapFee, uint256 withdrawFee, uint256 flashLoanFee ); function setProtocolFees( uint256 swapFee, uint256 withdrawFee, uint256 flashLoanFee ) external; function getCollectedFees(IERC20[] memory tokens) external view returns (uint256[] memory); function withdrawCollectedFees( IERC20[] calldata tokens, uint256[] calldata amounts, address recipient ) external; }   interface IBasePool { function onJoinPool( bytes32 poolId, address sender, address recipient, uint256[] calldata currentBalances, uint256 latestBlockNumberUsed, uint256 protocolSwapFee, bytes calldata userData ) external returns (uint256[] memory amountsIn, uint256[] memory dueProtocolFeeAmounts); function onExitPool( bytes32 poolId, address sender, address recipient, uint256[] calldata currentBalances, uint256 latestBlockNumberUsed, uint256 protocolSwapFee, bytes calldata userData ) external returns (uint256[] memory amountsOut, uint256[] memory dueProtocolFeeAmounts); function getRate() external view returns (uint256); } interface IPoolSwapStructs { struct SwapRequestGivenIn { IERC20 tokenIn; IERC20 tokenOut; uint256 amountIn; bytes32 poolId; uint256 latestBlockNumberUsed; address from; address to; bytes userData; } struct SwapRequestGivenOut { IERC20 tokenIn; IERC20 tokenOut; uint256 amountOut; bytes32 poolId; uint256 latestBlockNumberUsed; address from; address to; bytes userData; } }   interface IMinimalSwapInfoPool is IBasePool { function onSwapGivenIn( IPoolSwapStructs.SwapRequestGivenIn calldata swapRequest, uint256 currentBalanceTokenIn, uint256 currentBalanceTokenOut ) external returns (uint256 amountOut); function onSwapGivenOut( IPoolSwapStructs.SwapRequestGivenOut calldata swapRequest, uint256 currentBalanceTokenIn, uint256 currentBalanceTokenOut ) external returns (uint256 amountIn); } library Math { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "ADD_OVERFLOW"); return c; } function add(int256 a, int256 b) internal pure returns (int256) { int256 c = a + b; require((b >= 0 && c >= a) || (b < 0 && c < a), "ADD_OVERFLOW"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SUB_OVERFLOW"); uint256 c = a - b; return c; } function sub(int256 a, int256 b) internal pure returns (int256) { int256 c = a - b; require((b >= 0 && c <= a) || (b < 0 && c > a), "SUB_OVERFLOW"); return c; } function max(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a * b; require(a == 0 || c / a == b, "MUL_OVERFLOW"); return c; } function divDown(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "ZERO_DIVISION"); return a / b; } function divUp(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "ZERO_DIVISION"); if (a == 0) { return 0; } else { return 1 + (a - 1) / b; } } } contract BalancerPoolToken is IERC20 { using Math for uint256; uint8 private constant _DECIMALS = 18; mapping(address => uint256) private _balance; mapping(address => mapping(address => uint256)) private _allowance; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory tokenName, string memory tokenSymbol) { _name = tokenName; _symbol = tokenSymbol; } function allowance(address owner, address spender) external view override returns (uint256) { return _allowance[owner][spender]; } function balanceOf(address account) external view override returns (uint256) { return _balance[account]; } function approve(address spender, uint256 amount) external override returns (bool) { _setAllowance(msg.sender, spender, amount); return true; } function increaseApproval(address spender, uint256 amount) external returns (bool) { _setAllowance(msg.sender, spender, _allowance[msg.sender][spender].add(amount)); return true; } function decreaseApproval(address spender, uint256 amount) external returns (bool) { uint256 currentAllowance = _allowance[msg.sender][spender]; if (amount >= currentAllowance) { _setAllowance(msg.sender, spender, 0); } else { _setAllowance(msg.sender, spender, currentAllowance.sub(amount)); } return true; } function transfer(address recipient, uint256 amount) external override returns (bool) { _move(msg.sender, recipient, amount); return true; } function transferFrom( address sender, address recipient, uint256 amount ) external override returns (bool) { uint256 currentAllowance = _allowance[sender][msg.sender]; require(msg.sender == sender || currentAllowance >= amount, "INSUFFICIENT_ALLOWANCE"); _move(sender, recipient, amount); if (msg.sender != sender && currentAllowance != uint256(-1)) { require(currentAllowance >= amount, "INSUFFICIENT_ALLOWANCE"); _setAllowance(sender, msg.sender, currentAllowance - amount); } return true; } function name() public view returns (string memory) { return _name; } function symbol() public view returns (string memory) { return _symbol; } function decimals() public pure returns (uint8) { return _DECIMALS; } function totalSupply() public view override returns (uint256) { return _totalSupply; } function _mintPoolTokens(address recipient, uint256 amount) internal { _balance[recipient] = _balance[recipient].add(amount); _totalSupply = _totalSupply.add(amount); emit Transfer(address(0), recipient, amount); } function _burnPoolTokens(address sender, uint256 amount) internal { uint256 currentBalance = _balance[sender]; require(currentBalance >= amount, "INSUFFICIENT_BALANCE"); _balance[sender] = currentBalance - amount; _totalSupply = _totalSupply.sub(amount); emit Transfer(sender, address(0), amount); } function _move( address sender, address recipient, uint256 amount ) internal { uint256 currentBalance = _balance[sender]; require(currentBalance >= amount, "INSUFFICIENT_BALANCE"); _balance[sender] = currentBalance - amount; _balance[recipient] = _balance[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _setAllowance( address owner, address spender, uint256 amount ) private { _allowance[owner][spender] = amount; emit Approval(owner, spender, amount); } }






contract ConvergentCurvePool is IMinimalSwapInfoPool, BalancerPoolToken {
    using LogExpMath for uint256;
    using FixedPoint for uint256;
    IERC20 public immutable underlying;
    uint8 public immutable underlyingDecimals;
    IERC20 public immutable bond;
    uint8 public immutable bondDecimals;
    uint256 public immutable expiration;
    uint256 public immutable unitSeconds;
    IVault private immutable _vault;
    bytes32 private immutable _poolId;
    uint128 public feesUnderlying;
    uint128 public feesBond;
    address public governance;
    uint256 public immutable percentFee;
    uint256 public immutable percentFeeGov;
    constructor(
        IERC20 _underlying,
        IERC20 _bond,
        uint256 _expiration,
        uint256 _unitSeconds,
        IVault vault,
        uint256 _percentFee,
        uint256 _percentFeeGov,
        address _governance,
        string memory name,
        string memory symbol
    ) BalancerPoolToken(name, symbol) {
        bytes32 poolId = vault.registerPool(
            IVault.PoolSpecialization.TWO_TOKEN
        );
        IERC20[] memory tokens = new IERC20[](2);
        if (_underlying < _bond) {
            tokens[0] = _underlying;
            tokens[1] = _bond;
        } else {
            tokens[0] = _bond;
            tokens[1] = _underlying;
        }
        vault.registerTokens(poolId, tokens, new address[](2));
        _vault = vault;
        _poolId = poolId;
        percentFee = _percentFee;
        percentFeeGov = _percentFeeGov;
        underlying = _underlying;
        underlyingDecimals = IERC20Decimals(address(_underlying)).decimals();
        bond = _bond;
        bondDecimals = IERC20Decimals(address(_bond)).decimals();
        expiration = _expiration;
        unitSeconds = _unitSeconds;
        governance = _governance;
    }
    function getRate() external override view returns (uint256) {
        return FixedPoint.ONE;
    }
    function getVault() external view returns (IVault) {
        return _vault;
    }
    function getPoolId() external view returns (bytes32) {
        return _poolId;
    }
    function onSwapGivenIn(
        IPoolSwapStructs.SwapRequestGivenIn calldata request,
        uint256 currentBalanceTokenIn,
        uint256 currentBalanceTokenOut
    ) public override returns (uint256) {
        uint256 amountTokenIn = _tokenToFixed(
            request.amountIn,
            request.tokenIn
        );
        (uint256 tokenInReserve, uint256 tokenOutReserve) = _adjustedReserve(
            currentBalanceTokenIn,
            request.tokenIn,
            currentBalanceTokenOut,
            request.tokenOut
        );
        tokenInReserve = _tokenToFixed(tokenInReserve, request.tokenIn);
        tokenOutReserve = _tokenToFixed(tokenOutReserve, request.tokenOut);
        uint256 quote = solveTradeInvariant(
            amountTokenIn,
            tokenInReserve,
            tokenOutReserve,
            true
        );
        quote = _assignTradeFee(amountTokenIn, quote, request.tokenOut, false);
        return _fixedToToken(quote, request.tokenOut);
    }
    function onSwapGivenOut(
        IPoolSwapStructs.SwapRequestGivenOut calldata request,
        uint256 currentBalanceTokenIn,
        uint256 currentBalanceTokenOut
    ) public override returns (uint256) {
        uint256 amountTokenOut = _tokenToFixed(
            request.amountOut,
            request.tokenOut
        );
        (uint256 tokenInReserve, uint256 tokenOutReserve) = _adjustedReserve(
            currentBalanceTokenIn,
            request.tokenIn,
            currentBalanceTokenOut,
            request.tokenOut
        );
        tokenInReserve = _tokenToFixed(tokenInReserve, request.tokenIn);
        tokenOutReserve = _tokenToFixed(tokenOutReserve, request.tokenOut);
        uint256 quote = solveTradeInvariant(
            amountTokenOut,
            tokenOutReserve,
            tokenInReserve,
            false
        );
        quote = _assignTradeFee(quote, amountTokenOut, request.tokenOut, true);
        return _fixedToToken(quote, request.tokenIn);
    }
    function _getSortedBalances(uint256[] memory currentBalances)
        internal
        view
        returns (uint256 underlyingBalance, uint256 bondBalance)
    {
        if (underlying < bond) {
            underlyingBalance = currentBalances[0];
            bondBalance = currentBalances[1];
        } else {
            underlyingBalance = currentBalances[1];
            bondBalance = currentBalances[0];
        }
    }
    function onJoinPool(
        bytes32,  
        address,  
        address recipient,
        uint256[] calldata currentBalances,
        uint256,
        uint256 protocolSwapFee,
        bytes calldata userData
    )
        external
        override
        returns (
            uint256[] memory amountsIn,
            uint256[] memory dueProtocolFeeAmounts
        )
    {
        require(msg.sender == address(_vault), "Non Vault caller");
        uint256[2] memory maxAmountsIn = abi.decode(userData, (uint256[2]));
        require(
            currentBalances.length == 2 && maxAmountsIn.length == 2,
            "Invalid format"
        );
        {
            (
                uint256 localFeeUnderlying,
                uint256 localFeeBond
            ) = _mintGovernanceLP(currentBalances);
            dueProtocolFeeAmounts = new uint256[](2);
            if (underlying < bond) {
                dueProtocolFeeAmounts[0] = localFeeUnderlying.mul(
                    protocolSwapFee
                );
                dueProtocolFeeAmounts[1] = localFeeBond.mul(protocolSwapFee);
            } else {
                dueProtocolFeeAmounts[1] = localFeeUnderlying.mul(
                    protocolSwapFee
                );
                dueProtocolFeeAmounts[0] = localFeeBond.mul(protocolSwapFee);
            }
        }
        {
            (uint256 callerUsedUnderlying, uint256 callerUsedBond) = _mintLP(
                maxAmountsIn[0],
                maxAmountsIn[1],
                currentBalances,
                recipient
            );
            amountsIn = new uint256[](2);
            if (underlying < bond) {
                amountsIn[0] = callerUsedUnderlying;
                amountsIn[1] = callerUsedBond;
            } else {
                amountsIn[1] = callerUsedUnderlying;
                amountsIn[0] = callerUsedBond;
            }
        }
    }
    function onExitPool(
        bytes32,
        address,
        address recipient,
        uint256[] calldata currentBalances,
        uint256,
        uint256 protocolSwapFee,
        bytes calldata userData
    )
        external
        override
        returns (
            uint256[] memory amountsOut,
            uint256[] memory dueProtocolFeeAmounts
        )
    {
        require(msg.sender == address(_vault), "Non Vault caller");
        uint256[2] memory minAmountsOut = abi.decode(userData, (uint256[2]));
        require(
            currentBalances.length == 2 && minAmountsOut.length == 2,
            "Invalid format"
        );
        {
            (
                uint256 localFeeUnderlying,
                uint256 localFeeBond
            ) = _mintGovernanceLP(currentBalances);
            dueProtocolFeeAmounts = new uint256[](2);
            if (underlying < bond) {
                dueProtocolFeeAmounts[0] = localFeeUnderlying.mul(
                    protocolSwapFee
                );
                dueProtocolFeeAmounts[1] = localFeeBond.mul(protocolSwapFee);
            } else {
                dueProtocolFeeAmounts[1] = localFeeUnderlying.mul(
                    protocolSwapFee
                );
                dueProtocolFeeAmounts[0] = localFeeBond.mul(protocolSwapFee);
            }
        }
        {
            (uint256 releasedUnderlying, uint256 releasedBond) = _burnLP(
                minAmountsOut[0],
                minAmountsOut[1],
                currentBalances,
                recipient
            );
            amountsOut = new uint256[](2);
            if (underlying < bond) {
                amountsOut[0] = releasedUnderlying;
                amountsOut[1] = releasedBond;
            } else {
                amountsOut[1] = releasedUnderlying;
                amountsOut[0] = releasedBond;
            }
        }
    }
    function solveTradeInvariant(
        uint256 amountX,
        uint256 reserveX,
        uint256 reserveY,
        bool out
    ) public view returns (uint256) {
        uint256 a = _getYieldExponent();
        uint256 xBeforePowA = LogExpMath.pow(reserveX, a);
        uint256 yBeforePowA = LogExpMath.pow(reserveY, a);
        uint256 xAfterPowA = out
            ? LogExpMath.pow(reserveX + amountX, a)
            : LogExpMath.pow(reserveX.sub(amountX), a);
        uint256 yAfter = (xBeforePowA + yBeforePowA).sub(xAfterPowA);
        yAfter = LogExpMath.pow(yAfter, uint256(FixedPoint.ONE).div(a));
        return out ? reserveY.sub(yAfter) : yAfter.sub(reserveY);
    }
    function _assignTradeFee(
        uint256 amountIn,
        uint256 amountOut,
        IERC20 outputToken,
        bool isInputTrade
    ) internal returns (uint256) {
        if (isInputTrade) {
            if (outputToken == bond) {
                uint256 impliedYieldFee = percentFee.mul(
                    amountOut.sub(amountIn)
                );
                feesUnderlying += uint128(
                    _fixedToToken(impliedYieldFee, underlying)
                );
                return amountIn.add(impliedYieldFee);
            } else {
                uint256 impliedYieldFee = percentFee.mul(
                    amountIn.sub(amountOut)
                );
                feesBond += uint128(_fixedToToken(impliedYieldFee, bond));
                return amountIn.add(impliedYieldFee);
            }
        } else {
            if (outputToken == bond) {
                uint256 impliedYieldFee = percentFee.mul(
                    amountOut.sub(amountIn)
                );
                feesBond += uint128(_fixedToToken(impliedYieldFee, bond));
                return amountOut.sub(impliedYieldFee);
            } else {
                uint256 impliedYieldFee = percentFee.mul(
                    amountIn.sub(amountOut)
                );
                feesUnderlying += uint128(
                    _fixedToToken(impliedYieldFee, underlying)
                );
                return amountOut.sub(impliedYieldFee);
            }
        }
    }
    function _mintLP(
        uint256 inputUnderlying,
        uint256 inputBond,
        uint256[] memory currentBalances,
        address recipient
    ) internal returns (uint256, uint256) {
        (uint256 reserveUnderlying, uint256 reserveBond) = _getSortedBalances(
            currentBalances
        );
        uint256 localTotalSupply = totalSupply();
        if (localTotalSupply == 0) {
            _mintPoolTokens(recipient, inputUnderlying);
            return (inputUnderlying, 0);
        }
        uint256 underlyingPerBond = reserveUnderlying.div(reserveBond);
        uint256 neededUnderlying = underlyingPerBond.mul(inputBond);
        if (neededUnderlying > inputUnderlying) {
            uint256 mintAmount = (inputUnderlying.mul(localTotalSupply)).div(
                reserveUnderlying
            );
            _mintPoolTokens(recipient, mintAmount);
            return (inputUnderlying, inputUnderlying.div(underlyingPerBond));
        } else {
            uint256 mintAmount = (neededUnderlying.mul(localTotalSupply)).div(
                reserveUnderlying
            );
            _mintPoolTokens(recipient, mintAmount);
            return (neededUnderlying, inputBond);
        }
    }
    function _burnLP(
        uint256 minOutputUnderlying,
        uint256 minOutputBond,
        uint256[] memory currentBalances,
        address source
    ) internal returns (uint256, uint256) {
        (uint256 reserveUnderlying, uint256 reserveBond) = _getSortedBalances(
            currentBalances
        );
        uint256 localTotalSupply = totalSupply();
        uint256 underlyingPerBond = reserveUnderlying.div(reserveBond);
        if (minOutputUnderlying > minOutputBond.mul(underlyingPerBond)) {
            uint256 burned = (minOutputUnderlying.mul(localTotalSupply)).div(
                reserveUnderlying
            );
            _burnPoolTokens(source, burned);
            return (
                minOutputUnderlying,
                minOutputUnderlying.div(underlyingPerBond)
            );
        } else {
            uint256 burned = (minOutputBond.mul(localTotalSupply)).div(
                reserveBond
            );
            _burnPoolTokens(source, burned);
            return (minOutputBond.mul(underlyingPerBond), minOutputBond);
        }
    }
    function _mintGovernanceLP(uint256[] memory currentBalances)
        internal
        returns (uint256, uint256)
    {
        if (percentFeeGov == 0) {
            return (feesUnderlying, feesBond);
        }
        uint256 localFeeUnderlying = uint256(feesUnderlying);
        uint256 localFeeBond = uint256(feesBond);
        (uint256 feesUsedUnderlying, uint256 feesUsedBond) = _mintLP(
            localFeeUnderlying.mul(percentFeeGov),
            localFeeBond.mul(percentFeeGov),
            currentBalances,
            governance
        );
        require(
            localFeeUnderlying >= (feesUsedUnderlying).div(percentFeeGov),
            "Underflow"
        );
        require(localFeeBond >= (feesUsedBond).div(percentFeeGov), "Underflow");
        (feesUnderlying, feesBond) = (
            uint128(
                localFeeUnderlying - (feesUsedUnderlying).div(percentFeeGov)
            ),
            uint128(localFeeBond - (feesUsedBond).div(percentFeeGov))
        );
        return (localFeeUnderlying, localFeeBond);
    }
    function _getYieldExponent() internal virtual view returns (uint256) {
        uint256 timeTillExpiry = block.timestamp < expiration
            ? expiration - block.timestamp
            : 0;
        timeTillExpiry *= 1e18;
        timeTillExpiry = timeTillExpiry.div(unitSeconds * 1e18);
        uint256 result = uint256(FixedPoint.ONE).sub(timeTillExpiry);
        return result;
    }
    function _adjustedReserve(
        uint256 reserveTokenIn,
        IERC20 tokenIn,
        uint256 reserveTokenOut,
        IERC20 tokenOut
    ) internal view returns (uint256, uint256) {
        if (tokenIn == underlying && tokenOut == bond) {
            return (reserveTokenIn, reserveTokenOut + totalSupply());
        } else if (tokenIn == bond && tokenOut == underlying) {
            return (reserveTokenIn + totalSupply(), reserveTokenOut);
        }
        revert("Token request doesn't match stored");
    }
    function _tokenToFixed(uint256 amount, IERC20 token)
        internal
        view
        returns (uint256)
    {
        if (token == underlying) {
            return _normalize(amount, underlyingDecimals, 18);
        } else if (token == bond) {
            return _normalize(amount, bondDecimals, 18);
        }
        revert("Called with non pool token");
    }
    function _fixedToToken(uint256 amount, IERC20 token)
        internal
        view
        returns (uint256)
    {
        if (token == underlying) {
            return _normalize(amount, 18, underlyingDecimals);
        } else if (token == bond) {
            return _normalize(amount, 18, bondDecimals);
        }
        revert("Called with non pool token");
    }
    function _normalize(
        uint256 amount,
        uint8 decimalsBefore,
        uint8 decimalsAfter
    ) internal view returns (uint256) {
        if (decimalsBefore > decimalsAfter) {
            amount = amount / 10**(decimalsBefore - decimalsAfter);
        } else if (decimalsBefore < decimalsAfter) {
            amount = amount * 10**(decimalsAfter - decimalsBefore);
        }
        return amount;
    }
}