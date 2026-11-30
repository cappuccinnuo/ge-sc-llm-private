pragma solidity 0.7.0;
abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } abstract contract ReentrancyGuard { uint256 private constant _NOT_ENTERED = 1; uint256 private constant _ENTERED = 2; uint256 private _status; constructor () internal { _status = _NOT_ENTERED; } modifier nonReentrant() { require(_status != _ENTERED, "ReentrancyGuard: reentrant call"); _status = _ENTERED; _; _status = _NOT_ENTERED; } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } library Counters { using SafeMath for uint256; struct Counter { uint256 _value; } function current(Counter storage counter) internal view returns (uint256) { return counter._value; } function increment(Counter storage counter) internal { counter._value += 1; } function decrement(Counter storage counter) internal { counter._value = counter._value.sub(1); } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } }





contract ChimVesting is Ownable, ReentrancyGuard {
    using SafeMath for uint256;
    using SafeERC20 for IERC20;
    address private _erc20TokenAddress;
    uint256 private _releaseTime;
    struct LockPlanData {
        string name;
        uint256 maxPlanTotal;
        uint256 total;
        uint256 withdrawn;
        uint16 startPercent;
        uint32 startDelay;
        uint16 nextPercent;
        uint32 nextDelay;
    }
    uint256 private constant _MAX_PERCENT = 10000;  
    uint256 private constant _MAX_LOCK_PLANS = 15;
    Counters.Counter private _lockPLanIdTracker;
    mapping(uint256 => LockPlanData) private _lockPLans;
    struct AddressLockData {
        uint256 total;
        uint256 withdrawn;
    }
    mapping(address => mapping(uint256 => AddressLockData)) private _addressLocks;
    event ReleaseTimeSet(uint256 time);
    event LockPlanAdded(uint256 lockPlanId);
    event LockPlanUpdated(uint256 lockPlanId);
    event TokensLocked(address indexed account, uint256 lockPlanId, uint256 amount);
    event TokensWithdrawn(address indexed account, uint256 lockPlanId, uint256 amount);
    constructor(address erc20TokenAddress_) {
        require(erc20TokenAddress_ != address(0), "ChimVesting: Invalid erc20 token address");
        _erc20TokenAddress = erc20TokenAddress_;
    }
    function erc20TokenAddress() external view returns (address) {
        return _erc20TokenAddress;
    }
    function maxLockPlans() external pure returns (uint256) {
        return _MAX_LOCK_PLANS;
    }
    function getLockPlanCount() external view returns (uint256) {
        return Counters.current(_lockPLanIdTracker);
    }
    function getLockPlan(uint256 lockPlanId_)
        external
        view
        returns (
            string memory name,
            uint256 maxPlanTotal,
            uint256 total,
            uint256 locked,
            uint256 withdrawn,
            uint16 startPercent,
            uint32 startDelay,
            uint16 nextPercent,
            uint32 nextDelay
        )
    {
        LockPlanData storage lockPlan = _lockPLans[lockPlanId_];
        return (
            lockPlan.name,
            lockPlan.maxPlanTotal,
            lockPlan.total,
            lockPlan.total.sub(lockPlan.withdrawn),
            lockPlan.withdrawn,
            lockPlan.startPercent,
            lockPlan.startDelay,
            lockPlan.nextPercent,
            lockPlan.nextDelay
        );
    }
    function getPlanBalanceOf(
        address account_,
        uint256 lockPlanId_
    )
        external
        view
        returns (
            uint256 total,
            uint256 locked,
            uint256 withdrawn
        )
    {
        AddressLockData storage addressLockData = _addressLocks[account_][lockPlanId_];
        return (
            addressLockData.total,
            addressLockData.total.sub(addressLockData.withdrawn),
            addressLockData.withdrawn
        );
    }
    function getTotalBalanceOf(address account_)
        external
        view
        returns (
            uint256 total,
            uint256 locked,
            uint256 withdrawn
        )
    {
        for (uint256 i = 1; i <= Counters.current(_lockPLanIdTracker); i++) {
            AddressLockData storage addressLockData = _addressLocks[account_][i];
            total = total.add(addressLockData.total);
            withdrawn = withdrawn.add(addressLockData.withdrawn);
        }
        return (
            total,
            total.sub(withdrawn),
            withdrawn
        );
    }
    function releaseTime() external view returns (uint256) {
        return _releaseTime;
    }
    function stats()
        external
        view
        returns (
            uint256 totalBalance,
            uint256 maxPlansTotal,
            uint256 total,
            uint256 totalLocked,
            uint256 totalWithdrawn
        )
    {
        totalBalance = IERC20(_erc20TokenAddress).balanceOf(address(this));
        for (uint256 i = 1; i <= Counters.current(_lockPLanIdTracker); i++) {
            LockPlanData storage lockPlan = _lockPLans[i];
            maxPlansTotal = maxPlansTotal.add(lockPlan.maxPlanTotal);
            total = total.add(lockPlan.total);
            totalWithdrawn = totalWithdrawn.add(lockPlan.withdrawn);
        }
        return (
            totalBalance,
            maxPlansTotal,
            total,
            total.sub(totalWithdrawn),
            totalWithdrawn
        );
    }
    function checkLocks(
        address account_,
        uint256 lockPlanId_
    )
        public
        view
        returns (
            uint256 afterReleaseTime,
            uint256 unlockPercents,
            uint256 nextUnlockTime,
            uint256 total,
            uint256 totalUnlock,
            uint256 withdrawn,
            uint256 pendingUnlock
        )
    {
        if (_releaseTime == 0 || _releaseTime > block.timestamp || lockPlanId_ == 0 || lockPlanId_ > Counters.current(_lockPLanIdTracker)) {
            return (0, 0, 0, 0, 0, 0, 0);
        }
        LockPlanData storage lockPlan = _lockPLans[lockPlanId_];
        afterReleaseTime = block.timestamp.sub(_releaseTime);
        unlockPercents = lockPlan.startPercent;
        for (nextUnlockTime = lockPlan.startDelay; lockPlan.nextPercent > 0 && lockPlan.nextDelay > 0 && nextUnlockTime <= afterReleaseTime && unlockPercents < _MAX_PERCENT; nextUnlockTime = nextUnlockTime.add(lockPlan.nextDelay)) {
            unlockPercents = unlockPercents.add(lockPlan.nextPercent);
        }
        if (unlockPercents >= _MAX_PERCENT) {
            unlockPercents = _MAX_PERCENT;
            nextUnlockTime = 0;
        }
        AddressLockData storage addressLockData = _addressLocks[account_][lockPlanId_];
        total = addressLockData.total;
        totalUnlock = total.mul(unlockPercents).div(_MAX_PERCENT);
        withdrawn = addressLockData.withdrawn;
        if (totalUnlock > withdrawn) {
            pendingUnlock = totalUnlock.sub(withdrawn);
        }
        return (
            afterReleaseTime,
            unlockPercents,
            nextUnlockTime,
            total,
            totalUnlock,
            withdrawn,
            pendingUnlock
        );
    }
    function withdraw(uint256 lockPlanId_) external nonReentrant {
        require(_releaseTime != 0, "ChimVesting: The release time not set");
        require(lockPlanId_ > 0 && lockPlanId_ <= Counters.current(_lockPLanIdTracker), "ChimVesting: LockPlanId not exist");
        (, , , , , , uint256 pendingUnlock) = checkLocks(_msgSender(), lockPlanId_);
        if (pendingUnlock == 0) {
            return;
        }
        LockPlanData storage lockPlan = _lockPLans[lockPlanId_];
        lockPlan.withdrawn = lockPlan.withdrawn.add(pendingUnlock);
        AddressLockData storage addressLockData = _addressLocks[_msgSender()][lockPlanId_];
        addressLockData.withdrawn = addressLockData.withdrawn.add(pendingUnlock);
        IERC20(_erc20TokenAddress).safeTransfer(_msgSender(), pendingUnlock);
        emit TokensWithdrawn(_msgSender(), lockPlanId_, pendingUnlock);
    }
    function setReleaseTime(uint256 time_) external onlyOwner {
        require(_releaseTime == 0, "ChimVesting: The release time can only be set once");
        _releaseTime = time_;
        emit ReleaseTimeSet(time_);
    }
    function addLockPlan(
        string memory name_,
        uint256 maxPlanTotal_,
        uint16 startPercent_,
        uint32 startDelay_,
        uint16 nextPercent_,
        uint32 nextDelay_
    )
        external
        onlyOwner
    {
        require(Counters.current(_lockPLanIdTracker) < _MAX_LOCK_PLANS, "ChimVesting: Max lock plans limit reached");
        require(bytes(name_).length != 0, "ChimVesting: Invalid name");
        require(maxPlanTotal_ != 0, "ChimVesting: Invalid max plan total");
        require(startPercent_ <= _MAX_PERCENT, "ChimVesting: Invalid start percent");
        require(nextPercent_ <= _MAX_PERCENT, "ChimVesting: Invalid next percent");
        require(startPercent_ == _MAX_PERCENT || (nextPercent_ > 0 && nextDelay_ > 0), "ChimVesting: Invalid plan params");
        Counters.increment(_lockPLanIdTracker);
        LockPlanData storage lockPlan = _lockPLans[Counters.current(_lockPLanIdTracker)];
        lockPlan.name = name_;
        lockPlan.maxPlanTotal = maxPlanTotal_;
        lockPlan.startPercent = startPercent_;
        lockPlan.startDelay = startDelay_;
        lockPlan.nextPercent = nextPercent_;
        lockPlan.nextDelay = nextDelay_;
        emit LockPlanAdded(Counters.current(_lockPLanIdTracker));
    }
    function updateLockPlan(
        uint256 lockPlanId_,
        string memory name_,
        uint16 startPercent_,
        uint32 startDelay_,
        uint16 nextPercent_,
        uint32 nextDelay_
    )
        external
        onlyOwner
    {
        require(lockPlanId_ > 0 && lockPlanId_ <= Counters.current(_lockPLanIdTracker), "ChimVesting: LockPlanId not exist");
        require(bytes(name_).length != 0, "ChimVesting: Invalid name");
        require(startPercent_ <= _MAX_PERCENT, "ChimVesting: Invalid start percent");
        require(nextPercent_ <= _MAX_PERCENT, "ChimVesting: Invalid next percent");
        require(startPercent_ == _MAX_PERCENT || (nextPercent_ > 0 && nextDelay_ > 0), "ChimVesting: Invalid plan params");
        LockPlanData storage lockPlan = _lockPLans[lockPlanId_];
        lockPlan.name = name_;
        lockPlan.startPercent = startPercent_;
        lockPlan.startDelay = startDelay_;
        lockPlan.nextPercent = nextPercent_;
        lockPlan.nextDelay = nextDelay_;
        emit LockPlanUpdated(lockPlanId_);
    }
    function lockTokens(
        address account_,
        uint256 amount_,
        uint256 lockPlanId_
    )
        external
        onlyOwner
        nonReentrant
    {
        require(account_ != address(0), "ChimVesting: Invalid address");
        require(lockPlanId_ > 0 && lockPlanId_ <= Counters.current(_lockPLanIdTracker), "ChimVesting: LockPlanId not exist");
        LockPlanData storage lockPlan = _lockPLans[lockPlanId_];
        lockPlan.total = lockPlan.total.add(amount_);
        require(lockPlan.maxPlanTotal >= lockPlan.total, "ChimVesting: Max plan total limit reached");
        AddressLockData storage addressLockData = _addressLocks[account_][lockPlanId_];
        addressLockData.total = addressLockData.total.add(amount_);
        emit TokensLocked(account_, lockPlanId_, amount_);
    }
}