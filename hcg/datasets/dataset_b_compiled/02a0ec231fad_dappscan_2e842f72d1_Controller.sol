pragma solidity =0.6.10;
pragma experimental ABIEncoderV2;
contract Initializable { bool private initialized; bool private initializing; modifier initializer() { require(initializing || isConstructor() || !initialized, "Contract instance has already been initialized"); bool isTopLevelCall = !initializing; if (isTopLevelCall) { initializing = true; initialized = true; } _; if (isTopLevelCall) { initializing = false; } } function isConstructor() private view returns (bool) { address self = address(this); uint256 cs; assembly { cs := extcodesize(self) } return cs == 0; } uint256[50] private ______gap; } contract ContextUpgradeSafe is Initializable { function __Context_init() internal initializer { __Context_init_unchained(); } function __Context_init_unchained() internal initializer {} function _msgSender() internal virtual view returns (address payable) { return msg.sender; } function _msgData() internal virtual view returns (bytes memory) { this; return msg.data; } uint256[50] private __gap; } contract OwnableUpgradeSafe is Initializable, ContextUpgradeSafe { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function __Ownable_init(address _sender) internal initializer { __Context_init_unchained(); __Ownable_init_unchained(_sender); } function __Ownable_init_unchained(address _sender) internal initializer { _owner = _sender; emit OwnershipTransferred(address(0), _sender); } function owner() public view returns (address) { return _owner; } modifier onlyOwner() { require(_owner == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } uint256[49] private __gap; } contract ReentrancyGuardUpgradeSafe is Initializable { bool private _notEntered; function __ReentrancyGuard_init() internal initializer { __ReentrancyGuard_init_unchained(); } function __ReentrancyGuard_init_unchained() internal initializer { _notEntered = true; } modifier nonReentrant() { require(_notEntered, "ReentrancyGuard: reentrant call"); _notEntered = false; _; _notEntered = true; } uint256[49] private __gap; } library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } }   library MarginVault { using SafeMath for uint256; struct Vault { address[] shortOtokens; address[] longOtokens; address[] collateralAssets; uint256[] shortAmounts; uint256[] longAmounts; uint256[] collateralAmounts; } function addShort( Vault storage _vault, address _shortOtoken, uint256 _amount, uint256 _index ) external { require(_amount > 0, "MarginVault: invalid short otoken amount"); if ((_index >= _vault.shortOtokens.length) && ((_index >= _vault.shortAmounts.length))) { _vault.shortOtokens.push(_shortOtoken); _vault.shortAmounts.push(_amount); } else { require( (_vault.shortOtokens[_index] == _shortOtoken) || (_vault.shortOtokens[_index] == address(0)), "MarginVault: invalid short otoken position" ); _vault.shortAmounts[_index] = _vault.shortAmounts[_index].add(_amount); _vault.shortOtokens[_index] = _shortOtoken; } } function removeShort( Vault storage _vault, address _shortOtoken, uint256 _amount, uint256 _index ) external { require( (_index < _vault.shortOtokens.length) && (_vault.shortOtokens[_index] == _shortOtoken), "MarginVault: short otoken address mismatch" ); _vault.shortAmounts[_index] = _vault.shortAmounts[_index].sub(_amount); if (_vault.shortAmounts[_index] == 0) { delete _vault.shortOtokens[_index]; } } function addLong( Vault storage _vault, address _longOtoken, uint256 _amount, uint256 _index ) external { require(_amount > 0, "MarginVault: invalid long otoken amount"); if ((_index >= _vault.longOtokens.length) && ((_index >= _vault.longAmounts.length))) { _vault.longOtokens.push(_longOtoken); _vault.longAmounts.push(_amount); } else { require( (_vault.longOtokens[_index] == _longOtoken) || (_vault.longOtokens[_index] == address(0)), "MarginVault: invalid long otoken position" ); _vault.longAmounts[_index] = _vault.longAmounts[_index].add(_amount); _vault.longOtokens[_index] = _longOtoken; } } function removeLong( Vault storage _vault, address _longOtoken, uint256 _amount, uint256 _index ) external { require( (_index < _vault.longOtokens.length) && (_vault.longOtokens[_index] == _longOtoken), "MarginVault: long otoken address mismatch" ); _vault.longAmounts[_index] = _vault.longAmounts[_index].sub(_amount); if (_vault.longAmounts[_index] == 0) { delete _vault.longOtokens[_index]; } } function addCollateral( Vault storage _vault, address _collateralAsset, uint256 _amount, uint256 _index ) external { require(_amount > 0, "MarginVault: invalid collateral amount"); if ((_index >= _vault.collateralAssets.length) && ((_index >= _vault.collateralAmounts.length))) { _vault.collateralAssets.push(_collateralAsset); _vault.collateralAmounts.push(_amount); } else { require( (_vault.collateralAssets[_index] == _collateralAsset) || (_vault.collateralAssets[_index] == address(0)), "MarginVault: invalid collateral token position" ); _vault.collateralAmounts[_index] = _vault.collateralAmounts[_index].add(_amount); _vault.collateralAssets[_index] = _collateralAsset; } } function removeCollateral( Vault storage _vault, address _collateralAsset, uint256 _amount, uint256 _index ) external { require( (_index < _vault.collateralAssets.length) && (_vault.collateralAssets[_index] == _collateralAsset), "MarginVault: collateral token address mismatch" ); _vault.collateralAmounts[_index] = _vault.collateralAmounts[_index].sub(_amount); if (_vault.collateralAmounts[_index] == 0) { delete _vault.collateralAssets[_index]; } } } library Actions { enum ActionType { OpenVault, MintShortOption, BurnShortOption, DepositLongOption, WithdrawLongOption, DepositCollateral, WithdrawCollateral, SettleVault, Redeem, Call } struct ActionArgs { ActionType actionType; address owner; address secondAddress; address asset; uint256 vaultId; uint256 amount; uint256 index; bytes data; } struct MintArgs { address owner; uint256 vaultId; address to; address otoken; uint256 index; uint256 amount; } struct BurnArgs { address owner; uint256 vaultId; address from; address otoken; uint256 index; uint256 amount; } struct OpenVaultArgs { address owner; uint256 vaultId; } struct DepositArgs { address owner; uint256 vaultId; address from; address asset; uint256 index; uint256 amount; } struct RedeemArgs { address receiver; address otoken; uint256 amount; } struct WithdrawArgs { address owner; uint256 vaultId; address to; address asset; uint256 index; uint256 amount; } struct SettleVaultArgs { address owner; uint256 vaultId; address to; } struct CallArgs { address owner; address callee; uint256 vaultId; uint256 msgValue; bytes data; } function _parseOpenVaultArgs(ActionArgs memory _args) internal pure returns (OpenVaultArgs memory) { require(_args.actionType == ActionType.OpenVault, "Actions: can only parse arguments for open vault actions"); require(_args.owner != address(0), "Actions: cannot open vault for an invalid account"); return OpenVaultArgs({owner: _args.owner, vaultId: _args.vaultId}); } function _parseMintArgs(ActionArgs memory _args) internal pure returns (MintArgs memory) { require(_args.actionType == ActionType.MintShortOption, "Actions: can only parse arguments for mint actions"); require(_args.owner != address(0), "Actions: cannot mint from an invalid account"); return MintArgs({ owner: _args.owner, vaultId: _args.vaultId, to: _args.secondAddress, otoken: _args.asset, index: _args.index, amount: _args.amount }); } function _parseBurnArgs(ActionArgs memory _args) internal pure returns (BurnArgs memory) { require(_args.actionType == ActionType.BurnShortOption, "Actions: can only parse arguments for burn actions"); require(_args.owner != address(0), "Actions: cannot burn from an invalid account"); return BurnArgs({ owner: _args.owner, vaultId: _args.vaultId, from: _args.secondAddress, otoken: _args.asset, index: _args.index, amount: _args.amount }); } function _parseDepositArgs(ActionArgs memory _args) internal pure returns (DepositArgs memory) { require( (_args.actionType == ActionType.DepositLongOption) || (_args.actionType == ActionType.DepositCollateral), "Actions: can only parse arguments for deposit actions" ); require(_args.owner != address(0), "Actions: cannot deposit to an invalid account"); return DepositArgs({ owner: _args.owner, vaultId: _args.vaultId, from: _args.secondAddress, asset: _args.asset, index: _args.index, amount: _args.amount }); } function _parseWithdrawArgs(ActionArgs memory _args) internal pure returns (WithdrawArgs memory) { require( (_args.actionType == ActionType.WithdrawLongOption) || (_args.actionType == ActionType.WithdrawCollateral), "Actions: can only parse arguments for withdraw actions" ); require(_args.owner != address(0), "Actions: cannot withdraw from an invalid account"); require(_args.secondAddress != address(0), "Actions: cannot withdraw to an invalid account"); return WithdrawArgs({ owner: _args.owner, vaultId: _args.vaultId, to: _args.secondAddress, asset: _args.asset, index: _args.index, amount: _args.amount }); } function _parseRedeemArgs(ActionArgs memory _args) internal pure returns (RedeemArgs memory) { require(_args.actionType == ActionType.Redeem, "Actions: can only parse arguments for redeem actions"); require(_args.secondAddress != address(0), "Actions: cannot redeem to an invalid account"); return RedeemArgs({receiver: _args.secondAddress, otoken: _args.asset, amount: _args.amount}); } function _parseSettleVaultArgs(ActionArgs memory _args) internal pure returns (SettleVaultArgs memory) { require( _args.actionType == ActionType.SettleVault, "Actions: can only parse arguments for settle vault actions" ); require(_args.owner != address(0), "Actions: cannot settle vault for an invalid account"); require(_args.secondAddress != address(0), "Actions: cannot withdraw payout to an invalid account"); return SettleVaultArgs({owner: _args.owner, vaultId: _args.vaultId, to: _args.secondAddress}); } function _parseCallArgs(ActionArgs memory _args) internal pure returns (CallArgs memory) { require(_args.actionType == ActionType.Call, "Actions: can only parse arguments for call actions"); require(_args.secondAddress != address(0), "Actions: target address cannot be address(0)"); return CallArgs({ owner: _args.owner, callee: _args.secondAddress, vaultId: _args.vaultId, msgValue: _args.amount, data: _args.data }); } } interface AddressBookInterface { function getOtokenImpl() external view returns (address); function getOtokenFactory() external view returns (address); function getWhitelist() external view returns (address); function getController() external view returns (address); function getOracle() external view returns (address); function getMarginPool() external view returns (address); function getMarginCalculator() external view returns (address); function getLiquidationManager() external view returns (address); function getAddress(bytes32 _id) external view returns (address); function setOtokenImpl(address _otokenImpl) external; function setOtokenFactory(address _factory) external; function setOracleImpl(address _otokenImpl) external; function setWhitelist(address _whitelist) external; function setController(address _controller) external; function setMarginPool(address _marginPool) external; function setMarginCalculator(address _calculator) external; function setLiquidationManager(address _liquidationManager) external; function setAddress(bytes32 _id, address _newImpl) external; } interface OtokenInterface { function underlyingAsset() external view returns (address); function strikeAsset() external view returns (address); function collateralAsset() external view returns (address); function strikePrice() external view returns (uint256); function expiryTimestamp() external view returns (uint256); function isPut() external view returns (bool); function init( address _addressBook, address _underlyingAsset, address _strikeAsset, address _collateralAsset, uint256 _strikePrice, uint256 _expiry, bool _isPut ) external; function mintOtoken(address account, uint256 amount) external; function burnOtoken(address account, uint256 amount) external; }   interface MarginCalculatorInterface { function getExpiredPayoutRate(address _otoken) external view returns (uint256); function getExcessCollateral(MarginVault.Vault memory _vault) external view returns (uint256 netValue, bool isExcess); } interface OracleInterface { function isLockingPeriodOver(address _asset, uint256 _expiryTimestamp) external view returns (bool); function isDisputePeriodOver(address _asset, uint256 _expiryTimestamp) external view returns (bool); function getExpiryPrice(address _asset, uint256 _expiryTimestamp) external view returns (uint256, bool); function getPricer(address _asset) external view returns (address); function getPrice(address _asset) external view returns (uint256); function getPricerLockingPeriod(address _pricer) external view returns (uint256); function getPricerDisputePeriod(address _pricer) external view returns (uint256); function setAssetPricer(address _asset, address _pricer) external; function setLockingPeriod(address _pricer, uint256 _lockingPeriod) external; function setDisputePeriod(address _pricer, uint256 _disputePeriod) external; function setExpiryPrice( address _asset, uint256 _expiryTimestamp, uint256 _price ) external; function disputeExpiryPrice( address _asset, uint256 _expiryTimestamp, uint256 _price ) external; } interface WhitelistInterface { function isWhitelistedProduct( address _underlying, address _strike, address _collateral, bool _isPut ) external view returns (bool); function isWhitelistedCollateral(address _collateral) external view returns (bool); function isWhitelistedOtoken(address _otoken) external view returns (bool); function whitelistProduct( address _underlying, address _strike, address _collateral, bool _isPut ) external; function whitelistCollateral(address _collateral) external; function whitelistOtoken(address _otoken) external; function isWhitelistedCallee(address _callee) external view returns (bool); } interface MarginPoolInterface { function transferToPool( address _asset, address _user, uint256 _amount ) external; function transferToUser( address _asset, address _user, uint256 _amount ) external; function transferToPool( address[] calldata _asset, address[] calldata _user, uint256[] calldata _amount ) external; function transferToUser( address[] calldata _asset, address[] calldata _user, uint256[] calldata _amount ) external; } interface CalleeInterface { function callFunction( address payable _sender, address _vaultOwner, uint256 _vaultId, bytes memory _data ) external payable; }












contract Controller is Initializable, OwnableUpgradeSafe, ReentrancyGuardUpgradeSafe {
    using MarginVault for MarginVault.Vault;
    using SafeMath for uint256;
    AddressBookInterface public addressbook;
    WhitelistInterface public whitelist;
    OracleInterface public oracle;
    MarginCalculatorInterface public calculator;
    MarginPoolInterface public pool;
    uint256 internal constant BASE = 8;
    address public partialPauser;
    address public fullPauser;
    bool public systemPartiallyPaused;
    bool public systemFullyPaused;
    bool public callRestricted;
    mapping(address => uint256) internal accountVaultCounter;
    mapping(address => mapping(uint256 => MarginVault.Vault)) internal vaults;
    mapping(address => mapping(address => bool)) internal operators;
    event AccountOperatorUpdated(address indexed accountOwner, address indexed operator, bool isSet);
    event VaultOpened(address indexed accountOwner, uint256 vaultId);
    event LongOtokenDeposited(
        address indexed otoken,
        address indexed accountOwner,
        address indexed from,
        uint256 vaultId,
        uint256 amount
    );
    event LongOtokenWithdrawed(
        address indexed otoken,
        address indexed AccountOwner,
        address indexed to,
        uint256 vaultId,
        uint256 amount
    );
    event CollateralAssetDeposited(
        address indexed asset,
        address indexed accountOwner,
        address indexed from,
        uint256 vaultId,
        uint256 amount
    );
    event CollateralAssetWithdrawed(
        address indexed asset,
        address indexed AccountOwner,
        address indexed to,
        uint256 vaultId,
        uint256 amount
    );
    event ShortOtokenMinted(
        address indexed otoken,
        address indexed AccountOwner,
        address indexed to,
        uint256 vaultId,
        uint256 amount
    );
    event ShortOtokenBurned(
        address indexed otoken,
        address indexed AccountOwner,
        address indexed from,
        uint256 vaultId,
        uint256 amount
    );
    event Redeem(
        address indexed otoken,
        address indexed redeemer,
        address indexed receiver,
        address collateralAsset,
        uint256 otokenBurned,
        uint256 payout
    );
    event VaultSettled(address indexed AccountOwner, address indexed to, uint256 vaultId, uint256 payout);
    event CallExecuted(
        address indexed from,
        address indexed to,
        address indexed vaultOwner,
        uint256 vaultId,
        bytes data
    );
    event FullPauserUpdated(address indexed oldFullPauser, address indexed newFullPauser);
    event PartialPauserUpdated(address indexed oldPartialPauser, address indexed newPartialPauser);
    event SystemPartiallyPaused(bool isActive);
    event SystemFullyPaused(bool isActive);
    event CallRestricted(bool isRestricted);
    modifier notPartiallyPaused {
        _isNotPartiallyPaused();
        _;
    }
    modifier notFullyPaused {
        _isNotFullyPaused();
        _;
    }
    modifier onlyFullPauser {
        require(msg.sender == fullPauser, "Controller: sender is not fullPauser");
        _;
    }
    modifier onlyPartialPauser {
        require(msg.sender == partialPauser, "Controller: sender is not partialPauser");
        _;
    }
    modifier onlyAuthorized(address _sender, address _accountOwner) {
        _isAuthorized(_sender, _accountOwner);
        _;
    }
    modifier onlyWhitelistedCallee(address _callee) {
        if (callRestricted) {
            require(_isCalleeWhitelisted(_callee), "Controller: callee is not a whitelisted address");
        }
        _;
    }
    function _isNotPartiallyPaused() internal view {
        require(!systemPartiallyPaused, "Controller: system is partially paused");
    }
    function _isNotFullyPaused() internal view {
        require(!systemFullyPaused, "Controller: system is fully paused");
    }
    function _isAuthorized(address _sender, address _accountOwner) internal view {
        require(
            (_sender == _accountOwner) || (operators[_accountOwner][_sender]),
            "Controller: msg.sender is not authorized to run action"
        );
    }
    function initialize(address _addressBook, address _owner) external initializer {
        require(_addressBook != address(0), "Controller: invalid addressbook address");
        require(_owner != address(0), "Controller: invalid owner address");
        __Context_init_unchained();
        __Ownable_init_unchained(_owner);
        __ReentrancyGuard_init_unchained();
        addressbook = AddressBookInterface(_addressBook);
        _refreshConfigInternal();
    }
    function setSystemPartiallyPaused(bool _partiallyPaused) external onlyPartialPauser {
        systemPartiallyPaused = _partiallyPaused;
        emit SystemPartiallyPaused(systemPartiallyPaused);
    }
    function setSystemFullyPaused(bool _fullyPaused) external onlyFullPauser {
        systemFullyPaused = _fullyPaused;
        emit SystemFullyPaused(systemFullyPaused);
    }
    function setFullPauser(address _fullPauser) external onlyOwner {
        require(_fullPauser != address(0), "Controller: fullPauser cannot be set to address zero");
        emit FullPauserUpdated(fullPauser, _fullPauser);
        fullPauser = _fullPauser;
    }
    function setPartialPauser(address _partialPauser) external onlyOwner {
        require(_partialPauser != address(0), "Controller: partialPauser cannot be set to address zero");
        emit PartialPauserUpdated(partialPauser, _partialPauser);
        partialPauser = _partialPauser;
    }
    function setCallRestriction(bool _isRestricted) external onlyOwner {
        callRestricted = _isRestricted;
        emit CallRestricted(callRestricted);
    }
    function setOperator(address _operator, bool _isOperator) external {
        operators[msg.sender][_operator] = _isOperator;
        emit AccountOperatorUpdated(msg.sender, _operator, _isOperator);
    }
    function refreshConfiguration() external onlyOwner {
        _refreshConfigInternal();
    }
    function operate(Actions.ActionArgs[] memory _actions) external payable nonReentrant notFullyPaused {
        (bool vaultUpdated, address vaultOwner, uint256 vaultId) = _runActions(_actions);
        if (vaultUpdated) _verifyFinalState(vaultOwner, vaultId);
    }
    function isOperator(address _owner, address _operator) external view returns (bool) {
        return operators[_owner][_operator];
    }
    function getConfiguration()
        external
        view
        returns (
            address,
            address,
            address,
            address
        )
    {
        return (address(whitelist), address(oracle), address(calculator), address(pool));
    }
    function getProceed(address _owner, uint256 _vaultId) external view returns (uint256) {
        MarginVault.Vault memory vault = getVault(_owner, _vaultId);
        (uint256 netValue, ) = calculator.getExcessCollateral(vault);
        return netValue;
    }
    function getPayout(address _otoken, uint256 _amount) public view returns (uint256) {
        uint256 rate = calculator.getExpiredPayoutRate(_otoken);
        return rate.mul(_amount).div(10**BASE);
    }
    function isSettlementAllowed(address _otoken) public view returns (bool) {
        OtokenInterface otoken = OtokenInterface(_otoken);
        address underlying = otoken.underlyingAsset();
        address strike = otoken.strikeAsset();
        address collateral = otoken.collateralAsset();
        uint256 expiry = otoken.expiryTimestamp();
        bool isUnderlyingFinalized = oracle.isDisputePeriodOver(underlying, expiry);
        bool isStrikeFinalized = oracle.isDisputePeriodOver(strike, expiry);
        bool isCollateralFinalized = oracle.isDisputePeriodOver(collateral, expiry);
        return isUnderlyingFinalized && isStrikeFinalized && isCollateralFinalized;
    }
    function getAccountVaultCounter(address _accountOwner) external view returns (uint256) {
        return accountVaultCounter[_accountOwner];
    }
    function hasExpired(address _otoken) external view returns (bool) {
        uint256 otokenExpiryTimestamp = OtokenInterface(_otoken).expiryTimestamp();
        return now > otokenExpiryTimestamp;
    }
    function getVault(address _owner, uint256 _vaultId) public view returns (MarginVault.Vault memory) {
        return vaults[_owner][_vaultId];
    }
    function _runActions(Actions.ActionArgs[] memory _actions)
        internal
        returns (
            bool,
            address,
            uint256
        )
    {
        address vaultOwner;
        uint256 vaultId;
        uint256 ethLeft = msg.value;
        bool vaultUpdated;
        for (uint256 i = 0; i < _actions.length; i++) {
            Actions.ActionArgs memory action = _actions[i];
            Actions.ActionType actionType = action.actionType;
            if (
                (actionType != Actions.ActionType.SettleVault) &&
                (actionType != Actions.ActionType.Redeem) &&
                (actionType != Actions.ActionType.Call)
            ) {
                if (vaultUpdated) {
                    require(vaultOwner == action.owner, "Controller: can not run actions for different owners");
                    require(vaultId == action.vaultId, "Controller: can not run actions on different vaults");
                }
                vaultUpdated = true;
                vaultId = action.vaultId;
                vaultOwner = action.owner;
            }
            if (actionType == Actions.ActionType.OpenVault) {
                _openVault(Actions._parseOpenVaultArgs(action));
            } else if (actionType == Actions.ActionType.DepositLongOption) {
                _depositLong(Actions._parseDepositArgs(action));
            } else if (actionType == Actions.ActionType.WithdrawLongOption) {
                _withdrawLong(Actions._parseWithdrawArgs(action));
            } else if (actionType == Actions.ActionType.DepositCollateral) {
                _depositCollateral(Actions._parseDepositArgs(action));
            } else if (actionType == Actions.ActionType.WithdrawCollateral) {
                _withdrawCollateral(Actions._parseWithdrawArgs(action));
            } else if (actionType == Actions.ActionType.MintShortOption) {
                _mintOtoken(Actions._parseMintArgs(action));
            } else if (actionType == Actions.ActionType.BurnShortOption) {
                _burnOtoken(Actions._parseBurnArgs(action));
            } else if (actionType == Actions.ActionType.Redeem) {
                _redeem(Actions._parseRedeemArgs(action));
            } else if (actionType == Actions.ActionType.SettleVault) {
                _settleVault(Actions._parseSettleVaultArgs(action));
            } else {
                ethLeft = _call(Actions._parseCallArgs(action), ethLeft);
            }
        }
        return (vaultUpdated, vaultOwner, vaultId);
    }
    function _verifyFinalState(address _owner, uint256 _vaultId) internal view {
        MarginVault.Vault memory _vault = getVault(_owner, _vaultId);
        (, bool isValidVault) = calculator.getExcessCollateral(_vault);
        require(isValidVault, "Controller: invalid final vault state");
    }
    function _openVault(Actions.OpenVaultArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        accountVaultCounter[_args.owner] = accountVaultCounter[_args.owner].add(1);
        require(
            _args.vaultId == accountVaultCounter[_args.owner],
            "Controller: can not run actions on inexistent vault"
        );
        emit VaultOpened(_args.owner, accountVaultCounter[_args.owner]);
    }
    function _depositLong(Actions.DepositArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        require(
            (_args.from == msg.sender) || (_args.from == _args.owner),
            "Controller: cannot deposit long otoken from this address"
        );
        require(
            whitelist.isWhitelistedOtoken(_args.asset),
            "Controller: otoken is not whitelisted to be used as collateral"
        );
        OtokenInterface otoken = OtokenInterface(_args.asset);
        require(now < otoken.expiryTimestamp(), "Controller: otoken used as collateral is already expired");
        vaults[_args.owner][_args.vaultId].addLong(_args.asset, _args.amount, _args.index);
        pool.transferToPool(_args.asset, _args.from, _args.amount);
        emit LongOtokenDeposited(_args.asset, _args.owner, _args.from, _args.vaultId, _args.amount);
    }
    function _withdrawLong(Actions.WithdrawArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        OtokenInterface otoken = OtokenInterface(_args.asset);
        require(now < otoken.expiryTimestamp(), "Controller: can not withdraw an expired otoken");
        vaults[_args.owner][_args.vaultId].removeLong(_args.asset, _args.amount, _args.index);
        pool.transferToUser(_args.asset, _args.to, _args.amount);
        emit LongOtokenWithdrawed(_args.asset, _args.owner, _args.to, _args.vaultId, _args.amount);
    }
    function _depositCollateral(Actions.DepositArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        require(
            (_args.from == msg.sender) || (_args.from == _args.owner),
            "Controller: cannot deposit collateral from this address"
        );
        require(
            whitelist.isWhitelistedCollateral(_args.asset),
            "Controller: asset is not whitelisted to be used as collateral"
        );
        vaults[_args.owner][_args.vaultId].addCollateral(_args.asset, _args.amount, _args.index);
        pool.transferToPool(_args.asset, _args.from, _args.amount);
        emit CollateralAssetDeposited(_args.asset, _args.owner, _args.from, _args.vaultId, _args.amount);
    }
    function _withdrawCollateral(Actions.WithdrawArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        MarginVault.Vault memory vault = getVault(_args.owner, _args.vaultId);
        if (_isNotEmpty(vault.shortOtokens)) {
            OtokenInterface otoken = OtokenInterface(vault.shortOtokens[0]);
            require(
                now < otoken.expiryTimestamp(),
                "Controller: can not withdraw collateral from a vault with an expired short otoken"
            );
        }
        vaults[_args.owner][_args.vaultId].removeCollateral(_args.asset, _args.amount, _args.index);
        pool.transferToUser(_args.asset, _args.to, _args.amount);
        emit CollateralAssetWithdrawed(_args.asset, _args.owner, _args.to, _args.vaultId, _args.amount);
    }
    function _mintOtoken(Actions.MintArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        require(whitelist.isWhitelistedOtoken(_args.otoken), "Controller: otoken is not whitelisted to be minted");
        OtokenInterface otoken = OtokenInterface(_args.otoken);
        require(now < otoken.expiryTimestamp(), "Controller: can not mint expired otoken");
        vaults[_args.owner][_args.vaultId].addShort(_args.otoken, _args.amount, _args.index);
        otoken.mintOtoken(_args.to, _args.amount);
        emit ShortOtokenMinted(_args.otoken, _args.owner, _args.to, _args.vaultId, _args.amount);
    }
    function _burnOtoken(Actions.BurnArgs memory _args)
        internal
        notPartiallyPaused
        onlyAuthorized(msg.sender, _args.owner)
    {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        require((_args.from == msg.sender) || (_args.from == _args.owner), "Controller: cannot burn from this address");
        OtokenInterface otoken = OtokenInterface(_args.otoken);
        require(now < otoken.expiryTimestamp(), "Controller: can not burn expired otoken");
        vaults[_args.owner][_args.vaultId].removeShort(_args.otoken, _args.amount, _args.index);
        otoken.burnOtoken(_args.from, _args.amount);
        emit ShortOtokenBurned(_args.otoken, _args.owner, _args.from, _args.vaultId, _args.amount);
    }
    function _redeem(Actions.RedeemArgs memory _args) internal {
        OtokenInterface otoken = OtokenInterface(_args.otoken);
        require(now > otoken.expiryTimestamp(), "Controller: can not redeem un-expired otoken");
        require(isSettlementAllowed(_args.otoken), "Controller: asset prices not finalized yet");
        uint256 payout = getPayout(_args.otoken, _args.amount);
        otoken.burnOtoken(msg.sender, _args.amount);
        pool.transferToUser(otoken.collateralAsset(), _args.receiver, payout);
        emit Redeem(_args.otoken, msg.sender, _args.receiver, otoken.collateralAsset(), _args.amount, payout);
    }
    function _settleVault(Actions.SettleVaultArgs memory _args) internal onlyAuthorized(msg.sender, _args.owner) {
        require(_checkVaultId(_args.owner, _args.vaultId), "Controller: invalid vault id");
        MarginVault.Vault memory vault = getVault(_args.owner, _args.vaultId);
        require(_isNotEmpty(vault.shortOtokens) || _isNotEmpty(vault.longOtokens), "Can't settle vault with no otoken");
        OtokenInterface otoken = _isNotEmpty(vault.shortOtokens)
            ? OtokenInterface(vault.shortOtokens[0])
            : OtokenInterface(vault.longOtokens[0]);
        require(now > otoken.expiryTimestamp(), "Controller: can not settle vault with un-expired otoken");
        require(isSettlementAllowed(address(otoken)), "Controller: asset prices not finalized yet");
        (uint256 payout, ) = calculator.getExcessCollateral(vault);
        if (_isNotEmpty(vault.longOtokens)) {
            OtokenInterface longOtoken = OtokenInterface(vault.longOtokens[0]);
            longOtoken.burnOtoken(address(pool), vault.longAmounts[0]);
        }
        delete vaults[_args.owner][_args.vaultId];
        pool.transferToUser(otoken.collateralAsset(), _args.to, payout);
        emit VaultSettled(_args.owner, _args.to, _args.vaultId, payout);
    }
    function _call(Actions.CallArgs memory _args, uint256 _ethLeft)
        internal
        notPartiallyPaused
        onlyWhitelistedCallee(_args.callee)
        returns (uint256)
    {
        _ethLeft = _ethLeft.sub(_args.msgValue, "Controller: msg.value and CallArgs.value mismatch");
        CalleeInterface(_args.callee).callFunction{value: _args.msgValue}(
            msg.sender,
            _args.owner,
            _args.vaultId,
            _args.data
        );
        emit CallExecuted(msg.sender, _args.callee, _args.owner, _args.vaultId, _args.data);
        return _ethLeft;
    }
    function _checkVaultId(address _accountOwner, uint256 _vaultId) internal view returns (bool) {
        return ((_vaultId > 0) && (_vaultId <= accountVaultCounter[_accountOwner]));
    }
    function _isNotEmpty(address[] memory _array) internal pure returns (bool) {
        return (_array.length > 0) && (_array[0] != address(0));
    }
    function _isCalleeWhitelisted(address _callee) internal view returns (bool) {
        return whitelist.isWhitelistedCallee(_callee);
    }
    function _refreshConfigInternal() internal {
        whitelist = WhitelistInterface(addressbook.getWhitelist());
        oracle = OracleInterface(addressbook.getOracle());
        calculator = MarginCalculatorInterface(addressbook.getMarginCalculator());
        pool = MarginPoolInterface(addressbook.getMarginPool());
    }
}