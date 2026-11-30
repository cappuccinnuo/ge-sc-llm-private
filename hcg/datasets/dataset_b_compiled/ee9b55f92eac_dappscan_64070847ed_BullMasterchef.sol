pragma solidity 0.8.4;
abstract contract ReentrancyGuard { uint256 private constant _NOT_ENTERED = 1; uint256 private constant _ENTERED = 2; uint256 private _status; constructor() { _status = _NOT_ENTERED; } modifier nonReentrant() { _nonReentrantBefore(); _; _nonReentrantAfter(); } function _nonReentrantBefore() private { require(_status != _ENTERED, "ReentrancyGuard: reentrant call"); _status = _ENTERED; } function _nonReentrantAfter() private { _status = _NOT_ENTERED; } function _reentrancyGuardEntered() internal view returns (bool) { return _status == _ENTERED; } } interface IERC721Receiver { function onERC721Received( address operator, address from, uint256 tokenId, bytes calldata data ) external returns (bytes4); } contract ERC721Holder is IERC721Receiver { function onERC721Received(address, address, uint256, bytes memory) public virtual override returns (bytes4) { return this.onERC721Received.selector; } } library Address { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); (bool success, bytes memory returndata) = target.call{value: value}(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { (bool success, bytes memory returndata) = target.staticcall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { (bool success, bytes memory returndata) = target.delegatecall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function verifyCallResultFromTarget( address target, bool success, bytes memory returndata, string memory errorMessage ) internal view returns (bytes memory) { if (success) { if (returndata.length == 0) { require(isContract(target), "Address: call to non-contract"); } return returndata; } else { _revert(returndata, errorMessage); } } function verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) internal pure returns (bytes memory) { if (success) { return returndata; } else { _revert(returndata, errorMessage); } } function _revert(bytes memory returndata, string memory errorMessage) private pure { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b > a) return (false, 0); return (true, a - b); } } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b == 0) return (false, 0); return (true, a / b); } } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { unchecked { if (b == 0) return (false, 0); return (true, a % b); } } function add(uint256 a, uint256 b) internal pure returns (uint256) { return a + b; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { return a * b; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b <= a, errorMessage); return a - b; } } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b > 0, errorMessage); return a / b; } } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { unchecked { require(b > 0, errorMessage); return a % b; } } } interface IBEP20 { function totalSupply() external view returns (uint256); function decimals() external view returns (uint8); function symbol() external view returns (string memory); function name() external view returns (string memory); function getOwner() external view returns (address); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address _owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeBEP20 { using SafeMath for uint256; using Address for address; function safeTransfer( IBEP20 token, address to, uint256 value ) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom( IBEP20 token, address from, address to, uint256 value ) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove( IBEP20 token, address spender, uint256 value ) internal { require( (value == 0) || (token.allowance(address(this), spender) == 0), "SafeBEP20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance( IBEP20 token, address spender, uint256 value ) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance( IBEP20 token, address spender, uint256 value ) internal { uint256 newAllowance = token.allowance(address(this), spender).sub( value, "SafeBEP20: decreased allowance below zero" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IBEP20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeBEP20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeBEP20: BEP20 operation did not succeed"); } } } interface IUniswapV2Factory { event PairCreated(address indexed token0, address indexed token1, address pair, uint); function feeTo() external view returns (address); function feeToSetter() external view returns (address); function getPair(address tokenA, address tokenB) external view returns (address pair); function allPairs(uint) external view returns (address pair); function allPairsLength() external view returns (uint); function createPair(address tokenA, address tokenB) external returns (address pair); function setFeeTo(address) external; function setFeeToSetter(address) external; } interface IUniswapV2Router01 { function factory() external pure returns (address); function WETH() external pure returns (address); function addLiquidity( address tokenA, address tokenB, uint amountADesired, uint amountBDesired, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB, uint liquidity); function addLiquidityETH( address token, uint amountTokenDesired, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external payable returns (uint amountToken, uint amountETH, uint liquidity); function removeLiquidity( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline ) external returns (uint amountA, uint amountB); function removeLiquidityETH( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountToken, uint amountETH); function removeLiquidityWithPermit( address tokenA, address tokenB, uint liquidity, uint amountAMin, uint amountBMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountA, uint amountB); function removeLiquidityETHWithPermit( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountToken, uint amountETH); function swapExactTokensForTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapTokensForExactTokens( uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline ) external returns (uint[] memory amounts); function swapExactETHForTokens(uint amountOutMin, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function swapTokensForExactETH(uint amountOut, uint amountInMax, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapExactTokensForETH(uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline) external returns (uint[] memory amounts); function swapETHForExactTokens(uint amountOut, address[] calldata path, address to, uint deadline) external payable returns (uint[] memory amounts); function quote(uint amountA, uint reserveA, uint reserveB) external pure returns (uint amountB); function getAmountOut(uint amountIn, uint reserveIn, uint reserveOut) external pure returns (uint amountOut); function getAmountIn(uint amountOut, uint reserveIn, uint reserveOut) external pure returns (uint amountIn); function getAmountsOut(uint amountIn, address[] calldata path) external view returns (uint[] memory amounts); function getAmountsIn(uint amountOut, address[] calldata path) external view returns (uint[] memory amounts); } interface IUniswapV2Router02 is IUniswapV2Router01 { function removeLiquidityETHSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline ) external returns (uint amountETH); function removeLiquidityETHWithPermitSupportingFeeOnTransferTokens( address token, uint liquidity, uint amountTokenMin, uint amountETHMin, address to, uint deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint amountETH); function swapExactTokensForTokensSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; function swapExactETHForTokensSupportingFeeOnTransferTokens( uint amountOutMin, address[] calldata path, address to, uint deadline ) external payable; function swapExactTokensForETHSupportingFeeOnTransferTokens( uint amountIn, uint amountOutMin, address[] calldata path, address to, uint deadline ) external; } interface IERC165 { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface IERC721 is IERC165 { event Transfer(address indexed from, address indexed to, uint256 indexed tokenId); event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId); event ApprovalForAll(address indexed owner, address indexed operator, bool approved); function balanceOf(address owner) external view returns (uint256 balance); function ownerOf(uint256 tokenId) external view returns (address owner); function safeTransferFrom(address from, address to, uint256 tokenId, bytes calldata data) external; function safeTransferFrom(address from, address to, uint256 tokenId) external; function transferFrom(address from, address to, uint256 tokenId) external; function approve(address to, uint256 tokenId) external; function setApprovalForAll(address operator, bool approved) external; function getApproved(uint256 tokenId) external view returns (address operator); function isApprovedForAll(address owner, address operator) external view returns (bool); } interface IBullNFT is IERC721{ function mint(uint256 _boostId, address _to) external; function canMint(uint256 _boostId) external view returns(bool); function remainingMint(uint256 _boostId) external view returns(uint256); function hasBoost(address _user, uint256 _boostId) external view returns(bool); function getBoost(uint256 _nftId) external view returns (uint256); function getBonus(uint256 _nftId) external view returns(uint256); function getAuthorizedMiner(uint256 _boostId) external view returns(address); } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } modifier onlyOwner() { _checkOwner(); _; } function owner() public view virtual returns (address) { return _owner; } function _checkOwner() internal view virtual { require(owner() == _msgSender(), "Ownable: caller is not the owner"); } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } contract BEP20 is Context, IBEP20, Ownable { using SafeMath for uint256; using Address for address; mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; constructor(string memory name, string memory symbol) public { _name = name; _symbol = symbol; _decimals = 18; } function getOwner() external override view returns (address) { return owner(); } function name() public override view returns (string memory) { return _name; } function decimals() public override view returns (uint8) { return _decimals; } function symbol() public override view returns (string memory) { return _symbol; } function totalSupply() public override view returns (uint256) { return _totalSupply; } function balanceOf(address account) public override view returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public override view returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom( address sender, address recipient, uint256 amount ) public override returns (bool) { _transfer(sender, recipient, amount); _approve( sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "BEP20: transfer amount exceeds allowance") ); return true; } function increaseAllowance(address spender, uint256 addedValue) public returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public returns (bool) { _approve( _msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "BEP20: decreased allowance below zero") ); return true; } function mint(uint256 amount) public onlyOwner returns (bool) { _mint(_msgSender(), amount); return true; } function _transfer( address sender, address recipient, uint256 amount ) internal virtual { require(sender != address(0), "BEP20: transfer from the zero address"); require(recipient != address(0), "BEP20: transfer to the zero address"); _balances[sender] = _balances[sender].sub(amount, "BEP20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal { require(account != address(0), "BEP20: mint to the zero address"); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal { require(account != address(0), "BEP20: burn from the zero address"); _balances[account] = _balances[account].sub(amount, "BEP20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve( address owner, address spender, uint256 amount ) internal { require(owner != address(0), "BEP20: approve from the zero address"); require(spender != address(0), "BEP20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _burnFrom(address account, uint256 amount) internal { _burn(account, amount); _approve( account, _msgSender(), _allowances[account][_msgSender()].sub(amount, "BEP20: burn amount exceeds allowance") ); } } contract BullGovernance { using SafeMath for uint256; mapping (address => address) internal _delegates; struct Checkpoint { uint32 fromBlock; uint256 votes; } mapping (address => mapping (uint32 => Checkpoint)) public checkpoints; mapping (address => uint32) public numCheckpoints; bytes32 public constant DOMAIN_TYPEHASH = keccak256("EIP712Domain(string name,uint256 chainId,address verifyingContract)"); bytes32 public constant DELEGATION_TYPEHASH = keccak256("Delegation(address delegatee,uint256 nonce,uint256 expiry)"); mapping (address => uint) public nonces; event DelegateChanged(address indexed delegator, address indexed fromDelegate, address indexed toDelegate); event DelegateVotesChanged(address indexed delegate, uint previousBalance, uint newBalance); IBEP20 bullToken; constructor(address _bullToken) public { bullToken = IBEP20(_bullToken); } function delegates(address delegator) external view returns (address) { return _delegates[delegator]; } function delegate(address delegatee) external { return _delegate(msg.sender, delegatee); } function delegateBySig( address delegatee, uint nonce, uint expiry, uint8 v, bytes32 r, bytes32 s ) external { bytes32 domainSeparator = keccak256( abi.encode( DOMAIN_TYPEHASH, keccak256(bytes(bullToken.name())), getChainId(), address(this) ) ); bytes32 structHash = keccak256( abi.encode( DELEGATION_TYPEHASH, delegatee, nonce, expiry ) ); bytes32 digest = keccak256( abi.encodePacked( "\x19\x01", domainSeparator, structHash ) ); address signatory = ecrecover(digest, v, r, s); require(signatory != address(0), "BULL::delegateBySig: invalid signature"); require(nonce == nonces[signatory]++, "BULL::delegateBySig: invalid nonce"); require(block.timestamp <= expiry, "BULL::delegateBySig: signature expired"); return _delegate(signatory, delegatee); } function getCurrentVotes(address account) external view returns (uint256) { uint32 nCheckpoints = numCheckpoints[account]; return nCheckpoints > 0 ? checkpoints[account][nCheckpoints - 1].votes : 0; } function getPriorVotes(address account, uint blockNumber) external view returns (uint256) { require(blockNumber < block.number, "BULL::getPriorVotes: not yet determined"); uint32 nCheckpoints = numCheckpoints[account]; if (nCheckpoints == 0) { return 0; } if (checkpoints[account][nCheckpoints - 1].fromBlock <= blockNumber) { return checkpoints[account][nCheckpoints - 1].votes; } if (checkpoints[account][0].fromBlock > blockNumber) { return 0; } uint32 lower = 0; uint32 upper = nCheckpoints - 1; while (upper > lower) { uint32 center = upper - (upper - lower) / 2; Checkpoint memory cp = checkpoints[account][center]; if (cp.fromBlock == blockNumber) { return cp.votes; } else if (cp.fromBlock < blockNumber) { lower = center; } else { upper = center - 1; } } return checkpoints[account][lower].votes; } function _delegate(address delegator, address delegatee) internal { address currentDelegate = _delegates[delegator]; uint256 delegatorBalance = bullToken.balanceOf(delegator); _delegates[delegator] = delegatee; emit DelegateChanged(delegator, currentDelegate, delegatee); _moveDelegates(currentDelegate, delegatee, delegatorBalance); } function _moveDelegates(address srcRep, address dstRep, uint256 amount) internal { if (srcRep != dstRep && amount > 0) { if (srcRep != address(0)) { uint32 srcRepNum = numCheckpoints[srcRep]; uint256 srcRepOld = srcRepNum > 0 ? checkpoints[srcRep][srcRepNum - 1].votes : 0; uint256 srcRepNew = srcRepOld.sub(amount); _writeCheckpoint(srcRep, srcRepNum, srcRepOld, srcRepNew); } if (dstRep != address(0)) { uint32 dstRepNum = numCheckpoints[dstRep]; uint256 dstRepOld = dstRepNum > 0 ? checkpoints[dstRep][dstRepNum - 1].votes : 0; uint256 dstRepNew = dstRepOld.add(amount); _writeCheckpoint(dstRep, dstRepNum, dstRepOld, dstRepNew); } } } function _writeCheckpoint( address delegatee, uint32 nCheckpoints, uint256 oldVotes, uint256 newVotes ) internal { uint32 blockNumber = safe32(block.number, "BULL::_writeCheckpoint: block number exceeds 32 bits"); if (nCheckpoints > 0 && checkpoints[delegatee][nCheckpoints - 1].fromBlock == blockNumber) { checkpoints[delegatee][nCheckpoints - 1].votes = newVotes; } else { checkpoints[delegatee][nCheckpoints] = Checkpoint(blockNumber, newVotes); numCheckpoints[delegatee] = nCheckpoints + 1; } emit DelegateVotesChanged(delegatee, oldVotes, newVotes); } function safe32(uint n, string memory errorMessage) internal pure returns (uint32) { require(n < 2**32, errorMessage); return uint32(n); } function getChainId() internal view returns (uint) { uint256 chainId; assembly { chainId := chainid() } return chainId; } } contract BullToken is BEP20, BullGovernance { using SafeMath for uint256; uint16 public transferTaxRate = 500; uint16 public burnRate = 20; uint16 public constant MAXIMUM_TRANSFER_TAX_RATE = 1000; address public constant BURN_ADDRESS = 0x000000000000000000000000000000000000dEaD; uint16 public maxBalanceAmountRate = 50; mapping(address => bool) private _excludedFromAntiWhale; mapping(address => bool) private _excludedFromTax; bool public swapAndLiquifyEnabled = false; uint256 public minAmountToLiquify = 500 ether; IUniswapV2Router02 public bullSwapRouter; address lpLocker; address public bullSwapPair; bool private _inSwapAndLiquify; address private _operator; IBullNFT public bullNFT; uint256 goldenBull = 1; uint256 silverBull = 2; uint256 bronzeBull = 3; event OperatorTransferred(address indexed previousOperator, address indexed newOperator); event TransferTaxRateUpdated(address indexed operator, uint256 previousRate, uint256 newRate); event BurnRateUpdated(address indexed operator, uint256 previousRate, uint256 newRate); event maxBalanceAmountRateUpdated(address indexed operator, uint256 previousRate, uint256 newRate); event SwapAndLiquifyEnabledUpdated(address indexed operator, bool enabled); event MinAmountToLiquifyUpdated(address indexed operator, uint256 previousAmount, uint256 newAmount); event BullSwapRouterUpdated(address indexed operator, address indexed router, address indexed pair); event SwapAndLiquify(uint256 tokensSwapped, uint256 ethReceived, uint256 tokensIntoLiqudity); modifier onlyOperator() { require(_operator == msg.sender, "operator: caller is not the operator"); _; } modifier antiWhale(address sender, address recipient, uint256 amount) { if (maxBalanceAmount() > 0) { if ( _excludedFromAntiWhale[recipient] == false && sender != owner() ) { require(balanceOf(recipient).add(amount) <= maxBalanceAmount(), "BULL::antiWhale: Transfer would exceed the maxBalanceAmount of the recipient"); } } _; } modifier lockTheSwap { _inSwapAndLiquify = true; _; _inSwapAndLiquify = false; } modifier transferTaxFree { uint16 _transferTaxRate = transferTaxRate; transferTaxRate = 0; _; transferTaxRate = _transferTaxRate; } constructor() public BEP20("BullSwap Token", "BULL") BullGovernance(address(this)) { _operator = _msgSender(); lpLocker = _msgSender(); emit OperatorTransferred(address(0), _operator); _excludedFromAntiWhale[msg.sender] = true; _excludedFromAntiWhale[address(0)] = true; _excludedFromAntiWhale[address(this)] = true; _excludedFromAntiWhale[BURN_ADDRESS] = true; _excludedFromTax[msg.sender] = true; } function mint(address _to, uint256 _amount) public onlyOwner { _mint(_to, _amount); _moveDelegates(address(0), _delegates[_to], _amount); } function _transfer(address sender, address recipient, uint256 amount) internal virtual override antiWhale(sender, recipient, amount) { if ( swapAndLiquifyEnabled == true && _inSwapAndLiquify == false && address(bullSwapRouter) != address(0) && bullSwapPair != address(0) && sender != bullSwapPair && sender != owner() ) { swapAndLiquify(); } if (recipient == BURN_ADDRESS || transferTaxRate == 0 || _excludedFromTax[sender] || _excludedFromTax[recipient]) { super._transfer(sender, recipient, amount); } else { uint256 userTransferTaxRate = transferTaxRate; if(address(bullNFT) != address(0)){ if(bullNFT.hasBoost(sender, goldenBull) || bullNFT.hasBoost(recipient, goldenBull)){ userTransferTaxRate = userTransferTaxRate.sub(userTransferTaxRate.mul(bullNFT.getBonus(goldenBull)).div(10000)); }else if(bullNFT.hasBoost(sender, silverBull) || bullNFT.hasBoost(recipient, silverBull)){ userTransferTaxRate = userTransferTaxRate.sub(userTransferTaxRate.mul(bullNFT.getBonus(silverBull)).div(10000)); }else if(bullNFT.hasBoost(sender, bronzeBull) || bullNFT.hasBoost(recipient, bronzeBull)){ userTransferTaxRate = userTransferTaxRate.sub(userTransferTaxRate.mul(bullNFT.getBonus(bronzeBull)).div(10000)); } } uint256 taxAmount = amount.mul(userTransferTaxRate).div(10000); uint256 burnAmount = taxAmount.mul(burnRate).div(100); uint256 liquidityAmount = taxAmount.sub(burnAmount); require(taxAmount == burnAmount + liquidityAmount, "BULL::transfer: Burn value invalid"); uint256 sendAmount = amount.sub(taxAmount); require(amount == sendAmount + taxAmount, "BULL::transfer: Tax value invalid"); super._transfer(sender, BURN_ADDRESS, burnAmount); super._transfer(sender, address(this), liquidityAmount); super._transfer(sender, recipient, sendAmount); amount = sendAmount; } } function swapAndLiquify() private lockTheSwap transferTaxFree { uint256 contractTokenBalance = balanceOf(address(this)); uint256 maxBalanceAmount = maxBalanceAmount(); contractTokenBalance = contractTokenBalance > maxBalanceAmount ? maxBalanceAmount : contractTokenBalance; if (contractTokenBalance >= minAmountToLiquify) { uint256 liquifyAmount = minAmountToLiquify; uint256 half = liquifyAmount.div(2); uint256 otherHalf = liquifyAmount.sub(half); uint256 initialBalance = address(this).balance; swapTokensForEth(half); uint256 newBalance = address(this).balance.sub(initialBalance); addLiquidity(otherHalf, newBalance); emit SwapAndLiquify(half, newBalance, otherHalf); } } function swapTokensForEth(uint256 tokenAmount) private { address[] memory path = new address[](2); path[0] = address(this); path[1] = bullSwapRouter.WETH(); _approve(address(this), address(bullSwapRouter), tokenAmount); bullSwapRouter.swapExactTokensForETHSupportingFeeOnTransferTokens( tokenAmount, 0, path, address(this), block.timestamp ); } function addLiquidity(uint256 tokenAmount, uint256 ethAmount) private { _approve(address(this), address(bullSwapRouter), tokenAmount); bullSwapRouter.addLiquidityETH{value: ethAmount}( address(this), tokenAmount, 0, 0, lpLocker, block.timestamp ); } function maxBalanceAmount() public view returns (uint256) { return totalSupply().mul(maxBalanceAmountRate).div(10000); } function isExcludedFromAntiWhale(address _account) public view returns (bool) { return _excludedFromAntiWhale[_account]; } function isExcludedFromTax(address _account) public view returns (bool) { return _excludedFromTax[_account]; } receive() external payable {} function updateTransferTaxRate(uint16 _transferTaxRate) public onlyOperator { require(_transferTaxRate <= MAXIMUM_TRANSFER_TAX_RATE, "BULL::updateTransferTaxRate: Transfer tax rate must not exceed the maximum rate."); emit TransferTaxRateUpdated(msg.sender, transferTaxRate, _transferTaxRate); transferTaxRate = _transferTaxRate; } function updateBurnRate(uint16 _burnRate) public onlyOperator { require(_burnRate <= 100, "BULL::updateBurnRate: Burn rate must not exceed the maximum rate."); emit BurnRateUpdated(msg.sender, burnRate, _burnRate); burnRate = _burnRate; } function updatemaxBalanceAmountRate(uint16 _maxBalanceAmountRate) public onlyOperator { require(_maxBalanceAmountRate <= 10000, "BULL::updatemaxBalanceAmountRate: Max transfer amount rate must not exceed the maximum rate."); emit maxBalanceAmountRateUpdated(msg.sender, maxBalanceAmountRate, _maxBalanceAmountRate); maxBalanceAmountRate = _maxBalanceAmountRate; } function updateMinAmountToLiquify(uint256 _minAmount) public onlyOperator { emit MinAmountToLiquifyUpdated(msg.sender, minAmountToLiquify, _minAmount); minAmountToLiquify = _minAmount; } function setExcludedFromAntiWhale(address _account, bool _excluded) public onlyOperator { _excludedFromAntiWhale[_account] = _excluded; } function setExcludedFromTax(address _account, bool _excluded) public onlyOperator { _excludedFromTax[_account] = _excluded; } function updateSwapAndLiquifyEnabled(bool _enabled) public onlyOperator { emit SwapAndLiquifyEnabledUpdated(msg.sender, _enabled); swapAndLiquifyEnabled = _enabled; } function updateBullSwapRouter(address _router) public onlyOperator { bullSwapRouter = IUniswapV2Router02(_router); bullSwapPair = IUniswapV2Factory(bullSwapRouter.factory()).getPair(address(this), bullSwapRouter.WETH()); require(bullSwapPair != address(0), "BULL::updateBullSwapRouter: Invalid pair address."); emit BullSwapRouterUpdated(msg.sender, address(bullSwapRouter), bullSwapPair); } function updateBullNFTContract(address _bullNFT) external onlyOperator { bullNFT = IBullNFT(_bullNFT); } function updateLpLocker(address _lpLocker) external onlyOperator { lpLocker = _lpLocker; } function operator() public view returns (address) { return _operator; } function transferOperator(address newOperator) public onlyOperator { require(newOperator != address(0), "BULL::transferOperator: new operator is the zero address"); emit OperatorTransferred(_operator, newOperator); _operator = newOperator; } } contract RewardDistribution is Ownable { using SafeMath for uint256; using SafeBEP20 for IBEP20; struct UserInfo { uint256 amount; uint256 rewardDebt; } struct PoolInfo { IBEP20 lpToken; uint256 lastRewardBlock; uint256 accRewardTokenPerShare; uint32 allocPoint; } mapping(uint16 => PoolInfo) public poolInfo; uint16[] public poolPids; mapping(uint16 => mapping(address => UserInfo)) public userInfo; uint256 private totalAllocPoint = 0; uint256 public startBlock; uint128 public rewardPerBlock; uint256 public endBlockRewards; IBEP20 public rewardToken; uint256 public assignedRewards; address public masterchef; event Deposit(address indexed user, uint256 indexed pid, uint256 amount); event DepositRewards(uint256 amount); event Withdraw(address indexed user, uint256 indexed pid, uint256 amount); event EmergencyRewardWithdraw(address indexed user, uint256 amount); event Harvest(address indexed user, uint256 indexed pid, uint256 amount); constructor(IBEP20 _rewardToken, address _masterchef, uint256 _endBlockRewards) public { rewardToken = _rewardToken; masterchef = _masterchef; endBlockRewards = _endBlockRewards; } modifier onlyMasterchef(){ require(msg.sender == masterchef, "You are not the masterchef"); _; } modifier onlyOwnerOrMasterchef(){ require(msg.sender == masterchef || msg.sender == owner()); _; } mapping(uint256 => bool) public poolExistence; modifier nonDuplicated(uint256 _pid) { require(poolExistence[_pid] == false, "nonDuplicated: duplicated"); _; } function add(IBEP20 _lpToken, uint16 _pid) public onlyOwnerOrMasterchef nonDuplicated(_pid) { _massUpdatePools(); uint256 lastRewardBlock = block.number > startBlock ? block.number : startBlock; totalAllocPoint = totalAllocPoint.add(100); poolExistence[_pid] = true; poolPids.push(_pid); poolInfo[_pid] = (PoolInfo({ lpToken: _lpToken, allocPoint: 100, lastRewardBlock: lastRewardBlock, accRewardTokenPerShare: 0 })); } function getMultiplier(uint256 _from, uint256 _to) public view returns (uint256) { if (_to <= endBlockRewards) { return _to.sub(_from); } else if (_from >= endBlockRewards) { return 0; } else { return endBlockRewards.sub(_from); } } function pendingReward(uint16 _pid, address _user) external view returns (uint256) { PoolInfo storage pool = poolInfo[_pid]; UserInfo storage user = userInfo[_pid][_user]; uint256 accRewardTokenPerShare = pool.accRewardTokenPerShare; uint256 lpSupply = pool.lpToken.balanceOf(address(masterchef)); if (block.number > pool.lastRewardBlock && lpSupply != 0) { uint256 multiplier = getMultiplier(pool.lastRewardBlock, block.number); uint256 tokenReward = multiplier.mul(rewardPerBlock).mul(pool.allocPoint).div(totalAllocPoint); accRewardTokenPerShare = accRewardTokenPerShare.add(tokenReward.mul(1e30).div(lpSupply)); } return user.amount.mul(accRewardTokenPerShare).div(1e30).sub(user.rewardDebt); } function _updatePool(uint16 _pid) private { PoolInfo storage pool = poolInfo[_pid]; if (block.number <= pool.lastRewardBlock) { return; } uint256 lpSupply = pool.lpToken.balanceOf(address(masterchef)); if (lpSupply == 0 || rewardPerBlock == 0) { pool.lastRewardBlock = block.number; return; } uint256 multiplier = getMultiplier(pool.lastRewardBlock, block.number); uint256 tokenReward = multiplier.mul(rewardPerBlock).mul(pool.allocPoint).div(totalAllocPoint); pool.accRewardTokenPerShare = pool.accRewardTokenPerShare.add(tokenReward.mul(1e30).div(lpSupply)); assignedRewards = assignedRewards.add(tokenReward); pool.lastRewardBlock = block.number; } function _massUpdatePools() private { uint256 length = poolPids.length; for (uint16 pid = 0; pid < length; pid++) { _updatePool(poolPids[pid]); } } function safeTransferReward(address _to, uint256 _amount) internal { rewardToken.safeTransfer(_to, _amount); } function incrementBalance(uint16 _pid,uint256 _amount, address _user) public onlyMasterchef{ require(poolExistence[_pid], "pool not found"); require(_amount > 0, "IncrementBalance error: amount should be more than zero."); PoolInfo storage pool = poolInfo[_pid]; UserInfo storage user = userInfo[_pid][_user]; _updatePool(_pid); user.amount = user.amount.add(_amount); user.rewardDebt = user.amount.mul(pool.accRewardTokenPerShare).div(1e30); emit Deposit(_user, _pid, _amount); } function reduceBalance(uint16 _pid, uint256 _amount, address _user) public onlyMasterchef{ require(_amount > 0, "ReduceBalance error: amount should be more than zero."); PoolInfo storage pool = poolInfo[_pid]; UserInfo storage user = userInfo[_pid][_user]; _updatePool(_pid); if(user.amount < _amount){ _amount = user.amount; } if(_amount == 0){ return; } user.amount = user.amount.sub(_amount); user.rewardDebt = user.amount.mul(pool.accRewardTokenPerShare).div(1e30); emit Withdraw(_user, _pid, _amount); } function harvest(uint16 _pid, address _user) public onlyMasterchef{ PoolInfo storage pool = poolInfo[_pid]; UserInfo storage user = userInfo[_pid][_user]; _updatePool(_pid); uint256 pending = user.amount.mul(pool.accRewardTokenPerShare).div(1e30).sub(user.rewardDebt); if(pending > 0) { uint256 currentRewardBalance = rewardBalance(); if(currentRewardBalance > 0) { if(pending > currentRewardBalance) { pending = currentRewardBalance; } require(assignedRewards >= pending, "Ups harvest"); assignedRewards = assignedRewards.sub(pending); safeTransferReward(_user, pending); user.rewardDebt = user.amount.mul(pool.accRewardTokenPerShare).div(1e30); emit Harvest(_user, _pid, pending); } } } function rewardBalance() public view returns (uint256) { return rewardToken.balanceOf(address(this)); } function depositRewards(uint256 _newRewards) external onlyOwner{ rewardToken.safeTransferFrom(msg.sender, address(this), _newRewards); _massUpdatePools(); updateRewardPerBlock(); emit DepositRewards(_newRewards); } function updateRewardPerBlock() internal{ uint256 rewardsAvailable = rewardToken.balanceOf(address(this)).sub(assignedRewards); require(block.number < endBlockRewards, "Rewards distribution finished"); rewardPerBlock = uint128(rewardsAvailable.div(endBlockRewards.sub(block.number))); } function updateEndBlockRewards(uint256 _endBlockReward) external onlyOwner{ _massUpdatePools(); endBlockRewards = _endBlockReward; updateRewardPerBlock(); } function updateMasterchef(address _masterchef) external onlyOwner{ masterchef = _masterchef; } function emergencyWithdrawRewards(uint256 _amount) external onlyOwner{ require(_amount <= rewardBalance(), 'not enough rewards'); safeTransferReward(msg.sender, rewardToken.balanceOf(address(this))); rewardPerBlock = 0; emit EmergencyRewardWithdraw(msg.sender, _amount); } } interface IBullReferral { function recordReferral(address user, address referrer) external; function recordReferralCommission(address referrer, uint256 commission) external; function getReferrer(address user) external view returns (address); }






contract MasterChef is ERC721Holder, Ownable, ReentrancyGuard {
    using SafeMath for uint256;
    using SafeBEP20 for IBEP20;
    struct UserInfo {
        uint256 amount;          
        uint256 rewardDebt;      
        uint256 rewardLockedUp;   
        uint256 strength;  
        uint256 nftId;  
        uint64 nextHarvestUntil;  
        uint64 lastHarvest;  
    }
    struct PoolInfo {
        IBEP20 lpToken;             
        uint256 lastRewardBlock;    
        uint256 accBullPerShare;   
        uint256 totalStrength;      
        uint32 allocPoint;         
        uint32 harvestInterval;    
        uint16 depositFeeBP;        
    }
    BullToken public bull;
    address public devAddress;
    address public feeAddress;
    uint128 public bullPerBlock;
    uint256 public constant MAXIMUM_HARVEST_INTERVAL = 7 days;
    PoolInfo[] public poolInfo;
    mapping(uint16 => mapping(address => UserInfo)) public userInfo;
    uint256 public totalAllocPoint = 0;
    uint256 public startBlock;
    uint256 public totalLockedUpRewards;
    RewardDistribution public rewardDistribution;
    IBullReferral public bullReferral;
    uint16 public referralCommissionRate = 200;
    uint16 public constant MAXIMUM_REFERRAL_COMMISSION_RATE = 1000;
    uint8 thePersistentBull = 4;
    uint8 bullseye = 5;
    uint8 missedBull = 6;
    uint8 bullFarmer = 8;
    uint32 constant private TWO_DAYS = 2 days;  
    uint256 constant private MINIMUM_REWARDS_FOR_NFT = 100 * 10**18;
    IBullNFT public bullNFT;
    event Deposit(address indexed user, uint256 indexed pid, uint256 amount);
    event Withdraw(address indexed user, uint256 indexed pid, uint256 amount);
    event EmergencyWithdraw(address indexed user, uint256 indexed pid, uint256 amount);
    event DepositNFT(address indexed user, uint256 indexed pid, uint256 nftId);
    event WithdrawNFT(address indexed user, uint256 indexed pid, uint256 nftId);
    event EmissionRateUpdated(address indexed caller, uint256 previousAmount, uint256 newAmount);
    event ReferralCommissionPaid(address indexed user, address indexed referrer, uint256 commissionAmount);
    event RewardLockedUp(address indexed user, uint256 indexed pid, uint256 amountLockedUp);
    event RewardPaid(address indexed user, uint256 indexed pid, uint256 amountReward);
    constructor(
        BullToken _bull,
        IBullNFT _bullNFT,
        address _feeAddress,
        uint128 _bullPerBlock,
        uint256 _startBlock
    ) public {
        bull = _bull;
        bullNFT = _bullNFT;
        devAddress = msg.sender;
        feeAddress = _feeAddress;
        bullPerBlock = _bullPerBlock;
        startBlock = _startBlock;
    }
    function setRewardDistribution(RewardDistribution _rewardDistribution) external onlyOwner{
        rewardDistribution = _rewardDistribution;
    }
    function poolLength() external view returns (uint256) {
        return poolInfo.length;
    }
    mapping(IBEP20 => bool) public poolExistence;
    modifier nonDuplicated(IBEP20 _lpToken) {
        require(poolExistence[_lpToken] == false, "nonDuplicated: duplicated");
        _;
    }
    function add(uint32 _allocPoint, IBEP20 _lpToken, uint16 _depositFeeBP, uint32 _harvestInterval, bool _withRewards) public onlyOwner nonDuplicated(_lpToken) {
        require(_depositFeeBP <= 1500, "add: deposit fee can't be more than 15%");
        require(_harvestInterval <= MAXIMUM_HARVEST_INTERVAL, "add: invalid harvest interval");
        _massUpdatePools();
        uint256 lastRewardBlock = block.number > startBlock ? block.number : startBlock;
        totalAllocPoint = totalAllocPoint.add(_allocPoint);
        poolExistence[_lpToken] = true;
        poolInfo.push(PoolInfo({
            lpToken: _lpToken,
            allocPoint: _allocPoint,
            lastRewardBlock: lastRewardBlock,
            accBullPerShare: 0,
            depositFeeBP: _depositFeeBP,
            harvestInterval: _harvestInterval,
            totalStrength: 0
        }));
        if(_withRewards){
            uint16 pid = uint16(poolInfo.length - 1);
            rewardDistribution.add(_lpToken, pid);
        }   
    }
    function set(uint256 _pid, uint32 _allocPoint, uint16 _depositFeeBP, uint32 _harvestInterval) public onlyOwner {
        require(_depositFeeBP <= 10000, "set: invalid deposit fee basis points");
        require(_harvestInterval <= MAXIMUM_HARVEST_INTERVAL, "set: invalid harvest interval");
        _massUpdatePools();
        totalAllocPoint = totalAllocPoint.sub(poolInfo[_pid].allocPoint).add(_allocPoint);
        poolInfo[_pid].allocPoint = _allocPoint;
        poolInfo[_pid].depositFeeBP = _depositFeeBP;
        poolInfo[_pid].harvestInterval = _harvestInterval;
    }
    function pendingBull(uint16 _pid, address _user) external view returns (uint256) {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][_user];
        uint256 accBullPerShare = pool.accBullPerShare;
        if (block.number > pool.lastRewardBlock && pool.totalStrength != 0) {
            uint256 multiplier = block.number.sub(pool.lastRewardBlock);
            uint256 bullReward = multiplier.mul(bullPerBlock).mul(pool.allocPoint).div(totalAllocPoint);
            accBullPerShare = accBullPerShare.add(bullReward.mul(1e12).div(pool.totalStrength));
        }
        uint256 pending = user.strength.mul(accBullPerShare).div(1e12).sub(user.rewardDebt);
        return pending.add(user.rewardLockedUp);
    }
    function canHarvest(uint16 _pid, address _user) public view returns (bool) {
        UserInfo storage user = userInfo[_pid][_user];
        return block.timestamp >= user.nextHarvestUntil;
    }
    function _massUpdatePools() private {
        uint256 length = poolInfo.length;
        for (uint256 pid = 0; pid < length; ++pid) {
            _updatePool(pid);
        }
    }
    function _updatePool(uint256 _pid) private {
        PoolInfo storage pool = poolInfo[_pid];
        if (block.number <= pool.lastRewardBlock) {
            return;
        }
        if (pool.totalStrength == 0 || pool.allocPoint == 0) {
            pool.lastRewardBlock = block.number;
            return;
        }
        uint256 multiplier = block.number.sub(pool.lastRewardBlock);
        uint256 bullReward = multiplier.mul(bullPerBlock).mul(pool.allocPoint).div(totalAllocPoint);
        bull.mint(devAddress, bullReward.div(10));
        bull.mint(address(this), bullReward);
        pool.accBullPerShare = pool.accBullPerShare.add(bullReward.mul(1e12).div(pool.totalStrength));
        pool.lastRewardBlock = block.number;
    }
    function deposit(uint16 _pid, uint256 _amount, address _referrer) public nonReentrant {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        _updatePool(_pid);
        if (_amount > 0 && address(bullReferral) != address(0) && _referrer != address(0) && _referrer != msg.sender) {
            bullReferral.recordReferral(msg.sender, _referrer);
        }
        payOrLockupPendingBull(_pid);
        if (_amount > 0) {
            pool.lpToken.safeTransferFrom(address(msg.sender), address(this), _amount);
            if (address(pool.lpToken) == address(bull)) {
                uint256 transferTax = _amount.mul(bull.transferTaxRate()).div(10000);
                _amount = _amount.sub(transferTax);
            }
            if (pool.depositFeeBP > 0) {
                uint256 depositFee = _amount.mul(pool.depositFeeBP).div(10000);
                pool.lpToken.safeTransfer(feeAddress, depositFee);
                user.amount = user.amount.add(_amount).sub(depositFee);
            } else {
                user.amount = user.amount.add(_amount);
                if(rewardDistribution.poolExistence(_pid)){
                    rewardDistribution.incrementBalance(_pid, _amount, msg.sender);
                }
            }
        }
        _updateStrength(_pid);
        user.rewardDebt = user.strength.mul(pool.accBullPerShare).div(1e12);
        emit Deposit(msg.sender, _pid, _amount);
    }
    function withdraw(uint16 _pid, uint256 _amount) public nonReentrant {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        require(user.amount >= _amount, "withdraw: not good");
        _updatePool(_pid);
        payOrLockupPendingBull(_pid);
        if (_amount > 0) {
            user.amount = user.amount.sub(_amount);
            pool.lpToken.safeTransfer(address(msg.sender), _amount);
            if(rewardDistribution.poolExistence(_pid)){
                rewardDistribution.reduceBalance(_pid, _amount, msg.sender);
            }
        }
        _updateStrength(_pid);
        user.rewardDebt = user.strength.mul(pool.accBullPerShare).div(1e12);
        emit Withdraw(msg.sender, _pid, _amount);
    }
    function emergencyWithdraw(uint16 _pid) public nonReentrant {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        uint256 amount = user.amount;
        user.amount = 0;
        user.strength = 0;
        user.rewardDebt = 0;
        user.rewardLockedUp = 0;
        user.nextHarvestUntil = 0;
        pool.lpToken.safeTransfer(address(msg.sender), amount);
        emit EmergencyWithdraw(msg.sender, _pid, amount);
    }
    function safeBullTransfer(address _to, uint256 _amount) internal {
        uint256 bullBal = bull.balanceOf(address(this));
        bool transferSuccess = false;
        if (_amount > bullBal) {
            transferSuccess = bull.transfer(_to, bullBal);
        } else {
            transferSuccess = bull.transfer(_to, _amount);
        }
        require(transferSuccess, "safeBullTransfer: transfer failed");
    }
    function payOrLockupPendingBull(uint16 _pid) internal {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        uint256 harvestInterval = pool.harvestInterval;
        if(user.nftId > 0){
            uint256 boostId = bullNFT.getBoost(user.nftId);
            if(boostId == thePersistentBull){
                harvestInterval = harvestInterval > bullNFT.getBonus(boostId) ? harvestInterval.sub(bullNFT.getBonus(boostId)) : 0;
            }
        }
        if (user.nextHarvestUntil == 0) {
            user.nextHarvestUntil = uint64(block.timestamp.add(harvestInterval));
        }
        uint256 pending = user.strength.mul(pool.accBullPerShare).div(1e12).sub(user.rewardDebt);
        if (canHarvest(_pid, msg.sender)) {
            if (pending > 0 || user.rewardLockedUp > 0) {
                uint256 totalRewards = pending.add(user.rewardLockedUp);
                totalLockedUpRewards = totalLockedUpRewards.sub(user.rewardLockedUp);
                user.rewardLockedUp = 0;
                user.nextHarvestUntil = uint64(block.timestamp.add(harvestInterval));
                safeBullTransfer(msg.sender, totalRewards);
                if(totalRewards >= MINIMUM_REWARDS_FOR_NFT){
                    checkMintNFT(_pid, msg.sender);
                }
                if(rewardDistribution.poolExistence(_pid)){
                    rewardDistribution.harvest(_pid, msg.sender);
                }
                payReferralCommission(msg.sender, totalRewards);
                emit RewardPaid(msg.sender, _pid, totalRewards);
            }
        } else if (pending > 0) {
            user.rewardLockedUp = user.rewardLockedUp.add(pending);
            totalLockedUpRewards = totalLockedUpRewards.add(pending);
            emit RewardLockedUp(msg.sender, _pid, pending);
        }
        user.lastHarvest = uint64(block.timestamp);
    }
    function checkMintNFT(uint16 _pid, address _user) private {
        UserInfo storage user = userInfo[_pid][_user];
        if(bullNFT.canMint(bullFarmer) && bullNFT.getAuthorizedMiner(bullFarmer) == address(this)){
            if(block.timestamp.sub(user.lastHarvest) >= TWO_DAYS){
                bullNFT.mint(bullFarmer, msg.sender);
            }
        }
    }
    function depositNFT(uint16 _pid, uint256 _nftId) external {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        _updatePool(_pid);
        payOrLockupPendingBull(_pid);
        uint256 boostId = bullNFT.getBoost(_nftId);
        if (user.nftId == 0 &&
            (boostId == bullseye ||
             boostId == missedBull ||
             boostId == bullFarmer)
             ){
            bullNFT.safeTransferFrom(address(msg.sender), address(this), _nftId);
            user.nftId = _nftId;
        }
        _updateStrength(_pid);	
        user.rewardDebt = user.strength.mul(pool.accBullPerShare).div(1e12);
        emit DepositNFT(msg.sender, _pid, _nftId);
    }
    function withdrawNFT(uint16 _pid) public {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        require(user.nftId > 0, "user has no NFT");
        _updatePool(_pid);
        payOrLockupPendingBull(_pid);
        uint256 _nftId = user.nftId;
        bullNFT.transferFrom(address(this), address(msg.sender), user.nftId);
        user.nftId = 0;
        _updateStrength(_pid);
        user.rewardDebt = user.strength.mul(pool.accBullPerShare).div(1e12);
        emit WithdrawNFT(msg.sender, _pid, _nftId);
    }
    function _updateStrength(uint16 _pid) private {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        uint256 oldStrength = user.strength;
        user.strength = user.amount;
        if (user.nftId > 0) {
            uint bonus = bullNFT.getBonus(user.nftId);
            user.strength = user.strength.add(user.strength.mul(bonus).div(10000));
        }
        pool.totalStrength = pool.totalStrength.add(user.strength).sub(oldStrength);
    }
    function setDevAddress(address _devAddress) public {
        require(msg.sender == devAddress, "setDevAddress: FORBIDDEN");
        require(_devAddress != address(0), "setDevAddress: ZERO");
        devAddress = _devAddress;
    }
    function setFeeAddress(address _feeAddress) public {
        require(msg.sender == feeAddress, "setFeeAddress: FORBIDDEN");
        require(_feeAddress != address(0), "setFeeAddress: ZERO");
        feeAddress = _feeAddress;
    }
    function updateEmissionRate(uint128 _bullPerBlock) public onlyOwner {
        _massUpdatePools();
        bullPerBlock = _bullPerBlock;
        emit EmissionRateUpdated(msg.sender, bullPerBlock, _bullPerBlock);
    }
    function setBullReferral(IBullReferral _bullReferral) public onlyOwner {
        bullReferral = _bullReferral;
    }
    function setReferralCommissionRate(uint16 _referralCommissionRate) public onlyOwner {
        require(_referralCommissionRate <= MAXIMUM_REFERRAL_COMMISSION_RATE, "setReferralCommissionRate: invalid referral commission rate basis points");
        referralCommissionRate = _referralCommissionRate;
    }
    function payReferralCommission(address _user, uint256 _pending) internal {
        if (address(bullReferral) != address(0) && referralCommissionRate > 0) {
            address referrer = bullReferral.getReferrer(_user);
            uint256 commissionAmount = _pending.mul(referralCommissionRate).div(10000);
            if (referrer != address(0) && commissionAmount > 0) {
                bull.mint(referrer, commissionAmount);
                bullReferral.recordReferralCommission(referrer, commissionAmount);
                emit ReferralCommissionPaid(_user, referrer, commissionAmount);
            }
        }
    }
}