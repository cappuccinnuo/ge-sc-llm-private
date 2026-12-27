pragma solidity 0.8.10;
interface IProxyVault { enum VaultType{ Erc20Baic, UniV3 } function initialize(address _owner, address _stakingAddress, address _stakingToken, address _rewardsAddress) external; } interface IFeeRegistry{ function cvxfxsIncentive() external view returns(uint256); function cvxIncentive() external view returns(uint256); function platformIncentive() external view returns(uint256); function totalFees() external view returns(uint256); function maxFees() external view returns(uint256); function feeDeposit() external view returns(address); } interface IFraxFarmUniV3 { struct LockedNFT { uint256 token_id; uint256 liquidity; uint256 start_timestamp; uint256 ending_timestamp; uint256 lock_multiplier; int24 tick_lower; int24 tick_upper; } function owner() external view returns (address); function stakingToken() external view returns (address); function uni_token0() external view returns (address); function uni_token1() external view returns (address); function uni_tick_lower() external view returns (int24); function uni_tick_upper() external view returns (int24); function uni_required_fee() external view returns (uint24); function fraxPerLPToken() external view returns (uint256); function calcCurCombinedWeight(address account) external view returns ( uint256 old_combined_weight, uint256 new_vefxs_multiplier, uint256 new_combined_weight ); function lockedNFTsOf(address account) external view returns (LockedNFT[] memory); function lockedNFTsOfLength(address account) external view returns (uint256); function lockAdditional(uint256 token_id, uint256 token0_amt, uint256 token1_amt,uint256 token0_min_in, uint256 token1_min_in, bool use_balof_override) external; function stakeLocked(uint256 token_id, uint256 secs) external; function withdrawLocked(uint256 token_id, address destination_address) external; function periodFinish() external view returns (uint256); function getAllRewardTokens() external view returns (address[] memory); function earned(address account) external view returns (uint256[] memory new_earned); function totalLiquidityLocked() external view returns (uint256); function lockedLiquidityOf(address account) external view returns (uint256); function totalCombinedWeight() external view returns (uint256); function combinedWeightOf(address account) external view returns (uint256); function lockMultiplier(uint256 secs) external view returns (uint256); function rewardRates(uint256 token_idx) external view returns (uint256 rwd_rate); function userStakedFrax(address account) external view returns (uint256); function proxyStakedFrax(address proxy_address) external view returns (uint256); function maxLPForMaxBoost(address account) external view returns (uint256); function minVeFXSForMaxBoost(address account) external view returns (uint256); function minVeFXSForMaxBoostProxy(address proxy_address) external view returns (uint256); function veFXSMultiplier(address account) external view returns (uint256 vefxs_multiplier); function toggleValidVeFXSProxy(address proxy_address) external; function proxyToggleStaker(address staker_address) external; function stakerSetVeFXSProxy(address proxy_address) external; function getReward(address destination_address) external returns (uint256[] memory); function getReward(address destination_address, bool also_claim_extra) external returns (uint256[] memory); function vefxs_max_multiplier() external view returns(uint256); function vefxs_boost_scale_factor() external view returns(uint256); function vefxs_per_frax_for_max_boost() external view returns(uint256); function sync() external; } interface IRewards{ struct EarnedData { address token; uint256 amount; } function initialize(uint256 _pid, bool _startActive) external; function addReward(address _rewardsToken, address _distributor) external; function approveRewardDistributor( address _rewardsToken, address _distributor, bool _approved ) external; function deposit(address _owner, uint256 _amount) external; function withdraw(address _owner, uint256 _amount) external; function getReward(address _forward) external; function notifyRewardAmount(address _rewardsToken, uint256 _reward) external; function balanceOf(address account) external view returns (uint256); function claimableRewards(address _account) external view returns(EarnedData[] memory userRewards); function rewardTokens(uint256 _rid) external view returns (address); function rewardTokenLength() external view returns(uint256); function active() external view returns(bool); } interface IERC165 { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface IERC721 is IERC165 { event Transfer(address indexed from, address indexed to, uint256 indexed tokenId); event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId); event ApprovalForAll(address indexed owner, address indexed operator, bool approved); function balanceOf(address owner) external view returns (uint256 balance); function ownerOf(uint256 tokenId) external view returns (address owner); function safeTransferFrom(address from, address to, uint256 tokenId, bytes calldata data) external; function safeTransferFrom(address from, address to, uint256 tokenId) external; function transferFrom(address from, address to, uint256 tokenId) external; function approve(address to, uint256 tokenId) external; function setApprovalForAll(address operator, bool approved) external; function getApproved(uint256 tokenId) external view returns (address operator); function isApprovedForAll(address owner, address operator) external view returns (bool); } interface IERC721Metadata is IERC721 { function name() external view returns (string memory); function symbol() external view returns (string memory); function tokenURI(uint256 tokenId) external view returns (string memory); } interface IERC721Enumerable is IERC721 { function totalSupply() external view returns (uint256); function tokenOfOwnerByIndex(address owner, uint256 index) external view returns (uint256); function tokenByIndex(uint256 index) external view returns (uint256); } interface INonfungiblePositionManager is IERC721Metadata, IERC721Enumerable { event IncreaseLiquidity(uint256 indexed tokenId, uint128 liquidity, uint256 amount0, uint256 amount1); event DecreaseLiquidity(uint256 indexed tokenId, uint128 liquidity, uint256 amount0, uint256 amount1); event Collect(uint256 indexed tokenId, address recipient, uint256 amount0, uint256 amount1); function positions(uint256 tokenId) external view returns ( uint96 nonce, address operator, address token0, address token1, uint24 fee, int24 tickLower, int24 tickUpper, uint128 liquidity, uint256 feeGrowthInside0LastX128, uint256 feeGrowthInside1LastX128, uint128 tokensOwed0, uint128 tokensOwed1 ); struct MintParams { address token0; address token1; uint24 fee; int24 tickLower; int24 tickUpper; uint256 amount0Desired; uint256 amount1Desired; uint256 amount0Min; uint256 amount1Min; address recipient; uint256 deadline; } function mint(MintParams calldata params) external payable returns ( uint256 tokenId, uint128 liquidity, uint256 amount0, uint256 amount1 ); struct IncreaseLiquidityParams { uint256 tokenId; uint256 amount0Desired; uint256 amount1Desired; uint256 amount0Min; uint256 amount1Min; uint256 deadline; } function increaseLiquidity(IncreaseLiquidityParams calldata params) external payable returns ( uint128 liquidity, uint256 amount0, uint256 amount1 ); struct DecreaseLiquidityParams { uint256 tokenId; uint128 liquidity; uint256 amount0Min; uint256 amount1Min; uint256 deadline; } function decreaseLiquidity(DecreaseLiquidityParams calldata params) external payable returns (uint256 amount0, uint256 amount1); struct CollectParams { uint256 tokenId; address recipient; uint128 amount0Max; uint128 amount1Max; } function collect(CollectParams calldata params) external payable returns (uint256 amount0, uint256 amount1); function burn(uint256 tokenId) external payable; function tokenOfOwnerByIndex(address owner, uint256 index) external view returns(uint256); function balanceOf(address owner) external view returns(uint256); } interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } interface IERC20Permit { function permit( address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) external; function nonces(address owner) external view returns (uint256); function DOMAIN_SEPARATOR() external view returns (bytes32); } library Address { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); (bool success, bytes memory returndata) = target.call{value: value}(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { (bool success, bytes memory returndata) = target.staticcall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { (bool success, bytes memory returndata) = target.delegatecall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function verifyCallResultFromTarget( address target, bool success, bytes memory returndata, string memory errorMessage ) internal view returns (bytes memory) { if (success) { if (returndata.length == 0) { require(isContract(target), "Address: call to non-contract"); } return returndata; } else { _revert(returndata, errorMessage); } } function verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) internal pure returns (bytes memory) { if (success) { return returndata; } else { _revert(returndata, errorMessage); } } function _revert(bytes memory returndata, string memory errorMessage) private pure { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } library SafeERC20 { using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require( (value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 oldAllowance = token.allowance(address(this), spender); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, oldAllowance + value)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { unchecked { uint256 oldAllowance = token.allowance(address(this), spender); require(oldAllowance >= value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, oldAllowance - value)); } } function forceApprove(IERC20 token, address spender, uint256 value) internal { bytes memory approvalCall = abi.encodeWithSelector(token.approve.selector, spender, value); if (!_callOptionalReturnBool(token, approvalCall)) { _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, 0)); _callOptionalReturn(token, approvalCall); } } function safePermit( IERC20Permit token, address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) internal { uint256 nonceBefore = token.nonces(owner); token.permit(owner, spender, value, deadline, v, r, s); uint256 nonceAfter = token.nonces(owner); require(nonceAfter == nonceBefore + 1, "SafeERC20: permit did not succeed"); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); require(returndata.length == 0 || abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } function _callOptionalReturnBool(IERC20 token, bytes memory data) private returns (bool) { (bool success, bytes memory returndata) = address(token).call(data); return success && (returndata.length == 0 || abi.decode(returndata, (bool))) && Address.isContract(address(token)); } }






contract StakingProxyUniV3 is IProxyVault{
    using SafeERC20 for IERC20;
    address public constant fxs = address(0x3432B6A60D23Ca0dFCa7761B7ab56459D9C964D0);
    address public constant vefxsProxy = address(0x59CFCD384746ec3035299D90782Be065e466800B);
    address public constant positionManager = address(0xC36442b4a4522E871399CD717aBDD847Ab11FE88);
    address public immutable feeRegistry;  
    address public owner;  
    address public stakingAddress;  
    address public rewards;  
    uint256 public constant FEE_DENOMINATOR = 10000;
    constructor(address _feeRegistry) {
        feeRegistry = _feeRegistry;
    }
    function vaultType() external pure returns(VaultType){
        return VaultType.UniV3;
    }
    function vaultVersion() external pure returns(uint256){
        return 1;
    }
    function initialize(address _owner, address _stakingAddress, address _stakingToken, address _rewardsAddress) external{
        require(owner == address(0),"already init");
        owner = _owner;
        stakingAddress = _stakingAddress;
        rewards = _rewardsAddress;
        IFraxFarmUniV3(_stakingAddress).stakerSetVeFXSProxy(vefxsProxy);
        INonfungiblePositionManager(positionManager).setApprovalForAll(_stakingAddress, true);
    }
    modifier onlyOwner() {
        require(owner == msg.sender, "!auth");
        _;
    }
    function onERC721Received(
        address,
        address,
        uint256,
        bytes memory
    ) external pure returns (bytes4) {
        return this.onERC721Received.selector;
    }
    function stakeLocked(uint256 _token_id, uint256 _secs) external onlyOwner{
        uint256 userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this));
        if(_token_id > 0){
            INonfungiblePositionManager(positionManager).safeTransferFrom(msg.sender, address(this), _token_id);
            IFraxFarmUniV3(stakingAddress).stakeLocked(_token_id, _secs);
        }
        if(IRewards(rewards).active()){
            userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this)) - userLiq;
            IRewards(rewards).deposit(owner,userLiq);
        }
    }
    function lockAdditional(uint256 _token_id, uint256 _token0_amt, uint256 _token1_amt) external onlyOwner{
        uint256 userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this));
        if(_token_id > 0 && _token0_amt > 0 && _token1_amt > 0){
            address token0 = IFraxFarmUniV3(stakingAddress).uni_token0();
            address token1 = IFraxFarmUniV3(stakingAddress).uni_token1();
            IERC20(token0).safeTransferFrom(msg.sender, stakingAddress, _token0_amt);
            IERC20(token1).safeTransferFrom(msg.sender, stakingAddress, _token1_amt);
            IFraxFarmUniV3(stakingAddress).lockAdditional(_token_id, _token0_amt, _token1_amt, 0, 0, true);
        }
        if(IRewards(rewards).active()){
            userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this)) - userLiq;
            IRewards(rewards).deposit(owner,userLiq);
        }
    }
    function withdrawLocked(uint256 _token_id) external onlyOwner{
        uint256 userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this));
        IFraxFarmUniV3(stakingAddress).withdrawLocked(_token_id, msg.sender);
        if(IRewards(rewards).active()){
            userLiq -= IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this));
            IRewards(rewards).withdraw(owner,userLiq);
        }
    }
    function earned() external view returns (address[] memory token_addresses, uint256[] memory total_earned) {
        address[] memory rewardTokens = IFraxFarmUniV3(stakingAddress).getAllRewardTokens();
        uint256[] memory stakedearned = IFraxFarmUniV3(stakingAddress).earned(address(this));
        token_addresses = new address[](rewardTokens.length + IRewards(rewards).rewardTokenLength());
        total_earned = new uint256[](rewardTokens.length + IRewards(rewards).rewardTokenLength());
        for(uint256 i = 0; i < rewardTokens.length; i++){
            token_addresses[i] = rewardTokens[i];
            total_earned[i] = stakedearned[i] + IERC20(rewardTokens[i]).balanceOf(address(this));
        }
        IRewards.EarnedData[] memory extraRewards = IRewards(rewards).claimableRewards(address(this));
        for(uint256 i = 0; i < extraRewards.length; i++){
            token_addresses[i+rewardTokens.length] = extraRewards[i].token;
            total_earned[i+rewardTokens.length] = extraRewards[i].amount;
        }
    }
    function getReward() external onlyOwner{
        getReward(true);
    }
    function getReward(bool _claim) public onlyOwner{
        if(_claim){
            IFraxFarmUniV3(stakingAddress).getReward(address(this), false);
            IFraxFarmUniV3(stakingAddress).getReward(owner, true);
        }
        _processFxs();
        address[] memory rewardTokens = IFraxFarmUniV3(stakingAddress).getAllRewardTokens();
        _transferTokens(rewardTokens);
        _processExtraRewards();
    }
    function getReward(bool _claim, address[] calldata _rewardTokenList) external onlyOwner{
        if(_claim){
            IFraxFarmUniV3(stakingAddress).getReward(address(this), false);
            IFraxFarmUniV3(stakingAddress).getReward(owner, true);
        }
        _processFxs();
        _transferTokens(_rewardTokenList);
        _processExtraRewards();
    }
    function _processExtraRewards() internal{
        if(IRewards(rewards).active()){
            uint256 bal = IRewards(rewards).balanceOf(address(this));
            if(bal == 0){
                uint256 userLiq = IFraxFarmUniV3(stakingAddress).lockedLiquidityOf(address(this));
                IRewards(rewards).deposit(owner,userLiq);
            }
            IRewards(rewards).getReward(owner);
        }
    }
    function _processFxs() internal{
        uint256 totalFees = IFeeRegistry(feeRegistry).totalFees();
        uint256 fxsBalance = IERC20(fxs).balanceOf(address(this));
        uint256 sendAmount = fxsBalance * totalFees / FEE_DENOMINATOR;
        if(sendAmount > 0){
            IERC20(fxs).transfer(IFeeRegistry(feeRegistry).feeDeposit(), sendAmount);
        }
        sendAmount = IERC20(fxs).balanceOf(address(this));
        if(sendAmount > 0){
            IERC20(fxs).transfer(msg.sender, sendAmount);
        }
    }
    function _transferTokens(address[] memory _tokens) internal{
        for(uint256 i = 0; i < _tokens.length; i++){
            if(_tokens[i] != fxs){
                uint256 bal = IERC20(_tokens[i]).balanceOf(address(this));
                if(bal > 0){
                    IERC20(_tokens[i]).transfer(msg.sender, bal);
                }
            }
        }
    }
    function recoverERC721(address _tokenAddress, uint256 _token_id) external onlyOwner {
        INonfungiblePositionManager(_tokenAddress).safeTransferFrom(address(this), owner, _token_id);
    }
}