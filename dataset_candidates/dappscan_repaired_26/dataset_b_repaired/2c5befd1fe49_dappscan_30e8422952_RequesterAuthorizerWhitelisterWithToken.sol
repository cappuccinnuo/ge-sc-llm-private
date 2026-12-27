pragma solidity 0.8.9;
interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } library Address { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); (bool success, bytes memory returndata) = target.call{value: value}(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { (bool success, bytes memory returndata) = target.staticcall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { (bool success, bytes memory returndata) = target.delegatecall(data); return verifyCallResultFromTarget(target, success, returndata, errorMessage); } function verifyCallResultFromTarget( address target, bool success, bytes memory returndata, string memory errorMessage ) internal view returns (bytes memory) { if (success) { if (returndata.length == 0) { require(isContract(target), "Address: call to non-contract"); } return returndata; } else { _revert(returndata, errorMessage); } } function verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) internal pure returns (bytes memory) { if (success) { return returndata; } else { _revert(returndata, errorMessage); } } function _revert(bytes memory returndata, string memory errorMessage) private pure { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Multicall is Context { function multicall(bytes[] calldata data) external virtual returns (bytes[] memory results) { bytes memory context = msg.sender == _msgSender() ? new bytes(0) : msg.data[msg.data.length - _contextSuffixLength():]; results = new bytes[](data.length); for (uint256 i = 0; i < data.length; i++) { results[i] = Address.functionDelegateCall(address(this), abi.encodePacked(data[i], context)); } return results; } } contract RoleDeriver { function _deriveRootRole(address manager) internal pure returns (bytes32 rootRole) { rootRole = keccak256(abi.encodePacked(manager)); } function _deriveRole(bytes32 adminRole, string memory description) internal pure returns (bytes32 role) { role = _deriveRole(adminRole, keccak256(abi.encodePacked(description))); } function _deriveRole(bytes32 adminRole, bytes32 descriptionHash) internal pure returns (bytes32 role) { role = keccak256(abi.encodePacked(adminRole, descriptionHash)); } } interface IAccessControl { event RoleAdminChanged(bytes32 indexed role, bytes32 indexed previousAdminRole, bytes32 indexed newAdminRole); event RoleGranted(bytes32 indexed role, address indexed account, address indexed sender); event RoleRevoked(bytes32 indexed role, address indexed account, address indexed sender); function hasRole(bytes32 role, address account) external view returns (bool); function getRoleAdmin(bytes32 role) external view returns (bytes32); function grantRole(bytes32 role, address account) external; function revokeRole(bytes32 role, address account) external; function renounceRole(bytes32 role, address account) external; } interface IAccessControlRegistry is IAccessControl { event InitializedManager(bytes32 indexed rootRole, address indexed manager); event InitializedRole( bytes32 indexed role, bytes32 indexed adminRole, string description, address sender ); function initializeManager(address manager) external; function initializeRoleAndGrantToSender( bytes32 adminRole, string calldata description ) external returns (bytes32 role); function deriveRootRole(address manager) external pure returns (bytes32 rootRole); function deriveRole(bytes32 adminRole, string calldata description) external pure returns (bytes32 role); } interface IAccessControlRegistryUser { function accessControlRegistry() external view returns (address); } contract AccessControlRegistryUser is IAccessControlRegistryUser { address public immutable override accessControlRegistry; constructor(address _accessControlRegistry) { require(_accessControlRegistry != address(0), "ACR address zero"); accessControlRegistry = _accessControlRegistry; } } interface IAccessControlRegistryAdminned is IAccessControlRegistryUser { function adminRoleDescription() external view returns (string memory); } contract AccessControlRegistryAdminned is RoleDeriver, AccessControlRegistryUser, IAccessControlRegistryAdminned { string public override adminRoleDescription; bytes32 internal immutable adminRoleDescriptionHash; constructor( address _accessControlRegistry, string memory _adminRoleDescription ) AccessControlRegistryUser(_accessControlRegistry) { require( bytes(_adminRoleDescription).length > 0, "Admin role description empty" ); adminRoleDescription = _adminRoleDescription; adminRoleDescriptionHash = keccak256( abi.encodePacked(_adminRoleDescription) ); } function _deriveAdminRole(address manager) internal view returns (bytes32 adminRole) { adminRole = _deriveRole( _deriveRootRole(manager), adminRoleDescriptionHash ); } } interface IAccessControlRegistryAdminnedWithManager is IAccessControlRegistryAdminned { function manager() external view returns (address); function adminRole() external view returns (bytes32); } contract AccessControlRegistryAdminnedWithManager is AccessControlRegistryAdminned, IAccessControlRegistryAdminnedWithManager { address public immutable override manager; bytes32 public immutable override adminRole; constructor( address _accessControlRegistry, string memory _adminRoleDescription, address _manager ) AccessControlRegistryAdminned( _accessControlRegistry, _adminRoleDescription ) { require(_manager != address(0), "Manager address zero"); manager = _manager; adminRole = _deriveAdminRole(_manager); } } interface IAirnodeEndpointPriceRegistry { event RegisterDefaultPrice(uint256 price, address sender); event RegisterDefaultChainPrice( uint256 chainId, uint256 price, address sender ); event RegisterAirnodePrice(address airnode, uint256 price, address sender); event RegisterAirnodeChainPrice( address airnode, uint256 chainId, uint256 price, address sender ); event RegisterAirnodeEndpointPrice( address airnode, bytes32 endpointId, uint256 price, address sender ); event RegisterAirnodeChainEndpointPrice( address airnode, uint256 chainId, bytes32 endpointId, uint256 price, address sender ); event SetEndpointAndChainPricePriority( address indexed airnode, bool status, address sender ); function registerDefaultPrice(uint256 price) external; function registerDefaultChainPrice(uint256 chainId, uint256 price) external; function registerAirnodePrice(address airnode, uint256 price) external; function registerAirnodeChainPrice( address airnode, uint256 chainId, uint256 price ) external; function registerAirnodeEndpointPrice( address airnode, bytes32 endpointId, uint256 price ) external; function registerAirnodeChainEndpointPrice( address airnode, uint256 chainId, bytes32 endpointId, uint256 price ) external; function setEndpointAndChainPricePriority(address airnode, bool status) external; function tryReadDefaultPrice() external view returns (bool success, uint256 price); function tryReadDefaultChainPrice(uint256 chainId) external view returns (bool success, uint256 price); function tryReadAirnodePrice(address airnode) external view returns (bool success, uint256 price); function tryReadAirnodeChainPrice(address airnode, uint256 chainId) external view returns (bool success, uint256 price); function tryReadAirnodeEndpointPrice(address airnode, bytes32 endpointId) external view returns (bool success, uint256 price); function tryReadAirnodeChainEndpointPrice( address airnode, uint256 chainId, bytes32 endpointId ) external view returns (bool success, uint256 price); function getPrice( address airnode, uint256 chainId, bytes32 endpointId ) external view returns (uint256 price); function prioritizeEndpointPriceOverChainPrice(address airnode) external view returns (bool); function DENOMINATION() external view returns (string memory); function DECIMALS() external view returns (uint256); function PRICING_INTERVAL() external view returns (uint256); } interface IAirnodeEndpointPriceRegistryUser { function airnodeEndpointPriceRegistry() external view returns (address); } contract AirnodeEndpointPriceRegistryUser is IAirnodeEndpointPriceRegistryUser { address public immutable override airnodeEndpointPriceRegistry; constructor(address _airnodeEndpointPriceRegistry) { require( _airnodeEndpointPriceRegistry != address(0), "Price registry address zero" ); airnodeEndpointPriceRegistry = _airnodeEndpointPriceRegistry; } } interface IRegistryRolesWithManager is IAccessControlRegistryAdminned { function REGISTRAR_ROLE_DESCRIPTION() external view returns (string memory); function registrarRole() external view returns (bytes32); } interface IAddressRegistry is IRegistryRolesWithManager { function tryReadRegisteredAddress(bytes32 id) external view returns (bool success, address address_); } interface IRequesterAuthorizerRegistry is IAddressRegistry { event RegisteredChainRequesterAuthorizer( uint256 chainId, address requesterAuthorizer, address sender ); function registerChainRequesterAuthorizer( uint256 chainId, address requesterAuthorizer ) external; function tryReadChainRequesterAuthorizer(uint256 chainId) external view returns (bool success, address requesterAuthorizer); } interface IRequesterAuthorizerRegistryUser { function requesterAuthorizerRegistry() external view returns (address); } contract RequesterAuthorizerRegistryUser is IRequesterAuthorizerRegistryUser { address public immutable override requesterAuthorizerRegistry; constructor(address _requesterAuthorizerRegistry) { require( _requesterAuthorizerRegistry != address(0), "Authorizer registry address zero" ); requesterAuthorizerRegistry = _requesterAuthorizerRegistry; } } interface IRequesterAuthorizerWhitelisterWithToken is IAccessControlRegistryAdminnedWithManager, IAirnodeEndpointPriceRegistryUser, IRequesterAuthorizerRegistryUser { enum AirnodeParticipationStatus { Inactive, Active, OptedOut } event SetTokenPrice(uint256 tokenPrice, address sender); event SetPriceCoefficient(uint256 priceCoefficient, address sender); event SetAirnodeParticipationStatus( address airnode, AirnodeParticipationStatus airnodeParticipationStatus, address sender ); event SetProceedsDestination(address proceedsDestination); event SetRequesterBlockStatus( address requester, bool status, address sender ); event SetRequesterBlockStatusForAirnode( address airnode, address requester, bool status, address sender ); function setTokenPrice(uint256 _tokenPrice) external; function setPriceCoefficient(uint256 _priceCoefficient) external; function setAirnodeParticipationStatus( address airnode, AirnodeParticipationStatus airnodeParticipationStatus ) external; function setProceedsDestination(address _proceedsDestination) external; function setRequesterBlockStatus(address requester, bool status) external; function setRequesterBlockStatusForAirnode( address airnode, address requester, bool status ) external; function getTokenAmount( address airnode, uint256 chainId, bytes32 endpointId ) external view returns (uint256 amount); function token() external view returns (address); function tokenPrice() external view returns (uint256); function priceCoefficient() external view returns (uint256); function proceedsDestination() external view returns (address); function airnodeToParticipationStatus(address airnode) external view returns (AirnodeParticipationStatus); function requesterToBlockStatus(address requester) external view returns (bool); function airnodeToRequesterToBlockStatus(address airnode, address requester) external view returns (bool); function MAINTAINER_ROLE_DESCRIPTION() external view returns (string memory); function maintainerRole() external view returns (bytes32); function BLOCKER_ROLE_DESCRIPTION() external view returns (string memory); function blockerRole() external view returns (bytes32); } interface IRequesterAuthorizer { event ExtendedWhitelistExpiration( address indexed airnode, bytes32 endpointId, address indexed requester, address indexed sender, uint256 expiration ); event SetWhitelistExpiration( address indexed airnode, bytes32 endpointId, address indexed requester, address indexed sender, uint256 expiration ); event SetIndefiniteWhitelistStatus( address indexed airnode, bytes32 endpointId, address indexed requester, address indexed sender, bool status, uint192 indefiniteWhitelistCount ); event RevokedIndefiniteWhitelistStatus( address indexed airnode, bytes32 endpointId, address indexed requester, address indexed setter, address sender, uint192 indefiniteWhitelistCount ); function extendWhitelistExpiration( address airnode, bytes32 endpointId, address requester, uint64 expirationTimestamp ) external; function setWhitelistExpiration( address airnode, bytes32 endpointId, address requester, uint64 expirationTimestamp ) external; function setIndefiniteWhitelistStatus( address airnode, bytes32 endpointId, address requester, bool status ) external; function revokeIndefiniteWhitelistStatus( address airnode, bytes32 endpointId, address requester, address setter ) external; function airnodeToEndpointIdToRequesterToWhitelistStatus( address airnode, bytes32 endpointId, address requester ) external view returns (uint64 expirationTimestamp, uint192 indefiniteWhitelistCount); function airnodeToEndpointIdToRequesterToSetterToIndefiniteWhitelistStatus( address airnode, bytes32 endpointId, address requester, address setter ) external view returns (bool indefiniteWhitelistStatus); function isAuthorized( address airnode, bytes32 endpointId, address requester ) external view returns (bool); }






contract RequesterAuthorizerWhitelisterWithToken is
    Multicall,
    AccessControlRegistryAdminnedWithManager,
    AirnodeEndpointPriceRegistryUser,
    RequesterAuthorizerRegistryUser,
    IRequesterAuthorizerWhitelisterWithToken
{
    string public constant override MAINTAINER_ROLE_DESCRIPTION = "Maintainer";
    string public constant override BLOCKER_ROLE_DESCRIPTION = "Blocker";
    bytes32 public immutable override maintainerRole;
    bytes32 public immutable override blockerRole;
    address public immutable token;
    uint256 public override tokenPrice;
    uint256 public override priceCoefficient;
    address public override proceedsDestination;
    mapping(address => AirnodeParticipationStatus)
        public
        override airnodeToParticipationStatus;
    mapping(address => bool) public override requesterToBlockStatus;
    mapping(address => mapping(address => bool))
        public
        override airnodeToRequesterToBlockStatus;
    modifier onlyNonZeroAirnode(address airnode) {
        require(airnode != address(0), "Airnode address zero");
        _;
    }
    modifier onlyActiveAirnode(address airnode) {
        require(
            airnodeToParticipationStatus[airnode] ==
                AirnodeParticipationStatus.Active,
            "Airnode not active"
        );
        _;
    }
    modifier onlyNonZeroChainId(uint256 chainId) {
        require(chainId != 0, "Chain ID zero");
        _;
    }
    modifier onlyNonZeroRequester(address requester) {
        require(requester != address(0), "Requester address zero");
        _;
    }
    modifier onlyNonBlockedRequester(address airnode, address requester) {
        require(!requesterIsBlocked(airnode, requester), "Requester blocked");
        _;
    }
    modifier onlyMaintainerOrManager() {
        require(
            manager == msg.sender ||
                IAccessControlRegistry(accessControlRegistry).hasRole(
                    maintainerRole,
                    msg.sender
                ),
            "Sender cannot maintain"
        );
        _;
    }
    modifier onlyBlockerOrManager() {
        require(
            manager == msg.sender ||
                IAccessControlRegistry(accessControlRegistry).hasRole(
                    blockerRole,
                    msg.sender
                ),
            "Sender cannot block"
        );
        _;
    }
    constructor(
        address _accessControlRegistry,
        string memory _adminRoleDescription,
        address _manager,
        address _airnodeEndpointPriceRegistry,
        address _requesterAuthorizerRegistry,
        address _token,
        uint256 _tokenPrice,
        uint256 _priceCoefficient,
        address _proceedsDestination
    )
        AccessControlRegistryAdminnedWithManager(
            _accessControlRegistry,
            _adminRoleDescription,
            _manager
        )
        AirnodeEndpointPriceRegistryUser(_airnodeEndpointPriceRegistry)
        RequesterAuthorizerRegistryUser(_requesterAuthorizerRegistry)
    {
        require(_token != address(0), "Token address zero");
        token = _token;
        _setTokenPrice(_tokenPrice);
        _setPriceCoefficient(_priceCoefficient);
        _setProceedsDestination(_proceedsDestination);
        maintainerRole = _deriveRole(
            adminRole,
            keccak256(abi.encodePacked(MAINTAINER_ROLE_DESCRIPTION))
        );
        blockerRole = _deriveRole(
            adminRole,
            keccak256(abi.encodePacked(BLOCKER_ROLE_DESCRIPTION))
        );
        require(
            keccak256(
                abi.encodePacked(
                    IAirnodeEndpointPriceRegistry(airnodeEndpointPriceRegistry)
                        .DENOMINATION()
                )
            ) == keccak256(abi.encodePacked("USD")),
            "Price denomination mismatch"
        );
        require(
            IAirnodeEndpointPriceRegistry(airnodeEndpointPriceRegistry)
                .DECIMALS() == 18,
            "Price decimals mismatch"
        );
    }
    function setTokenPrice(uint256 _tokenPrice)
        external
        override
        onlyMaintainerOrManager
    {
        _setTokenPrice(_tokenPrice);
        emit SetTokenPrice(_tokenPrice, msg.sender);
    }
    function setPriceCoefficient(uint256 _priceCoefficient)
        external
        override
        onlyMaintainerOrManager
    {
        _setPriceCoefficient(_priceCoefficient);
        emit SetPriceCoefficient(_priceCoefficient, msg.sender);
    }
    function setAirnodeParticipationStatus(
        address airnode,
        AirnodeParticipationStatus airnodeParticipationStatus
    ) external override onlyNonZeroAirnode(airnode) {
        if (msg.sender == airnode) {
            require(
                airnodeParticipationStatus ==
                    AirnodeParticipationStatus.OptedOut,
                "Airnode can only opt out"
            );
        } else {
            require(
                manager == msg.sender ||
                    IAccessControlRegistry(accessControlRegistry).hasRole(
                        maintainerRole,
                        msg.sender
                    ),
                "Sender cannot maintain"
            );
            require(
                airnodeParticipationStatus !=
                    AirnodeParticipationStatus.OptedOut,
                "Only Airnode can opt out"
            );
            require(
                airnodeToParticipationStatus[airnode] !=
                    AirnodeParticipationStatus.OptedOut,
                "Airnode opted out"
            );
        }
        airnodeToParticipationStatus[airnode] = airnodeParticipationStatus;
        emit SetAirnodeParticipationStatus(
            airnode,
            airnodeParticipationStatus,
            msg.sender
        );
    }
    function setProceedsDestination(address _proceedsDestination)
        external
        override
    {
        require(msg.sender == manager, "Sender not manager");
        _setProceedsDestination(_proceedsDestination);
        emit SetProceedsDestination(_proceedsDestination);
    }
    function setRequesterBlockStatus(address requester, bool status)
        external
        override
        onlyBlockerOrManager
        onlyNonZeroRequester(requester)
    {
        requesterToBlockStatus[requester] = status;
        emit SetRequesterBlockStatus(requester, status, msg.sender);
    }
    function setRequesterBlockStatusForAirnode(
        address airnode,
        address requester,
        bool status
    )
        external
        override
        onlyBlockerOrManager
        onlyNonZeroAirnode(airnode)
        onlyNonZeroRequester(requester)
    {
        airnodeToRequesterToBlockStatus[airnode][requester] = status;
        emit SetRequesterBlockStatusForAirnode(
            airnode,
            requester,
            status,
            msg.sender
        );
    }
    function getTokenAmount(
        address airnode,
        uint256 chainId,
        bytes32 endpointId
    ) public view override returns (uint256 amount) {
        uint256 endpointPrice = IAirnodeEndpointPriceRegistry(
            airnodeEndpointPriceRegistry
        ).getPrice(airnode, chainId, endpointId);
        amount = (endpointPrice * priceCoefficient) / tokenPrice;
    }
    function requesterIsBlocked(address airnode, address requester)
        internal
        view
        returns (bool)
    {
        return
            requesterToBlockStatus[requester] ||
            airnodeToRequesterToBlockStatus[airnode][requester];
    }
    function getRequesterAuthorizerAddress(uint256 chainId)
        internal
        view
        returns (address)
    {
        (
            bool success,
            address requesterAuthorizer
        ) = IRequesterAuthorizerRegistry(requesterAuthorizerRegistry)
                .tryReadChainRequesterAuthorizer(chainId);
        require(success, "No Authorizer set for chain");
        return requesterAuthorizer;
    }
    function _setTokenPrice(uint256 _tokenPrice) private {
        require(_tokenPrice != 0, "Token price zero");
        tokenPrice = _tokenPrice;
    }
    function _setPriceCoefficient(uint256 _priceCoefficient) private {
        require(_priceCoefficient != 0, "Price coefficient zero");
        priceCoefficient = _priceCoefficient;
    }
    function _setProceedsDestination(address _proceedsDestination) private {
        require(
            _proceedsDestination != address(0),
            "Proceeds destination zero"
        );
        proceedsDestination = _proceedsDestination;
    }
}