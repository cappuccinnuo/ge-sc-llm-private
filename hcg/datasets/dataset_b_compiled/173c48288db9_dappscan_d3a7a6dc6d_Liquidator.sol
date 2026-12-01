pragma solidity 0.8.7;
interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 amount); event Approval(address indexed owner, address indexed spender, uint256 amount); function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transfer(address recipient, uint256 amount) external returns (bool); function transferFrom(address owner, address recipient, uint256 amount) external returns (bool); } library ERC20Helper { function transfer(address token, address to, uint256 amount) internal returns (bool) { return _call(token, abi.encodeWithSelector(IERC20.transfer.selector, to, amount)); } function transferFrom(address token, address from, address to, uint256 amount) internal returns (bool) { return _call(token, abi.encodeWithSelector(IERC20.transferFrom.selector, from, to, amount)); } function approve(address token, address spender, uint256 amount) internal returns (bool) { return _call(token, abi.encodeWithSelector(IERC20.approve.selector, spender, amount)); } function _call(address token, bytes memory data) private returns (bool success) { bytes memory returnData; (success, returnData) = token.call(data); return success && (returnData.length == 0 || abi.decode(returnData, (bool))); } } interface ILiquidator { event AuctioneerSet(address auctioneer_); event FundsPulled(address token_, address destination_, uint256 amount_); event PortionLiquidated(uint256 swapAmount_, uint256 returnedAmount_); function collateralAsset() external view returns (address); function destination() external view returns (address); function auctioneer() external view returns (address); function fundsAsset() external view returns (address); function owner() external view returns (address); function setAuctioneer(address auctioneer_) external; function pullFunds(address token_, address destination_, uint256 amount_) external; function getExpectedAmount(uint256 swapAmount_) external returns (uint256 expectedAmount_); function liquidatePortion(uint256 swapAmount_, bytes calldata data_) external; } interface IAuctioneerLike { function getExpectedAmount(uint256 swapAmount_) external view returns (uint256 expectedAmount_); } interface IERC20Like { function approve(address account_, uint256 amount_) external; function balanceOf(address account_) external view returns (uint256 balance_); function decimals() external view returns (uint256 decimals_); } interface ILiquidatorLike { function getExpectedAmount(uint256 swapAmount_) external returns (uint256 expectedAmount_); function liquidatePortion(uint256 swapAmount_, bytes calldata data_) external; } interface IMapleGlobalsLike { function getLatestPrice(address asset_) external view returns (uint256 price_); } interface IOracleLike { function latestRoundData() external view returns ( uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound ); } interface IUniswapRouterLike { function swapExactTokensForTokens( uint256 amountIn, uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external returns (uint256[] memory amounts); function swapTokensForExactTokens( uint256 amountOut, uint256 amountInMax, address[] calldata path, address to, uint256 deadline ) external returns (uint[] memory amounts); }


contract Liquidator is ILiquidator {
    address public override auctioneer;
    address public override collateralAsset;
    address public override destination;
    address public override fundsAsset;
    address public override owner;
    constructor(address owner_, address collateralAsset_, address fundsAsset_, address auctioneer_, address destination_) {
        owner           = owner_;
        collateralAsset = collateralAsset_;
        fundsAsset      = fundsAsset_;
        auctioneer      = auctioneer_;
        destination     = destination_;
    }
    function setAuctioneer(address auctioneer_) external override {
        require(msg.sender == owner, "LIQ:SA:NOT_OWNER");
        auctioneer = auctioneer_;
        emit AuctioneerSet(auctioneer_);
    }
    function pullFunds(address token_, address destination_, uint256 amount_) external override {
        require(msg.sender == owner,                                 "LIQ:PF:NOT_OWNER");
        require(ERC20Helper.transfer(token_, destination_, amount_), "LIQ:PF:TRANSFER");
        emit FundsPulled(token_, destination_, amount_);
    }
    function getExpectedAmount(uint256 swapAmount_) public view override returns (uint256 expectedAmount_) {
        return IAuctioneerLike(auctioneer).getExpectedAmount(swapAmount_);
    }
    function liquidatePortion(uint256 swapAmount_, bytes calldata data_) external override {
        ERC20Helper.transfer(collateralAsset, msg.sender, swapAmount_);
        msg.sender.call(data_);
        uint256 returnAmount = getExpectedAmount(swapAmount_);
        require(ERC20Helper.transferFrom(fundsAsset, msg.sender, destination, returnAmount), "LIQ:LP:TRANSFER_FROM");
        emit PortionLiquidated(swapAmount_, returnAmount);
    }
}