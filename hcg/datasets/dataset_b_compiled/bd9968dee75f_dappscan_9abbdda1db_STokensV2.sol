pragma solidity >=0.7.0;
library AddressUpgradeable { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } abstract contract Initializable { bool private _initialized; bool private _initializing; modifier initializer() { require(_initializing || _isConstructor() || !_initialized, "Initializable: contract is already initialized"); bool isTopLevelCall = !_initializing; if (isTopLevelCall) { _initializing = true; _initialized = true; } _; if (isTopLevelCall) { _initializing = false; } } function _isConstructor() private view returns (bool) { return !AddressUpgradeable.isContract(address(this)); } } abstract contract ContextUpgradeable is Initializable { function __Context_init() internal initializer { __Context_init_unchained(); } function __Context_init_unchained() internal initializer { } function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } uint256[50] private __gap; } interface IERC20Upgradeable { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMathUpgradeable { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } contract ERC20Upgradeable is Initializable, ContextUpgradeable, IERC20Upgradeable { using SafeMathUpgradeable for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; function __ERC20_init(string memory name_, string memory symbol_) internal initializer { __Context_init_unchained(); __ERC20_init_unchained(name_, symbol_); } function __ERC20_init_unchained(string memory name_, string memory symbol_) internal initializer { _name = name_; _symbol = symbol_; _decimals = 18; } function name() public view virtual returns (string memory) { return _name; } function symbol() public view virtual returns (string memory) { return _symbol; } function decimals() public view virtual returns (uint8) { return _decimals; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal virtual { _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } uint256[44] private __gap; } abstract contract PausableUpgradeable is Initializable, ContextUpgradeable { event Paused(address account); event Unpaused(address account); bool private _paused; function __Pausable_init() internal initializer { __Context_init_unchained(); __Pausable_init_unchained(); } function __Pausable_init_unchained() internal initializer { _paused = false; } function paused() public view virtual returns (bool) { return _paused; } modifier whenNotPaused() { require(!paused(), "Pausable: paused"); _; } modifier whenPaused() { require(paused(), "Pausable: not paused"); _; } function _pause() internal virtual whenNotPaused { _paused = true; emit Paused(_msgSender()); } function _unpause() internal virtual whenPaused { _paused = false; emit Unpaused(_msgSender()); } uint256[49] private __gap; } library EnumerableSetUpgradeable { struct Set { bytes32[] _values; mapping (bytes32 => uint256) _indexes; } function _add(Set storage set, bytes32 value) private returns (bool) { if (!_contains(set, value)) { set._values.push(value); set._indexes[value] = set._values.length; return true; } else { return false; } } function _remove(Set storage set, bytes32 value) private returns (bool) { uint256 valueIndex = set._indexes[value]; if (valueIndex != 0) { uint256 toDeleteIndex = valueIndex - 1; uint256 lastIndex = set._values.length - 1; bytes32 lastvalue = set._values[lastIndex]; set._values[toDeleteIndex] = lastvalue; set._indexes[lastvalue] = toDeleteIndex + 1; set._values.pop(); delete set._indexes[value]; return true; } else { return false; } } function _contains(Set storage set, bytes32 value) private view returns (bool) { return set._indexes[value] != 0; } function _length(Set storage set) private view returns (uint256) { return set._values.length; } function _at(Set storage set, uint256 index) private view returns (bytes32) { require(set._values.length > index, "EnumerableSet: index out of bounds"); return set._values[index]; } struct Bytes32Set { Set _inner; } function add(Bytes32Set storage set, bytes32 value) internal returns (bool) { return _add(set._inner, value); } function remove(Bytes32Set storage set, bytes32 value) internal returns (bool) { return _remove(set._inner, value); } function contains(Bytes32Set storage set, bytes32 value) internal view returns (bool) { return _contains(set._inner, value); } function length(Bytes32Set storage set) internal view returns (uint256) { return _length(set._inner); } function at(Bytes32Set storage set, uint256 index) internal view returns (bytes32) { return _at(set._inner, index); } struct AddressSet { Set _inner; } function add(AddressSet storage set, address value) internal returns (bool) { return _add(set._inner, bytes32(uint256(uint160(value)))); } function remove(AddressSet storage set, address value) internal returns (bool) { return _remove(set._inner, bytes32(uint256(uint160(value)))); } function contains(AddressSet storage set, address value) internal view returns (bool) { return _contains(set._inner, bytes32(uint256(uint160(value)))); } function length(AddressSet storage set) internal view returns (uint256) { return _length(set._inner); } function at(AddressSet storage set, uint256 index) internal view returns (address) { return address(uint160(uint256(_at(set._inner, index)))); } struct UintSet { Set _inner; } function add(UintSet storage set, uint256 value) internal returns (bool) { return _add(set._inner, bytes32(value)); } function remove(UintSet storage set, uint256 value) internal returns (bool) { return _remove(set._inner, bytes32(value)); } function contains(UintSet storage set, uint256 value) internal view returns (bool) { return _contains(set._inner, bytes32(value)); } function length(UintSet storage set) internal view returns (uint256) { return _length(set._inner); } function at(UintSet storage set, uint256 index) internal view returns (uint256) { return uint256(_at(set._inner, index)); } } abstract contract AccessControlUpgradeable is Initializable, ContextUpgradeable { function __AccessControl_init() internal initializer { __Context_init_unchained(); __AccessControl_init_unchained(); } function __AccessControl_init_unchained() internal initializer { } using EnumerableSetUpgradeable for EnumerableSetUpgradeable.AddressSet; using AddressUpgradeable for address; struct RoleData { EnumerableSetUpgradeable.AddressSet members; bytes32 adminRole; } mapping (bytes32 => RoleData) private _roles; bytes32 public constant DEFAULT_ADMIN_ROLE = 0x00; event RoleAdminChanged(bytes32 indexed role, bytes32 indexed previousAdminRole, bytes32 indexed newAdminRole); event RoleGranted(bytes32 indexed role, address indexed account, address indexed sender); event RoleRevoked(bytes32 indexed role, address indexed account, address indexed sender); function hasRole(bytes32 role, address account) public view returns (bool) { return _roles[role].members.contains(account); } function getRoleMemberCount(bytes32 role) public view returns (uint256) { return _roles[role].members.length(); } function getRoleMember(bytes32 role, uint256 index) public view returns (address) { return _roles[role].members.at(index); } function getRoleAdmin(bytes32 role) public view returns (bytes32) { return _roles[role].adminRole; } function grantRole(bytes32 role, address account) public virtual { require(hasRole(_roles[role].adminRole, _msgSender()), "AccessControl: sender must be an admin to grant"); _grantRole(role, account); } function revokeRole(bytes32 role, address account) public virtual { require(hasRole(_roles[role].adminRole, _msgSender()), "AccessControl: sender must be an admin to revoke"); _revokeRole(role, account); } function renounceRole(bytes32 role, address account) public virtual { require(account == _msgSender(), "AccessControl: can only renounce roles for self"); _revokeRole(role, account); } function _setupRole(bytes32 role, address account) internal virtual { _grantRole(role, account); } function _setRoleAdmin(bytes32 role, bytes32 adminRole) internal virtual { emit RoleAdminChanged(role, _roles[role].adminRole, adminRole); _roles[role].adminRole = adminRole; } function _grantRole(bytes32 role, address account) private { if (_roles[role].members.add(account)) { emit RoleGranted(role, account, _msgSender()); } } function _revokeRole(bytes32 role, address account) private { if (_roles[role].members.remove(account)) { emit RoleRevoked(role, account, _msgSender()); } } uint256[49] private __gap; } interface ISTokens is IERC20Upgradeable { function mint(address to, uint256 tokens) external returns (bool); function burn(address from, uint256 tokens) external returns (bool); function isContractWhitelisted(address whitelistedAddress) external view returns (bool result); function getHolderData(address whitelistedAddress) external view returns ( address holderAddress, address lpAddress, uint256 lastHolderRewardTimestamp ); function setRewardRate(uint256 rewardRate) external returns (bool success); function calculatePendingRewards(address to) external view returns (uint256 pendingRewards); function calculateRewards(address to) external returns (bool success); function calculateHolderRewards( address to, address from, uint256 amount ) external returns (bool success); function setUTokensContract(address uTokenContract) external; function setLiquidStakingContract(address liquidStakingContract) external; event SetUTokensContract(address indexed _contract); event SetLiquidStakingContract(address indexed _contract); event SetWhitelistedAddress( address indexed whitelistedAddress, address holderContractAddress, address lpContractAddress, uint256 timestamp ); event RemoveWhitelistedAddress( address indexed whitelistedAddress, address holderContractAddress, address lpContractAddress, uint256 timestamp ); event CalculateRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event CalculateHolderRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event TriggeredCalculateRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event SetRewardRate(uint256 indexed rewardRate); event TriggeredCalculateHolderRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); } interface IUTokens is IERC20Upgradeable { function mint(address to, uint256 tokens) external returns (bool success); function burn(address from, uint256 tokens) external returns (bool success); function setLiquidStakingContract(address liquidStakingContract) external; function setSTokenContract(address stokenContract) external; function setWrapperContract(address wrapperTokensContract) external; event SetSTokensContract(address indexed _contract); event SetWrapperContract(address indexed _contract); event SetLiquidStakingContract(address indexed _contract); } interface IHolder { function setSTokensContract(address utokenContract) external; function setStakeLPContract(address stakeLPContract) external; function getSTokenSupply( address to, address from, uint256 amount ) external view returns (uint256); function safeTransfer( address token, address to, uint256 value ) external; event SetSTokensContract(address indexed _contract); event SetStakeLPContract(address indexed _contract); } library FullMath { function fullMul(uint256 x, uint256 y) internal pure returns (uint256 l, uint256 h) { uint256 mm = mulmod(x, y, uint256(-1)); l = x * y; h = mm - l; if (mm < l) h -= 1; } function fullDiv( uint256 l, uint256 h, uint256 d ) private pure returns (uint256) { uint256 pow2 = d & -d; d /= pow2; l /= pow2; l += h * ((-pow2) / pow2 + 1); uint256 r = 1; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; return l * r; } function mulDiv( uint256 x, uint256 y, uint256 d ) internal pure returns (uint256) { (uint256 l, uint256 h) = fullMul(x, y); uint256 mm = mulmod(x, y, d); if (mm > l) h -= 1; l -= mm; if (h == 0) return l / d; require(h < d, "FullMath: FULLDIV_OVERFLOW"); return fullDiv(l, h, d); } }








contract STokensV2 is
	ERC20Upgradeable,
	ISTokens,
	PausableUpgradeable,
	AccessControlUpgradeable
{
	using SafeMathUpgradeable for uint256;
	using FullMath for uint256;
	using EnumerableSetUpgradeable for EnumerableSetUpgradeable.AddressSet;
	bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");
	EnumerableSetUpgradeable.AddressSet private _whitelistedAddresses;
	mapping(address => address) public _holderContractAddress;
	mapping(address => address) public _lpContractAddress;
	mapping(address => uint256) public _lastHolderRewardTimestamp;
	address public _liquidStakingContract;
	IUTokens public _uTokens;
	uint256[] private _rewardRate;
	uint256[] private _lastMovingRewardTimestamp;
	uint256 private _valueDivisor;
	mapping(address => uint256) private _lastUserRewardTimestamp;
	function initialize(
		address uaddress,
		address pauserAddress,
		uint256 rewardRate,
		uint256 valueDivisor
	) public virtual initializer {
		__ERC20_init("pSTAKE Staked ATOM", "stkATOM");
		__AccessControl_init();
		__Pausable_init();
		_setupRole(DEFAULT_ADMIN_ROLE, _msgSender());
		_setupRole(PAUSER_ROLE, pauserAddress);
		setUTokensContract(uaddress);
		_valueDivisor = valueDivisor;
		require(rewardRate <= _valueDivisor.mul(100), "ST1");
		_rewardRate.push(rewardRate);
		_lastMovingRewardTimestamp.push(block.timestamp);
		_setupDecimals(6);
	}
	function isContractWhitelisted(address whitelistedAddress)
		public
		view
		virtual
		override
		returns (bool result)
	{
		result = _whitelistedAddresses.contains(whitelistedAddress);
		return result;
	}
	function getHolderData(address whitelistedAddress)
		public
		view
		virtual
		override
		returns (
			address holderAddress,
			address lpAddress,
			uint256 lastHolderRewardTimestamp
		)
	{
		holderAddress = _holderContractAddress[whitelistedAddress];
		lpAddress = _lpContractAddress[whitelistedAddress];
		lastHolderRewardTimestamp = _lastHolderRewardTimestamp[
			whitelistedAddress
		];
	}
	function setRewardRate(uint256 rewardRate)
		public
		virtual
		override
		returns (bool success)
	{
		require(rewardRate <= _valueDivisor.mul(100), "ST17");
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "ST2");
		_rewardRate.push(rewardRate);
		_lastMovingRewardTimestamp.push(block.timestamp);
		emit SetRewardRate(rewardRate);
		return true;
	}
	function getRewardRate()
		public
		view
		virtual
		returns (uint256[] memory rewardRate, uint256 valueDivisor)
	{
		rewardRate = _rewardRate;
		valueDivisor = _valueDivisor;
	}
	function getLastUserRewardTimestamp(address to)
		public
		view
		virtual
		returns (uint256 lastUserRewardTimestamp)
	{
		lastUserRewardTimestamp = _lastUserRewardTimestamp[to];
	}
	function mint(address to, uint256 tokens)
		public
		virtual
		override
		returns (bool)
	{
		require(_msgSender() == _liquidStakingContract, "ST3");
		_mint(to, tokens);
		return true;
	}
	function burn(address from, uint256 tokens)
		public
		virtual
		override
		returns (bool)
	{
		require(_msgSender() == _liquidStakingContract, "ST4");
		_burn(from, tokens);
		return true;
	}
	function _calculatePendingRewards(
		uint256 principal,
		uint256 lastRewardTimestamp
	) internal view returns (uint256 pendingRewards) {
		uint256 _index;
		uint256 _rewardBlocks;
		uint256 _simpleInterestOfInterval;
		uint256 _temp;
		if (principal == 0 || block.timestamp.sub(lastRewardTimestamp) == 0)
			return 0;
		uint256 _lastMovingRewardLength = _lastMovingRewardTimestamp.length.sub(
			1
		);
		for (_index = _lastMovingRewardLength; _index >= 0; ) {
			if (_index < _lastMovingRewardTimestamp.length.sub(1)) {
				if (_lastMovingRewardTimestamp[_index] > lastRewardTimestamp) {
					_rewardBlocks = (_lastMovingRewardTimestamp[_index.add(1)])
						.sub(_lastMovingRewardTimestamp[_index]);
					_temp = principal.mulDiv(_rewardRate[_index], 100);
					_simpleInterestOfInterval = _temp.mulDiv(
						_rewardBlocks,
						_valueDivisor
					);
					pendingRewards = pendingRewards.add(
						_simpleInterestOfInterval
					);
				} else {
					_rewardBlocks = (_lastMovingRewardTimestamp[_index.add(1)])
						.sub(lastRewardTimestamp);
					_temp = principal.mulDiv(_rewardRate[_index], 100);
					_simpleInterestOfInterval = _temp.mulDiv(
						_rewardBlocks,
						_valueDivisor
					);
					pendingRewards = pendingRewards.add(
						_simpleInterestOfInterval
					);
					break;
				}
			}
			else {
				if (_lastMovingRewardTimestamp[_index] > lastRewardTimestamp) {
					_rewardBlocks = (block.timestamp).sub(
						_lastMovingRewardTimestamp[_index]
					);
					_temp = principal.mulDiv(_rewardRate[_index], 100);
					_simpleInterestOfInterval = _temp.mulDiv(
						_rewardBlocks,
						_valueDivisor
					);
					pendingRewards = pendingRewards.add(
						_simpleInterestOfInterval
					);
				} else {
					_rewardBlocks = (block.timestamp).sub(lastRewardTimestamp);
					_temp = principal.mulDiv(_rewardRate[_index], 100);
					_simpleInterestOfInterval = _temp.mulDiv(
						_rewardBlocks,
						_valueDivisor
					);
					pendingRewards = pendingRewards.add(
						_simpleInterestOfInterval
					);
					break;
				}
			}
			if (_index == 0) break;
			else {
				_index = _index.sub(1);
			}
		}
		return pendingRewards;
	}
	function calculatePendingRewards(address to)
		public
		view
		virtual
		override
		returns (uint256 pendingRewards)
	{
		uint256 _lastRewardTimestamp = _lastUserRewardTimestamp[to];
		uint256 _balance = balanceOf(to);
		pendingRewards = _calculatePendingRewards(
			_balance,
			_lastRewardTimestamp
		);
		return pendingRewards;
	}
	function _calculateRewards(address to) internal returns (uint256) {
		uint256 _reward = calculatePendingRewards(to);
		_lastUserRewardTimestamp[to] = block.timestamp;
		if (_reward > 0) {
			_uTokens.mint(to, _reward);
		}
		emit CalculateRewards(to, _reward, block.timestamp);
		return _reward;
	}
	function calculateRewards(address to)
		public
		virtual
		override
		whenNotPaused
		returns (bool success)
	{
		require(to == _msgSender(), "ST5");
		uint256 reward = _calculateRewards(to);
		emit TriggeredCalculateRewards(to, reward, block.timestamp);
		return true;
	}
	function _calculateHolderRewards(
		address to,
		address from,
		uint256 amount
	) internal returns (uint256 rewards) {
		require(
			_whitelistedAddresses.contains(to) &&
				_holderContractAddress[to] != address(0) &&
				_lpContractAddress[to] != address(0),
			"ST6"
		);
		uint256 _sTokenSupply = IHolder(_holderContractAddress[to])
			.getSTokenSupply(to, from, amount);
		rewards = _calculatePendingRewards(
			_sTokenSupply,
			_lastHolderRewardTimestamp[to]
		);
		_lastHolderRewardTimestamp[to] = block.timestamp;
		if (rewards > 0) {
			_uTokens.mint(_holderContractAddress[to], rewards);
		}
		emit CalculateHolderRewards(to, rewards, block.timestamp);
		return rewards;
	}
	function calculateHolderRewards(
		address to,
		address from,
		uint256 amount
	) public virtual override whenNotPaused returns (bool success) {
		require(to != address(0) && to != address(0), "ST16");
		uint256 rewards = _calculateHolderRewards(to, from, amount);
		emit TriggeredCalculateHolderRewards(to, rewards, block.timestamp);
		return true;
	}
	function _beforeTokenTransfer(
		address from,
		address to,
		uint256 amount
	) internal virtual override {
		require(!paused(), "ST7");
		super._beforeTokenTransfer(from, to, amount);
		if (from == address(0)) {
			if (!_whitelistedAddresses.contains(to)) {
				_calculateRewards(to);
			} else {
				_calculateHolderRewards(to, from, amount);
			}
		}
		if (from != address(0) && !_whitelistedAddresses.contains(from)) {
			if (to == address(0)) {
				_calculateRewards(from);
			}
			if (to != address(0) && !_whitelistedAddresses.contains(to)) {
				_calculateRewards(from);
				_calculateRewards(to);
			}
			if (to != address(0) && _whitelistedAddresses.contains(to)) {
				_calculateRewards(from);
				_calculateHolderRewards(to, from, amount);
			}
		}
		if (from != address(0) && _whitelistedAddresses.contains(from)) {
			if (to == address(0)) {
				_calculateHolderRewards(from, to, amount);
			}
			if (to != address(0) && !_whitelistedAddresses.contains(to)) {
				_calculateHolderRewards(from, to, amount);
				_calculateRewards(to);
			}
			if (to != address(0) && _whitelistedAddresses.contains(to)) {
				_calculateHolderRewards(from, address(0), amount);
				_calculateHolderRewards(to, address(0), amount);
			}
		}
	}
	function setWhitelistedAddress(
		address whitelistedAddress,
		address holderContractAddress,
		address lpContractAddress
	) public virtual returns (bool success) {
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "ST8");
		require(whitelistedAddress != address(0), "ST9");
		if (!_whitelistedAddresses.contains(whitelistedAddress))
			_whitelistedAddresses.add(whitelistedAddress);
		_holderContractAddress[whitelistedAddress] = holderContractAddress;
		_lpContractAddress[whitelistedAddress] = lpContractAddress;
		emit SetWhitelistedAddress(
			whitelistedAddress,
			holderContractAddress,
			lpContractAddress,
			block.timestamp
		);
		success = true;
		return success;
	}
	function removeWhitelistedAddress(address whitelistedAddress)
		public
		virtual
		returns (bool success)
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "ST10");
		require(whitelistedAddress != address(0), "ST11");
		_whitelistedAddresses.remove(whitelistedAddress);
		address _holderContractAddressLocal = _holderContractAddress[
			whitelistedAddress
		];
		address _lpContractAddressLocal = _lpContractAddress[
			whitelistedAddress
		];
		delete _holderContractAddress[whitelistedAddress];
		delete _lpContractAddress[whitelistedAddress];
		emit RemoveWhitelistedAddress(
			whitelistedAddress,
			_holderContractAddressLocal,
			_lpContractAddressLocal,
			block.timestamp
		);
		success = true;
		return success;
	}
	function setUTokensContract(address uTokenContract)
		public
		virtual
		override
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "ST12");
		_uTokens = IUTokens(uTokenContract);
		emit SetUTokensContract(uTokenContract);
	}
	function setLiquidStakingContract(address liquidStakingContract)
		public
		virtual
		override
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "ST13");
		_liquidStakingContract = liquidStakingContract;
		emit SetLiquidStakingContract(liquidStakingContract);
	}
	function pause() public virtual returns (bool success) {
		require(hasRole(PAUSER_ROLE, _msgSender()), "ST14");
		_pause();
		return true;
	}
	function unpause() public virtual returns (bool success) {
		require(hasRole(PAUSER_ROLE, _msgSender()), "ST15");
		_unpause();
		return true;
	}
}