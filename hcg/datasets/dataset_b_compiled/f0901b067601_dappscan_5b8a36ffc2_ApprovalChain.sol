pragma solidity ^0.6.12;
struct GovernanceInfoStruct { mapping(address => bool) effectiveGovernors; address candidateGovernor; bool initialized; } abstract contract MGovernance { function _isGovernor(address testGovernor) internal view virtual returns (bool); modifier onlyGovernance() { require(_isGovernor(msg.sender), "ONLY_GOVERNANCE"); _; } } contract GovernanceStorage { mapping(string => GovernanceInfoStruct) internal governanceInfo; } contract ProxyStorage is GovernanceStorage { mapping(address => bytes32) internal initializationHash_DEPRECATED; mapping(bytes32 => uint256) internal enabledTime; mapping(bytes32 => bool) internal initialized; } library Addresses { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function performEthTransfer(address recipient, uint256 amount) internal { (bool success, ) = recipient.call{value: amount}(""); require(success, "ETH_TRANSFER_FAILED"); } function safeTokenContractCall(address tokenAddress, bytes memory callData) internal { require(isContract(tokenAddress), "BAD_TOKEN_ADDRESS"); (bool success, bytes memory returndata) = tokenAddress.call(callData); require(success, string(returndata)); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "TOKEN_OPERATION_FAILED"); } } function validateContractId(address contractAddress, bytes32 expectedIdHash) internal { require(isContract(contractAddress), "ADDRESS_NOT_CONTRACT"); (bool success, bytes memory returndata) = contractAddress.call( abi.encodeWithSignature("identify()") ); require(success, "FAILED_TO_IDENTIFY_CONTRACT"); string memory realContractId = abi.decode(returndata, (string)); require( keccak256(abi.encodePacked(realContractId)) == expectedIdHash, "UNEXPECTED_CONTRACT_IDENTIFIER" ); } } library StarkExTypes { struct ApprovalChainData { address[] list; mapping(address => uint256) unlockedForRemovalTime; } } contract MainStorage is ProxyStorage { uint256 internal constant LAYOUT_LENGTH = 2**64; address escapeVerifierAddress; bool stateFrozen; uint256 unFreezeTime; mapping(uint256 => mapping(uint256 => mapping(uint256 => uint256))) pendingDeposits; mapping(uint256 => mapping(uint256 => mapping(uint256 => uint256))) cancellationRequests; mapping(uint256 => mapping(uint256 => uint256)) pendingWithdrawals; mapping(uint256 => bool) escapesUsed; uint256 escapesUsedCount; mapping(uint256 => mapping(uint256 => uint256)) fullWithdrawalRequests_DEPRECATED; uint256 sequenceNumber; uint256 validiumVaultRoot; uint256 validiumTreeHeight; uint256 orderRoot; uint256 orderTreeHeight; mapping(address => bool) tokenAdmins; mapping(address => bool) userAdmins_DEPRECATED; mapping(address => bool) operators; mapping(uint256 => bytes) assetTypeToAssetInfo; mapping(uint256 => bool) registeredAssetType; mapping(uint256 => uint256) assetTypeToQuantum; mapping(address => uint256) starkKeys_DEPRECATED; mapping(uint256 => address) ethKeys; StarkExTypes.ApprovalChainData verifiersChain; StarkExTypes.ApprovalChainData availabilityVerifiersChain; uint256 lastBatchId; mapping(uint256 => address) subContracts; mapping(uint256 => bool) permissiveAssetType_DEPRECATED; uint256 onchainDataVersion_DEPRECATED; mapping(uint256 => uint256) forcedRequestsInBlock; mapping(bytes32 => uint256) forcedActionRequests; mapping(bytes32 => uint256) actionsTimeLock; bytes32[] actionHashList; uint256 rollupVaultRoot; uint256 rollupTreeHeight; uint256 globalConfigCode; uint256[LAYOUT_LENGTH - 40] private __endGap; } interface IFactRegistry { function isValid(bytes32 fact) external view returns (bool); } interface IQueryableFactRegistry is IFactRegistry { function hasRegisteredFact() external view returns (bool); } interface Identity { function identify() external pure returns (string memory); } abstract contract MApprovalChain { uint256 constant ENTRY_NOT_FOUND = uint256(~0); function addEntry( StarkExTypes.ApprovalChainData storage chain, address entry, uint256 maxLength, string memory identifier ) internal virtual; function findEntry(address[] storage list, address entry) internal view virtual returns (uint256); function safeFindEntry(address[] storage list, address entry) internal view virtual returns (uint256 idx); function announceRemovalIntent( StarkExTypes.ApprovalChainData storage chain, address entry, uint256 removalDelay ) internal virtual; function removeEntry(StarkExTypes.ApprovalChainData storage chain, address entry) internal virtual; } abstract contract MFreezable { function isFrozen() public view virtual returns (bool); modifier notFrozen() { require(!isFrozen(), "STATE_IS_FROZEN"); _; } function validateFreezeRequest(uint256 requestTime) internal virtual; modifier onlyFrozen() { require(isFrozen(), "STATE_NOT_FROZEN"); _; } function freeze() internal virtual; }







abstract contract ApprovalChain is MainStorage, MApprovalChain, MGovernance, MFreezable {
    using Addresses for address;
    event LogRemovalIntent(address entry, string entryId);
    event LogRegistered(address entry, string entryId);
    event LogRemoved(address entry, string entryId);
    function addEntry(
        StarkExTypes.ApprovalChainData storage chain,
        address entry,
        uint256 maxLength,
        string memory identifier
    ) internal override onlyGovernance notFrozen {
        address[] storage list = chain.list;
        require(entry.isContract(), "ADDRESS_NOT_CONTRACT");
        bytes32 hash_real = keccak256(abi.encodePacked(Identity(entry).identify()));
        bytes32 hash_identifier = keccak256(abi.encodePacked(identifier));
        require(hash_real == hash_identifier, "UNEXPECTED_CONTRACT_IDENTIFIER");
        require(list.length < maxLength, "CHAIN_AT_MAX_CAPACITY");
        require(findEntry(list, entry) == ENTRY_NOT_FOUND, "ENTRY_ALREADY_EXISTS");
        require(
            list.length == 0 || IQueryableFactRegistry(entry).hasRegisteredFact(),
            "ENTRY_NOT_ENABLED"
        );
        chain.list.push(entry);
        emit LogRegistered(entry, identifier);
    }
    function findEntry(address[] storage list, address entry)
        internal
        view
        override
        returns (uint256)
    {
        uint256 n_entries = list.length;
        for (uint256 i = 0; i < n_entries; i++) {
            if (list[i] == entry) {
                return i;
            }
        }
        return ENTRY_NOT_FOUND;
    }
    function safeFindEntry(address[] storage list, address entry)
        internal
        view
        override
        returns (uint256 idx)
    {
        idx = findEntry(list, entry);
        require(idx != ENTRY_NOT_FOUND, "ENTRY_DOES_NOT_EXIST");
    }
    function announceRemovalIntent(
        StarkExTypes.ApprovalChainData storage chain,
        address entry,
        uint256 removalDelay
    ) internal override onlyGovernance notFrozen {
        safeFindEntry(chain.list, entry);
        require(block.timestamp + removalDelay > block.timestamp, "INVALID_REMOVAL_DELAY");
        require(chain.unlockedForRemovalTime[entry] == 0, "ALREADY_ANNOUNCED");
        chain.unlockedForRemovalTime[entry] = block.timestamp + removalDelay;
        emit LogRemovalIntent(entry, Identity(entry).identify());
    }
    function removeEntry(StarkExTypes.ApprovalChainData storage chain, address entry)
        internal
        override
        onlyGovernance
        notFrozen
    {
        address[] storage list = chain.list;
        uint256 idx = safeFindEntry(list, entry);
        uint256 unlockedForRemovalTime = chain.unlockedForRemovalTime[entry];
        require(unlockedForRemovalTime > 0, "REMOVAL_NOT_ANNOUNCED");
        require(block.timestamp >= unlockedForRemovalTime, "REMOVAL_NOT_ENABLED_YET");
        uint256 n_entries = list.length;
        require(n_entries > 1, "LAST_ENTRY_MAY_NOT_BE_REMOVED");
        if (idx != n_entries - 1) {
            list[idx] = list[n_entries - 1];
        }
        list.pop();
        delete chain.unlockedForRemovalTime[entry];
        emit LogRemoved(entry, Identity(entry).identify());
    }
}