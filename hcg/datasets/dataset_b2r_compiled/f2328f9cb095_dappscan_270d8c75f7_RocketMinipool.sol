pragma solidity 0.7.6;
interface RocketStorageInterface { function getGuardian() external view returns(address); function setGuardian(address _newAddress) external; function confirmGuardian() external; function getAddress(bytes32 _key) external view returns (address); function getUint(bytes32 _key) external view returns (uint); function getString(bytes32 _key) external view returns (string memory); function getBytes(bytes32 _key) external view returns (bytes memory); function getBool(bytes32 _key) external view returns (bool); function getInt(bytes32 _key) external view returns (int); function getBytes32(bytes32 _key) external view returns (bytes32); function setAddress(bytes32 _key, address _value) external; function setUint(bytes32 _key, uint _value) external; function setString(bytes32 _key, string calldata _value) external; function setBytes(bytes32 _key, bytes calldata _value) external; function setBool(bytes32 _key, bool _value) external; function setInt(bytes32 _key, int _value) external; function setBytes32(bytes32 _key, bytes32 _value) external; function deleteAddress(bytes32 _key) external; function deleteUint(bytes32 _key) external; function deleteString(bytes32 _key) external; function deleteBytes(bytes32 _key) external; function deleteBool(bytes32 _key) external; function deleteInt(bytes32 _key) external; function deleteBytes32(bytes32 _key) external; function addUint(bytes32 _key, uint256 _amount) external; function subUint(bytes32 _key, uint256 _amount) external; function getNodeWithdrawalAddress(address _nodeAddress) external view returns (address); function getNodePendingWithdrawalAddress(address _nodeAddress) external view returns (address); function setWithdrawalAddress(address _nodeAddress, address _newWithdrawalAddress, bool _confirm) external; function confirmWithdrawalAddress(address _nodeAddress) external; } enum MinipoolDeposit { None, Full, Half, Empty } enum MinipoolStatus { Initialized, Prelaunch, Staking, Withdrawable, Dissolved } abstract contract RocketMinipoolStorageLayout { enum StorageState { Undefined, Uninitialised, Initialised } RocketStorageInterface internal rocketStorage = RocketStorageInterface(0); MinipoolStatus internal status; uint256 internal statusBlock; uint256 internal statusTime; uint256 internal withdrawalBlock; MinipoolDeposit internal depositType; address internal nodeAddress; uint256 internal nodeFee; uint256 internal nodeDepositBalance; bool internal nodeDepositAssigned; uint256 internal nodeRefundBalance; uint256 internal nodeSlashBalance; uint256 internal userDepositBalance; uint256 internal userDepositAssignedTime; bool internal useLatestDelegate = false; address internal rocketMinipoolDelegate; address internal rocketMinipoolDelegatePrev; address internal rocketTokenRETH; address internal rocketMinipoolPenalty; StorageState storageState = StorageState.Undefined; bool internal finalised; }



contract RocketMinipool is RocketMinipoolStorageLayout {
    event EtherReceived(address indexed from, uint256 amount, uint256 time);
    event DelegateUpgraded(address oldDelegate, address newDelegate, uint256 time);
    event DelegateRolledBack(address oldDelegate, address newDelegate, uint256 time);
    modifier onlyMinipoolOwner() {
        address withdrawalAddress = rocketStorage.getNodeWithdrawalAddress(nodeAddress);
        require(msg.sender == nodeAddress || msg.sender == withdrawalAddress, "Only the node operator can access this method");
        _;
    }
    constructor(RocketStorageInterface _rocketStorageAddress, address _nodeAddress, MinipoolDeposit _depositType) {
        require(address(_rocketStorageAddress) != address(0x0), "Invalid storage address");
        rocketStorage = RocketStorageInterface(_rocketStorageAddress);
        storageState = StorageState.Uninitialised;
        rocketMinipoolDelegate = getContractAddress("rocketMinipoolDelegate");
        rocketMinipoolPenalty = getContractAddress("rocketMinipoolPenalty");
        (bool success, bytes memory data) = getContractAddress("rocketMinipoolDelegate").delegatecall(abi.encodeWithSignature('initialise(address,uint8)', _nodeAddress, uint8(_depositType)));
        if (!success) { revert(getRevertMessage(data)); }
    }
    receive() external payable {
        emit EtherReceived(msg.sender, msg.value, block.timestamp);
    }
    function delegateUpgrade() external onlyMinipoolOwner {
        rocketMinipoolDelegatePrev = rocketMinipoolDelegate;
        rocketMinipoolDelegate = getContractAddress("rocketMinipoolDelegate");
        require(rocketMinipoolDelegate != rocketMinipoolDelegatePrev, "New delegate is the same as the existing one");
        emit DelegateUpgraded(rocketMinipoolDelegatePrev, rocketMinipoolDelegate, block.timestamp);
    }
    function delegateRollback() external onlyMinipoolOwner {
        require(rocketMinipoolDelegatePrev != address(0x0), "Previous delegate contract is not set");
        address originalDelegate = rocketMinipoolDelegate;
        rocketMinipoolDelegate = rocketMinipoolDelegatePrev;
        rocketMinipoolDelegatePrev = address(0x0);
        emit DelegateRolledBack(originalDelegate, rocketMinipoolDelegate, block.timestamp);
    }
    function setUseLatestDelegate(bool _setting) external onlyMinipoolOwner {
        useLatestDelegate = _setting;
    }
    function getUseLatestDelegate() external view returns (bool) {
        return useLatestDelegate;
    }
    function getDelegate() external view returns (address) {
        return rocketMinipoolDelegate;
    }
    function getPreviousDelegate() external view returns (address) {
        return rocketMinipoolDelegatePrev;
    }
    function getEffectiveDelegate() external view returns (address) {
        return useLatestDelegate ? getContractAddress("rocketMinipoolDelegate") : rocketMinipoolDelegate;
    }
    fallback(bytes calldata _input) external payable returns (bytes memory) {
        address delegateContract = useLatestDelegate ? getContractAddress("rocketMinipoolDelegate") : rocketMinipoolDelegate;
        (bool success, bytes memory data) = delegateContract.delegatecall(_input);
        if (!success) { revert(getRevertMessage(data)); }
        return data;
    }
    function getContractAddress(string memory _contractName) private view returns (address) {
        address contractAddress = rocketStorage.getAddress(keccak256(abi.encodePacked("contract.address", _contractName)));
        require(contractAddress != address(0x0), "Contract not found");
        return contractAddress;
    }
    function getRevertMessage(bytes memory _returnData) private pure returns (string memory) {
        if (_returnData.length < 68) { return "Transaction reverted silently"; }
        assembly {
            _returnData := add(_returnData, 0x04)
        }
        return abi.decode(_returnData, (string));
    }
}