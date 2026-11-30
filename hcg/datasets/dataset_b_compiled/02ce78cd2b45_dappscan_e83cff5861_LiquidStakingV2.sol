pragma solidity >=0.7.0;
library SafeMathUpgradeable { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } library EnumerableSetUpgradeable { struct Set { bytes32[] _values; mapping (bytes32 => uint256) _indexes; } function _add(Set storage set, bytes32 value) private returns (bool) { if (!_contains(set, value)) { set._values.push(value); set._indexes[value] = set._values.length; return true; } else { return false; } } function _remove(Set storage set, bytes32 value) private returns (bool) { uint256 valueIndex = set._indexes[value]; if (valueIndex != 0) { uint256 toDeleteIndex = valueIndex - 1; uint256 lastIndex = set._values.length - 1; bytes32 lastvalue = set._values[lastIndex]; set._values[toDeleteIndex] = lastvalue; set._indexes[lastvalue] = toDeleteIndex + 1; set._values.pop(); delete set._indexes[value]; return true; } else { return false; } } function _contains(Set storage set, bytes32 value) private view returns (bool) { return set._indexes[value] != 0; } function _length(Set storage set) private view returns (uint256) { return set._values.length; } function _at(Set storage set, uint256 index) private view returns (bytes32) { require(set._values.length > index, "EnumerableSet: index out of bounds"); return set._values[index]; } struct Bytes32Set { Set _inner; } function add(Bytes32Set storage set, bytes32 value) internal returns (bool) { return _add(set._inner, value); } function remove(Bytes32Set storage set, bytes32 value) internal returns (bool) { return _remove(set._inner, value); } function contains(Bytes32Set storage set, bytes32 value) internal view returns (bool) { return _contains(set._inner, value); } function length(Bytes32Set storage set) internal view returns (uint256) { return _length(set._inner); } function at(Bytes32Set storage set, uint256 index) internal view returns (bytes32) { return _at(set._inner, index); } struct AddressSet { Set _inner; } function add(AddressSet storage set, address value) internal returns (bool) { return _add(set._inner, bytes32(uint256(uint160(value)))); } function remove(AddressSet storage set, address value) internal returns (bool) { return _remove(set._inner, bytes32(uint256(uint160(value)))); } function contains(AddressSet storage set, address value) internal view returns (bool) { return _contains(set._inner, bytes32(uint256(uint160(value)))); } function length(AddressSet storage set) internal view returns (uint256) { return _length(set._inner); } function at(AddressSet storage set, uint256 index) internal view returns (address) { return address(uint160(uint256(_at(set._inner, index)))); } struct UintSet { Set _inner; } function add(UintSet storage set, uint256 value) internal returns (bool) { return _add(set._inner, bytes32(value)); } function remove(UintSet storage set, uint256 value) internal returns (bool) { return _remove(set._inner, bytes32(value)); } function contains(UintSet storage set, uint256 value) internal view returns (bool) { return _contains(set._inner, bytes32(value)); } function length(UintSet storage set) internal view returns (uint256) { return _length(set._inner); } function at(UintSet storage set, uint256 index) internal view returns (uint256) { return uint256(_at(set._inner, index)); } } library AddressUpgradeable { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } abstract contract Initializable { bool private _initialized; bool private _initializing; modifier initializer() { require(_initializing || _isConstructor() || !_initialized, "Initializable: contract is already initialized"); bool isTopLevelCall = !_initializing; if (isTopLevelCall) { _initializing = true; _initialized = true; } _; if (isTopLevelCall) { _initializing = false; } } function _isConstructor() private view returns (bool) { return !AddressUpgradeable.isContract(address(this)); } } abstract contract ContextUpgradeable is Initializable { function __Context_init() internal initializer { __Context_init_unchained(); } function __Context_init_unchained() internal initializer { } function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } uint256[50] private __gap; } abstract contract AccessControlUpgradeable is Initializable, ContextUpgradeable { function __AccessControl_init() internal initializer { __Context_init_unchained(); __AccessControl_init_unchained(); } function __AccessControl_init_unchained() internal initializer { } using EnumerableSetUpgradeable for EnumerableSetUpgradeable.AddressSet; using AddressUpgradeable for address; struct RoleData { EnumerableSetUpgradeable.AddressSet members; bytes32 adminRole; } mapping (bytes32 => RoleData) private _roles; bytes32 public constant DEFAULT_ADMIN_ROLE = 0x00; event RoleAdminChanged(bytes32 indexed role, bytes32 indexed previousAdminRole, bytes32 indexed newAdminRole); event RoleGranted(bytes32 indexed role, address indexed account, address indexed sender); event RoleRevoked(bytes32 indexed role, address indexed account, address indexed sender); function hasRole(bytes32 role, address account) public view returns (bool) { return _roles[role].members.contains(account); } function getRoleMemberCount(bytes32 role) public view returns (uint256) { return _roles[role].members.length(); } function getRoleMember(bytes32 role, uint256 index) public view returns (address) { return _roles[role].members.at(index); } function getRoleAdmin(bytes32 role) public view returns (bytes32) { return _roles[role].adminRole; } function grantRole(bytes32 role, address account) public virtual { require(hasRole(_roles[role].adminRole, _msgSender()), "AccessControl: sender must be an admin to grant"); _grantRole(role, account); } function revokeRole(bytes32 role, address account) public virtual { require(hasRole(_roles[role].adminRole, _msgSender()), "AccessControl: sender must be an admin to revoke"); _revokeRole(role, account); } function renounceRole(bytes32 role, address account) public virtual { require(account == _msgSender(), "AccessControl: can only renounce roles for self"); _revokeRole(role, account); } function _setupRole(bytes32 role, address account) internal virtual { _grantRole(role, account); } function _setRoleAdmin(bytes32 role, bytes32 adminRole) internal virtual { emit RoleAdminChanged(role, _roles[role].adminRole, adminRole); _roles[role].adminRole = adminRole; } function _grantRole(bytes32 role, address account) private { if (_roles[role].members.add(account)) { emit RoleGranted(role, account, _msgSender()); } } function _revokeRole(bytes32 role, address account) private { if (_roles[role].members.remove(account)) { emit RoleRevoked(role, account, _msgSender()); } } uint256[49] private __gap; } abstract contract PausableUpgradeable is Initializable, ContextUpgradeable { event Paused(address account); event Unpaused(address account); bool private _paused; function __Pausable_init() internal initializer { __Context_init_unchained(); __Pausable_init_unchained(); } function __Pausable_init_unchained() internal initializer { _paused = false; } function paused() public view virtual returns (bool) { return _paused; } modifier whenNotPaused() { require(!paused(), "Pausable: paused"); _; } modifier whenPaused() { require(paused(), "Pausable: not paused"); _; } function _pause() internal virtual whenNotPaused { _paused = true; emit Paused(_msgSender()); } function _unpause() internal virtual whenPaused { _paused = false; emit Unpaused(_msgSender()); } uint256[49] private __gap; } interface IERC20Upgradeable { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface ISTokens is IERC20Upgradeable { function mint(address to, uint256 tokens) external returns (bool); function burn(address from, uint256 tokens) external returns (bool); function isContractWhitelisted(address whitelistedAddress) external view returns (bool result); function getHolderData(address whitelistedAddress) external view returns ( address holderAddress, address lpAddress, uint256 lastHolderRewardTimestamp ); function setRewardRate(uint256 rewardRate) external returns (bool success); function calculatePendingRewards(address to) external view returns (uint256 pendingRewards); function calculateRewards(address to) external returns (bool success); function calculateHolderRewards( address to, address from, uint256 amount ) external returns (bool success); function setUTokensContract(address uTokenContract) external; function setLiquidStakingContract(address liquidStakingContract) external; event SetUTokensContract(address indexed _contract); event SetLiquidStakingContract(address indexed _contract); event SetWhitelistedAddress( address indexed whitelistedAddress, address holderContractAddress, address lpContractAddress, uint256 timestamp ); event RemoveWhitelistedAddress( address indexed whitelistedAddress, address holderContractAddress, address lpContractAddress, uint256 timestamp ); event CalculateRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event CalculateHolderRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event TriggeredCalculateRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); event SetRewardRate(uint256 indexed rewardRate); event TriggeredCalculateHolderRewards( address indexed accountAddress, uint256 tokens, uint256 timestamp ); } interface IUTokens is IERC20Upgradeable { function mint(address to, uint256 tokens) external returns (bool success); function burn(address from, uint256 tokens) external returns (bool success); function setLiquidStakingContract(address liquidStakingContract) external; function setSTokenContract(address stokenContract) external; function setWrapperContract(address wrapperTokensContract) external; event SetSTokensContract(address indexed _contract); event SetWrapperContract(address indexed _contract); event SetLiquidStakingContract(address indexed _contract); } interface ILiquidStaking { function stake(address to, uint256 amount) external returns (bool); function unStake(address to, uint256 amount) external returns (bool); function getUnstakeEpochMilestone(uint256 _unstakeTimestamp) external view returns (uint256 unstakeEpochMilestone); function getUnstakeTime(uint256 _unstakeTimestamp) external view returns ( uint256 unstakeTime, uint256 unstakeEpoch, uint256 unstakeEpochPrevious ); function withdrawUnstakedTokens(address staker) external; function getTotalUnbondedTokens(address staker) external view returns (uint256 unbondingTokens); function getTotalUnbondingTokens(address staker) external view returns (uint256 unbondingTokens); function setUTokensContract(address uAddress) external; function setSTokensContract(address sAddress) external; event SetFees(uint256 stakeFee, uint256 unstakeFee); event SetUnstakingLockTime(uint256 unstakingLockTime); event SetMinimumValues(uint256 minStake, uint256 minUnstake); event SetUnstakeEpoch( uint256 unstakeEpoch, uint256 unstakeEpochPrevious, uint256 epochInterval ); event SetUTokensContract(address indexed _contract); event SetSTokensContract(address indexed _contract); event StakeTokens( address indexed accountAddress, uint256 tokens, uint256 finalTokens, uint256 timestamp ); event UnstakeTokens( address indexed accountAddress, uint256 tokens, uint256 finalTokens, uint256 timestamp ); event WithdrawUnstakeTokens( address indexed accountAddress, uint256 tokens, uint256 timestamp ); } library FullMath { function fullMul(uint256 x, uint256 y) internal pure returns (uint256 l, uint256 h) { uint256 mm = mulmod(x, y, uint256(-1)); l = x * y; h = mm - l; if (mm < l) h -= 1; } function fullDiv( uint256 l, uint256 h, uint256 d ) private pure returns (uint256) { uint256 pow2 = d & -d; d /= pow2; l /= pow2; l += h * ((-pow2) / pow2 + 1); uint256 r = 1; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; r *= 2 - d * r; return l * r; } function mulDiv( uint256 x, uint256 y, uint256 d ) internal pure returns (uint256) { (uint256 l, uint256 h) = fullMul(x, y); uint256 mm = mulmod(x, y, d); if (mm > l) h -= 1; l -= mm; if (h == 0) return l / d; require(h < d, "FullMath: FULLDIV_OVERFLOW"); return fullDiv(l, h, d); } }






contract LiquidStakingV2 is
	ILiquidStaking,
	PausableUpgradeable,
	AccessControlUpgradeable
{
	using SafeMathUpgradeable for uint256;
	using FullMath for uint256;
	IUTokens public _uTokens;
	ISTokens public _sTokens;
	uint256 private _minStake;
	uint256 private _minUnstake;
	uint256 private _stakeFee;
	uint256 private _unstakeFee;
	uint256 private _valueDivisor;
	bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");
	uint256 private _unstakingLockTime;
	uint256 private _epochInterval;
	uint256 private _unstakeEpoch;
	uint256 private _unstakeEpochPrevious;
	mapping(address => uint256[]) private _unstakingExpiration;
	mapping(address => uint256[]) private _unstakingAmount;
	mapping(address => uint256) internal _withdrawCounters;
	function initialize(
		address uAddress,
		address sAddress,
		address pauserAddress,
		uint256 unstakingLockTime,
		uint256 epochInterval,
		uint256 valueDivisor
	) public virtual initializer {
		__AccessControl_init();
		__Pausable_init();
		_setupRole(DEFAULT_ADMIN_ROLE, _msgSender());
		_setupRole(PAUSER_ROLE, pauserAddress);
		setUTokensContract(uAddress);
		setSTokensContract(sAddress);
		setUnstakingLockTime(unstakingLockTime);
		setMinimumValues(1, 1);
		_valueDivisor = valueDivisor;
		setUnstakeEpoch(block.timestamp, block.timestamp, epochInterval);
	}
	function setFees(uint256 stakeFee, uint256 unstakeFee)
		public
		virtual
		returns (bool success)
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ1");
		require(
			(stakeFee <= _valueDivisor.mul(100) || stakeFee == 0) &&
				(unstakeFee <= _valueDivisor.mul(100) || unstakeFee == 0),
			"LQ2"
		);
		_stakeFee = stakeFee;
		_unstakeFee = unstakeFee;
		emit SetFees(stakeFee, unstakeFee);
		return true;
	}
	function setUnstakingLockTime(uint256 unstakingLockTime)
		public
		virtual
		returns (bool success)
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ3");
		_unstakingLockTime = unstakingLockTime;
		emit SetUnstakingLockTime(unstakingLockTime);
		return true;
	}
	function getStakeUnstakeProps()
		public
		view
		virtual
		returns (
			uint256 stakeFee,
			uint256 unstakeFee,
			uint256 minStake,
			uint256 minUnstake,
			uint256 valueDivisor,
			uint256 epochInterval,
			uint256 unstakeEpoch,
			uint256 unstakeEpochPrevious,
			uint256 unstakingLockTime
		)
	{
		stakeFee = _stakeFee;
		unstakeFee = _unstakeFee;
		minStake = _minStake;
		minUnstake = _minStake;
		valueDivisor = _valueDivisor;
		epochInterval = _epochInterval;
		unstakeEpoch = _unstakeEpoch;
		unstakeEpochPrevious = _unstakeEpochPrevious;
		unstakingLockTime = _unstakingLockTime;
	}
	function setMinimumValues(uint256 minStake, uint256 minUnstake)
		public
		virtual
		returns (bool success)
	{
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ4");
		require(minStake >= 1, "LQ5");
		require(minUnstake >= 1, "LQ6");
		_minStake = minStake;
		_minUnstake = minUnstake;
		emit SetMinimumValues(minStake, minUnstake);
		return true;
	}
	function setUnstakeEpoch(
		uint256 unstakeEpoch,
		uint256 unstakeEpochPrevious,
		uint256 epochInterval
	) public virtual returns (bool success) {
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ7");
		require(unstakeEpochPrevious <= unstakeEpoch, "LQ8");
		if (unstakeEpoch == 0 && epochInterval != 0) revert("LQ9");
		_unstakeEpoch = unstakeEpoch;
		_unstakeEpochPrevious = unstakeEpochPrevious;
		_epochInterval = epochInterval;
		emit SetUnstakeEpoch(unstakeEpoch, unstakeEpochPrevious, epochInterval);
		return true;
	}
	function setUTokensContract(address uAddress) public virtual override {
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ10");
		_uTokens = IUTokens(uAddress);
		emit SetUTokensContract(uAddress);
	}
	function setSTokensContract(address sAddress) public virtual override {
		require(hasRole(DEFAULT_ADMIN_ROLE, _msgSender()), "LQ11");
		_sTokens = ISTokens(sAddress);
		emit SetSTokensContract(sAddress);
	}
	function stake(address to, uint256 amount)
		public
		virtual
		override
		whenNotPaused
		returns (bool)
	{
		require(to == _msgSender(), "LQ12");
		uint256 _currentUTokenBalance = _uTokens.balanceOf(to);
		uint256 _stakeFeeAmount = (amount.mulDiv(_stakeFee, _valueDivisor)).div(
			100
		);
		uint256 _finalTokens = amount.add(_stakeFeeAmount);
		require(amount >= _minStake, "LQ13");
		require(_currentUTokenBalance >= _finalTokens, "LQ14");
		emit StakeTokens(to, amount, _finalTokens, block.timestamp);
		_uTokens.burn(to, _finalTokens);
		_sTokens.mint(to, amount);
		return true;
	}
	function unStake(address to, uint256 amount)
		public
		virtual
		override
		whenNotPaused
		returns (bool)
	{
		require(to == _msgSender(), "LQ15");
		uint256 _currentSTokenBalance = _sTokens.balanceOf(to);
		uint256 _unstakeFeeAmount = (amount.mulDiv(_unstakeFee, _valueDivisor))
			.div(100);
		uint256 _finalTokens = amount.add(_unstakeFeeAmount);
		require(amount >= _minUnstake, "LQ18");
		require(_currentSTokenBalance >= _finalTokens, "LQ19");
		_sTokens.burn(to, _finalTokens);
		_unstakingExpiration[to].push(block.timestamp);
		_unstakingAmount[to].push(amount);
		emit UnstakeTokens(to, amount, _finalTokens, block.timestamp);
		return true;
	}
	function getUnstakeEpochMilestone(uint256 _unstakeTimestamp)
		public
		view
		virtual
		override
		returns (uint256 unstakeEpochMilestone)
	{
		if (_unstakeTimestamp == 0) return 0;
		if (
			(_unstakeEpoch == 0 && _unstakeEpochPrevious == 0) ||
			_epochInterval == 0
		) return _unstakeTimestamp;
		if (_unstakeEpoch > _unstakeTimestamp) return (_unstakeEpoch);
		uint256 _referenceStartTime = (_unstakeTimestamp).add(
			_unstakeEpoch.sub(_unstakeEpochPrevious)
		);
		uint256 _timeDiff = _referenceStartTime.sub(_unstakeEpoch);
		unstakeEpochMilestone = (_timeDiff.mod(_epochInterval)).add(
			_referenceStartTime
		);
		return (unstakeEpochMilestone);
	}
	function getUnstakeTime(uint256 _unstakeTimestamp)
		public
		view
		virtual
		override
		returns (
			uint256 unstakeTime,
			uint256 unstakeEpoch,
			uint256 unstakeEpochPrevious
		)
	{
		uint256 _unstakeEpochMilestone = getUnstakeEpochMilestone(
			_unstakeTimestamp
		);
		if (_unstakeEpochMilestone == 0)
			return (0, unstakeEpoch, unstakeEpochPrevious);
		unstakeEpoch = _unstakeEpoch;
		unstakeEpochPrevious = _unstakeEpochPrevious;
		unstakeTime = _unstakeEpochMilestone.add(_unstakingLockTime);
		return (unstakeTime, unstakeEpoch, unstakeEpochPrevious);
	}
	function withdrawUnstakedTokens(address staker)
		public
		virtual
		override
		whenNotPaused
	{
		require(staker == _msgSender(), "LQ20");
		uint256 _withdrawBalance;
		uint256 _unstakingExpirationLength = _unstakingExpiration[staker]
			.length;
		uint256 _counter = _withdrawCounters[staker];
		for (
			uint256 i = _counter;
			i < _unstakingExpirationLength;
			i = i.add(1)
		) {
			(uint256 _getUnstakeTime, , ) = getUnstakeTime(
				_unstakingExpiration[staker][i]
			);
			if (block.timestamp >= _getUnstakeTime) {
				_withdrawBalance = _withdrawBalance.add(
					_unstakingAmount[staker][i]
				);
				_unstakingExpiration[staker][i] = 0;
				_unstakingAmount[staker][i] = 0;
				_withdrawCounters[staker] = _withdrawCounters[staker].add(1);
			}
		}
		require(_withdrawBalance > 0, "LQ21");
		emit WithdrawUnstakeTokens(staker, _withdrawBalance, block.timestamp);
		_uTokens.mint(staker, _withdrawBalance);
	}
	function getTotalUnbondedTokens(address staker)
		public
		view
		virtual
		override
		returns (uint256 unbondingTokens)
	{
		uint256 _unstakingExpirationLength = _unstakingExpiration[staker]
			.length;
		uint256 _counter = _withdrawCounters[staker];
		for (
			uint256 i = _counter;
			i < _unstakingExpirationLength;
			i = i.add(1)
		) {
			(uint256 _getUnstakeTime, , ) = getUnstakeTime(
				_unstakingExpiration[staker][i]
			);
			if (block.timestamp >= _getUnstakeTime) {
				unbondingTokens = unbondingTokens.add(
					_unstakingAmount[staker][i]
				);
			}
		}
		return unbondingTokens;
	}
	function getTotalUnbondingTokens(address staker)
		public
		view
		virtual
		override
		returns (uint256 unbondingTokens)
	{
		uint256 _unstakingExpirationLength = _unstakingExpiration[staker]
			.length;
		uint256 _counter = _withdrawCounters[staker];
		for (
			uint256 i = _counter;
			i < _unstakingExpirationLength;
			i = i.add(1)
		) {
			(uint256 _getUnstakeTime, , ) = getUnstakeTime(
				_unstakingExpiration[staker][i]
			);
			if (block.timestamp < _getUnstakeTime) {
				unbondingTokens = unbondingTokens.add(
					_unstakingAmount[staker][i]
				);
			}
		}
		return unbondingTokens;
	}
	function pause() public virtual returns (bool success) {
		require(hasRole(PAUSER_ROLE, _msgSender()), "LQ22");
		_pause();
		return true;
	}
	function unpause() public virtual returns (bool success) {
		require(hasRole(PAUSER_ROLE, _msgSender()), "LQ23");
		_unpause();
		return true;
	}
}