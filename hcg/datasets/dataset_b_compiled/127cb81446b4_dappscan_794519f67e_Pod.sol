pragma solidity >=0.7.0 <0.8.0;
abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } library AddressUpgradeable { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } abstract contract Initializable { bool private _initialized; bool private _initializing; modifier initializer() { require(_initializing || _isConstructor() || !_initialized, "Initializable: contract is already initialized"); bool isTopLevelCall = !_initializing; if (isTopLevelCall) { _initializing = true; _initialized = true; } _; if (isTopLevelCall) { _initializing = false; } } function _isConstructor() private view returns (bool) { return !AddressUpgradeable.isContract(address(this)); } } abstract contract ContextUpgradeable is Initializable { function __Context_init() internal initializer { __Context_init_unchained(); } function __Context_init_unchained() internal initializer { } function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } uint256[50] private __gap; } interface IERC20Upgradeable { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMathUpgradeable { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } contract ERC20Upgradeable is Initializable, ContextUpgradeable, IERC20Upgradeable { using SafeMathUpgradeable for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; function __ERC20_init(string memory name_, string memory symbol_) internal initializer { __Context_init_unchained(); __ERC20_init_unchained(name_, symbol_); } function __ERC20_init_unchained(string memory name_, string memory symbol_) internal initializer { _name = name_; _symbol = symbol_; _decimals = 18; } function name() public view virtual returns (string memory) { return _name; } function symbol() public view virtual returns (string memory) { return _symbol; } function decimals() public view virtual returns (uint8) { return _decimals; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal virtual { _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } uint256[44] private __gap; } abstract contract OwnableUpgradeable is Initializable, ContextUpgradeable { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function __Ownable_init() internal initializer { __Context_init_unchained(); __Ownable_init_unchained(); } function __Ownable_init_unchained() internal initializer { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } uint256[49] private __gap; } interface IERC165 { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface IERC721 is IERC165 { event Transfer(address indexed from, address indexed to, uint256 indexed tokenId); event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId); event ApprovalForAll(address indexed owner, address indexed operator, bool approved); function balanceOf(address owner) external view returns (uint256 balance); function ownerOf(uint256 tokenId) external view returns (address owner); function safeTransferFrom(address from, address to, uint256 tokenId) external; function transferFrom(address from, address to, uint256 tokenId) external; function approve(address to, uint256 tokenId) external; function getApproved(uint256 tokenId) external view returns (address operator); function setApprovalForAll(address operator, bool _approved) external; function isApprovedForAll(address owner, address operator) external view returns (bool); function safeTransferFrom(address from, address to, uint256 tokenId, bytes calldata data) external; } interface IPod is IERC20Upgradeable { function prizePool() external view returns (address); function depositTo(address to, uint256 tokenAmount) external returns (uint256); function withdraw(uint256 shareAmount) external returns (uint256); function getPricePerShare() external view returns (uint256); function batch(uint256 batchAmount) external returns (bool); function withdrawERC20(IERC20Upgradeable token, uint256 amount) external returns (bool); function withdrawERC721(IERC721 token, uint256 tokenId) external returns (bool); function claim(address user, address token) external returns (uint256); } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library OpenZeppelinSafeMath_V3_3_0 { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } } library FixedPoint { using OpenZeppelinSafeMath_V3_3_0 for uint256; uint256 internal constant SCALE = 1e18; function calculateMantissa(uint256 numerator, uint256 denominator) internal pure returns (uint256) { uint256 mantissa = numerator.mul(SCALE); mantissa = mantissa.div(denominator); return mantissa; } function multiplyUintByMantissa(uint256 b, uint256 mantissa) internal pure returns (uint256) { uint256 result = mantissa.mul(b); result = result.div(SCALE); return result; } function divideUintByMantissa(uint256 dividend, uint256 mantissa) internal pure returns (uint256) { uint256 result = SCALE.mul(dividend); result = result.div(mantissa); return result; } } library ExtendedSafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn't fit in an uint128"); return uint128(value); } function toUint112(uint256 value) internal pure returns (uint112) { require(value < 2**112, "SafeCast: value doesn't fit in an uint112"); return uint112(value); } } contract TokenDrop is Initializable { using SafeMath for uint256; using ExtendedSafeCast for uint256; IERC20Upgradeable public asset; IERC20Upgradeable public measure; uint112 public exchangeRateMantissa; uint112 public totalUnclaimed; uint32 public lastDripTimestamp; address public factory; event Dripped(uint256 newTokens); event Deposited(address indexed user, uint256 amount); event Claimed(address indexed user, uint256 newTokens); struct UserState { uint128 lastExchangeRateMantissa; uint256 balance; } mapping(address => UserState) public userStates; function initialize(address _measure, address _asset) external { measure = IERC20Upgradeable(_measure); asset = IERC20Upgradeable(_asset); factory = msg.sender; } function beforeTokenTransfer( address from, address to, address token ) external { if (token == address(measure)) { drop(); _captureNewTokensForUser(to); if (from != address(0)) { _captureNewTokensForUser(from); } } } function addAssetToken(uint256 amount) external returns (bool) { asset.transferFrom(msg.sender, address(this), amount); drop(); return true; } function claim(address user) external returns (uint256) { drop(); _captureNewTokensForUser(user); uint256 balance = userStates[user].balance; userStates[user].balance = 0; totalUnclaimed = uint256(totalUnclaimed).sub(balance).toUint112(); asset.transfer(user, balance); emit Claimed(user, balance); return balance; } function drop() public returns (uint256) { uint256 assetTotalSupply = asset.balanceOf(address(this)); uint256 newTokens = assetTotalSupply.sub(totalUnclaimed); if (newTokens > 0) { uint256 measureTotalSupply = measure.totalSupply(); if (measureTotalSupply > 0) { uint256 indexDeltaMantissa = FixedPoint.calculateMantissa(newTokens, measureTotalSupply); uint256 nextExchangeRateMantissa = uint256(exchangeRateMantissa).add(indexDeltaMantissa); exchangeRateMantissa = nextExchangeRateMantissa.toUint112(); totalUnclaimed = uint256(totalUnclaimed) .add(newTokens) .toUint112(); } emit Dripped(newTokens); } return newTokens; } function _captureNewTokensForUser(address user) private returns (uint128) { UserState storage userState = userStates[user]; if (exchangeRateMantissa == userState.lastExchangeRateMantissa) { return 0; } uint256 deltaExchangeRateMantissa = uint256(exchangeRateMantissa).sub( userState.lastExchangeRateMantissa ); uint256 userMeasureBalance = measure.balanceOf(user); uint128 newTokens = FixedPoint .multiplyUintByMantissa( userMeasureBalance, deltaExchangeRateMantissa ) .toUint128(); userStates[user] = UserState({ lastExchangeRateMantissa: exchangeRateMantissa, balance: uint256(userState.balance).add(newTokens).toUint128() }); return newTokens; } function supportsInterface(bytes4 interfaceId) external view returns (bool) { return true; } } interface IPodManager { function liquidate( address _pod, IERC20Upgradeable target, uint256 amountIn, uint256 amountOutMin, address[] calldata path ) external returns (bool); function withdrawCollectible( address _pod, IERC721 target, uint256 tokenId ) external returns (bool); } interface TokenFaucet { function claim(address user) external returns (uint256); function dripRatePerSecond() external returns (uint256); function exchangeRateMantissa() external returns (uint112); function totalUnclaimed() external returns (uint112); function lastDripTimestamp() external returns (uint32); } interface TokenControllerInterface { function beforeTokenTransfer( address from, address to, uint256 amount ) external; } interface ControlledTokenInterface is IERC20Upgradeable { function controller() external view returns (TokenControllerInterface); function controllerMint(address _user, uint256 _amount) external; function controllerBurn(address _user, uint256 _amount) external; function controllerBurnFrom( address _operator, address _user, uint256 _amount ) external; } interface IERC165Upgradeable { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface TokenListenerInterface is IERC165Upgradeable { function beforeTokenMint( address to, uint256 amount, address controlledToken, address referrer ) external; function beforeTokenTransfer( address from, address to, uint256 amount, address controlledToken ) external; } interface IPrizePool { function prizeStrategy() external returns (address); function depositTo( address to, uint256 amount, address controlledToken, address referrer ) external; function withdrawInstantlyFrom( address from, uint256 amount, address controlledToken, uint256 maximumExitFee ) external returns (uint256); function withdrawWithTimelockFrom( address from, uint256 amount, address controlledToken ) external returns (uint256); function withdrawReserve(address to) external returns (uint256); function awardBalance() external view returns (uint256); function captureAwardBalance() external returns (uint256); function award( address to, uint256 amount, address controlledToken ) external; function transferExternalERC20( address to, address externalToken, uint256 amount ) external; function awardExternalERC20( address to, address externalToken, uint256 amount ) external; function awardExternalERC721( address to, address externalToken, uint256[] calldata tokenIds ) external; function sweepTimelockBalances(address[] calldata users) external returns (uint256); function calculateTimelockDuration( address from, address controlledToken, uint256 amount ) external returns (uint256 durationSeconds, uint256 burnedCredit); function calculateEarlyExitFee( address from, address controlledToken, uint256 amount ) external returns (uint256 exitFee, uint256 burnedCredit); function estimateCreditAccrualTime( address _controlledToken, uint256 _principal, uint256 _interest ) external view returns (uint256 durationSeconds); function balanceOfCredit(address user, address controlledToken) external returns (uint256); function setCreditPlanOf( address _controlledToken, uint128 _creditRateMantissa, uint128 _creditLimitMantissa ) external; function creditPlanOf(address controlledToken) external view returns (uint128 creditLimitMantissa, uint128 creditRateMantissa); function setLiquidityCap(uint256 _liquidityCap) external; function setPrizeStrategy(TokenListenerInterface _prizeStrategy) external; function token() external view returns (address); function tokens() external view returns (address[] memory); function timelockBalanceAvailableAt(address user) external view returns (uint256); function timelockBalanceOf(address user) external view returns (uint256); function accountedBalance() external view returns (uint256); } interface IPrizeStrategyMinimal { function isRngRequested() external returns (bool); }











contract Pod is Initializable, ERC20Upgradeable, OwnableUpgradeable, IPod {
    using SafeMath for uint256;
    IERC20Upgradeable public token;
    IERC20Upgradeable public ticket;
    IERC20Upgradeable public pool;
    TokenFaucet public faucet;
    TokenDrop public drop;
    IPrizePool private _prizePool;
    IPodManager public manager;
    address public factory;
    mapping(address => TokenDrop) public drops;
    event Deposited(address user, uint256 amount, uint256 shares);
    event Withdrawl(address user, uint256 amount, uint256 shares);
    event Batch(uint256 amount, uint256 timestamp);
    event Sponsored(address sponsor, uint256 amount);
    event Claimed(address user, uint256 balance);
    event PodClaimed(uint256 amount);
    event ERC20Withdrawn(address target, uint256 tokenId);
    event ERC721Withdrawn(address target, uint256 tokenId);
    event DripCalculate(address account, uint256 amount);
    event ManagementTransferred(
        address indexed previousmanager,
        address indexed newmanager
    );
    modifier onlyManager() {
        require(
            address(manager) == _msgSender(),
            "Manager: caller is not the manager"
        );
        _;
    }
    modifier pauseDepositsDuringAwarding() {
        require(
            !IPrizeStrategyMinimal(_prizePool.prizeStrategy()).isRngRequested(),
            "Cannot deposit while prize is being awarded"
        );
        _;
    }
    function initialize(
        address _prizePoolTarget,
        address _ticket,
        address _pool,
        address _faucet,
        address _manager
    ) external initializer {
        _prizePool = IPrizePool(_prizePoolTarget);
        __ERC20_init_unchained(
            string(
                abi.encodePacked(
                    "Pod ",
                    ERC20Upgradeable(_prizePool.token()).name()
                )
            ),
            string(
                abi.encodePacked(
                    "p",
                    ERC20Upgradeable(_prizePool.token()).symbol()
                )
            )
        );
        __Ownable_init_unchained();
        address[] memory tickets = _prizePool.tokens();
        require(
            address(_ticket) == address(tickets[0]) ||
                address(_ticket) == address(tickets[1]),
            "Pod:initialize-invalid-ticket"
        );
        token = IERC20Upgradeable(_prizePool.token());
        ticket = IERC20Upgradeable(tickets[1]);
        pool = IERC20Upgradeable(_pool);
        faucet = TokenFaucet(_faucet);
        manager = IPodManager(_manager);
        factory = msg.sender;
    }
    function podManager() external view returns (address) {
        return address(manager);
    }
    function setManager(IPodManager newManager)
        public
        virtual
        onlyOwner
        returns (bool)
    {
        require(address(manager) != address(0), "Pod:invalid-manager-address");
        emit ManagementTransferred(address(manager), address(newManager));
        manager = newManager;
        return true;
    }
    function prizePool() external view override returns (address) {
        return address(_prizePool);
    }
    function depositTo(address to, uint256 tokenAmount)
        external
        override
        returns (uint256)
    {
        require(tokenAmount > 0, "Pod:invalid-amount");
        uint256 shares = _deposit(to, tokenAmount);
        IERC20Upgradeable(token).transferFrom(
            msg.sender,
            address(this),
            tokenAmount
        );
        emit Deposited(to, tokenAmount, shares);
        return shares;
    }
    function withdraw(uint256 shareAmount) external override returns (uint256) {
        require(
            balanceOf(msg.sender) >= shareAmount,
            "Pod:insufficient-shares"
        );
        uint256 tokens = _burnShares(shareAmount);
        emit Withdrawl(msg.sender, tokens, shareAmount);
        return tokens;
    }
    function batch(uint256 batchAmount) external override returns (bool) {
        uint256 tokenBalance = vaultTokenBalance();
        require(tokenBalance > 0, "Pod:zero-float-balance");
        require(batchAmount <= tokenBalance, "Pod:insufficient-float-balance");
        uint256 poolAmount = claimPodPool();
        emit PodClaimed(poolAmount);
        token.approve(address(_prizePool), tokenBalance);
        _prizePool.depositTo(
            address(this),
            batchAmount,
            address(ticket),
            address(this)
        );
        emit Batch(tokenBalance, block.timestamp);
        return true;
    }
    function withdrawERC20(IERC20Upgradeable _target, uint256 amount)
        external
        override
        onlyManager
        returns (bool)
    {
        require(
            address(_target) != address(token) &&
                address(_target) != address(ticket) &&
                address(_target) != address(pool),
            "Pod:invalid-target-token"
        );
        _target.transfer(msg.sender, amount);
        emit ERC20Withdrawn(address(_target), amount);
        return true;
    }
    function withdrawERC721(IERC721 _target, uint256 tokenId)
        external
        override
        onlyManager
        returns (bool)
    {
        _target.transferFrom(address(this), msg.sender, tokenId);
        emit ERC721Withdrawn(address(_target), tokenId);
        return true;
    }
    function claim(address user, address _token)
        external
        override
        returns (uint256)
    {
        require(
            drops[_token] != TokenDrop(address(0)),
            "Pod:invalid-token-drop"
        );
        uint256 _balance = drops[_token].claim(user);
        emit Claimed(user, _balance);
        return _balance;
    }
    function claimPodPool() public returns (uint256) {
        uint256 _claimedAmount = faucet.claim(address(this));
        pool.approve(address(drop), _claimedAmount);
        drop.addAssetToken(_claimedAmount);
        return _claimedAmount;
    }
    function setTokenDrop(address _token, address _tokenDrop)
        external
        returns (bool)
    {
        require(
            msg.sender == factory || msg.sender == owner(),
            "Pod:unauthorized-set-token-drop"
        );
        require(
            drops[_token] == TokenDrop(0),
            "Pod:target-tokendrop-mapping-exists"
        );
        drop = TokenDrop(_tokenDrop);
        drops[_token] = drop;
        return true;
    }
    function _deposit(address user, uint256 amount) internal returns (uint256) {
        uint256 allocation = 0;
        if (totalSupply() == 0) {
            allocation = amount;
        } else {
            allocation = (amount.mul(totalSupply())).div(balance());
        }
        _mint(user, allocation);
        return allocation;
    }
    function _burnShares(uint256 shares) internal returns (uint256) {
        uint256 amount = (balance().mul(shares)).div(totalSupply());
        _burn(msg.sender, shares);
        IERC20Upgradeable _token = IERC20Upgradeable(token);
        uint256 currentBalance = _token.balanceOf(address(this));
        if (amount > currentBalance) {
            uint256 _withdraw = amount.sub(currentBalance);
            uint256 exitFee = _withdrawFromPool(_withdraw);
            amount = amount.sub(exitFee);
        }
        _token.transfer(msg.sender, amount);
        return amount;
    }
    function _withdrawFromPool(uint256 _amount) internal returns (uint256) {
        IPrizePool _pool = IPrizePool(_prizePool);
        (uint256 exitFee, ) =
            _pool.calculateEarlyExitFee(
                address(this),
                address(ticket),
                _amount
            );
        uint256 exitFeePaid =
            _pool.withdrawInstantlyFrom(
                address(this),
                _amount,
                address(ticket),
                exitFee
            );
        return exitFeePaid;
    }
    function getPricePerShare() external view override returns (uint256) {
        if (totalSupply() > 0) {
            return balance().mul(1e18).div(totalSupply());
        } else {
            return 0;
        }
    }
    function getUserPricePerShare(address user)
        external
        view
        returns (uint256)
    {
        if (totalSupply() > 0) {
            return balanceOf(user).mul(1e18).div(balance());
        } else {
            return 0;
        }
    }
    function vaultTokenBalance() public view returns (uint256) {
        return token.balanceOf(address(this));
    }
    function vaultTicketBalance() public view returns (uint256) {
        return ticket.balanceOf(address(this));
    }
    function vaultPoolBalance() public view returns (uint256) {
        return pool.balanceOf(address(this));
    }
    function balance() public view returns (uint256) {
        return vaultTokenBalance().add(vaultTicketBalance());
    }
    function _beforeTokenTransfer(
        address from,
        address to,
        uint256 amount
    ) internal virtual override {
        super._beforeTokenTransfer(from, to, amount);
        drop.beforeTokenTransfer(from, to, address(this));
        emit DripCalculate(from, amount);
    }
}