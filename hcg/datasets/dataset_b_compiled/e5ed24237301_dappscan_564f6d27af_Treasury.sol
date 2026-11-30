pragma solidity ^0.8.3;
interface IERC20 { function symbol() external view returns (string memory); function balanceOf(address account) external view returns (uint256); function decimals() external view returns (uint8); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval( address indexed owner, address indexed spender, uint256 value ); }
contract Treasury {
    address _governance;
    address internal constant _ETH_CONSTANT =
        address(0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE);
    modifier onlyGovernance() {
        require(msg.sender == _governance, "!governance");
        _;
    }
    constructor(address __governance) {
        _governance = __governance;
    }
    function sendFunds(
        address _token,
        uint256 _amount,
        address _recipient
    ) external onlyGovernance {
        if (_token == _ETH_CONSTANT) {
            payable(_recipient).transfer(_amount);
        } else {
            IERC20(_token).transfer(_recipient, _amount);
        }
    }
    function approve(
        address _token,
        address _spender,
        uint256 _amount
    ) external onlyGovernance {
        IERC20(_token).approve(_spender, _amount);
    }
    function genericCall(address _target, bytes calldata _callData)
        external
        onlyGovernance
    {
        _target.call(_callData);
    }
    fallback() external payable {}
}