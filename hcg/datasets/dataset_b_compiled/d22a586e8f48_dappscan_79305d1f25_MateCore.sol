pragma solidity 0.8.4;
abstract contract ReentrancyGuard { uint256 private constant _NOT_ENTERED = 1; uint256 private constant _ENTERED = 2; uint256 private _status; constructor() { _status = _NOT_ENTERED; } modifier nonReentrant() { _nonReentrantBefore(); _; _nonReentrantAfter(); } function _nonReentrantBefore() private { require(_status != _ENTERED, "ReentrancyGuard: reentrant call"); _status = _ENTERED; } function _nonReentrantAfter() private { _status = _NOT_ENTERED; } function _reentrancyGuardEntered() internal view returns (bool) { return _status == _ENTERED; } } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Pausable is Context { event Paused(address account); event Unpaused(address account); bool private _paused; constructor() { _paused = false; } modifier whenNotPaused() { _requireNotPaused(); _; } modifier whenPaused() { _requirePaused(); _; } function paused() public view virtual returns (bool) { return _paused; } function _requireNotPaused() internal view virtual { require(!paused(), "Pausable: paused"); } function _requirePaused() internal view virtual { require(paused(), "Pausable: not paused"); } function _pause() internal virtual whenNotPaused { _paused = true; emit Paused(_msgSender()); } function _unpause() internal virtual whenPaused { _paused = false; emit Unpaused(_msgSender()); } } interface IUniswapV2Pair { event Approval(address indexed owner, address indexed spender, uint value); event Transfer(address indexed from, address indexed to, uint value); function name() external pure returns (string memory); function symbol() external pure returns (string memory); function decimals() external pure returns (uint8); function totalSupply() external view returns (uint); function balanceOf(address owner) external view returns (uint); function allowance(address owner, address spender) external view returns (uint); function approve(address spender, uint value) external returns (bool); function transfer(address to, uint value) external returns (bool); function transferFrom(address from, address to, uint value) external returns (bool); function DOMAIN_SEPARATOR() external view returns (bytes32); function PERMIT_TYPEHASH() external pure returns (bytes32); function nonces(address owner) external view returns (uint); function permit(address owner, address spender, uint value, uint deadline, uint8 v, bytes32 r, bytes32 s) external; event Mint(address indexed sender, uint amount0, uint amount1); event Burn(address indexed sender, uint amount0, uint amount1, address indexed to); event Swap( address indexed sender, uint amount0In, uint amount1In, uint amount0Out, uint amount1Out, address indexed to ); event Sync(uint112 reserve0, uint112 reserve1); function MINIMUM_LIQUIDITY() external pure returns (uint); function factory() external view returns (address); function token0() external view returns (address); function token1() external view returns (address); function getReserves() external view returns (uint112 reserve0, uint112 reserve1, uint32 blockTimestampLast); function price0CumulativeLast() external view returns (uint); function price1CumulativeLast() external view returns (uint); function kLast() external view returns (uint); function mint(address to) external returns (uint liquidity); function burn(address to) external returns (uint amount0, uint amount1); function swap(uint amount0Out, uint amount1Out, address to, bytes calldata data) external; function skim(address to) external; function sync() external; function initialize(address, address) external; } interface IUniswapV2Factory { event PairCreated(address indexed token0, address indexed token1, address pair, uint); function feeTo() external view returns (address); function feeToSetter() external view returns (address); function getPair(address tokenA, address tokenB) external view returns (address pair); function allPairs(uint) external view returns (address pair); function allPairsLength() external view returns (uint); function createPair(address tokenA, address tokenB) external returns (address pair); function setFeeTo(address) external; function setFeeToSetter(address) external; } interface IUniswapV2Router01 { function factory() external pure returns (address); function WETH() external pure returns (address); function addLiquidity( address tokenA, address tokenB, uint amountADesired, uint amountBDesired, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB, uint liquidity); function addLiquidityETH( address token, uint amountTokenDesired, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external payable returns (uint amountToken, uint amountETH, uint liquidity); function removeLiquidity( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB); function removeLiquidityETH( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountToken, uint amountETH); function removeLiquidityWithPermit( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountA, uint amountB); function removeLiquidityETHWithPermit( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountToken, uint amountETH); function swapExactTokensForTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapTokensForExactTokens( uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapExactETHForTokens(uint amountOutMin, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function swapTokensForExactETH(uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapExactTokensForETH(uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapETHForExactTokens(uint amountOut, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function quote(uint amountA, uint reserveA, uint reserveB) external pure returns (uint amountB); function getAmountOut(uint amountIn, uint reserveIn, uint reserveOut) external pure returns (uint amountOut); function getAmountIn(uint amountOut, uint reserveIn, uint reserveOut) external pure returns (uint amountIn); function getAmountsOut(uint amountIn, address[] calldata path) external view returns (uint[] memory amounts); function getAmountsIn(uint amountOut, address[] calldata path) external view returns (uint[] memory amounts); } interface IUniswapV2Router02 is IUniswapV2Router01 { function removeLiquidityETHSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountETH); function removeLiquidityETHWithPermitSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountETH); function swapExactTokensForTokensSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; function swapExactETHForTokensSupportingFeeOnTransferTokens( uint amountOutMin, address[] calldata path, address to, uint deadline ) external payable; function swapExactTokensForETHSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; } interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } interface IERC20Permit { function permit( address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) external; function nonces(address owner) external view returns (uint256); function DOMAIN_SEPARATOR() external view returns (bytes32); } library Address { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); (bool success, bytes memory returndata) = target.call{value: value}(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { (bool success, bytes memory returndata) = target.staticcall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { (bool success, bytes memory returndata) = target.delegatecall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function verifyCallResultFromTarget( address target, bool success, bytes memory returndata, string memory errorMessage ) internal view returns (bytes memory) { if (success) { if (returndata.length == 0) { require(isContract(target), "Address: call to non-contract"); } return returndata; } else { _revert(returndata, errorMessage); } } function verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) internal pure returns (bytes memory) { if (success) { return returndata; } else { _revert(returndata, errorMessage); } } function _revert(bytes memory returndata, string memory errorMessage) private pure { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } library SafeERC20 { using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require( (value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 oldAllowance = token.allowance(address(this), spender); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, oldAllowance + value)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { unchecked { uint256 oldAllowance = token.allowance(address(this), spender); require(oldAllowance >= value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, oldAllowance - value)); } } function forceApprove(IERC20 token, address spender, uint256 value) internal { bytes memory approvalCall = abi.encodeWithSelector(token.approve.selector, spender, value); if (!_callOptionalReturnBool(token, approvalCall)) { _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, 0)); _callOptionalReturn(token, approvalCall); } } function safePermit( IERC20Permit token, address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) internal { uint256 nonceBefore = token.nonces(owner); token.permit(owner, spender, value, deadline, v, r, s); uint256 nonceAfter = token.nonces(owner); require(nonceAfter == nonceBefore + 1, "SafeERC20: permit did not succeed"); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); require(returndata.length == 0 || abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } function _callOptionalReturnBool(IERC20 token, bytes memory data) private returns (bool) { (bool success, bytes memory returndata) = address(token).call(data); return success && (returndata.length == 0 || abi.decode(returndata, (bool))) && Address.isContract(address(token)); } } contract UniswapHandler { using SafeERC20 for IERC20; IUniswapV2Router02 public router; IUniswapV2Factory public factory; function _swap( address[] memory _path, uint256 _amountIn, uint256 _amountOutMin, address _recipient ) internal returns (uint256) { IERC20(_path[0]).safeIncreaseAllowance(address(router), _amountIn); uint256[] memory amounts = router.swapExactTokensForTokens( _amountIn, _amountOutMin, _path, _recipient, block.timestamp + 120 ); return amounts[_path.length - 1]; } function getReserves(address _tokenIn, address _tokenOut) external view returns (uint256 reserveIn, uint256 reserveOut) { IUniswapV2Pair pair = IUniswapV2Pair( factory.getPair(_tokenIn, _tokenOut) ); (uint256 reserve0, uint256 reserve1, ) = pair.getReserves(); return _tokenIn < _tokenOut ? (reserve0, reserve1) : (reserve1, reserve0); } function getAmountOutMin(uint256 _amountIn, address[] memory _path) public view returns (uint256) { uint256[] memory amountOutMins = router.getAmountsOut(_amountIn, _path); return amountOutMins[_path.length - 1]; } function getAmountsOut(uint256 _amountIn, address[] memory _path) external view returns (uint256[] memory) { return router.getAmountsOut(_amountIn, _path); } } contract OrderBook is UniswapHandler, Pausable { enum Status { None, Open, Filled, Canceled } struct Order { bytes32 id; address tokenIn; address tokenOut; uint256 amountIn; uint256 amountOutMin; address recipient; address creator; uint256 createdAt; uint256 expiration; Status status; } mapping(bytes32 => Order) public orders; mapping(address => uint256) private _nonces; mapping(address => mapping(address => uint256)) internal _lockedBalance; bytes32[] public openOrders; event OrderPlaced( bytes32 indexed orderId, address tokenIn, address tokenOut, uint256 amountIn, uint256 amountOutMin, address indexed recipient, address indexed creator, uint256 expiration, uint256 timestamp ); event OrderCanceled( bytes32 indexed orderId, address indexed creator, uint256 timestamp ); function placeOrder( address _tokenIn, address _tokenOut, uint256 _amountIn, uint256 _amountOutMin, address _recipient, uint256 _expiration ) external whenNotPaused { require(_tokenIn != address(0), "Invalid input token address"); require(_tokenOut != address(0), "Invalid output token address"); require(_amountIn > 0, "Invalid input amount"); require(_amountOutMin > 0, "Invalid output amount"); require(_recipient != address(0), "Invalid recipient address"); require(_expiration > block.timestamp, "Invalid expiration timestamp"); uint256 balance = IERC20(_tokenIn).balanceOf(msg.sender); require(balance >= _amountIn, "Insufficient balance"); uint256 lockedBalance = _lockedBalance[msg.sender][_tokenIn]; uint256 availableBalance = balance > lockedBalance ? balance - lockedBalance : 0; require(availableBalance >= _amountIn, "Unavailable balance"); uint256 allowance = IERC20(_tokenIn).allowance( msg.sender, address(this) ); require(allowance >= _amountIn, "Insufficient allowance"); bytes32 id = keccak256( abi.encodePacked(address(this), msg.sender, _nonces[msg.sender]++) ); Order storage order = orders[id]; order.id = id; order.tokenIn = _tokenIn; order.tokenOut = _tokenOut; order.amountIn = _amountIn; order.amountOutMin = _amountOutMin; order.recipient = _recipient; order.creator = msg.sender; order.createdAt = block.timestamp; order.expiration = _expiration; _lockedBalance[order.creator][order.tokenIn] += order.amountIn; _addOpenOrder(order); emit OrderPlaced( id, _tokenIn, _tokenOut, _amountIn, _amountOutMin, _recipient, msg.sender, _expiration, block.timestamp ); } function cancelOrder(bytes32 _orderId) external { Order storage order = orders[_orderId]; require(msg.sender == order.creator, "Only order creator"); _cancelOrder(order); } function cancelExpiredOrders(bytes32[] memory _orderIds) external { for (uint256 i = 0; i < _orderIds.length; i++) { bytes32 orderId = _orderIds[i]; Order storage order = orders[orderId]; if (order.expiration <= block.timestamp) { _cancelOrder(order); } } } function _cancelOrder(Order storage _order) private { require(_order.status == Status.Open, "Cannot cancel unopen order"); _order.status = Status.Canceled; _lockedBalance[_order.creator][_order.tokenIn] -= _order.amountIn; _removeOpenOrder(_order.id); emit OrderCanceled(_order.id, _order.creator, block.timestamp); } function _removeOpenOrder(bytes32 _orderId) internal { uint256 length = openOrders.length; for (uint256 i = 0; i < length; i++) { if (openOrders[i] == _orderId) { openOrders[i] = openOrders[length - 1]; openOrders.pop(); break; } } } function _addOpenOrder(Order storage _order) private { _order.status = Status.Open; openOrders.push(_order.id); } function getAvailableBalance(address _account, address _token) external view returns (uint256) { uint256 balance = IERC20(_token).balanceOf(_account); uint256 lockedBalance = _lockedBalance[_account][_token]; return balance > lockedBalance ? balance - lockedBalance : 0; } function getLockedBalance(address _account, address _token) external view returns (uint256) { return _lockedBalance[_account][_token]; } function getNonce(address _account) external view returns (uint256) { return _nonces[_account]; } function getOrder(bytes32 _orderId) public view returns ( bytes32 id, address tokenIn, address tokenOut, uint256 amountIn, uint256 amountOutMin, address recipient, address creator, uint256 createdAt, uint256 expiration, uint8 status ) { Order storage order = orders[_orderId]; id = order.id; tokenIn = order.tokenIn; tokenOut = order.tokenOut; amountIn = order.amountIn; amountOutMin = order.amountOutMin; recipient = order.recipient; createdAt = order.createdAt; creator = order.creator; expiration = order.expiration; status = uint8(order.status); } function getOpenOrders() external view returns (bytes32[] memory) { return openOrders; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } modifier onlyOwner() { _checkOwner(); _; } function owner() public view virtual returns (address) { return _owner; } function _checkOwner() internal view virtual { require(owner() == _msgSender(), "Ownable: caller is not the owner"); } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } contract FeeManager is Ownable { uint256 public constant DENOMINATOR = 10000; uint256 public executorFeeNumerator = 15; uint256 public feeNumerator = 5; address public feeTo; event FeeSet(uint256 feeNumerator, uint256 timestamp); event ExecutorFeeSet(uint256 executorFeeNumerator, uint256 timestamp); event FeeToSet(address feeTo, uint256 timestamp); function calculateFees(uint256 _amount) public view returns (uint256 fee, uint256 executorFee) { fee = (_amount * feeNumerator) / DENOMINATOR; executorFee = (_amount * executorFeeNumerator) / DENOMINATOR; } function setFeeNumerator(uint256 _feeNumerator) external onlyOwner { feeNumerator = _feeNumerator; emit FeeSet(_feeNumerator, block.timestamp); } function setExecutorFeeNumerator(uint256 _executorFeeNumerator) external onlyOwner { executorFeeNumerator = _executorFeeNumerator; emit ExecutorFeeSet(_executorFeeNumerator, block.timestamp); } function setFeeTo(address _feeTo) external onlyOwner { require(_feeTo != address(0), "Invalid fee to address"); feeTo = _feeTo; emit FeeToSet(feeTo, block.timestamp); } }


contract MateCore is OrderBook, FeeManager, ReentrancyGuard {
    using SafeERC20 for IERC20;
    address public immutable mate;
    constructor(
        address _router,
        address _mate,
        address _feeTo
    ) {
        router = IUniswapV2Router02(_router);
        factory = IUniswapV2Factory(router.factory());
        mate = _mate;
        feeTo = _feeTo;
    }
    event OrderExecuted(
        bytes32 indexed orderId,
        address indexed creator,
        address indexed executor,
        uint256 amountOut,
        uint256 timestamp
    );
    function canExecuteOrder(bytes32 _orderId, address[] memory _pathToTokenOut)
        external
        view
        returns (bool success, string memory reason)
    {
        return _canExecuteOrder(_orderId, _pathToTokenOut, new address[](0));
    }
    function canExecuteOrder(
        bytes32 _orderId,
        address[] memory _pathToTokenOut,
        address[] memory _pathToMate
    ) external view returns (bool success, string memory reason) {
        return _canExecuteOrder(_orderId, _pathToTokenOut, _pathToMate);
    }
    function _canExecuteOrder(
        bytes32 _orderId,
        address[] memory _pathToTokenOut,
        address[] memory _pathToMate
    ) internal view returns (bool success, string memory reason) {
        if (paused()) {
            return (false, "Paused");
        }
        Order storage order = orders[_orderId];
        uint256 balance = IERC20(order.tokenIn).balanceOf(order.creator);
        if (balance < order.amountIn) return (false, "Insufficient balance");
        uint256 allowance = IERC20(order.tokenIn).allowance(
            order.creator,
            address(this)
        );
        if (allowance < order.amountIn)
            return (false, "Insufficient allowance");
        if (block.timestamp > order.expiration) return (false, "Expired order");
        if (order.status != Status.Open) return (false, "Invalid status");
        if (
            _pathToTokenOut.length < 1 ||
            _pathToTokenOut[0] != order.tokenIn ||
            _pathToTokenOut[_pathToTokenOut.length - 1] != order.tokenOut
        ) return (false, "Invalid path to output token");
        if (order.tokenIn != mate && _pathToMate.length > 1) {
            if (
                _pathToMate[0] != order.tokenIn ||
                _pathToMate[_pathToMate.length - 1] != mate
            ) return (false, "Invalid path to Mate token");
        }
        (uint256 fee, uint256 executorFee) = calculateFees(order.amountIn);
        uint256 amountInWithFees = order.amountIn - fee - executorFee;
        uint256 amountOutMin = getAmountOutMin(
            amountInWithFees,
            _pathToTokenOut
        );
        if (amountOutMin < order.amountOutMin)
            return (false, "Insufficient output amount");
        return (true, "");
    }
    function executeOrder(bytes32 _orderId, address[] memory _pathToTokenOut)
        external
    {
        _executeOrder(_orderId, _pathToTokenOut, new address[](0));
    }
    function executeOrder(
        bytes32 _orderId,
        address[] memory _pathToTokenOut,
        address[] memory _pathToMate
    ) external {
        _executeOrder(_orderId, _pathToTokenOut, _pathToMate);
    }
    function _executeOrder(
        bytes32 _orderId,
        address[] memory _pathToTokenOut,
        address[] memory _pathToMate
    ) internal nonReentrant whenNotPaused {
        Order storage order = orders[_orderId];
        uint256 balance = IERC20(order.tokenIn).balanceOf(order.creator);
        require(balance >= order.amountIn, "Insufficient balance");
        uint256 allowance = IERC20(order.tokenIn).allowance(
            order.creator,
            address(this)
        );
        require(allowance >= order.amountIn, "Insufficient allowance");
        require(block.timestamp <= order.expiration, "Expired order");
        require(order.status == Status.Open, "Invalid status");
        require(
            _pathToTokenOut.length > 1 &&
                _pathToTokenOut[0] == order.tokenIn &&
                _pathToTokenOut[_pathToTokenOut.length - 1] == order.tokenOut,
            "Invalid path to output token"
        );
        if (order.tokenIn != mate && _pathToMate.length > 1) {
            require(
                _pathToMate[0] == order.tokenIn &&
                    _pathToMate[_pathToMate.length - 1] == mate,
                "Invalid path to Mate token"
            );
        }
        (uint256 fee, uint256 executorFee) = calculateFees(order.amountIn);
        uint256 amountInWithFees = order.amountIn - fee - executorFee;
        uint256 amountOutMin = getAmountOutMin(
            amountInWithFees,
            _pathToTokenOut
        );
        require(
            amountOutMin >= order.amountOutMin,
            "Insufficient output amount"
        );
        order.status = Status.Filled;
        _lockedBalance[order.creator][order.tokenIn] -= order.amountIn;
        IERC20(order.tokenIn).safeTransferFrom(
            order.creator,
            address(this),
            order.amountIn
        );
        uint256 amountOut = _swap(
            _pathToTokenOut,
            amountInWithFees,
            order.amountOutMin,
            order.recipient
        );
        _removeOpenOrder(order.id);
        _transferFees(fee, executorFee, order.tokenIn, _pathToMate);
        emit OrderExecuted(
            _orderId,
            order.creator,
            msg.sender,
            amountOut,
            block.timestamp
        );
    }
    function _transferFees(
        uint256 _fee,
        uint256 _executorFee,
        address _tokenIn,
        address[] memory _pathToMate
    ) internal {
        if (_fee > 0) {
            IERC20(_tokenIn).safeTransfer(feeTo, _fee);
        }
        if (_executorFee > 0) {
            if (_tokenIn == mate || _pathToMate.length <= 1) {
                IERC20(_tokenIn).safeTransfer(msg.sender, _executorFee);
            } else {
                _swap(
                    _pathToMate,
                    _executorFee,
                    getAmountOutMin(_executorFee, _pathToMate),
                    msg.sender
                );
            }
        }
    }
    function pause() external onlyOwner {
        _pause();
    }
    function unpause() external onlyOwner {
        _unpause();
    }
}