pragma solidity >=0.6.0;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } } library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function callOptionalReturn(IERC20 token, bytes memory data) private { require(address(token).isContract(), "SafeERC20: call to non-contract"); (bool success, bytes memory returndata) = address(token).call(data); require(success, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } }
interface IACL {
    function accessible(address sender, address to, bytes4 sig)
        external
        view
        returns (bool);
}
contract PRA {
    using SafeERC20 for IERC20;
    using SafeMath for uint256;
    event MonitorEvent(
        address indexed who,
        address indexed bond,
        bytes32 indexed name,
        bytes
    );
    address public ACL;
    address public gov;
    uint256 public line;
    struct Lock {
        uint256 amount;
        bool reviewed;
    }
    mapping(address => Lock) public deposits;
    mapping(address => bool) public raters;
    modifier auth {
        IACL _ACL = IACL(ACL);
        require(
            _ACL.accessible(msg.sender, address(this), msg.sig),
            "PRA: access unauthorized"
        );
        _;
    }
    function setACL(address _ACL) external {
        require(msg.sender == ACL, "require ACL");
        ACL = _ACL;
    }
    constructor(address _ACL, address _gov, uint256 _line) public {
        ACL = _ACL;
        gov = _gov;
        line = _line;
    }
    function reline(uint256 _line) external auth {
        line = _line;
    }
    function lock() external {
        address who = msg.sender;
        require(deposits[who].amount == 0, "sender already locked");
        require(
            IERC20(gov).allowance(who, address(this)) >= line,
            "insufficient allowance to lock"
        );
        require(
            IERC20(gov).balanceOf(who) >= line,
            "insufficient balance to lock"
        );
        deposits[who].amount = line;
        IERC20(gov).safeTransferFrom(who, address(this), line);
        emit MonitorEvent(who, address(0), "lock", abi.encodePacked(line));
    }
    function set(address who, bool enable) external auth {
        require(deposits[who].amount >= line, "insufficient deposit token");
        if (enable)
            require(
                !raters[who],
                "set account already is a professional rater"
            );
        deposits[who].reviewed = true;
        raters[who] = enable;
        emit MonitorEvent(who, address(0), "set", abi.encodePacked(enable));
    }
    function unlock() external {
        address who = msg.sender;
        require(!raters[who], "raters is not broken");
        require(deposits[who].reviewed, "not submitted for review");
        uint256 amount = deposits[who].amount;
        deposits[who].reviewed = false;
        deposits[who].amount = 0;
        IERC20(gov).safeTransfer(who, amount);
        emit MonitorEvent(who, address(0), "unlock", abi.encodePacked(amount));
    }
}