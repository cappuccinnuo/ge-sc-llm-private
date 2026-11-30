pragma solidity >=0.6.10 <0.8.0;
library Math { function max(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function average(uint256 a, uint256 b) internal pure returns (uint256) { return (a / 2) + (b / 2) + ((a % 2 + b % 2) / 2); } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeDecimalMath { using SafeMath for uint256; uint256 private constant decimals = 18; uint256 private constant highPrecisionDecimals = 27; uint256 private constant UNIT = 10**uint256(decimals); uint256 private constant PRECISE_UNIT = 10**uint256(highPrecisionDecimals); uint256 private constant UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR = 10**uint256(highPrecisionDecimals - decimals); function multiplyDecimal(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(y).div(UNIT); } function multiplyDecimalPrecise(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(y).div(PRECISE_UNIT); } function divideDecimal(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(UNIT).div(y); } function divideDecimalPrecise(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(PRECISE_UNIT).div(y); } function decimalToPreciseDecimal(uint256 i) internal pure returns (uint256) { return i.mul(UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR); } function preciseDecimalToDecimal(uint256 i) internal pure returns (uint256) { uint256 quotientTimesTen = i.mul(10).div(UNIT_TO_HIGH_PRECISION_CONVERSION_FACTOR); if (quotientTimesTen % 10 >= 5) { quotientTimesTen = quotientTimesTen.add(10); } return quotientTimesTen.div(10); } function saturatingMul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; return c / a != b ? type(uint256).max : c; } function saturatingMultiplyDecimal(uint256 x, uint256 y) internal pure returns (uint256) { return saturatingMul(x, y).div(UNIT); } }



contract LiquidityStaking {
    using Math for uint256;
    using SafeMath for uint256;
    using SafeDecimalMath for uint256;
    address public immutable rewardToken;
    address public immutable stakedToken;
    uint256 public immutable startTimestamp;
    uint256 public immutable endTimestamp;
    uint256 public rate;
    uint256 public lastTimestamp;
    uint256 public globalIntegral;
    uint256 public totalStakes;
    mapping(address => uint256) public integrals;
    mapping(address => uint256) public stakes;
    mapping(address => uint256) public claimableRewards;
    constructor(
        address rewardToken_,
        address stakedToken_,
        uint256 startTimestamp_,
        uint256 endTimestamp_
    ) public {
        require(startTimestamp_ >= block.timestamp, "Start cannot be in the past");
        rewardToken = rewardToken_;
        stakedToken = stakedToken_;
        startTimestamp = startTimestamp_;
        lastTimestamp = startTimestamp_;
        endTimestamp = endTimestamp_;
    }
    function initialize(uint256 rate_) external {
        require(rate == 0 && rate_ != 0, "Should not initialize twice");
        require(startTimestamp >= block.timestamp, "Start cannot be in the past");
        uint256 amount = rate_.mul(endTimestamp.sub(startTimestamp));
        require(
            IERC20(rewardToken).transferFrom(msg.sender, address(this), amount),
            "Reward transferFrom failed"
        );
        rate = rate_;
    }
    function userCheckpoint(address account) public {
        _checkpoint();
        _rewardCheckpoint(account);
    }
    function deposit(uint256 amount) external {
        userCheckpoint(msg.sender);
        require(
            IERC20(stakedToken).transferFrom(msg.sender, address(this), amount),
            "Staked transferFrom failed"
        );
        totalStakes = totalStakes.add(amount);
        stakes[msg.sender] = stakes[msg.sender].add(amount);
    }
    function withdraw(uint256 amount) external {
        userCheckpoint(msg.sender);
        _withdraw(msg.sender, amount);
    }
    function claimRewards() public returns (uint256 rewards) {
        userCheckpoint(msg.sender);
        rewards = _claimRewards(msg.sender);
    }
    function exit() external returns (uint256 rewards) {
        userCheckpoint(msg.sender);
        _withdraw(msg.sender, stakes[msg.sender]);
        rewards = _claimRewards(msg.sender);
    }
    function _withdraw(address account, uint256 amount) private {
        require(IERC20(stakedToken).transfer(account, amount), "Staked transfer failed");
        totalStakes = totalStakes.sub(amount, "Exceed staked balances");
        stakes[account] = stakes[account].sub(amount, "Exceed staked balances");
    }
    function _claimRewards(address account) private returns (uint256 rewards) {
        rewards = claimableRewards[account];
        require(IERC20(rewardToken).transfer(account, rewards), "Reward transfer failed");
        delete claimableRewards[account];
    }
    function _checkpoint() private {
        if (block.timestamp < startTimestamp) {
            return;
        }
        uint256 nextTimestamp = endTimestamp.min(block.timestamp);
        uint256 timeLapse = nextTimestamp.sub(lastTimestamp);
        if (timeLapse != 0) {
            uint256 totalStakes_ = totalStakes;
            if (totalStakes_ != 0) {
                globalIntegral = globalIntegral.add(
                    rate.mul(timeLapse).divideDecimalPrecise(totalStakes_)
                );
            }
            lastTimestamp = nextTimestamp;
        }
    }
    function _rewardCheckpoint(address account) private {
        uint256 claimableReward =
            stakes[account].multiplyDecimalPrecise(globalIntegral.sub(integrals[account]));
        claimableRewards[account] = claimableRewards[account].add(claimableReward);
        integrals[account] = globalIntegral;
    }
}