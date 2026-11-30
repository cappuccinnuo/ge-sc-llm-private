pragma solidity 0.8.9;
contract Whitelist { struct WhitelistStatus { uint64 expirationTimestamp; uint192 indefiniteWhitelistCount; } mapping(bytes32 => mapping(address => WhitelistStatus)) internal serviceIdToUserToWhitelistStatus; mapping(bytes32 => mapping(address => mapping(address => bool))) internal serviceIdToUserToSetterToIndefiniteWhitelistStatus; function _extendWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) internal { require( expirationTimestamp > serviceIdToUserToWhitelistStatus[serviceId][user] .expirationTimestamp, "Does not extend expiration" ); serviceIdToUserToWhitelistStatus[serviceId][user] .expirationTimestamp = expirationTimestamp; } function _setWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) internal { serviceIdToUserToWhitelistStatus[serviceId][user] .expirationTimestamp = expirationTimestamp; } function _setIndefiniteWhitelistStatus( bytes32 serviceId, address user, bool status ) internal returns (uint192 indefiniteWhitelistCount) { indefiniteWhitelistCount = serviceIdToUserToWhitelistStatus[serviceId][ user ].indefiniteWhitelistCount; if ( status && !serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][ user ][msg.sender] ) { serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][user][ msg.sender ] = true; indefiniteWhitelistCount++; serviceIdToUserToWhitelistStatus[serviceId][user] .indefiniteWhitelistCount = indefiniteWhitelistCount; } else if ( !status && serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][user][ msg.sender ] ) { serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][user][ msg.sender ] = false; indefiniteWhitelistCount--; serviceIdToUserToWhitelistStatus[serviceId][user] .indefiniteWhitelistCount = indefiniteWhitelistCount; } } function _revokeIndefiniteWhitelistStatus( bytes32 serviceId, address user, address setter ) internal returns (bool revoked, uint192 indefiniteWhitelistCount) { indefiniteWhitelistCount = serviceIdToUserToWhitelistStatus[serviceId][ user ].indefiniteWhitelistCount; if ( serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][user][ setter ] ) { serviceIdToUserToSetterToIndefiniteWhitelistStatus[serviceId][user][ setter ] = false; indefiniteWhitelistCount--; serviceIdToUserToWhitelistStatus[serviceId][user] .indefiniteWhitelistCount = indefiniteWhitelistCount; revoked = true; } } function userIsWhitelisted(bytes32 serviceId, address user) internal view returns (bool isWhitelisted) { WhitelistStatus storage whitelistStatus = serviceIdToUserToWhitelistStatus[ serviceId ][user]; return whitelistStatus.indefiniteWhitelistCount > 0 || whitelistStatus.expirationTimestamp > block.timestamp; } } interface IWhitelistRoles { function WHITELIST_EXPIRATION_EXTENDER_ROLE_DESCRIPTION() external view returns (string memory); function WHITELIST_EXPIRATION_SETTER_ROLE_DESCRIPTION() external view returns (string memory); function INDEFINITE_WHITELISTER_ROLE_DESCRIPTION() external view returns (string memory); } contract WhitelistRoles is IWhitelistRoles { string public constant override WHITELIST_EXPIRATION_EXTENDER_ROLE_DESCRIPTION = "Whitelist expiration extender"; string public constant override WHITELIST_EXPIRATION_SETTER_ROLE_DESCRIPTION = "Whitelist expiration setter"; string public constant override INDEFINITE_WHITELISTER_ROLE_DESCRIPTION = "Indefinite whitelister"; bytes32 internal constant WHITELIST_EXPIRATION_EXTENDER_ROLE_DESCRIPTION_HASH = keccak256( abi.encodePacked(WHITELIST_EXPIRATION_EXTENDER_ROLE_DESCRIPTION) ); bytes32 internal constant WHITELIST_EXPIRATION_SETTER_ROLE_DESCRIPTION_HASH = keccak256( abi.encodePacked(WHITELIST_EXPIRATION_SETTER_ROLE_DESCRIPTION) ); bytes32 internal constant INDEFINITE_WHITELISTER_ROLE_DESCRIPTION_HASH = keccak256(abi.encodePacked(INDEFINITE_WHITELISTER_ROLE_DESCRIPTION)); } contract RoleDeriver { function _deriveRootRole(address manager) internal pure returns (bytes32 rootRole) { rootRole = keccak256(abi.encodePacked(manager)); } function _deriveRole(bytes32 adminRole, string memory description) internal pure returns (bytes32 role) { role = _deriveRole(adminRole, keccak256(abi.encodePacked(description))); } function _deriveRole(bytes32 adminRole, bytes32 descriptionHash) internal pure returns (bytes32 role) { role = keccak256(abi.encodePacked(adminRole, descriptionHash)); } } interface IAccessControl { event RoleAdminChanged(bytes32 indexed role, bytes32 indexed previousAdminRole, bytes32 indexed newAdminRole); event RoleGranted(bytes32 indexed role, address indexed account, address indexed sender); event RoleRevoked(bytes32 indexed role, address indexed account, address indexed sender); function hasRole(bytes32 role, address account) external view returns (bool); function getRoleAdmin(bytes32 role) external view returns (bytes32); function grantRole(bytes32 role, address account) external; function revokeRole(bytes32 role, address account) external; function renounceRole(bytes32 role, address account) external; } interface IAccessControlRegistry is IAccessControl { event InitializedManager(bytes32 indexed rootRole, address indexed manager); event InitializedRole( bytes32 indexed role, bytes32 indexed adminRole, string description, address sender ); function initializeManager(address manager) external; function initializeRoleAndGrantToSender( bytes32 adminRole, string calldata description ) external returns (bytes32 role); function deriveRootRole(address manager) external pure returns (bytes32 rootRole); function deriveRole(bytes32 adminRole, string calldata description) external pure returns (bytes32 role); } interface IAccessControlRegistryUser { function accessControlRegistry() external view returns (address); } contract AccessControlRegistryUser is IAccessControlRegistryUser { address public immutable override accessControlRegistry; constructor(address _accessControlRegistry) { require(_accessControlRegistry != address(0), "ACR address zero"); accessControlRegistry = _accessControlRegistry; } } interface IAccessControlRegistryAdminned is IAccessControlRegistryUser { function adminRoleDescription() external view returns (string memory); } contract AccessControlRegistryAdminned is RoleDeriver, AccessControlRegistryUser, IAccessControlRegistryAdminned { string public override adminRoleDescription; bytes32 internal immutable adminRoleDescriptionHash; constructor( address _accessControlRegistry, string memory _adminRoleDescription ) AccessControlRegistryUser(_accessControlRegistry) { require( bytes(_adminRoleDescription).length > 0, "Admin role description empty" ); adminRoleDescription = _adminRoleDescription; adminRoleDescriptionHash = keccak256( abi.encodePacked(_adminRoleDescription) ); } function _deriveAdminRole(address manager) internal view returns (bytes32 adminRole) { adminRole = _deriveRole( _deriveRootRole(manager), adminRoleDescriptionHash ); } } interface IAccessControlRegistryAdminnedWithManager is IAccessControlRegistryAdminned { function manager() external view returns (address); function adminRole() external view returns (bytes32); } contract AccessControlRegistryAdminnedWithManager is AccessControlRegistryAdminned, IAccessControlRegistryAdminnedWithManager { address public immutable override manager; bytes32 public immutable override adminRole; constructor( address _accessControlRegistry, string memory _adminRoleDescription, address _manager ) AccessControlRegistryAdminned( _accessControlRegistry, _adminRoleDescription ) { require(_manager != address(0), "Manager address zero"); manager = _manager; adminRole = _deriveAdminRole(_manager); } } interface IWhitelistRolesWithManager is IWhitelistRoles, IAccessControlRegistryAdminnedWithManager { function whitelistExpirationExtenderRole() external view returns (bytes32); function whitelistExpirationSetterRole() external view returns (bytes32); function indefiniteWhitelisterRole() external view returns (bytes32); } contract WhitelistRolesWithManager is WhitelistRoles, AccessControlRegistryAdminnedWithManager, IWhitelistRolesWithManager { bytes32 public immutable override whitelistExpirationExtenderRole; bytes32 public immutable override whitelistExpirationSetterRole; bytes32 public immutable override indefiniteWhitelisterRole; constructor( address _accessControlRegistry, string memory _adminRoleDescription, address _manager ) AccessControlRegistryAdminnedWithManager( _accessControlRegistry, _adminRoleDescription, _manager ) { whitelistExpirationExtenderRole = _deriveRole( adminRole, WHITELIST_EXPIRATION_EXTENDER_ROLE_DESCRIPTION_HASH ); whitelistExpirationSetterRole = _deriveRole( adminRole, WHITELIST_EXPIRATION_SETTER_ROLE_DESCRIPTION_HASH ); indefiniteWhitelisterRole = _deriveRole( adminRole, INDEFINITE_WHITELISTER_ROLE_DESCRIPTION_HASH ); } function hasWhitelistExpirationExtenderRoleOrIsManager(address account) internal view returns (bool) { return manager == account || IAccessControlRegistry(accessControlRegistry).hasRole( whitelistExpirationExtenderRole, account ); } function hasWhitelistExpirationSetterRoleOrIsManager(address account) internal view returns (bool) { return manager == account || IAccessControlRegistry(accessControlRegistry).hasRole( whitelistExpirationSetterRole, account ); } function hasIndefiniteWhitelisterRoleOrIsManager(address account) internal view returns (bool) { return manager == account || IAccessControlRegistry(accessControlRegistry).hasRole( indefiniteWhitelisterRole, account ); } } interface IWhitelistWithManager is IWhitelistRolesWithManager { event ExtendedWhitelistExpiration( bytes32 indexed serviceId, address indexed user, address indexed sender, uint256 expiration ); event SetWhitelistExpiration( bytes32 indexed serviceId, address indexed user, address indexed sender, uint256 expiration ); event SetIndefiniteWhitelistStatus( bytes32 indexed serviceId, address indexed user, address indexed sender, bool status, uint192 indefiniteWhitelistCount ); event RevokedIndefiniteWhitelistStatus( bytes32 indexed serviceId, address indexed user, address indexed setter, address sender, uint192 indefiniteWhitelistCount ); function extendWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) external; function setWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) external; function setIndefiniteWhitelistStatus( bytes32 serviceId, address user, bool status ) external; function revokeIndefiniteWhitelistStatus( bytes32 serviceId, address user, address setter ) external; } contract WhitelistWithManager is Whitelist, WhitelistRolesWithManager, IWhitelistWithManager { constructor( address _accessControlRegistry, string memory _adminRoleDescription, address _manager ) WhitelistRolesWithManager( _accessControlRegistry, _adminRoleDescription, _manager ) {} function extendWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) external override { require( hasWhitelistExpirationExtenderRoleOrIsManager(msg.sender), "Cannot extend expiration" ); require(serviceId != bytes32(0), "Service ID zero"); require(user != address(0), "User address zero"); _extendWhitelistExpiration(serviceId, user, expirationTimestamp); emit ExtendedWhitelistExpiration( serviceId, user, msg.sender, expirationTimestamp ); } function setWhitelistExpiration( bytes32 serviceId, address user, uint64 expirationTimestamp ) external override { require( hasWhitelistExpirationSetterRoleOrIsManager(msg.sender), "Cannot set expiration" ); require(serviceId != bytes32(0), "Service ID zero"); require(user != address(0), "User address zero"); _setWhitelistExpiration(serviceId, user, expirationTimestamp); emit SetWhitelistExpiration( serviceId, user, msg.sender, expirationTimestamp ); } function setIndefiniteWhitelistStatus( bytes32 serviceId, address user, bool status ) external override { require( hasIndefiniteWhitelisterRoleOrIsManager(msg.sender), "Cannot set indefinite status" ); require(serviceId != bytes32(0), "Service ID zero"); require(user != address(0), "User address zero"); uint192 indefiniteWhitelistCount = _setIndefiniteWhitelistStatus( serviceId, user, status ); emit SetIndefiniteWhitelistStatus( serviceId, user, msg.sender, status, indefiniteWhitelistCount ); } function revokeIndefiniteWhitelistStatus( bytes32 serviceId, address user, address setter ) external override { require( !hasIndefiniteWhitelisterRoleOrIsManager(setter), "setter can set indefinite status" ); ( bool revoked, uint192 indefiniteWhitelistCount ) = _revokeIndefiniteWhitelistStatus(serviceId, user, setter); if (revoked) { emit RevokedIndefiniteWhitelistStatus( serviceId, user, setter, msg.sender, indefiniteWhitelistCount ); } } } interface IStorageUtils { event StoredTemplate( bytes32 indexed templateId, bytes32 endpointId, bytes parameters ); event StoredSubscription( bytes32 indexed subscriptionId, uint256 chainId, address airnode, bytes32 templateId, bytes parameters, bytes conditions, address relayer, address sponsor, address requester, bytes4 fulfillFunctionId ); function storeTemplate(bytes32 endpointId, bytes calldata parameters) external returns (bytes32 templateId); function storeSubscription( uint256 chainId, address airnode, bytes32 templateId, bytes calldata parameters, bytes calldata conditions, address relayer, address sponsor, address requester, bytes4 fulfillFunctionId ) external returns (bytes32 subscriptionId); function MAXIMUM_PARAMETER_LENGTH() external view returns (uint256); function templates(bytes32 templateId) external view returns (bytes32 endpointId, bytes memory parameters); function subscriptions(bytes32 subscriptionId) external view returns ( uint256 chainId, address airnode, bytes32 templateId, bytes memory parameters, bytes memory conditions, address relayer, address sponsor, address requester, bytes4 fulfillFunctionId ); } interface ISponsorshipUtils { event SetRrpSponsorshipStatus( address indexed sponsor, address indexed requester, bool status ); event SetPspSponsorshipStatus( address indexed sponsor, bytes32 indexed subscriptionId, bool status ); function setRrpSponsorshipStatus(address requester, bool status) external; function setPspSponsorshipStatus(bytes32 subscriptionId, bool status) external; function sponsorToRequesterToRrpSponsorshipStatus( address sponsor, address requester ) external view returns (bool status); function sponsorToSubscriptionIdToPspSponsorshipStatus( address sponsor, bytes32 subscriptionId ) external view returns (bool status); } interface IWithdrawalUtils { event RequestedWithdrawal( address indexed airnodeOrRelayer, address indexed sponsor, bytes32 indexed withdrawalRequestId, uint256 protocolId ); event FulfilledWithdrawal( address indexed airnodeOrRelayer, address indexed sponsor, bytes32 indexed withdrawalRequestId, uint256 protocolId, address sponsorWallet, uint256 amount ); event ClaimedBalance(address indexed sponsor, uint256 amount); function requestWithdrawal(address airnodeOrRelayer, uint256 protocolId) external; function fulfillWithdrawal( bytes32 withdrawalRequestId, address airnodeOrRelayer, uint256 protocolId, address sponsor, uint256 timestamp, bytes calldata signature ) external payable; function claimBalance() external; function withdrawalRequestIsAwaitingFulfillment(bytes32 withdrawalRequestId) external view returns (bool); function sponsorToBalance(address sponsor) external view returns (uint256); function sponsorToWithdrawalRequestCount(address sponsor) external view returns (uint256); } interface IAirnodeProtocol is IStorageUtils, ISponsorshipUtils, IWithdrawalUtils { event MadeRequest( address indexed airnode, bytes32 indexed requestId, address requester, uint256 requesterRequestCount, bytes32 templateId, bytes parameters, address sponsor, bytes4 fulfillFunctionId ); event FulfilledRequest( address indexed airnode, bytes32 indexed requestId, uint256 timestamp, bytes data ); event FailedRequest( address indexed airnode, bytes32 indexed requestId, uint256 timestamp, string errorMessage ); event MadeRequestRelayed( address indexed relayer, bytes32 indexed requestId, address indexed airnode, address requester, uint256 requesterRequestCount, bytes32 templateId, bytes parameters, address sponsor, bytes4 fulfillFunctionId ); event FulfilledRequestRelayed( address indexed relayer, bytes32 indexed requestId, address indexed airnode, uint256 timestamp, bytes data ); event FailedRequestRelayed( address indexed relayer, bytes32 indexed requestId, address indexed airnode, uint256 timestamp, string errorMessage ); function makeRequest( address airnode, bytes32 templateId, bytes calldata parameters, address sponsor, bytes4 fulfillFunctionId ) external returns (bytes32 requestId); function fulfillRequest( bytes32 requestId, address airnode, address requester, bytes4 fulfillFunctionId, uint256 timestamp, bytes calldata data, bytes calldata signature ) external returns (bool callSuccess, bytes memory callData); function failRequest( bytes32 requestId, address airnode, address requester, bytes4 fulfillFunctionId, uint256 timestamp, string calldata errorMessage, bytes calldata signature ) external; function makeRequestRelayed( address airnode, bytes32 templateId, bytes calldata parameters, address relayer, address sponsor, bytes4 fulfillFunctionId ) external returns (bytes32 requestId); function fulfillRequestRelayed( bytes32 requestId, address airnode, address requester, address relayer, bytes4 fulfillFunctionId, uint256 timestamp, bytes calldata data, bytes calldata signature ) external returns (bool callSuccess, bytes memory callData); function failRequestRelayed( bytes32 requestId, address airnode, address requester, address relayer, bytes4 fulfillFunctionId, uint256 timestamp, string calldata errorMessage, bytes calldata signature ) external; function requestIsAwaitingFulfillment(bytes32 requestId) external view returns (bool); function requesterToRequestCount(address requester) external view returns (uint256); } interface IAirnodeRequester { function airnodeProtocol() external view returns (address); } contract AirnodeRequester is IAirnodeRequester { address public immutable override airnodeProtocol; modifier onlyAirnodeProtocol() { require( msg.sender == address(airnodeProtocol), "Sender not Airnode protocol" ); _; } modifier onlyValidTimestamp(uint256 timestamp) { require(timestampIsValid(timestamp), "Timestamp not valid"); _; } constructor(address _airnodeProtocol) { require(_airnodeProtocol != address(0), "AirnodeProtocol address zero"); airnodeProtocol = _airnodeProtocol; } function timestampIsValid(uint256 timestamp) internal view returns (bool) { return timestamp + 1 hours > block.timestamp && timestamp < block.timestamp + 15 minutes; } } contract Sort { uint256 internal constant MAX_SORT_LENGTH = 9; function sort(int256[] memory array) internal pure { uint256 arrayLength = array.length; require(arrayLength <= MAX_SORT_LENGTH, "Array too long to sort"); if (arrayLength < 6) { if (arrayLength < 4) { if (arrayLength == 3) { swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 0, 1); } else if (arrayLength == 2) { swapIfFirstIsLarger(array, 0, 1); } } else { if (arrayLength == 5) { swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 0, 2); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 0, 3); swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 1, 2); } else { swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 0, 2); swapIfFirstIsLarger(array, 1, 2); } } } else { if (arrayLength < 8) { if (arrayLength == 7) { swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 5, 6); swapIfFirstIsLarger(array, 0, 2); swapIfFirstIsLarger(array, 4, 6); swapIfFirstIsLarger(array, 3, 5); swapIfFirstIsLarger(array, 2, 6); swapIfFirstIsLarger(array, 1, 5); swapIfFirstIsLarger(array, 0, 4); swapIfFirstIsLarger(array, 2, 5); swapIfFirstIsLarger(array, 0, 3); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 4, 5); } else { swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 4, 5); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 3, 5); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 0, 2); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 2, 3); } } else { if (arrayLength == 9) { swapIfFirstIsLarger(array, 1, 8); swapIfFirstIsLarger(array, 2, 7); swapIfFirstIsLarger(array, 3, 6); swapIfFirstIsLarger(array, 4, 5); swapIfFirstIsLarger(array, 1, 4); swapIfFirstIsLarger(array, 5, 8); swapIfFirstIsLarger(array, 0, 2); swapIfFirstIsLarger(array, 6, 7); swapIfFirstIsLarger(array, 2, 6); swapIfFirstIsLarger(array, 7, 8); swapIfFirstIsLarger(array, 0, 3); swapIfFirstIsLarger(array, 4, 5); swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 3, 5); swapIfFirstIsLarger(array, 6, 7); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 1, 3); swapIfFirstIsLarger(array, 5, 7); swapIfFirstIsLarger(array, 4, 6); swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 5, 6); swapIfFirstIsLarger(array, 7, 8); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 4, 5); } else { swapIfFirstIsLarger(array, 0, 7); swapIfFirstIsLarger(array, 1, 6); swapIfFirstIsLarger(array, 2, 5); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 0, 3); swapIfFirstIsLarger(array, 4, 7); swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 5, 6); swapIfFirstIsLarger(array, 0, 1); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 4, 5); swapIfFirstIsLarger(array, 6, 7); swapIfFirstIsLarger(array, 3, 5); swapIfFirstIsLarger(array, 2, 4); swapIfFirstIsLarger(array, 1, 2); swapIfFirstIsLarger(array, 3, 4); swapIfFirstIsLarger(array, 5, 6); swapIfFirstIsLarger(array, 2, 3); swapIfFirstIsLarger(array, 4, 5); swapIfFirstIsLarger(array, 3, 4); } } } } function swapIfFirstIsLarger( int256[] memory array, uint256 ind1, uint256 ind2 ) private pure { if (array[ind1] > array[ind2]) { (array[ind1], array[ind2]) = (array[ind2], array[ind1]); } } } contract Quickselect { function quickselectK(int256[] memory array, uint256 k) internal pure returns (uint256 indK) { (indK, ) = quickselect(array, 0, array.length - 1, k, false); } function quickselectKPlusOne(int256[] memory array, uint256 k) internal pure returns (uint256 indK, uint256 indKPlusOne) { uint256 arrayLength = array.length; require(arrayLength > 1, "Array too short to select k+1"); return quickselect(array, 0, arrayLength - 1, k, true); } function quickselect( int256[] memory array, uint256 lo, uint256 hi, uint256 k, bool selectKPlusOne ) private pure returns (uint256 indK, uint256 indKPlusOne) { if (lo == hi) { return (k, 0); } uint256 indPivot = partition(array, lo, hi); if (k < indPivot) { (indK, ) = quickselect(array, lo, indPivot - 1, k, false); } else if (k > indPivot) { (indK, ) = quickselect(array, indPivot + 1, hi, k, false); } else { indK = indPivot; } if (selectKPlusOne) { indKPlusOne = indK + 1; for (uint256 i = indKPlusOne + 1; i < array.length; i++) { if (array[i] < array[indKPlusOne]) { indKPlusOne = i; } } } } function partition( int256[] memory array, uint256 lo, uint256 hi ) private pure returns (uint256 pivotInd) { if (lo == hi) { return lo; } int256 pivot = array[lo]; uint256 i = lo; pivotInd = hi + 1; while (true) { do { i++; } while (i < array.length && array[i] < pivot); do { pivotInd--; } while (array[pivotInd] > pivot); if (i >= pivotInd) { (array[lo], array[pivotInd]) = (array[pivotInd], array[lo]); return pivotInd; } (array[i], array[pivotInd]) = (array[pivotInd], array[i]); } } } contract Median is Sort, Quickselect { function median(int256[] memory array) internal pure returns (int256) { uint256 arrayLength = array.length; if (arrayLength <= MAX_SORT_LENGTH) { sort(array); if (arrayLength % 2 == 1) { return array[arrayLength / 2]; } else { return (array[arrayLength / 2 - 1] + array[arrayLength / 2]) / 2; } } else { if (arrayLength % 2 == 1) { return array[quickselectK(array, arrayLength / 2)]; } else { (uint256 mid1, uint256 mid2) = quickselectKPlusOne( array, arrayLength / 2 - 1 ); return (array[mid1] + array[mid2]) / 2; } } } } interface IDapiServer is IAirnodeRequester { event SetRrpBeaconUpdatePermissionStatus( address indexed sponsor, address indexed rrpBeaconUpdateRequester, bool status ); event RequestedRrpBeaconUpdate( bytes32 indexed beaconId, address indexed sponsor, address indexed requester, bytes32 requestId, address airnode, bytes32 templateId ); event RequestedRrpBeaconUpdateRelayed( bytes32 indexed beaconId, address indexed sponsor, address indexed requester, bytes32 requestId, address airnode, address relayer, bytes32 templateId ); event UpdatedBeaconWithRrp( bytes32 indexed beaconId, bytes32 requestId, int256 value, uint256 timestamp ); event RegisteredBeaconUpdateSubscription( bytes32 indexed subscriptionId, address airnode, bytes32 templateId, bytes parameters, bytes conditions, address relayer, address sponsor, address requester, bytes4 fulfillFunctionId ); event UpdatedBeaconWithPsp( bytes32 indexed beaconId, bytes32 subscriptionId, int224 value, uint32 timestamp ); event UpdatedBeaconWithSignedData( bytes32 indexed beaconId, int256 value, uint256 timestamp ); event UpdatedDapiWithBeacons( bytes32 indexed dapiId, int224 value, uint32 timestamp ); event UpdatedDapiWithSignedData( bytes32 indexed dapiId, int224 value, uint32 timestamp ); event SetName( bytes32 indexed name, bytes32 dataPointId, address indexed sender ); function setRrpBeaconUpdatePermissionStatus( address rrpBeaconUpdateRequester, bool status ) external; function requestRrpBeaconUpdate( address airnode, bytes32 templateId, address sponsor ) external returns (bytes32 requestId); function requestRrpBeaconUpdateRelayed( address airnode, bytes32 templateId, address relayer, address sponsor ) external returns (bytes32 requestId); function fulfillRrpBeaconUpdate( bytes32 requestId, uint256 timestamp, bytes calldata data ) external; function registerBeaconUpdateSubscription( address airnode, bytes32 templateId, bytes memory conditions, address relayer, address sponsor ) external returns (bytes32 subscriptionId); function conditionPspBeaconUpdate( bytes32 subscriptionId, bytes calldata data, bytes calldata conditionParameters ) external view returns (bool); function fulfillPspBeaconUpdate( bytes32 subscriptionId, address airnode, address relayer, address sponsor, uint256 timestamp, bytes calldata data, bytes calldata signature ) external; function updateBeaconWithSignedData( address airnode, bytes32 beaconId, uint256 timestamp, bytes calldata data, bytes calldata signature ) external; function updateDapiWithBeacons(bytes32[] memory beaconIds) external returns (bytes32 dapiId); function conditionPspDapiUpdate( bytes32 subscriptionId, bytes calldata data, bytes calldata conditionParameters ) external returns (bool); function fulfillPspDapiUpdate( bytes32 subscriptionId, address airnode, address relayer, address sponsor, uint256 timestamp, bytes calldata data, bytes calldata signature ) external; function updateDapiWithSignedData( address[] memory airnodes, bytes32[] memory templateIds, uint256[] memory timestamps, bytes[] memory data, bytes[] memory signatures ) external returns (bytes32 dapiId); function setName(bytes32 name, bytes32 dataPointId) external; function nameToDataPointId(bytes32 name) external view returns (bytes32); function readWithDataPointId(bytes32 dataPointId) external view returns (int224 value, uint32 timestamp); function readWithName(bytes32 name) external view returns (int224 value, uint32 timestamp); function readerCanReadDataPoint(bytes32 dataPointId, address reader) external view returns (bool); function dataPointIdToReaderToWhitelistStatus( bytes32 dataPointId, address reader ) external view returns (uint64 expirationTimestamp, uint192 indefiniteWhitelistCount); function dataPointIdToReaderToSetterToIndefiniteWhitelistStatus( bytes32 dataPointId, address reader, address setter ) external view returns (bool indefiniteWhitelistStatus); function deriveBeaconId(address airnode, bytes32 templateId) external pure returns (bytes32 beaconId); function deriveDapiId(bytes32[] memory beaconIds) external pure returns (bytes32 dapiId); function UNLIMITED_READER_ROLE_DESCRIPTION() external view returns (string memory); function NAME_SETTER_ROLE_DESCRIPTION() external view returns (string memory); function HUNDRED_PERCENT() external view returns (uint256); function unlimitedReaderRole() external view returns (bytes32); function nameSetterRole() external view returns (bytes32); function sponsorToRrpBeaconUpdateRequesterToPermissionStatus( address sponsor, address updateRequester ) external view returns (bool); function subscriptionIdToBeaconId(bytes32 subscriptionId) external view returns (bytes32); } library Math { enum Rounding { Down, Up, Zero } function max(uint256 a, uint256 b) internal pure returns (uint256) { return a > b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function average(uint256 a, uint256 b) internal pure returns (uint256) { return (a & b) + (a ^ b) / 2; } function ceilDiv(uint256 a, uint256 b) internal pure returns (uint256) { return a == 0 ? 0 : (a - 1) / b + 1; } function mulDiv(uint256 x, uint256 y, uint256 denominator) internal pure returns (uint256 result) { unchecked { uint256 prod0; uint256 prod1; assembly { let mm := mulmod(x, y, not(0)) prod0 := mul(x, y) prod1 := sub(sub(mm, prod0), lt(mm, prod0)) } if (prod1 == 0) { return prod0 / denominator; } require(denominator > prod1, "Math: mulDiv overflow"); uint256 remainder; assembly { remainder := mulmod(x, y, denominator) prod1 := sub(prod1, gt(remainder, prod0)) prod0 := sub(prod0, remainder) } uint256 twos = denominator & (~denominator + 1); assembly { denominator := div(denominator, twos) prod0 := div(prod0, twos) twos := add(div(sub(0, twos), twos), 1) } prod0 |= prod1 * twos; uint256 inverse = (3 * denominator) ^ 2; inverse *= 2 - denominator * inverse; inverse *= 2 - denominator * inverse; inverse *= 2 - denominator * inverse; inverse *= 2 - denominator * inverse; inverse *= 2 - denominator * inverse; inverse *= 2 - denominator * inverse; result = prod0 * inverse; return result; } } function mulDiv(uint256 x, uint256 y, uint256 denominator, Rounding rounding) internal pure returns (uint256) { uint256 result = mulDiv(x, y, denominator); if (rounding == Rounding.Up && mulmod(x, y, denominator) > 0) { result += 1; } return result; } function sqrt(uint256 a) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 result = 1 << (log2(a) >> 1); unchecked { result = (result + a / result) >> 1; result = (result + a / result) >> 1; result = (result + a / result) >> 1; result = (result + a / result) >> 1; result = (result + a / result) >> 1; result = (result + a / result) >> 1; result = (result + a / result) >> 1; return min(result, a / result); } } function sqrt(uint256 a, Rounding rounding) internal pure returns (uint256) { unchecked { uint256 result = sqrt(a); return result + (rounding == Rounding.Up && result * result < a ? 1 : 0); } } function log2(uint256 value) internal pure returns (uint256) { uint256 result = 0; unchecked { if (value >> 128 > 0) { value >>= 128; result += 128; } if (value >> 64 > 0) { value >>= 64; result += 64; } if (value >> 32 > 0) { value >>= 32; result += 32; } if (value >> 16 > 0) { value >>= 16; result += 16; } if (value >> 8 > 0) { value >>= 8; result += 8; } if (value >> 4 > 0) { value >>= 4; result += 4; } if (value >> 2 > 0) { value >>= 2; result += 2; } if (value >> 1 > 0) { result += 1; } } return result; } function log2(uint256 value, Rounding rounding) internal pure returns (uint256) { unchecked { uint256 result = log2(value); return result + (rounding == Rounding.Up && 1 << result < value ? 1 : 0); } } function log10(uint256 value) internal pure returns (uint256) { uint256 result = 0; unchecked { if (value >= 10 ** 64) { value /= 10 ** 64; result += 64; } if (value >= 10 ** 32) { value /= 10 ** 32; result += 32; } if (value >= 10 ** 16) { value /= 10 ** 16; result += 16; } if (value >= 10 ** 8) { value /= 10 ** 8; result += 8; } if (value >= 10 ** 4) { value /= 10 ** 4; result += 4; } if (value >= 10 ** 2) { value /= 10 ** 2; result += 2; } if (value >= 10 ** 1) { result += 1; } } return result; } function log10(uint256 value, Rounding rounding) internal pure returns (uint256) { unchecked { uint256 result = log10(value); return result + (rounding == Rounding.Up && 10 ** result < value ? 1 : 0); } } function log256(uint256 value) internal pure returns (uint256) { uint256 result = 0; unchecked { if (value >> 128 > 0) { value >>= 128; result += 16; } if (value >> 64 > 0) { value >>= 64; result += 8; } if (value >> 32 > 0) { value >>= 32; result += 4; } if (value >> 16 > 0) { value >>= 16; result += 2; } if (value >> 8 > 0) { result += 1; } } return result; } function log256(uint256 value, Rounding rounding) internal pure returns (uint256) { unchecked { uint256 result = log256(value); return result + (rounding == Rounding.Up && 1 << (result << 3) < value ? 1 : 0); } } } library SignedMath { function max(int256 a, int256 b) internal pure returns (int256) { return a > b ? a : b; } function min(int256 a, int256 b) internal pure returns (int256) { return a < b ? a : b; } function average(int256 a, int256 b) internal pure returns (int256) { int256 x = (a & b) + ((a ^ b) >> 1); return x + (int256(uint256(x) >> 255) & (a ^ b)); } function abs(int256 n) internal pure returns (uint256) { unchecked { return uint256(n >= 0 ? n : -n); } } } library Strings { bytes16 private constant _SYMBOLS = "0123456789abcdef"; uint8 private constant _ADDRESS_LENGTH = 20; function toString(uint256 value) internal pure returns (string memory) { unchecked { uint256 length = Math.log10(value) + 1; string memory buffer = new string(length); uint256 ptr; assembly { ptr := add(buffer, add(32, length)) } while (true) { ptr--; assembly { mstore8(ptr, byte(mod(value, 10), _SYMBOLS)) } value /= 10; if (value == 0) break; } return buffer; } } function toString(int256 value) internal pure returns (string memory) { return string(abi.encodePacked(value < 0 ? "-" : "", toString(SignedMath.abs(value)))); } function toHexString(uint256 value) internal pure returns (string memory) { unchecked { return toHexString(value, Math.log256(value) + 1); } } function toHexString(uint256 value, uint256 length) internal pure returns (string memory) { bytes memory buffer = new bytes(2 * length + 2); buffer[0] = "0"; buffer[1] = "x"; for (uint256 i = 2 * length + 1; i > 1; --i) { buffer[i] = _SYMBOLS[value & 0xf]; value >>= 4; } require(value == 0, "Strings: hex length insufficient"); return string(buffer); } function toHexString(address addr) internal pure returns (string memory) { return toHexString(uint256(uint160(addr)), _ADDRESS_LENGTH); } function equal(string memory a, string memory b) internal pure returns (bool) { return keccak256(bytes(a)) == keccak256(bytes(b)); } } library ECDSA { enum RecoverError { NoError, InvalidSignature, InvalidSignatureLength, InvalidSignatureS, InvalidSignatureV } function _throwError(RecoverError error) private pure { if (error == RecoverError.NoError) { return; } else if (error == RecoverError.InvalidSignature) { revert("ECDSA: invalid signature"); } else if (error == RecoverError.InvalidSignatureLength) { revert("ECDSA: invalid signature length"); } else if (error == RecoverError.InvalidSignatureS) { revert("ECDSA: invalid signature 's' value"); } } function tryRecover(bytes32 hash, bytes memory signature) internal pure returns (address, RecoverError) { if (signature.length == 65) { bytes32 r; bytes32 s; uint8 v; assembly { r := mload(add(signature, 0x20)) s := mload(add(signature, 0x40)) v := byte(0, mload(add(signature, 0x60))) } return tryRecover(hash, v, r, s); } else { return (address(0), RecoverError.InvalidSignatureLength); } } function recover(bytes32 hash, bytes memory signature) internal pure returns (address) { (address recovered, RecoverError error) = tryRecover(hash, signature); _throwError(error); return recovered; } function tryRecover(bytes32 hash, bytes32 r, bytes32 vs) internal pure returns (address, RecoverError) { bytes32 s = vs & bytes32(0x7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff); uint8 v = uint8((uint256(vs) >> 255) + 27); return tryRecover(hash, v, r, s); } function recover(bytes32 hash, bytes32 r, bytes32 vs) internal pure returns (address) { (address recovered, RecoverError error) = tryRecover(hash, r, vs); _throwError(error); return recovered; } function tryRecover(bytes32 hash, uint8 v, bytes32 r, bytes32 s) internal pure returns (address, RecoverError) { if (uint256(s) > 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0) { return (address(0), RecoverError.InvalidSignatureS); } address signer = ecrecover(hash, v, r, s); if (signer == address(0)) { return (address(0), RecoverError.InvalidSignature); } return (signer, RecoverError.NoError); } function recover(bytes32 hash, uint8 v, bytes32 r, bytes32 s) internal pure returns (address) { (address recovered, RecoverError error) = tryRecover(hash, v, r, s); _throwError(error); return recovered; } function toEthSignedMessageHash(bytes32 hash) internal pure returns (bytes32 message) { assembly { mstore(0x00, "\x19Ethereum Signed Message:\n32") mstore(0x1c, hash) message := keccak256(0x00, 0x3c) } } function toEthSignedMessageHash(bytes memory s) internal pure returns (bytes32) { return keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n", Strings.toString(s.length), s)); } function toTypedDataHash(bytes32 domainSeparator, bytes32 structHash) internal pure returns (bytes32 data) { assembly { let ptr := mload(0x40) mstore(ptr, "\x19\x01") mstore(add(ptr, 0x02), domainSeparator) mstore(add(ptr, 0x22), structHash) data := keccak256(ptr, 0x42) } } function toDataWithIntendedValidatorHash(address validator, bytes memory data) internal pure returns (bytes32) { return keccak256(abi.encodePacked("\x19\x00", validator, data)); } }




contract DapiServer is
    WhitelistWithManager,
    AirnodeRequester,
    Median,
    IDapiServer
{
    using ECDSA for bytes32;
    struct DataPoint {
        int224 value;
        uint32 timestamp;
    }
    string public constant override UNLIMITED_READER_ROLE_DESCRIPTION =
        "Unlimited reader";
    string public constant override NAME_SETTER_ROLE_DESCRIPTION =
        "Name setter";
    uint256 public constant override HUNDRED_PERCENT = 1e8;
    bytes32 public immutable override unlimitedReaderRole;
    bytes32 public immutable override nameSetterRole;
    mapping(address => mapping(address => bool))
        public
        override sponsorToRrpBeaconUpdateRequesterToPermissionStatus;
    mapping(bytes32 => bytes32) public override subscriptionIdToBeaconId;
    mapping(bytes32 => DataPoint) private dataPoints;
    mapping(bytes32 => bytes32) private requestIdToBeaconId;
    mapping(bytes32 => bytes32) private subscriptionIdToHash;
    mapping(bytes32 => bytes32) private nameHashToDataPointId;
    modifier onlyPermittedUpdateRequester(address sponsor) {
        require(
            sponsor == msg.sender ||
                sponsorToRrpBeaconUpdateRequesterToPermissionStatus[sponsor][
                    msg.sender
                ],
            "Sender not permitted"
        );
        _;
    }
    constructor(
        address _accessControlRegistry,
        string memory _adminRoleDescription,
        address _manager,
        address _airnodeProtocol
    )
        WhitelistWithManager(
            _accessControlRegistry,
            _adminRoleDescription,
            _manager
        )
        AirnodeRequester(_airnodeProtocol)
    {
        unlimitedReaderRole = _deriveRole(
            _deriveAdminRole(manager),
            keccak256(abi.encodePacked(UNLIMITED_READER_ROLE_DESCRIPTION))
        );
        nameSetterRole = _deriveRole(
            _deriveAdminRole(manager),
            keccak256(abi.encodePacked(NAME_SETTER_ROLE_DESCRIPTION))
        );
    }
    function setRrpBeaconUpdatePermissionStatus(
        address rrpBeaconUpdateRequester,
        bool status
    ) external override {
        require(
            rrpBeaconUpdateRequester != address(0),
            "Update requester zero"
        );
        sponsorToRrpBeaconUpdateRequesterToPermissionStatus[msg.sender][
            rrpBeaconUpdateRequester
        ] = status;
        emit SetRrpBeaconUpdatePermissionStatus(
            msg.sender,
            rrpBeaconUpdateRequester,
            status
        );
    }
    function requestRrpBeaconUpdate(
        address airnode,
        bytes32 templateId,
        address sponsor
    )
        external
        override
        onlyPermittedUpdateRequester(sponsor)
        returns (bytes32 requestId)
    {
        bytes32 beaconId = deriveBeaconId(airnode, templateId);
        requestId = IAirnodeProtocol(airnodeProtocol).makeRequest(
            airnode,
            templateId,
            "",
            sponsor,
            this.fulfillRrpBeaconUpdate.selector
        );
        requestIdToBeaconId[requestId] = beaconId;
        emit RequestedRrpBeaconUpdate(
            beaconId,
            sponsor,
            msg.sender,
            requestId,
            airnode,
            templateId
        );
    }
    function requestRrpBeaconUpdateRelayed(
        address airnode,
        bytes32 templateId,
        address relayer,
        address sponsor
    )
        external
        override
        onlyPermittedUpdateRequester(sponsor)
        returns (bytes32 requestId)
    {
        bytes32 beaconId = deriveBeaconId(airnode, templateId);
        requestId = IAirnodeProtocol(airnodeProtocol).makeRequestRelayed(
            airnode,
            templateId,
            "",
            relayer,
            sponsor,
            this.fulfillRrpBeaconUpdate.selector
        );
        requestIdToBeaconId[requestId] = beaconId;
        emit RequestedRrpBeaconUpdateRelayed(
            beaconId,
            sponsor,
            msg.sender,
            requestId,
            airnode,
            relayer,
            templateId
        );
    }
    function fulfillRrpBeaconUpdate(
        bytes32 requestId,
        uint256 timestamp,
        bytes calldata data
    ) external override onlyAirnodeProtocol onlyValidTimestamp(timestamp) {
        bytes32 beaconId = requestIdToBeaconId[requestId];
        delete requestIdToBeaconId[requestId];
        int256 decodedData = processBeaconUpdate(beaconId, timestamp, data);
        emit UpdatedBeaconWithRrp(beaconId, requestId, decodedData, timestamp);
    }
    function registerBeaconUpdateSubscription(
        address airnode,
        bytes32 templateId,
        bytes memory conditions,
        address relayer,
        address sponsor
    ) external override returns (bytes32 subscriptionId) {
        require(relayer != address(0), "Relayer address zero");
        require(sponsor != address(0), "Sponsor address zero");
        subscriptionId = keccak256(
            abi.encodePacked(
                block.chainid,
                airnode,
                templateId,
                "",
                conditions,
                relayer,
                sponsor,
                address(this),
                this.fulfillPspBeaconUpdate.selector
            )
        );
        subscriptionIdToHash[subscriptionId] = keccak256(
            abi.encodePacked(airnode, relayer, sponsor)
        );
        subscriptionIdToBeaconId[subscriptionId] = deriveBeaconId(
            airnode,
            templateId
        );
        emit RegisteredBeaconUpdateSubscription(
            subscriptionId,
            airnode,
            templateId,
            "",
            conditions,
            relayer,
            sponsor,
            address(this),
            this.fulfillPspBeaconUpdate.selector
        );
    }
    function conditionPspBeaconUpdate(
        bytes32 subscriptionId,
        bytes calldata data,
        bytes calldata conditionParameters
    ) external view override returns (bool) {
        require(msg.sender == address(0), "Sender not zero address");
        bytes32 beaconId = subscriptionIdToBeaconId[subscriptionId];
        require(beaconId != bytes32(0), "Subscription not registered");
        return
            calculateUpdateInPercentage(
                dataPoints[beaconId].value,
                decodeFulfillmentData(data)
            ) >= decodeConditionParameters(conditionParameters);
    }
    function fulfillPspBeaconUpdate(
        bytes32 subscriptionId,
        address airnode,
        address relayer,
        address sponsor,
        uint256 timestamp,
        bytes calldata data,
        bytes calldata signature
    ) external override onlyValidTimestamp(timestamp) {
        require(
            subscriptionIdToHash[subscriptionId] ==
                keccak256(abi.encodePacked(airnode, relayer, sponsor)),
            "Subscription not registered"
        );
        if (airnode == relayer) {
            require(
                (
                    keccak256(
                        abi.encodePacked(subscriptionId, timestamp, msg.sender)
                    ).toEthSignedMessageHash()
                ).recover(signature) == airnode,
                "Signature mismatch"
            );
        } else {
            require(
                (
                    keccak256(
                        abi.encodePacked(
                            subscriptionId,
                            timestamp,
                            msg.sender,
                            data
                        )
                    ).toEthSignedMessageHash()
                ).recover(signature) == airnode,
                "Signature mismatch"
            );
        }
        bytes32 beaconId = subscriptionIdToBeaconId[subscriptionId];
        int256 decodedData = processBeaconUpdate(beaconId, timestamp, data);
        emit UpdatedBeaconWithPsp(
            beaconId,
            subscriptionId,
            int224(decodedData),
            uint32(timestamp)
        );
    }
    function updateBeaconWithSignedData(
        address airnode,
        bytes32 templateId,
        uint256 timestamp,
        bytes calldata data,
        bytes calldata signature
    ) external override onlyValidTimestamp(timestamp) {
        require(
            (
                keccak256(abi.encodePacked(templateId, timestamp, data))
                    .toEthSignedMessageHash()
            ).recover(signature) == airnode,
            "Signature mismatch"
        );
        bytes32 beaconId = deriveBeaconId(airnode, templateId);
        int256 decodedData = processBeaconUpdate(beaconId, timestamp, data);
        emit UpdatedBeaconWithSignedData(beaconId, decodedData, timestamp);
    }
    function updateDapiWithBeacons(bytes32[] memory beaconIds)
        public
        override
        returns (bytes32 dapiId)
    {
        uint256 beaconCount = beaconIds.length;
        require(beaconCount > 1, "Specified less than two Beacons");
        int256[] memory values = new int256[](beaconCount);
        uint256 accumulatedTimestamp = 0;
        for (uint256 ind = 0; ind < beaconCount; ind++) {
            DataPoint storage datapoint = dataPoints[beaconIds[ind]];
            values[ind] = datapoint.value;
            accumulatedTimestamp += datapoint.timestamp;
        }
        uint32 updatedTimestamp = uint32(accumulatedTimestamp / beaconCount);
        dapiId = deriveDapiId(beaconIds);
        require(
            updatedTimestamp >= dataPoints[dapiId].timestamp,
            "Updated value outdated"
        );
        int224 updatedValue = int224(median(values));
        dataPoints[dapiId] = DataPoint({
            value: updatedValue,
            timestamp: updatedTimestamp
        });
        emit UpdatedDapiWithBeacons(dapiId, updatedValue, updatedTimestamp);
    }
    function conditionPspDapiUpdate(
        bytes32 subscriptionId,  
        bytes calldata data,
        bytes calldata conditionParameters
    ) external override returns (bool) {
        bytes32 dapiId = keccak256(data);
        int224 currentDapiValue = dataPoints[dapiId].value;
        require(
            dapiId == updateDapiWithBeacons(abi.decode(data, (bytes32[]))),
            "Data length not correct"
        );
        return
            calculateUpdateInPercentage(
                currentDapiValue,
                dataPoints[dapiId].value
            ) >= decodeConditionParameters(conditionParameters);
    }
    function fulfillPspDapiUpdate(
        bytes32 subscriptionId,  
        address airnode,  
        address relayer,  
        address sponsor,  
        uint256 timestamp,  
        bytes calldata data,
        bytes calldata signature  
    ) external override {
        require(
            keccak256(data) ==
                updateDapiWithBeacons(abi.decode(data, (bytes32[]))),
            "Data length not correct"
        );
    }
    function updateDapiWithSignedData(
        address[] memory airnodes,
        bytes32[] memory templateIds,
        uint256[] memory timestamps,
        bytes[] memory data,
        bytes[] memory signatures
    ) external override returns (bytes32 dapiId) {
        uint256 beaconCount = airnodes.length;
        require(
            beaconCount == templateIds.length &&
                beaconCount == timestamps.length &&
                beaconCount == data.length &&
                beaconCount == signatures.length,
            "Parameter length mismatch"
        );
        require(beaconCount > 1, "Specified less than two Beacons");
        bytes32[] memory beaconIds = new bytes32[](beaconCount);
        int256[] memory values = new int256[](beaconCount);
        uint256 accumulatedTimestamp = 0;
        for (uint256 ind = 0; ind < beaconCount; ind++) {
            if (signatures[ind].length != 0) {
                address airnode = airnodes[ind];
                uint256 timestamp = timestamps[ind];
                require(timestampIsValid(timestamp), "Timestamp not valid");
                require(
                    (
                        keccak256(
                            abi.encodePacked(
                                templateIds[ind],
                                timestamp,
                                data[ind]
                            )
                        ).toEthSignedMessageHash()
                    ).recover(signatures[ind]) == airnode,
                    "Signature mismatch"
                );
                values[ind] = decodeFulfillmentData(data[ind]);
                accumulatedTimestamp += timestamp;
                beaconIds[ind] = deriveBeaconId(airnode, templateIds[ind]);
            } else {
                bytes32 beaconId = deriveBeaconId(
                    airnodes[ind],
                    templateIds[ind]
                );
                DataPoint storage dataPoint = dataPoints[beaconId];
                values[ind] = dataPoint.value;
                accumulatedTimestamp += dataPoint.timestamp;
                beaconIds[ind] = beaconId;
            }
        }
        dapiId = deriveDapiId(beaconIds);
        uint32 updatedTimestamp = uint32(accumulatedTimestamp / beaconCount);
        require(
            updatedTimestamp >= dataPoints[dapiId].timestamp,
            "Updated value outdated"
        );
        int224 updatedValue = int224(median(values));
        dataPoints[dapiId] = DataPoint({
            value: updatedValue,
            timestamp: updatedTimestamp
        });
        emit UpdatedDapiWithSignedData(dapiId, updatedValue, updatedTimestamp);
    }
    function setName(bytes32 name, bytes32 dataPointId) external override {
        require(name != bytes32(0), "Name zero");
        require(dataPointId != bytes32(0), "Data point ID zero");
        require(
            msg.sender == manager ||
                IAccessControlRegistry(accessControlRegistry).hasRole(
                    nameSetterRole,
                    msg.sender
                ),
            "Sender cannot set name"
        );
        nameHashToDataPointId[keccak256(abi.encodePacked(name))] = dataPointId;
        emit SetName(name, dataPointId, msg.sender);
    }
    function nameToDataPointId(bytes32 name)
        external
        view
        override
        returns (bytes32)
    {
        return nameHashToDataPointId[keccak256(abi.encodePacked(name))];
    }
    function readWithDataPointId(bytes32 dataPointId)
        external
        view
        override
        returns (int224 value, uint32 timestamp)
    {
        require(
            readerCanReadDataPoint(dataPointId, msg.sender),
            "Sender cannot read"
        );
        DataPoint storage dataPoint = dataPoints[dataPointId];
        return (dataPoint.value, dataPoint.timestamp);
    }
    function readWithName(bytes32 name)
        external
        view
        override
        returns (int224 value, uint32 timestamp)
    {
        bytes32 nameHash = keccak256(abi.encodePacked(name));
        require(
            readerCanReadDataPoint(nameHash, msg.sender),
            "Sender cannot read"
        );
        DataPoint storage dataPoint = dataPoints[
            nameHashToDataPointId[nameHash]
        ];
        return (dataPoint.value, dataPoint.timestamp);
    }
    function readerCanReadDataPoint(bytes32 dataPointId, address reader)
        public
        view
        override
        returns (bool)
    {
        return
            reader == address(0) ||
            userIsWhitelisted(dataPointId, reader) ||
            IAccessControlRegistry(accessControlRegistry).hasRole(
                unlimitedReaderRole,
                reader
            );
    }
    function dataPointIdToReaderToWhitelistStatus(
        bytes32 dataPointId,
        address reader
    )
        external
        view
        override
        returns (uint64 expirationTimestamp, uint192 indefiniteWhitelistCount)
    {
        WhitelistStatus
            storage whitelistStatus = serviceIdToUserToWhitelistStatus[
                dataPointId
            ][reader];
        expirationTimestamp = whitelistStatus.expirationTimestamp;
        indefiniteWhitelistCount = whitelistStatus.indefiniteWhitelistCount;
    }
    function dataPointIdToReaderToSetterToIndefiniteWhitelistStatus(
        bytes32 dataPointId,
        address reader,
        address setter
    ) external view override returns (bool indefiniteWhitelistStatus) {
        indefiniteWhitelistStatus = serviceIdToUserToSetterToIndefiniteWhitelistStatus[
            dataPointId
        ][reader][setter];
    }
    function deriveBeaconId(address airnode, bytes32 templateId)
        public
        pure
        override
        returns (bytes32 beaconId)
    {
        require(airnode != address(0), "Airnode address zero");
        require(templateId != bytes32(0), "Template ID zero");
        beaconId = keccak256(abi.encodePacked(airnode, templateId));
    }
    function deriveDapiId(bytes32[] memory beaconIds)
        public
        pure
        override
        returns (bytes32 dapiId)
    {
        dapiId = keccak256(abi.encode(beaconIds));
    }
    function processBeaconUpdate(
        bytes32 beaconId,
        uint256 timestamp,
        bytes calldata data
    ) private returns (int256 updatedBeaconValue) {
        updatedBeaconValue = decodeFulfillmentData(data);
        require(
            timestamp > dataPoints[beaconId].timestamp,
            "Fulfillment older than Beacon"
        );
        dataPoints[beaconId] = DataPoint({
            value: int224(updatedBeaconValue),
            timestamp: uint32(timestamp)
        });
    }
    function decodeFulfillmentData(bytes memory data)
        private
        pure
        returns (int224)
    {
        require(data.length == 32, "Data length not correct");
        int256 decodedData = abi.decode(data, (int256));
        require(
            decodedData >= type(int224).min && decodedData <= type(int224).max,
            "Value typecasting error"
        );
        return int224(decodedData);
    }
    function decodeConditionParameters(bytes calldata conditionParameters)
        private
        pure
        returns (uint256 updateThresholdInPercentage)
    {
        require(conditionParameters.length == 32, "Incorrect parameter length");
        updateThresholdInPercentage = abi.decode(
            conditionParameters,
            (uint256)
        );
    }
    function calculateUpdateInPercentage(
        int224 initialValue,
        int224 updatedValue
    ) private pure returns (uint256 updateInPercentage) {
        int256 delta = int256(updatedValue) - int256(initialValue);
        uint256 absoluteDelta = delta > 0 ? uint256(delta) : uint256(-delta);
        uint256 absoluteInitialValue = initialValue > 0
            ? uint256(int256(initialValue))
            : uint256(-int256(initialValue));
        if (absoluteInitialValue == 0) {
            absoluteInitialValue = 1;
        }
        updateInPercentage =
            (absoluteDelta * HUNDRED_PERCENT) /
            absoluteInitialValue;
    }
}