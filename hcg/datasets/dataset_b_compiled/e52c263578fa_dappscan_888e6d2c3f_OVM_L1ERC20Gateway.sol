pragma solidity 0.7.0;
pragma experimental ABIEncoderV2;
  interface iOVM_L1TokenGateway { event DepositInitiated( address indexed _from, address _to, uint256 _amount ); event WithdrawalFinalized( address indexed _to, uint256 _amount ); function deposit( uint _amount ) external; function depositTo( address _to, uint _amount ) external; function finalizeWithdrawal( address _to, uint _amount ) external; }   interface iOVM_L2DepositedToken { event WithdrawalInitiated( address indexed _from, address _to, uint256 _amount ); event DepositFinalized( address indexed _to, uint256 _amount ); function withdraw( uint _amount ) external; function withdrawTo( address _to, uint _amount ) external; function finalizeDeposit( address _to, uint _amount ) external; }   interface iAbs_BaseCrossDomainMessenger { event SentMessage(bytes message); event RelayedMessage(bytes32 msgHash); function xDomainMessageSender() external view returns (address); function sendMessage( address _target, bytes calldata _message, uint32 _gasLimit ) external; } contract OVM_CrossDomainEnabled { address public messenger; constructor( address _messenger ) { messenger = _messenger; } modifier onlyFromCrossDomainAccount( address _sourceDomainAccount ) { require( msg.sender == address(getCrossDomainMessenger()), "OVM_XCHAIN: messenger contract unauthenticated" ); require( getCrossDomainMessenger().xDomainMessageSender() == _sourceDomainAccount, "OVM_XCHAIN: wrong sender of cross-domain message" ); _; } function getCrossDomainMessenger() internal virtual returns( iAbs_BaseCrossDomainMessenger ) { return iAbs_BaseCrossDomainMessenger(messenger); } function sendCrossDomainMessage( address _crossDomainTarget, bytes memory _data, uint32 _gasLimit ) internal { getCrossDomainMessenger().sendMessage(_crossDomainTarget, _data, _gasLimit); } }   abstract contract Abs_L1TokenGateway is iOVM_L1TokenGateway, OVM_CrossDomainEnabled { address public l2DepositedToken; constructor( address _l2DepositedToken, address _l1messenger ) OVM_CrossDomainEnabled(_l1messenger) { l2DepositedToken = _l2DepositedToken; } uint32 public DEFAULT_FINALIZE_DEPOSIT_L2_GAS = 1200000; function _handleFinalizeWithdrawal( address, uint256 ) internal virtual { revert("Implement me in child contracts"); } function _handleInitiateDeposit( address, address, uint256 ) internal virtual { revert("Implement me in child contracts"); } function getFinalizeDepositL2Gas() public view returns( uint32 ) { return DEFAULT_FINALIZE_DEPOSIT_L2_GAS; } function deposit( uint _amount ) public override { _initiateDeposit(msg.sender, msg.sender, _amount); } function depositTo( address _to, uint _amount ) public override { _initiateDeposit(msg.sender, _to, _amount); } function _initiateDeposit( address _from, address _to, uint _amount ) internal { _handleInitiateDeposit( _from, _to, _amount ); bytes memory data = abi.encodeWithSelector( iOVM_L2DepositedToken.finalizeDeposit.selector, _to, _amount ); sendCrossDomainMessage( l2DepositedToken, data, getFinalizeDepositL2Gas() ); emit DepositInitiated(_from, _to, _amount); } function finalizeWithdrawal( address _to, uint _amount ) external override onlyFromCrossDomainAccount(l2DepositedToken) { _handleFinalizeWithdrawal( _to, _amount ); emit WithdrawalFinalized(_to, _amount); } } interface iOVM_ERC20 { function totalSupply() external view returns (uint256); function balanceOf(address _owner) external view returns (uint256 balance); function transfer(address _to, uint256 _value) external returns (bool success); function transferFrom(address _from, address _to, uint256 _value) external returns (bool success); function approve(address _spender, uint256 _value) external returns (bool success); function allowance(address _owner, address _spender) external view returns (uint256 remaining); event Transfer(address indexed _from, address indexed _to, uint256 _value); event Approval(address indexed _owner, address indexed _spender, uint256 _value); event Mint(address indexed _account, uint256 _amount); event Burn(address indexed _account, uint256 _amount); }


contract OVM_L1ERC20Gateway is Abs_L1TokenGateway {
    iOVM_ERC20 public l1ERC20;
    constructor(
        iOVM_ERC20 _l1ERC20,
        address _l2DepositedERC20,
        address _l1messenger 
    )
        Abs_L1TokenGateway(
            _l2DepositedERC20,
            _l1messenger
        )
    {
        l1ERC20 = _l1ERC20;
    }
    function _handleInitiateDeposit(
        address _from,
        address,  
        uint256 _amount
    )
        internal
        override
    {
        l1ERC20.transferFrom(
            _from,
            address(this),
            _amount
        );
    }
    function _handleFinalizeWithdrawal(
        address _to,
        uint _amount
    )
        internal
        override
    {
        l1ERC20.transfer(_to, _amount);
    }
}