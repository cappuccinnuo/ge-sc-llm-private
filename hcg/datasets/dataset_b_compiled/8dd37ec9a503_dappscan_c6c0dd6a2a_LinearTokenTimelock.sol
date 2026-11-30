pragma solidity ^0.6.0;
library SafeMath32 { function add(uint32 a, uint32 b) internal pure returns (uint32) { uint32 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint32 a, uint32 b) internal pure returns (uint32) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint32 a, uint32 b, string memory errorMessage) internal pure returns (uint32) { require(b <= a, errorMessage); uint32 c = a - b; return c; } } library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } function toUint256(int256 value) internal pure returns (uint256) { require(value >= 0, "SafeCast: value must be positive"); return uint256(value); } function toInt128(int256 value) internal pure returns (int128) { require(value >= -2**127 && value < 2**127, "SafeCast: value doesn\'t fit in 128 bits"); return int128(value); } function toInt64(int256 value) internal pure returns (int64) { require(value >= -2**63 && value < 2**63, "SafeCast: value doesn\'t fit in 64 bits"); return int64(value); } function toInt32(int256 value) internal pure returns (int32) { require(value >= -2**31 && value < 2**31, "SafeCast: value doesn\'t fit in 32 bits"); return int32(value); } function toInt16(int256 value) internal pure returns (int16) { require(value >= -2**15 && value < 2**15, "SafeCast: value doesn\'t fit in 16 bits"); return int16(value); } function toInt8(int256 value) internal pure returns (int8) { require(value >= -2**7 && value < 2**7, "SafeCast: value doesn\'t fit in 8 bits"); return int8(value); } function toInt256(uint256 value) internal pure returns (int256) { require(value < 2**255, "SafeCast: value doesn't fit in an int256"); return int256(value); } } pragma experimental ABIEncoderV2; abstract contract Timed { using SafeCast for uint; using SafeMath32 for uint32; uint32 public startTime; uint32 public duration; constructor(uint32 _duration) public { duration = _duration; } function isTimeEnded() public view returns (bool) { return remainingTime() == 0; } function remainingTime() public view returns (uint32) { return duration.sub(timestamp()); } function timestamp() public view returns (uint32) { uint32 d = duration; uint32 t = now.toUint32().sub(startTime); return t > d ? d : t; } function _initTimed() internal { startTime = now.toUint32(); } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); }

contract LinearTokenTimelock is Timed {
    IERC20 public lockedToken;
    address public beneficiary;
    address public pendingBeneficiary;
    uint public initialBalance;
    uint internal lastBalance;
    event Release(address indexed _beneficiary, uint _amount);
    event BeneficiaryUpdate(address indexed _beneficiary);
    event PendingBeneficiaryUpdate(address indexed _pendingBeneficiary);
    constructor (address _beneficiary, uint32 _duration) public Timed(_duration) {
        require(_duration != 0, "LinearTokenTimelock: duration is 0");
        beneficiary = _beneficiary;
        _initTimed();
    }
    modifier balanceCheck() {
        if (totalToken() > lastBalance) {
            uint delta = totalToken() - lastBalance;
            initialBalance += delta;
        }
        _;
        lastBalance = totalToken();
    }
    modifier onlyBeneficiary() {
        require(msg.sender == beneficiary, "LinearTokenTimelock: Caller is not a beneficiary");
        _;
    }
    function release() external onlyBeneficiary balanceCheck {
        uint amount = availableForRelease();
        require(amount != 0, "LinearTokenTimelock: no tokens to release");
        lockedToken.transfer(beneficiary, amount);
        emit Release(beneficiary, amount);
    }
    function totalToken() public view virtual returns(uint) {
        return lockedToken.balanceOf(address(this));
    }
    function alreadyReleasedAmount() public view returns(uint) {
        return initialBalance - totalToken();
    }
    function availableForRelease() public view returns(uint) {
        uint elapsed = timestamp();
        uint _duration = duration;
        if (elapsed > _duration) {
            elapsed = _duration;
        }
        uint totalAvailable = initialBalance * elapsed / _duration;
        uint netAvailable = totalAvailable - alreadyReleasedAmount();
        return netAvailable;
    }
    function setPendingBeneficiary(address _pendingBeneficiary) public onlyBeneficiary {
        pendingBeneficiary = _pendingBeneficiary;
        emit PendingBeneficiaryUpdate(_pendingBeneficiary);
    }
    function acceptBeneficiary() public virtual {
        _setBeneficiary(msg.sender);
    }
    function _setBeneficiary(address newBeneficiary) internal {
        require(newBeneficiary == pendingBeneficiary, "LinearTokenTimelock: Caller is not pending beneficiary");
        beneficiary = newBeneficiary;
        emit BeneficiaryUpdate(newBeneficiary);
        pendingBeneficiary = address(0);
    }
    function setLockedToken(address tokenAddress) internal {
        lockedToken = IERC20(tokenAddress);
    }
}