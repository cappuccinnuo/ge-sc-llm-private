pragma solidity 0.6.12;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } interface IMdexRouter { function factory() external pure returns (address); function WHT() external pure returns (address); function swapMining() external pure returns (address); function addLiquidity( address tokenA, address tokenB, uint amountADesired, uint amountBDesired, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB, uint liquidity); function addLiquidityETH( address token, uint amountTokenDesired, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external payable returns (uint amountToken, uint amountETH, uint liquidity); function removeLiquidity( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB); function removeLiquidityETH( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountToken, uint amountETH); function removeLiquidityWithPermit( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountA, uint amountB); function removeLiquidityETHWithPermit( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountToken, uint amountETH); function swapExactTokensForTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapTokensForExactTokens( uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapExactETHForTokens(uint amountOutMin, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function swapTokensForExactETH(uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapExactTokensForETH(uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapETHForExactTokens(uint amountOut, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function quote(uint256 amountA, uint256 reserveA, uint256 reserveB) external view returns (uint256 amountB); function getAmountOut(uint256 amountIn, uint256 reserveIn, uint256 reserveOut) external view returns (uint256 amountOut); function getAmountIn(uint256 amountOut, uint256 reserveIn, uint256 reserveOut) external view returns (uint256 amountIn); function getAmountsOut(uint256 amountIn, address[] calldata path) external view returns (uint256[] memory amounts); function getAmountsIn(uint256 amountOut, address[] calldata path) external view returns (uint256[] memory amounts); function removeLiquidityETHSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountETH); function removeLiquidityETHWithPermitSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountETH); function swapExactTokensForTokensSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; function swapExactETHForTokensSupportingFeeOnTransferTokens( uint amountOutMin, address[] calldata path, address to, uint deadline ) external payable; function swapExactTokensForETHSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; } interface IMdexPair { function totalSupply() external view returns (uint); function balanceOf(address owner) external view returns (uint); function token0() external view returns (address); function token1() external view returns (address); function getReserves() external view returns (uint112 reserve0, uint112 reserve1, uint32 blockTimestampLast); } interface IMdexFactory { function getPair(address tokenA, address tokenB) external view returns (address pair); function getReserves(address tokenA, address tokenB) external view returns (uint256 reserveA, uint256 reserveB); function getAmountsOut(uint256 amountIn, address[] calldata path) external view returns (uint256[] memory amounts); function getAmountsIn(uint256 amountOut, address[] calldata path) external view returns (uint256[] memory amounts); } interface ISafeBox { function bank() external view returns(address); function token() external view returns(address); function getSource() external view returns (string memory); function supplyRatePerBlock() external view returns (uint256); function borrowRatePerBlock() external view returns (uint256); function getBorrowInfo(uint256 _bid) external view returns (address owner, uint256 amount, address strategy, uint256 pid); function getBorrowId(address _strategy, uint256 _pid, address _account) external view returns (uint256 borrowId); function getBorrowId(address _strategy, uint256 _pid, address _account, bool _add) external returns (uint256 borrowId); function getDepositTotal() external view returns (uint256); function getBorrowTotal() external view returns (uint256); function getBorrowAmount(address _account) external view returns (uint256 value); function getBaseTokenPerLPToken() external view returns (uint256); function deposit(uint256 _value) external; function withdraw(uint256 _value) external; function emergencyWithdraw() external; function emergencyRepay(uint256 _bid, uint256 _value) external; function borrowInfoLength() external view returns (uint256); function borrow(uint256 _bid, uint256 _value, address _to) external; function repay(uint256 _bid, uint256 _value) external; function claim(uint256 _tTokenAmount) external; function update() external; function mintDonate(uint256 _value) external; function pendingSupplyAmount(address _account) external view returns (uint256 value); function pendingBorrowAmount(uint256 _bid) external view returns (uint256 value); function pendingBorrowRewards(uint256 _bid) external view returns (uint256 value); } interface IStrategyLink { event StrategyDeposit(address indexed strategy, uint256 indexed pid, address indexed user, uint256 amount, uint256 borrowAmount); event StrategyBorrow(address indexed strategy, uint256 indexed pid, address indexed user, uint256 borrowAmount); event StrategyWithdraw(address indexed strategy, uint256 indexed pid, address indexed user, uint256 amount); event StrategyLiquidation(address indexed strategy, uint256 indexed pid, address indexed user, uint256 amount); function bank() external view returns(address); function getSource() external view returns (string memory); function userInfo(uint256 _pid, address _account) external view returns (uint256,uint256,address,uint256); function getPoolInfo(uint256 _pid) external view returns(address[] memory collateralToken, address baseToken, address lpToken, uint256 poolId, uint256 totalLPAmount, uint256 totalLPRefund); function getBorrowInfo(uint256 _pid, address _account) external view returns (address borrowFrom, uint256 bid); function getBorrowAmount(uint256 _pid, address _account) external view returns (uint256 value); function getDepositAmount(uint256 _pid, address _account) external view returns (uint256 amount); function getPoolCollateralToken(uint256 _pid) external view returns (address[] memory collateralToken); function getPoollpToken(uint256 _pid) external view returns (address lpToken); function getBaseToken(uint256 _pid) external view returns (address baseToken); function poolLength() external view returns (uint256); function pendingRewards(uint256 _pid, address _account) external view returns (uint256 value); function pendingLPAmount(uint256 _pid, address _account) external view returns (uint256 value); function massUpdatePools() external; function updatePool(uint256 _pid) external; function deposit(uint256 _pid, address _account, address _debtFrom, uint256 _bAmount, uint256 _desirePrice, uint256 _slippage) external returns (uint256 lpAmount); function depositLPToken(uint256 _pid, address _account, address _debtFrom, uint256 _bAmount, uint256 _desirePrice, uint256 _slippage) external returns (uint256 lpAmount); function withdraw(uint256 _pid, address _account, uint256 _rate) external; function withdrawLPToken(uint256 _pid, address _account, uint256 _rate) external; function emergencyWithdraw(uint256 _pid, address _account) external; function liquidation(uint256 _pid, address _account, address _hunter, uint256 _maxDebt) external; function repayBorrow(uint256 _pid, address _account, uint256 _rate, bool _fast) external; } interface IActionPools { function getPoolInfo(uint256 _pid) external view returns (address callFrom, uint256 callId, address rewardToken); function mintRewards(uint256 _callId) external; function getPoolIndex(address _callFrom, uint256 _callId) external view returns (uint256[] memory); function onAcionIn(uint256 _callId, address _account, uint256 _fromAmount, uint256 _toAmount) external; function onAcionOut(uint256 _callId, address _account, uint256 _fromAmount, uint256 _toAmount) external; function onAcionClaim(uint256 _callId, address _account) external; function onAcionEmergency(uint256 _callId, address _account) external; function onAcionUpdate(uint256 _callId) external; } interface IActionTrigger { function getATPoolInfo(uint256 _pid) external view returns (address lpToken, uint256 allocRate, uint256 totalAmount); function getATUserAmount(uint256 _pid, address _account) external view returns (uint256 acctAmount); } interface ITenBankHall { function makeBorrowFrom(uint256 _pid, address _account, address _debtFrom, uint256 _value) external returns (uint256 bid); } library TenMath { using SafeMath for uint256; function min(uint256 v1, uint256 v2) public pure returns (uint256 vr) { vr = v1 > v2 ? v2 : v1; } function safeSub(uint256 v1, uint256 v2) internal pure returns (uint256 vr) { vr = v1 > v2 ? v1.sub(v2) : 0; } function sqrt(uint256 x) internal pure returns (uint256) { if (x == 0) return 0; uint256 xx = x; uint256 r = 1; if (xx >= 0x100000000000000000000000000000000) { xx >>= 128; r <<= 64; } if (xx >= 0x10000000000000000) { xx >>= 64; r <<= 32; } if (xx >= 0x100000000) { xx >>= 32; r <<= 16; } if (xx >= 0x10000) { xx >>= 16; r <<= 8; } if (xx >= 0x100) { xx >>= 8; r <<= 4; } if (xx >= 0x10) { xx >>= 4; r <<= 2; } if (xx >= 0x8) { r <<= 1; } r = (r + x / r) >> 1; r = (r + x / r) >> 1; r = (r + x / r) >> 1; r = (r + x / r) >> 1; r = (r + x / r) >> 1; r = (r + x / r) >> 1; r = (r + x / r) >> 1; uint256 r1 = x / r; return (r < r1 ? r : r1); } } interface IMdexHecoPool { function poolInfo(uint256 _pid) external view returns(address, uint256, uint256, uint256, uint256, uint256); function userInfo(uint256 _pid, address _user) external view returns (uint256, uint256, uint256); function deposit(uint256 _pid, uint256 _amount) external; function pending(uint256 _pid, address _user) external view returns (uint256); function withdraw(uint256 _pid, uint256 _amount) external; function emergencyWithdraw(uint256 _pid) external; } contract StrategyMDexPools { using SafeMath for uint256; using SafeERC20 for IERC20; IMdexHecoPool constant hecopool = IMdexHecoPool(0xFB03e11D93632D97a8981158A632Dd5986F5E909); address mdxToken = address(0x25D2e80cB6B86881Fd7e07dd263Fb79f4AbE033c); function poolDepositToken(uint256 _poolId) public virtual view returns (address lpToken) { (lpToken,,,,,) = hecopool.poolInfo(_poolId); } function poolRewardToken(uint256 _poolId) public virtual view returns (address rewardToken) { _poolId; rewardToken = mdxToken; } function poolPending(uint256 _poolId) public virtual view returns (uint256 rewards) { rewards = hecopool.pending(_poolId, address(this)); } function poolTokenApprove(address _token, uint256 _value) internal virtual { IERC20(_token).approve(address(hecopool), _value); } function poolDeposit(uint256 _poolId, uint256 _lpAmount) internal virtual { hecopool.deposit(_poolId, _lpAmount); } function poolWithdraw(uint256 _poolId, uint256 _lpAmount) internal virtual { hecopool.withdraw(_poolId, _lpAmount); } function poolClaim(uint256 _poolId) internal virtual returns (uint256 rewards) { uint256 uBalanceBefore = IERC20(mdxToken).balanceOf(address(this)); hecopool.deposit(_poolId, 0); uint256 uBalanceAfter = IERC20(mdxToken).balanceOf(address(this)); rewards = uBalanceAfter.sub(uBalanceBefore); } } contract ERC20 is Context, IERC20 { using SafeMath for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; constructor (string memory name_, string memory symbol_) public { _name = name_; _symbol = symbol_; _decimals = 18; } function name() public view virtual returns (string memory) { return _name; } function symbol() public view virtual returns (string memory) { return _symbol; } function decimals() public view virtual returns (uint8) { return _decimals; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal virtual { _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } } interface IStrategyConfig { function getBorrowFactor(address _strategy, uint256 _poolid) external view returns (uint256); function setBorrowFactor(address _strategy, uint256 _poolid, uint256 _borrowFactor) external; function getLiquidationFactor(address _strategy, uint256 _poolid) external view returns (uint256); function setLiquidationFactor(address _strategy, uint256 _poolid, uint256 _liquidationFactor) external; function getFarmPoolFactor(address _strategy, uint256 _poolid) external view returns (uint256 value); function setFarmPoolFactor(address _strategy, uint256 _poolid, uint256 _farmPoolFactor) external; function getDepositFee(address _strategy, uint256 _poolid) external view returns (address, uint256); function setDepositFee(address _strategy, uint256 _poolid, uint256 _depositFee) external; function getWithdrawFee(address _strategy, uint256 _poolid) external view returns (address, uint256); function setWithdrawFee(address _strategy, uint256 _poolid, uint256 _withdrawFee) external; function getRefundFee(address _strategy, uint256 _poolid) external view returns (address, uint256); function setRefundFee(address _strategy, uint256 _poolid, uint256 _refundFee) external; function getClaimFee(address _strategy, uint256 _poolid) external view returns (address, uint256); function setClaimFee(address _strategy, uint256 _poolid, uint256 _claimFee) external; function getLiquidationFee(address _strategy, uint256 _poolid) external view returns (address, uint256); function setLiquidationFee(address _strategy, uint256 _poolid, uint256 _liquidationFee) external; } contract StrategyUtils is Ownable { using SafeMath for uint256; using SafeERC20 for IERC20; IStrategyConfig public sconfig; address public strategy; IMdexFactory constant factory = IMdexFactory(0xb0b670fc1F7724119963018DB0BfA86aDb22d941); IMdexRouter public constant router = IMdexRouter(0xED7d5F38C79115ca12fe6C0041abb22F0A06C300); constructor(address _sconfig) public { sconfig = IStrategyConfig(_sconfig); strategy = msg.sender; } function setSConfig(address _sconfig) external onlyOwner { sconfig = IStrategyConfig(_sconfig); } function makeDepositFee(uint256 _pid) external onlyOwner { if(address(sconfig) == address(0)) { return; } address[] memory collateralToken = IStrategyLink(strategy).getPoolCollateralToken(_pid); (address gather, uint256 feerate) = sconfig.getDepositFee(strategy, _pid); makeFeeTransfer(collateralToken[0], feerate, 1e9, gather); makeFeeTransfer(collateralToken[1], feerate, 1e9, gather); } function makeFeeTransfer(address _token, uint256 _feerate, uint256 _balancerate, address _gather) internal { if(_token == address(0) || _feerate == 0 || _gather == address(0)) { return ; } uint256 feeValue = IERC20(_token).balanceOf(strategy).mul(_balancerate).div(1e9).mul(_feerate).div(1e9); if(feeValue > 0) { IERC20(_token).safeTransferFrom(strategy, _gather, feeValue); } } function makeFeeTransferByValue(address _token, uint256 _feeValue, address _gather) internal { if(_token == address(0) || _feeValue == 0 || _gather == address(0)) { return ; } if(_feeValue > 0) { IERC20(_token).safeTransferFrom(strategy, _gather, _feeValue); } } function makeWithdrawRewardFee(uint256 _pid, uint256 _borrowRate, uint256 _rewardsRate) external onlyOwner { if(address(sconfig) == address(0)) { return; } address[] memory collateralToken = IStrategyLink(strategy).getPoolCollateralToken(_pid); (address gather, uint256 feerate) = sconfig.getWithdrawFee(strategy, _pid); uint256 rewardsByBorrowRate = _rewardsRate.mul(_borrowRate).div(1e9); if(rewardsByBorrowRate > 0) { makeFeeTransfer(collateralToken[0], feerate, rewardsByBorrowRate, gather); makeFeeTransfer(collateralToken[1], feerate, rewardsByBorrowRate, gather); } } function makeRefundFee(uint256 _pid, uint256 _newRewardBase) external onlyOwner { if(address(sconfig) == address(0)) { return; } address baseToken = IStrategyLink(strategy).getBaseToken(_pid); (address gather, uint256 feerate) = sconfig.getRefundFee(strategy, _pid); uint256 feeValue = _newRewardBase.mul(feerate).div(1e9); makeFeeTransferByValue(baseToken, feeValue, gather); } function makeLiquidationFee(uint256 _pid, address _baseToken, uint256 _borrowAmount) external onlyOwner { if(address(sconfig) == address(0)) { return ; } _borrowAmount; (address gather, uint256 feerate) = sconfig.getLiquidationFee(strategy, _pid); makeFeeTransfer(_baseToken, feerate, 1e9, gather); } function checkAddPoolLimit(uint256 _pid, address _baseToken, address _lpTokenInPools) external view returns (bool bok) { address[] memory collateralToken = IStrategyLink(strategy).getPoolCollateralToken(_pid); address lpToken = factory.getPair(collateralToken[0], collateralToken[1]); bok = true; if(lpToken == address(0)) { bok = false; } if(lpToken != _lpTokenInPools) { bok = false; } if(collateralToken[1] != _baseToken) { bok = false; } } function checkDepositLimit(uint256 _pid, address _account, uint256 _lpAmount) external view returns (bool bok) { _account; require(address(sconfig) != address(0), 'not config deposit limit'); uint256 farmLimit = sconfig.getFarmPoolFactor(strategy, _pid); if(farmLimit <= 0) { return true; } (,,,,, uint256 totalLPRefund) = IStrategyLink(strategy).getPoolInfo(_pid); bok = totalLPRefund.add(_lpAmount) <= farmLimit; } function checkSlippageLimit(uint256 _pid, uint256 _desirePrice, uint256 _slippage) external view returns (bool bok) { if(_slippage <= 0) { return true; } if(_slippage >= 1e9) { return false; } address[] memory collateralToken = IStrategyLink(strategy).getPoolCollateralToken(_pid); address pairs = factory.getPair(collateralToken[0], collateralToken[1]); (uint256 a, uint256 b,) = IMdexPair(pairs).getReserves(); bok = (a.mul(1e18).div(b) < _desirePrice.mul(uint256(1e9).add(_slippage)).div(1e9)) && (a.mul(1e18).div(b) > _desirePrice.mul(uint256(1e9).sub(_slippage)).div(1e9)); } function checkBorrowLimit(uint256 _pid, address _account, address _borrowFrom, uint256 _borrowAmount) public view returns (bool bok) { if(_borrowFrom == address(0) || _borrowAmount <= 0) { return true; } address baseToken = IStrategyLink(strategy).getBaseToken(_pid); uint256 holdAmount = checkBorrowGetHoldAmount(strategy, _pid, baseToken); uint256 totalAmount = IStrategyLink(strategy).getDepositAmount(_pid, _account); uint256 borrowAmount = IStrategyLink(strategy).getBorrowAmount(_pid, _account); totalAmount = totalAmount.add(holdAmount); uint256 borrowFactor = sconfig.getBorrowFactor(strategy, _pid); bok = borrowAmount.add(_borrowAmount) <= totalAmount.mul(borrowFactor).div(1e9); } function checkBorrowGetHoldAmount(address _strategy, uint256 _pid, address baseToken) internal view returns (uint256 holdAmount) { address[] memory collateralToken = IStrategyLink(_strategy).getPoolCollateralToken(_pid); address token0 = collateralToken[0]; address token1 = collateralToken[1]; uint256 amount0 = IERC20(token0).balanceOf(_strategy); uint256 amount1 = IERC20(token1).balanceOf(_strategy); if(amount0 > 0) { holdAmount = holdAmount.add(getAmountIn(token0, amount0, baseToken)); } if(amount1 > 0) { holdAmount = holdAmount.add(getAmountIn(token1, amount1, baseToken)); } } function checkLiquidationLimit(uint256 _pid, address _account, uint256 _borrowRate) external view returns (bool bok) { _account; require(address(sconfig) != address(0), 'not config liguidate'); uint256 liquRate = sconfig.getLiquidationFactor(strategy, _pid); bok = (_borrowRate > liquRate); } function makeRepay(uint256 _pid, address _borrowFrom, address _account, uint256 _rate, bool _fast) external onlyOwner { if(_borrowFrom == address(0)) { return ; } uint256 bid = ISafeBox(_borrowFrom).getBorrowId(msg.sender, _pid, _account); if( bid <= 0) { return ; } ISafeBox(_borrowFrom).update(); address[] memory collateralToken = IStrategyLink(strategy).getPoolCollateralToken(_pid); uint256 borrowAmount = IStrategyLink(strategy).getBorrowAmount(_pid, _account); uint256 repayAmount = borrowAmount.mul(_rate).div(1e9); if(repayAmount <= 0) { return ; } address token0 = collateralToken[0]; address token1 = collateralToken[1]; address baseToken = IStrategyLink(strategy).getBaseToken(_pid); uint256 baseTokenAmount = IERC20(baseToken).balanceOf(strategy); if( baseTokenAmount < repayAmount ) { uint256 amount0 = 0; if(_fast) { amount0 = getAmountOut(token0, token1, repayAmount.sub(baseTokenAmount)); } else { amount0 = IERC20(token0).balanceOf(strategy); } if(amount0 > 0) { IERC20(token0).safeTransferFrom(address(strategy), address(this), amount0); getTokenInTo(address(this), token0, amount0, baseToken); } uint256 amount1 = IERC20(token1).balanceOf(strategy); IERC20(token1).safeTransferFrom(address(strategy), address(this), amount1); } else { IERC20(baseToken).safeTransferFrom(address(strategy), address(this), repayAmount); } IERC20(baseToken).safeTransfer(address(_borrowFrom), repayAmount); ISafeBox(_borrowFrom).repay(bid, repayAmount); uint256 free = IERC20(baseToken).balanceOf(address(this)); if(free > 0) { IERC20(baseToken).safeTransfer(address(strategy), free); } } function getBorrowAmount(uint256 _pid, address _account) external view returns (uint256 value) { (address borrowFrom,uint256 bid) = IStrategyLink(strategy).getBorrowInfo(_pid, _account); if(borrowFrom != address(0) && bid != 0) { value = value.add(ISafeBox(borrowFrom).pendingBorrowAmount(bid)); value = value.add(ISafeBox(borrowFrom).pendingBorrowRewards(bid)); } else { value = 0; } } function transferFromAllToken(address _from, address _to, address _token0, address _token1) public onlyOwner { transferFromToken(_from, _to, _token0); transferFromToken(_from, _to, _token1); } function transferFromToken(address _from, address _to, address _token) public onlyOwner { uint256 amount = IERC20(_token).balanceOf(_from); if(amount <= 0) { return ; } if(_from == address(this)) { IERC20(_token).safeTransfer(_to, amount); } else { IERC20(_token).safeTransferFrom(_from, _to, amount); } } function optimalDepositAmount( address lpToken, uint amtA, uint amtB ) public view returns (uint swapAmt, bool isReversed) { uint256 resA; uint256 resB; (resA, resB, ) = IMdexPair(lpToken).getReserves(); if (amtA.mul(resB) >= amtB.mul(resA)) { swapAmt = _optimalDepositA(amtA, amtB, resA, resB); isReversed = false; } else { swapAmt = _optimalDepositA(amtB, amtA, resB, resA); isReversed = true; } } function _optimalDepositA( uint amtA, uint amtB, uint resA, uint resB ) internal pure returns (uint) { require(amtA.mul(resB) >= amtB.mul(resA), 'Reversed'); uint a = 997; uint b = uint(1997).mul(resA); uint _c = (amtA.mul(resB)).sub(amtB.mul(resA)); uint c = _c.mul(1000).div(amtB.add(resB)).mul(resA); uint d = a.mul(c).mul(4); uint e = TenMath.sqrt(b.mul(b).add(d)); uint numerator = e.sub(b); uint denominator = a.mul(2); return numerator.div(denominator); } function getLPToken2TokenAmount(address _lpToken, address _baseToken, uint256 _lpTokenAmount) public view returns (uint256 amount) { (uint256 a, uint256 b, ) = IMdexPair(_lpToken).getReserves(); address token0 = IMdexPair(_lpToken).token0(); address token1 = IMdexPair(_lpToken).token1(); if(token0 == _baseToken) { amount = _lpTokenAmount.mul(a).div(ERC20(_lpToken).totalSupply()).mul(2); }else if(token1 == _baseToken) { amount = _lpTokenAmount.mul(b).div(ERC20(_lpToken).totalSupply()).mul(2); } else{ require(false, 'unsupport baseToken not in pairs'); } } function getAmountOut(address _tokenIn, address _tokenOut, uint256 _amountOut) public virtual view returns (uint256) { if(_tokenIn == _tokenOut) { return _amountOut; } address[] memory path = new address[](2); path[0] = _tokenIn; path[1] = _tokenOut; uint256[] memory result = router.getAmountsIn(_amountOut, path); if(result.length == 0) { return 0; } return result[0]; } function getAmountIn(address _tokenIn, uint256 _amountIn, address _tokenOut) public virtual view returns (uint256) { if(_tokenIn == _tokenOut) { return _amountIn; } address[] memory path = new address[](2); path[0] = _tokenIn; path[1] = _tokenOut; uint256[] memory result = router.getAmountsOut(_amountIn, path); if(result.length == 0) { return 0; } return result[result.length-1]; } function getTokenOut(address _tokenIn, address _tokenOut, uint256 _amountOut) public virtual onlyOwner returns (uint256 value) { uint256 amountIn = getAmountOut(_tokenIn, _tokenOut, _amountOut); IERC20(_tokenIn).safeTransferFrom(msg.sender, address(this), amountIn); value = getTokenInTo(msg.sender, _tokenIn, amountIn, _tokenOut); transferFromAllToken(address(this), msg.sender, _tokenIn, _tokenOut); } function getTokenIn(address _tokenIn, uint256 _amountIn, address _tokenOut) public virtual onlyOwner returns (uint256 value) { IERC20(_tokenIn).safeTransferFrom(msg.sender, address(this), _amountIn); value = getTokenInTo(msg.sender, _tokenIn, _amountIn, _tokenOut); transferFromAllToken(address(this), msg.sender, _tokenIn, _tokenOut); } function getTokenInTo(address _toAddress, address _tokenIn, uint256 _amountIn, address _tokenOut) internal virtual returns (uint256 value) { if(_tokenIn == _tokenOut) { value = _amountIn; return value; } address[] memory path = new address[](2); path[0] = _tokenIn; path[1] = _tokenOut; uint256 amountOutMin = 0; IERC20(_tokenIn).approve(address(router), uint256(-1)); require(IERC20(_tokenIn).balanceOf(address(this)) >= _amountIn, 'getTokenInTo not amount in'); uint256[] memory result = router.swapExactTokensForTokens(_amountIn, amountOutMin, path, _toAddress, block.timestamp.add(60)); if(result.length == 0) { value = 0; } else { value = result[result.length-1]; } } }














contract StrategyMDex is StrategyMDexPools, Ownable, IStrategyLink, IActionTrigger {
    using SafeMath for uint256;
    using SafeERC20 for IERC20;
    struct UserInfo {
        uint256 lpAmount;        
        uint256 lpPoints;        
        address borrowFrom;      
        uint256 bid;             
    }
    struct PoolInfo {
        address[] collateralToken;       
        address baseToken;               
        IMdexPair lpToken;               
        uint256 poolId;                  
        uint256 lastRewardsBlock;        
        uint256 totalPoints;             
        uint256 totalLPAmount;           
        uint256 totalLPReinvest;         
        uint256 miniRewardAmount;        
    }
    IMdexFactory constant factory = IMdexFactory(0xb0b670fc1F7724119963018DB0BfA86aDb22d941);
    IMdexRouter constant router = IMdexRouter(0xED7d5F38C79115ca12fe6C0041abb22F0A06C300);
    PoolInfo[] public poolInfo;
    mapping (uint256 => mapping (address => UserInfo)) public override userInfo;
    StrategyUtils public utils;             
    address public override bank;           
    IActionPools public actionPool;         
    modifier onlyBank() {
        require(bank == msg.sender, 'mdex strategy only call by bank');
        _;
    }
    constructor(address _bank, address _sconfig) public {
        bank = _bank;
        utils = new StrategyUtils(address(_sconfig));
    }
    function getSource() external virtual override view returns (string memory) {
        return 'mdex';
    }
    function poolLength() external override view returns (uint256) {
        return poolInfo.length;
    }
    function getATPoolInfo(uint256 _pid) external override view 
        returns (address lpToken, uint256 allocRate, uint256 totalAmount) {
            lpToken = address(poolInfo[_pid].lpToken);
            allocRate = 5e8;
            totalAmount = poolInfo[_pid].totalLPAmount;
    }
    function getATUserAmount(uint256 _pid, address _account) external override view 
        returns (uint256 acctAmount) {
            acctAmount = userInfo[_pid][_account].lpAmount;
    }
    function getPoolInfo(uint256 _pid) external override view 
        returns(address[] memory collateralToken, address baseToken, address lpToken, 
            uint256 poolId, uint256 totalLPAmount, uint256 totalLPReinvest) {
        collateralToken = poolInfo[_pid].collateralToken;
        baseToken = address(poolInfo[_pid].baseToken);
        lpToken = address(poolInfo[_pid].lpToken);
        poolId = poolInfo[_pid].poolId;
        totalLPAmount = poolInfo[_pid].totalLPAmount;
        totalLPReinvest = poolInfo[_pid].totalLPReinvest;
    }
    function getPoolCollateralToken(uint256 _pid) external override view returns (address[] memory collateralToken) {
        collateralToken = poolInfo[_pid].collateralToken;
    }
    function getPoollpToken(uint256 _pid) external override view returns (address lpToken) {
        lpToken = address(poolInfo[_pid].lpToken);
    }
    function getBaseToken(uint256 _pid) external override view returns (address baseToken) {
        baseToken = address(poolInfo[_pid].baseToken);
    }
    function getBorrowInfo(uint256 _pid, address _account) 
        external override view returns (address borrowFrom, uint256 bid) {
        borrowFrom = userInfo[_pid][_account].borrowFrom;
        bid = userInfo[_pid][_account].bid;
    }
    function getTokenBalance_this(address _token0, address _token1)
        internal view returns (uint256 a1, uint256 a2) {
        a1 = IERC20(_token0).balanceOf(address(this));
        a2 = IERC20(_token1).balanceOf(address(this));
    }
    function addPool(uint256 _poolId, address[] memory _collateralToken, address _baseToken) public onlyOwner {
        require(_collateralToken.length == 2, 'lptoken pool only');
        address lpTokenInPools = poolDepositToken(_poolId);
        poolInfo.push(PoolInfo({
            collateralToken: _collateralToken,
            baseToken: _baseToken,
            lpToken: IMdexPair(lpTokenInPools),
            poolId: _poolId,
            lastRewardsBlock: block.number,
            totalPoints: 0,
            totalLPAmount: 0,
            totalLPReinvest: 0, 
            miniRewardAmount: 1e4
        }));
        uint256 pid = poolInfo.length.sub(1);
        require(utils.checkAddPoolLimit(pid, _baseToken, lpTokenInPools), 'check add pool limit');
        resetApprove(poolInfo.length.sub(1));
    }
    function resetApprove(uint256 _pid) public onlyOwner {
        PoolInfo storage pool = poolInfo[_pid];
        address rewardToken = poolRewardToken(pool.poolId);
        IERC20(pool.collateralToken[0]).approve(address(router), uint256(-1));
        IERC20(pool.collateralToken[1]).approve(address(router), uint256(-1));
        IERC20(address(pool.lpToken)).approve(address(router), uint256(-1));
        IERC20(rewardToken).approve(address(router), uint256(-1));
        IERC20(pool.collateralToken[0]).approve(address(utils), uint256(-1));
        IERC20(pool.collateralToken[1]).approve(address(utils), uint256(-1));
        IERC20(address(pool.lpToken)).approve(address(utils), uint256(-1));
        IERC20(rewardToken).approve(address(utils), uint256(-1));
        poolTokenApprove(address(pool.lpToken), uint256(-1));
    }
    function setAcionPool(address _actionPool) external onlyOwner {
        actionPool = IActionPools(_actionPool);
    }
    function setSConfig(address _sconfig) external onlyOwner {
        utils.setSConfig(_sconfig);
    }
    function setMiniRewardAmount(uint256 _pid, uint256 _miniRewardAmount) external onlyOwner {
        poolInfo[_pid].miniRewardAmount = _miniRewardAmount;
    }
    function pendingRewards(uint256 _pid, address _account) public override view returns (uint256 value) {
        value = pendingLPAmount(_pid, _account);
        value = TenMath.safeSub(value, userInfo[_pid][_account].lpAmount);
    }
    function pendingLPAmount(uint256 _pid, address _account) public override view returns (uint256 value) {
        PoolInfo storage pool = poolInfo[_pid];
        if(pool.totalPoints <= 0) {
            return 0;
        }
        value = userInfo[_pid][_account].lpPoints.mul(pool.totalLPReinvest).div(pool.totalPoints);
        value = TenMath.min(value, pool.totalLPReinvest);
    }
    function getBorrowAmount(uint256 _pid, address _account) public override view returns (uint256 amount) {
        amount = utils.getBorrowAmount(_pid, _account);
    }
    function getDepositAmount(uint256 _pid, address _account) external override view returns (uint256 amount) {
        uint256 lpTokenAmount = pendingLPAmount(_pid, _account);
        amount = utils.getLPToken2TokenAmount(address(poolInfo[_pid].lpToken), poolInfo[_pid].baseToken, lpTokenAmount);
    }
    function massUpdatePools() public override {
        uint256 length = poolInfo.length;
        for (uint256 pid = 0; pid < length; ++pid) {
            updatePool(pid);
        }
    }
    function updatePool(uint256 _pid) public override {
        PoolInfo storage pool = poolInfo[_pid];
        if(pool.lastRewardsBlock == block.number || 
            pool.totalLPAmount.add(pool.totalLPReinvest) == 0) {
            pool.lastRewardsBlock = block.number;
            return ;
        }
        if(address(actionPool) != address(0)) {
            actionPool.onAcionUpdate(_pid);
        }
        pool.lastRewardsBlock = block.number;
        address token0 = pool.collateralToken[0];
        address token1 = pool.collateralToken[1];
        (uint256 uBalanceBefore0, uint256 uBalanceBefore1) = getTokenBalance_this(token0, token1);
        uint256 newRewards = poolClaim(pool.poolId);
        if(newRewards < pool.miniRewardAmount) {
            return ;
        }
        address rewardToken = poolRewardToken(pool.poolId);
        if(utils.getAmountIn(rewardToken, newRewards, pool.baseToken) <= 0) {
            return ;
        }
        uint256 newRewardBase = utils.getTokenIn(rewardToken, newRewards, pool.baseToken);
        utils.makeRefundFee(_pid, newRewardBase);
        (uint256 uBalanceAfter0, uint256 uBalanceAfter1) = getTokenBalance_this(token0, token1);
        makeBalanceOptimalLiquidityByAmount(_pid, 
                                uBalanceAfter0.sub(uBalanceBefore0), 
                                uBalanceAfter1.sub(uBalanceBefore1));
        (uBalanceAfter0, uBalanceAfter1) = getTokenBalance_this(token0, token1);
        uint256 lpAmount = makeLiquidityAndDepositByAmount(_pid,
                        uBalanceAfter0.sub(uBalanceBefore0), 
                        uBalanceAfter1.sub(uBalanceBefore1));
        (uBalanceAfter0, uBalanceAfter1) = getTokenBalance_this(token0, token1);
        pool.totalLPReinvest = pool.totalLPReinvest.add(lpAmount);
    }
    function depositLPToken(uint256 _pid, address _account, address _borrowFrom,
                            uint256 _bAmount, uint256 _desirePrice, uint256 _slippage) 
                            public override onlyBank returns (uint256 lpAmount) {
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        uint256 withdrawLPAmount = poolInfo[_pid].lpToken.balanceOf(address(this));
        router.removeLiquidity(token0, token1, withdrawLPAmount, 0, 0, address(this), block.timestamp.add(60));
        lpAmount = deposit(_pid, _account, _borrowFrom, _bAmount, _desirePrice, _slippage);
    }
    function deposit(uint256 _pid, address _account, address _borrowFrom, 
                    uint256 _bAmount, uint256 _desirePrice, uint256 _slippage)
                    public override onlyBank returns (uint256 lpAmount) {
        UserInfo storage user = userInfo[_pid][_account];
        require(user.borrowFrom == address(0) || _bAmount == 0 ||
                user.borrowFrom == _borrowFrom, 
                'borrowFrom cannot changed');
        if(user.borrowFrom == address(0)) {
            user.borrowFrom = _borrowFrom;
        }
        require(utils.checkSlippageLimit(_pid, _desirePrice, _slippage), 'check slippage error');
        updatePool(_pid);
        require(utils.checkBorrowLimit(_pid, _account, user.borrowFrom, _bAmount), 'borrow to limit');
        utils.makeDepositFee(_pid);
        makeBorrowBaseToken(_pid, _account, user.borrowFrom, _bAmount);
        makeBalanceOptimalLiquidity(_pid);
        lpAmount = makeLiquidityAndDeposit(_pid);
        require(lpAmount > 0, 'no liqu lptoken');
        require(utils.checkDepositLimit(_pid, _account, lpAmount), 'farm lptoken amount to high');
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        utils.transferFromAllToken(address(this), _account, token0, token1);
        uint256 lpAmountOld = user.lpAmount;
        uint256 addPoint = lpAmount;
        if(poolInfo[_pid].totalLPReinvest > 0) {
            addPoint = lpAmount.mul(poolInfo[_pid].totalPoints).div(poolInfo[_pid].totalLPReinvest);
        }
        user.lpPoints = user.lpPoints.add(addPoint);
        poolInfo[_pid].totalPoints = poolInfo[_pid].totalPoints.add(addPoint);
        poolInfo[_pid].totalLPReinvest = poolInfo[_pid].totalLPReinvest.add(lpAmount);
        user.lpAmount = user.lpAmount.add(lpAmount);
        poolInfo[_pid].totalLPAmount = poolInfo[_pid].totalLPAmount.add(lpAmount);
        (,, uint256 borrowRate) =  makeWithdrawCalcAmount(_pid, _account);
        require(!utils.checkLiquidationLimit(_pid, _account, borrowRate), 'deposit in liquidation');
        emit StrategyDeposit(address(this), _pid, _account, lpAmount, _bAmount);
        if(address(actionPool) != address(0) && lpAmount > 0) {
            actionPool.onAcionIn(_pid, _account, lpAmountOld, user.lpAmount);
        }
    }
    function makeBorrowBaseToken(uint256 _pid, address _account, address _borrowFrom, uint256 _bAmount) internal {
        if(_borrowFrom == address(0) || _bAmount <= 0) {
            return ;
        }
        if(userInfo[_pid][_account].borrowFrom == address(0)) {
            return ;
        }
        uint256 bid = ITenBankHall(bank).makeBorrowFrom(_pid, _account, _borrowFrom, _bAmount);
        emit StrategyBorrow(address(this), _pid, _account, _bAmount);
        if(userInfo[_pid][_account].bid != 0 && bid != 0) {
            require(userInfo[_pid][_account].bid == bid, 'cannot change bid order');
        }
        userInfo[_pid][_account].bid = bid;
    }
    function makeBalanceOptimalLiquidity(uint256 _pid) internal {
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        (uint256 amount0, uint256 amount1) = getTokenBalance_this(token0, token1);
        makeBalanceOptimalLiquidityByAmount(_pid, amount0, amount1);
    }
    function makeBalanceOptimalLiquidityByAmount(uint256 _pid, uint256 _amount0, uint256 _amount1) internal {
        address pairs = factory.getPair(poolInfo[_pid].collateralToken[0], poolInfo[_pid].collateralToken[1]);
        address token0 = IMdexPair(pairs).token0();
        address token1 = IMdexPair(pairs).token1();
        if(token0 != poolInfo[_pid].collateralToken[0]) {
            (_amount0, _amount1) = (_amount1, _amount0);
        }
        (uint256 swapAmt, bool isReversed) = utils.optimalDepositAmount(address(pairs), _amount0, _amount1);
        if(swapAmt <= 0) {
            return ;
        }
        if(isReversed) {
            if(utils.getAmountIn(token1, swapAmt, token0) > 0) {
                utils.getTokenIn(token1, swapAmt, token0);
            }
        } else {
            if(utils.getAmountIn(token0, swapAmt, token1) > 0) {
                utils.getTokenIn(token0, swapAmt, token1);
            }  
        }
    }
    function makeLiquidityAndDeposit(uint256 _pid) internal returns (uint256 lpAmount) {
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        (uint256 amount0, uint256 amount1) = getTokenBalance_this(token0, token1);
        lpAmount = makeLiquidityAndDepositByAmount(_pid, amount0, amount1);
    }
    function makeLiquidityAndDepositByAmount(uint256 _pid, uint256 _amount0, uint256 _amount1)
        internal returns (uint256 lpAmount) {
        if(_amount0 <= 0 || _amount1 <= 0) {
            return 0;
        }
        uint256 uBalanceBefore = poolInfo[_pid].lpToken.balanceOf(address(this));
        router.addLiquidity(poolInfo[_pid].collateralToken[0], poolInfo[_pid].collateralToken[1], 
                        _amount0, _amount1, 0, 0, 
                        address(this), block.timestamp.add(60));
        uint256 uBalanceAfter = poolInfo[_pid].lpToken.balanceOf(address(this));
        lpAmount = uBalanceAfter.sub(uBalanceBefore);
        if(lpAmount > 0) {
            poolDeposit(poolInfo[_pid].poolId, lpAmount);
        }
    }
    function withdrawLPToken(uint256 _pid, address _account, uint256 _rate) external override onlyBank {
        _withdraw(_pid, _account, _rate, true);
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        makeBalanceOptimalLiquidity(_pid);
        (uint256 amount0, uint256 amount1) = getTokenBalance_this(token0, token1);
        if(amount0 != 0 && amount1 != 0) {
            router.addLiquidity(token0, token1, amount0, amount1, 0, 0, _account, block.timestamp.add(60));
        }
        utils.transferFromAllToken(address(this), _account, token0, token1);
        utils.transferFromAllToken(address(this), _account, poolInfo[_pid].baseToken, address(poolInfo[_pid].lpToken));
    }
    function withdraw(uint256 _pid, address _account, uint256 _rate) public override onlyBank {
        _withdraw(_pid, _account, _rate, false);
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        utils.transferFromAllToken(address(this), _account, token0, token1);
    }
    function _withdraw(uint256 _pid, address _account, uint256 _rate, bool _fast) internal {
        updatePool(_pid);
        UserInfo storage user = userInfo[_pid][_account];
        (, uint256 rewardsRate, uint256 borrowRate) =  makeWithdrawCalcAmount(_pid, _account);
        require(poolInfo[_pid].totalPoints > 0 && poolInfo[_pid].totalLPReinvest > 0, 'empty pool');
        uint256 removedPoint = user.lpPoints.mul(_rate).div(1e9);
        uint256 withdrawLPTokenAmount = removedPoint.mul(poolInfo[_pid].totalLPReinvest).div(poolInfo[_pid].totalPoints);
        uint256 removedLPAmount = _rate >= 1e9 ? user.lpAmount : user.lpAmount.mul(_rate).div(1e9);
        withdrawLPTokenAmount = TenMath.min(withdrawLPTokenAmount, poolInfo[_pid].totalLPReinvest);
        makeWithdrawRemoveLiquidity(_pid, withdrawLPTokenAmount);
        if(borrowRate > 0) {
            utils.makeWithdrawRewardFee(_pid, borrowRate, rewardsRate);
            repayBorrow(_pid, _account, _rate, _fast);
        }
        user.lpPoints = TenMath.safeSub(user.lpPoints, removedPoint);
        poolInfo[_pid].totalPoints = TenMath.safeSub(poolInfo[_pid].totalPoints, removedPoint);
        poolInfo[_pid].totalLPReinvest = TenMath.safeSub(poolInfo[_pid].totalLPReinvest, withdrawLPTokenAmount);
        uint256 lpAmountOld = user.lpAmount;
        user.lpAmount = TenMath.safeSub(user.lpAmount, removedLPAmount);
        poolInfo[_pid].totalLPAmount = TenMath.safeSub(poolInfo[_pid].totalLPAmount, removedLPAmount);
        emit StrategyWithdraw(address(this), _pid, _account, withdrawLPTokenAmount);
        if(address(actionPool) != address(0) && removedLPAmount > 0) {
            actionPool.onAcionOut(_pid, _account, lpAmountOld, user.lpAmount);
        }
    }
    function makeWithdrawCalcAmount(uint256 _pid, address _account) public view 
                returns (uint256 withdrawLPTokenAmount, uint256 rewardsRate, uint256 borrowRate) {
        UserInfo storage accountInfo = userInfo[_pid][_account];
        withdrawLPTokenAmount = pendingLPAmount(_pid, _account);
        if(withdrawLPTokenAmount > 0) {
            rewardsRate = pendingRewards(_pid, _account).mul(1e9).div(withdrawLPTokenAmount);
        }
        uint256 borrowAmount = getBorrowAmount(_pid, _account);        
        uint256 withdrawBaseAmount = utils.getLPToken2TokenAmount(address(poolInfo[_pid].lpToken), poolInfo[_pid].baseToken, withdrawLPTokenAmount);
        if (withdrawBaseAmount > 0) {
            borrowRate = borrowAmount.mul(1e9).div(withdrawBaseAmount);
        }
    }
    function makeWithdrawRemoveLiquidity(uint256 _pid, uint256 _withdrawLPTokenAmount) internal {
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        poolWithdraw(poolInfo[_pid].poolId, _withdrawLPTokenAmount);
        router.removeLiquidity(token0, token1, _withdrawLPTokenAmount, 0, 0, address(this), block.timestamp.add(60));
    }
    function repayBorrow(uint256 _pid, address _account, uint256 _rate, bool _fast) public override onlyBank {
        utils.makeRepay(_pid, userInfo[_pid][_account].borrowFrom, _account, _rate, _fast);
        if(getBorrowAmount(_pid, _account) == 0) {
            userInfo[_pid][_account].borrowFrom = address(0);
            userInfo[_pid][_account].bid = 0;
        }
        if(_rate == 1e9) {
            require(getBorrowAmount(_pid, _account) == 0, 'repay not clear');
        }
    }
    function emergencyWithdraw(uint256 _pid, address _account) external override onlyBank {
        _emergencyWithdraw(_pid, _account);
    }
    function _emergencyWithdraw(uint256 _pid, address _account) internal {
        UserInfo storage user = userInfo[_pid][_account];
        uint256 withdrawLPTokenAmount = pendingLPAmount(_pid, _account);
        poolInfo[_pid].totalLPReinvest = TenMath.safeSub(poolInfo[_pid].totalLPReinvest, withdrawLPTokenAmount);
        poolInfo[_pid].totalPoints = TenMath.safeSub(poolInfo[_pid].totalPoints, user.lpPoints);
        poolInfo[_pid].totalLPAmount = TenMath.safeSub(poolInfo[_pid].totalLPAmount, user.lpAmount);
        user.lpPoints = 0;
        user.lpAmount = 0;
        makeWithdrawRemoveLiquidity(_pid, withdrawLPTokenAmount);
        repayBorrow(_pid, _account, 1e9, false);
        utils.transferFromAllToken(address(this), _account, 
                        poolInfo[_pid].collateralToken[0], 
                        poolInfo[_pid].collateralToken[1]);
    }
    function liquidation(uint256 _pid, address _account, address _hunter, uint256 _maxDebt) external override onlyBank {
        _maxDebt;
        UserInfo storage user = userInfo[_pid][_account];
        updatePool(_pid);
        (,, uint256 borrowRate) =  makeWithdrawCalcAmount(_pid, _account);
        require(utils.checkLiquidationLimit(_pid, _account, borrowRate), 'not in liquidation');
        uint256 borrowAmount = getBorrowAmount(_pid, _account);
        if(borrowAmount <= 0) {
            return ;
        }
        uint256 lpAmountOld = user.lpAmount;
        uint256 withdrawLPTokenAmount = pendingLPAmount(_pid, _account);
        poolInfo[_pid].totalLPAmount = TenMath.safeSub(poolInfo[_pid].totalLPAmount, user.lpAmount);
        poolInfo[_pid].totalLPReinvest = TenMath.safeSub(poolInfo[_pid].totalLPReinvest, withdrawLPTokenAmount);
        poolInfo[_pid].totalPoints = TenMath.safeSub(poolInfo[_pid].totalPoints, user.lpPoints);
        user.lpPoints = 0;
        user.lpAmount = 0;
        makeWithdrawRemoveLiquidity(_pid, withdrawLPTokenAmount);
        emit StrategyLiquidation(address(this), _pid, _account, withdrawLPTokenAmount);
        makeLiquidationRepay(_pid, _account, borrowAmount);
        utils.makeLiquidationFee(_pid, poolInfo[_pid].baseToken, borrowAmount);
        utils.transferFromAllToken(address(this), _hunter, 
                            poolInfo[_pid].collateralToken[0], 
                            poolInfo[_pid].collateralToken[1]);
        if(address(actionPool) != address(0) && lpAmountOld > 0) {
            actionPool.onAcionOut(_pid, _account, lpAmountOld, 0);
        }
    }
    function makeLiquidationRepay(uint256 _pid, address _account, uint256 _borrowAmount) internal {
        _borrowAmount;
        address token0 = poolInfo[_pid].collateralToken[0];
        address token1 = poolInfo[_pid].collateralToken[1];
        (uint256 amount0, uint256 amount1) = getTokenBalance_this(token0, token1);
        utils.getTokenIn(token0, amount0, poolInfo[_pid].baseToken);
        utils.getTokenIn(token1, amount1, poolInfo[_pid].baseToken);
        repayBorrow(_pid, _account, 1e9, false);
        require(userInfo[_pid][_account].borrowFrom == address(0), 'debt not clear');
    }
}