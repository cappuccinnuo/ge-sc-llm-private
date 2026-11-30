pragma solidity ^0.8.0;
interface IUniswapRouter01 { function factory() external pure returns (address); function WETH() external pure returns (address); function addLiquidity( address tokenA, address tokenB, uint256 amountADesired, uint256 amountBDesired, uint256 amountAMin, uint256 amountBMin, address to, uint256 deadline ) external returns ( uint256 amountA, uint256 amountB, uint256 liquidity ); function addLiquidityETH( address token, uint256 amountTokenDesired, uint256 amountTokenMin, uint256 amountETHMin, address to, uint256 deadline ) external payable returns ( uint256 amountToken, uint256 amountETH, uint256 liquidity ); function removeLiquidity( address tokenA, address tokenB, uint256 liquidity, uint256 amountAMin, uint256 amountBMin, address to, uint256 deadline ) external returns (uint256 amountA, uint256 amountB); function removeLiquidityETH( address token, uint256 liquidity, uint256 amountTokenMin, uint256 amountETHMin, address to, uint256 deadline ) external returns (uint256 amountToken, uint256 amountETH); function removeLiquidityWithPermit( address tokenA, address tokenB, uint256 liquidity, uint256 amountAMin, uint256 amountBMin, address to, uint256 deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint256 amountA, uint256 amountB); function removeLiquidityETHWithPermit( address token, uint256 liquidity, uint256 amountTokenMin, uint256 amountETHMin, address to, uint256 deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint256 amountToken, uint256 amountETH); function swapExactTokensForTokens( uint256 amountIn, uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external returns (uint256[] memory amounts); function swapTokensForExactTokens( uint256 amountOut, uint256 amountInMax, address[] calldata path, address to, uint256 deadline ) external returns (uint256[] memory amounts); function swapExactETHForTokens( uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external payable returns (uint256[] memory amounts); function swapTokensForExactETH( uint256 amountOut, uint256 amountInMax, address[] calldata path, address to, uint256 deadline ) external returns (uint256[] memory amounts); function swapExactTokensForETH( uint256 amountIn, uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external returns (uint256[] memory amounts); function swapETHForExactTokens( uint256 amountOut, address[] calldata path, address to, uint256 deadline ) external payable returns (uint256[] memory amounts); function quote( uint256 amountA, uint256 reserveA, uint256 reserveB ) external pure returns (uint256 amountB); function getAmountOut( uint256 amountIn, uint256 reserveIn, uint256 reserveOut ) external pure returns (uint256 amountOut); function getAmountIn( uint256 amountOut, uint256 reserveIn, uint256 reserveOut ) external pure returns (uint256 amountIn); function getAmountsOut(uint256 amountIn, address[] calldata path) external view returns (uint256[] memory amounts); function getAmountsIn(uint256 amountOut, address[] calldata path) external view returns (uint256[] memory amounts); } interface IUniswapRouter02 is IUniswapRouter01 { function removeLiquidityETHSupportingFeeOnTransferTokens( address token, uint256 liquidity, uint256 amountTokenMin, uint256 amountETHMin, address to, uint256 deadline ) external returns (uint256 amountETH); function removeLiquidityETHWithPermitSupportingFeeOnTransferTokens( address token, uint256 liquidity, uint256 amountTokenMin, uint256 amountETHMin, address to, uint256 deadline, bool approveMax, uint8 v, bytes32 r, bytes32 s ) external returns (uint256 amountETH); function swapExactTokensForTokensSupportingFeeOnTransferTokens( uint256 amountIn, uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external; function swapExactETHForTokensSupportingFeeOnTransferTokens( uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external payable; function swapExactTokensForETHSupportingFeeOnTransferTokens( uint256 amountIn, uint256 amountOutMin, address[] calldata path, address to, uint256 deadline ) external; } interface IPauseable { event Paused(address account); event Unpaused(address account); function paused() external view returns (bool); function pause() external; function unpause() external; } interface IBlacklist { event AddBlacklist(address indexed account, address indexed caller); event RevokeBlacklist(address indexed account, address indexed caller); function blacklist(address account) external view returns (bool); function addBlacklist(address account) external; function revokeBlacklist(address account) external; } interface IKAP20Committee { event SetCommittee(address oldCommittee, address newComittee); function committee() external view returns (address); function setCommittee(address _committee) external; } interface IKYCBitkubChain { function kycsLevel(address _addr) external view returns (uint256); } interface IKAP20KYC { event ActivateOnlyKYCAddress(); event SetKYC(address oldKyc, address newKyc); event SetAccecptedKycLevel(uint256 oldKycLevel, uint256 newKycLevel); function activateOnlyKycAddress() external; function setKYC(address _kyc) external; function setAcceptedKycLevel(uint256 _kycLevel) external; function kyc() external returns(IKYCBitkubChain); function acceptedKycLevel() external returns(uint256); function isActivatedOnlyKycAddress() external returns(bool); } interface IKAP20 is IPauseable, IBlacklist, IKAP20Committee, IKAP20KYC { event Transfer(address indexed from, address indexed to, uint256 tokens); event Approval(address indexed tokenOwner, address indexed spender, uint256 tokens); function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint256); function balanceOf(address tokenOwner) external view returns (uint256 balance); function allowance(address tokenOwner, address spender) external view returns (uint256 remaining); function transfer(address to, uint256 tokens) external returns (bool success); function approve(address spender, uint256 tokens) external returns (bool success); function transferFrom(address from, address to, uint256 tokens) external returns (bool success); function adminTransfer(address _from, address _to, uint256 _value) external returns (bool success); } interface IMarketImpl { function marketBuy(address market, address srcToken, address destToken, uint amount, address payable beneficiary, uint slippageTolerrance) external payable returns (uint); function merketSell(address market, address srcToken, address destToken, uint amount, address payable beneficiary, uint slippageTolerrance) external returns (uint); }


contract MarketImpl is IMarketImpl {
    function merketSell(
        address market,
        address srcToken,
        address destToken,
        uint256 amountIn,
        address payable beneficiary,
        uint256 slippageTolerrance
    ) external override returns (uint256) {
        uint256 INTERVAL = 5 * 60 * 60;
        uint256 deadline = block.timestamp + INTERVAL;
        uint256[] memory amounts;
        address[] memory path = new address[](2);
        uint256 amountOutMin;
        IUniswapRouter02 router = IUniswapRouter02(market);
        path[0] = srcToken;
        IKAP20(srcToken).approve(address(router), amountIn * 10);
        if (destToken == address(0)) {
            path[1] = router.WETH();
            amounts = router.getAmountsOut(amountIn, path);
            amountOutMin =
                (amounts[amounts.length - 1] * (1e18 - slippageTolerrance)) /
                1e18;
            amounts = router.swapExactTokensForETH(
                amountIn,
                amountOutMin,
                path,
                beneficiary,
                deadline
            );
        } else {
            path[1] = destToken;
            amounts = router.getAmountsOut(amountIn, path);
            amountOutMin =
                (amounts[amounts.length - 1] * (1e18 - slippageTolerrance)) /
                1e18;
            amounts = router.swapExactTokensForTokens(
                amountIn,
                amountOutMin,
                path,
                beneficiary,
                deadline
            );
        }
        return amounts[amounts.length - 1];
    }
    function marketBuy(
        address market,
        address srcToken,
        address destToken,
        uint256 amountIn,
        address payable beneficiary,
        uint256 slippageTolerrance
    ) external payable override returns (uint256) {
        uint256 INTERVAL = 5 * 60 * 60;
        uint256 deadline = block.timestamp + INTERVAL;
        uint256[] memory amounts;
        address[] memory path = new address[](2);
        uint256 amountOutMin;
        IUniswapRouter02 router = IUniswapRouter02(market);
        if (srcToken == address(0)) {
            path[0] = router.WETH();
            path[1] = destToken;
            amounts = router.getAmountsOut(amountIn, path);
            amountOutMin = (amounts[amounts.length - 1] * (1e18 - slippageTolerrance)) / 1e18;
            amounts = router.swapExactETHForTokens{value: amountIn}(
                amountOutMin,
                path,
                beneficiary,
                deadline
            );
        } else {
            IKAP20(srcToken).approve(address(router), amountIn * 10);
            path[0] = srcToken;
            path[1] = destToken;
            amounts = router.getAmountsOut(amountIn, path);
            amountOutMin = (amounts[amounts.length - 1] * (1e18 - slippageTolerrance)) / 1e18;
            amounts = router.swapExactTokensForTokens(
                amountIn,
                amountOutMin,
                path,
                beneficiary,
                deadline
            );
        }
        return amounts[amounts.length - 1];
    }
}