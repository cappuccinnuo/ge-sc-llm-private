pragma solidity 0.8.10;
pragma experimental ABIEncoderV2;
interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address to, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _transfer(owner, to, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _approve(owner, spender, amount); return true; } function transferFrom(address from, address to, uint256 amount) public virtual override returns (bool) { address spender = _msgSender(); _spendAllowance(from, spender, amount); _transfer(from, to, amount); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { address owner = _msgSender(); _approve(owner, spender, allowance(owner, spender) + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { address owner = _msgSender(); uint256 currentAllowance = allowance(owner, spender); require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(owner, spender, currentAllowance - subtractedValue); } return true; } function _transfer(address from, address to, uint256 amount) internal virtual { require(from != address(0), "ERC20: transfer from the zero address"); require(to != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(from, to, amount); uint256 fromBalance = _balances[from]; require(fromBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[from] = fromBalance - amount; _balances[to] += amount; } emit Transfer(from, to, amount); _afterTokenTransfer(from, to, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; unchecked { _balances[account] += amount; } emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; _totalSupply -= amount; } emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _spendAllowance(address owner, address spender, uint256 amount) internal virtual { uint256 currentAllowance = allowance(owner, spender); if (currentAllowance != type(uint256).max) { require(currentAllowance >= amount, "ERC20: insufficient allowance"); unchecked { _approve(owner, spender, currentAllowance - amount); } } } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual {} function _afterTokenTransfer(address from, address to, uint256 amount) internal virtual {} } interface IERC20Permit is IERC20 { function nonces(address user) external view returns (uint256); function permit( address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) external; }   interface IAsset { } enum PoolSpecialization { GENERAL, MINIMAL_SWAP_INFO, TWO_TOKEN } interface IVault { enum SwapKind { GIVEN_IN, GIVEN_OUT } function swap( SingleSwap memory singleSwap, FundManagement memory funds, uint256 limit, uint256 deadline ) external payable returns (uint256); struct SingleSwap { bytes32 poolId; SwapKind kind; IAsset assetIn; IAsset assetOut; uint256 amount; bytes userData; } struct FundManagement { address sender; bool fromInternalBalance; address payable recipient; bool toInternalBalance; } function getPool(bytes32 poolId) external view returns (address, PoolSpecialization); struct BatchSwapStep { bytes32 poolId; uint256 assetInIndex; uint256 assetOutIndex; uint256 amount; bytes userData; } function queryBatchSwap( SwapKind kind, BatchSwapStep[] memory swaps, IAsset[] memory assets, FundManagement memory funds ) external view returns (int256[] memory assetDeltas); function getPoolTokens(bytes32 poolId) external view returns ( IERC20[] memory tokens, uint256[] memory balances, uint256 lastChangeBlock ); }   interface IPool is IERC20Permit { function getPoolId() external view returns (bytes32); function underlying() external view returns (IERC20); function expiration() external view returns (uint256); function getVault() external view returns (IVault); } interface ITranche is IERC20Permit { function deposit(uint256 _shares, address destination) external returns (uint256, uint256); function prefundedDeposit(address _destination) external returns (uint256, uint256); function withdrawPrincipal(uint256 _amount, address _destination) external returns (uint256); function withdrawInterest(uint256 _amount, address _destination) external returns (uint256); function interestSupply() external view returns (uint128); function position() external view returns (IERC20); function underlying() external view returns (IERC20); function speedbump() external view returns (uint256); function unlockTimestamp() external view returns (uint256); function hitSpeedbump() external; } interface IDeploymentValidator { function validateWPAddress(address wrappedPosition) external; function validatePoolAddress(address pool) external; function validateAddresses(address wrappedPosition, address pool) external; function checkWPValidation(address wrappedPosition) external view returns (bool); function checkPoolValidation(address pool) external view returns (bool); function checkPairValidation(address wrappedPosition, address pool) external view returns (bool); } interface IWrappedPosition is IERC20Permit { function token() external view returns (IERC20); function vault() external view returns (address); function balanceOfUnderlying(address who) external view returns (uint256); function getSharesToUnderlying(uint256 shares) external view returns (uint256); function deposit(address sender, uint256 amount) external returns (uint256); function withdraw( address sender, uint256 _shares, uint256 _minUnderlying ) external returns (uint256); function withdrawUnderlying( address _destination, uint256 _amount, uint256 _minUnderlying ) external returns (uint256, uint256); function prefundedDeposit(address _destination) external returns ( uint256, uint256, uint256 ); } interface IRollupProcessor { function defiBridgeProxy() external view returns (address); function processRollup( bytes calldata proofData, bytes calldata signatures, bytes calldata offchainTxData ) external; function depositPendingFunds( uint256 assetId, uint256 amount, address owner, bytes32 proofHash ) external payable; function depositPendingFundsPermit( uint256 assetId, uint256 amount, address owner, bytes32 proofHash, address spender, uint256 permitApprovalAmount, uint256 deadline, uint8 v, bytes32 r, bytes32 s ) external; function receiveEthFromBridge(uint256 interactionNonce) external payable; function setRollupProvider(address provderAddress, bool valid) external; function approveProof(bytes32 _proofHash) external; function pause() external; function setDefiBridgeProxy(address feeDistributorAddress) external; function setVerifier(address verifierAddress) external; function setSupportedAsset( address linkedToken, bool supportsPermit, uint256 gasLimit ) external; function setAssetPermitSupport(uint256 assetId, bool supportsPermit) external; function setSupportedBridge(address linkedBridge, uint256 gasLimit) external; function getSupportedAsset(uint256 assetId) external view returns (address); function getSupportedAssets() external view returns (address[] memory); function getSupportedBridge(uint256 bridgeAddressId) external view returns (address); function getBridgeGasLimit(uint256 bridgeAddressId) external view returns (uint256); function getSupportedBridges() external view returns (address[] memory); function getAssetPermitSupport(uint256 assetId) external view returns (bool); function getEscapeHatchStatus() external view returns (bool, uint256); function getUserPendingDeposit(uint256 assetId, address userAddress) external view returns (uint256); function processAsyncDefiInteraction(uint256 interactionNonce) external returns (bool); event DefiBridgeProcessed( uint256 indexed bridgeId, uint256 indexed nonce, uint256 totalInputValue, uint256 totalOutputValueA, uint256 totalOutputValueB, bool result ); event AsyncDefiBridgeProcessed( uint256 indexed bridgeId, uint256 indexed nonce, uint256 totalInputValue, uint256 totalOutputValueA, uint256 totalOutputValueB, bool result ); } library MinHeap { using MinHeap for MinHeapData;  uint64 internal constant MAX_INT = 2**64 - 1; struct MinHeapData { uint64[] heap; uint32 heapSize; } function initialise(MinHeapData storage self, uint32 initialSize) internal { for (uint32 i = 0; i < initialSize; i++) { self.heap.push(MAX_INT); } self.heapSize = 0; } function add(MinHeapData storage self, uint64 value) internal { addToHeap(self, value); } function min(MinHeapData storage self) internal view returns (uint64 minimum) { if (size(self) == 0) { revert("HEAP_EMPTY"); } minimum = self.heap[0]; } function remove(MinHeapData storage self, uint64 value) internal { removeExpiryFromHeap(self, value); } function pop(MinHeapData storage self) internal { popFromHeap(self); } function size(MinHeapData storage self) internal view returns (uint256 currentSize) { currentSize = self.heapSize; } function siftUp(MinHeapData storage self, uint256 index) internal { uint64 value = self.heap[index]; while (index > 0) { uint256 parentIndex = (index - 1) / 2; if (self.heap[parentIndex] <= value) { break; } self.heap[index] = self.heap[parentIndex]; index = parentIndex; } self.heap[index] = value; } function addToHeap(MinHeapData storage self, uint64 value) private { if (self.heapSize == self.heap.length) { self.heap.push(value); } else { self.heap[self.heapSize] = value; } uint256 index = self.heapSize++; siftUp(self, index); } function popFromHeap(MinHeapData storage self) private { if (self.heapSize == 0) { return; } uint64 last = self.heap[--self.heapSize]; uint256 index = 0; while (index < self.heapSize) { uint256 leftChildIndex = (index * 2) + 1; uint256 rightChildIndex = leftChildIndex + 1; uint256 swapIndex = index; uint64 smallestValue = last; if (leftChildIndex < self.heapSize && self.heap[leftChildIndex] < smallestValue) { swapIndex = leftChildIndex; smallestValue = self.heap[leftChildIndex]; } if (rightChildIndex < self.heapSize && self.heap[rightChildIndex] < smallestValue) { swapIndex = rightChildIndex; } if (swapIndex == index) { self.heap[index] = smallestValue; break; } self.heap[index] = self.heap[swapIndex]; index = swapIndex; } } function removeExpiryFromHeap(MinHeapData storage self, uint64 value) private { uint256 index = 0; while (index < self.heapSize && self.heap[index] != value) { ++index; } if (index == self.heapSize) { return; } if (index != 0) { self.heap[index] = 0; siftUp(self, index); } popFromHeap(self); } }   library AztecTypes { enum AztecAssetType { NOT_USED, ETH, ERC20, VIRTUAL } struct AztecAsset { uint256 id; address erc20Address; AztecAssetType assetType; } }   interface IDefiBridge { function convert( AztecTypes.AztecAsset calldata inputAssetA, AztecTypes.AztecAsset calldata inputAssetB, AztecTypes.AztecAsset calldata outputAssetA, AztecTypes.AztecAsset calldata outputAssetB, uint256 inputValue, uint256 interactionNonce, uint64 auxData, address rollupBeneficiary ) external payable virtual returns ( uint256 outputValueA, uint256 outputValueB, bool isAsync ); function finalise( AztecTypes.AztecAsset calldata inputAssetA, AztecTypes.AztecAsset calldata inputAssetB, AztecTypes.AztecAsset calldata outputAssetA, AztecTypes.AztecAsset calldata outputAssetB, uint256 interactionNonce, uint64 auxData ) external payable virtual returns (uint256 outputValueA, uint256 outputValueB, bool interactionComplete); }










contract ElementBridge is IDefiBridge {
    using MinHeap for MinHeap.MinHeapData;
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    struct Interaction {
        uint256 quantityPT;
        address trancheAddress;
        uint64 expiry;
        bool finalised;
        bool failed;
    }
    struct Pool {
        bytes32 poolId;
        address trancheAddress;
        address poolAddress;
        address wrappedPositionAddress;
    }
    enum TrancheRedemptionStatus { NOT_REDEEMED, REDEMPTION_FAILED, REDEMPTION_SUCCEEDED }
    struct TrancheAccount {
        uint256 quantityTokensHeld;
        uint256 quantityAssetRedeemed;
        uint256 quantityAssetRemaining;
        uint32 numDeposits;
        uint32 numFinalised;
        TrancheRedemptionStatus redemptionStatus;
    }
    address private immutable trancheFactory;
    bytes32 private immutable trancheBytecodeHash;  
    mapping(uint256 => Interaction) public interactions;
    mapping(address => uint64[]) public assetToExpirys;
    mapping(uint256 => Pool) public pools;
    mapping(address => TrancheAccount) private trancheAccounts;
    mapping (address => uint256) private trancheDeploymentBlockNumbers;
    address public immutable rollupProcessor;
    address private immutable balancerAddress;
    address private immutable elementDeploymentValidatorAddress;
    MinHeap.MinHeapData private heap;
    mapping(uint64 => uint256[]) private expiryToNonce;
    uint256 internal constant _FORTY_EIGHT_HOURS = 172800;
    uint256 internal constant MAX_INT = 2**256 - 1;
    uint256 internal constant MIN_GAS_FOR_CHECK_AND_FINALISE = 50000;
    uint256 internal constant MIN_GAS_FOR_FUNCTION_COMPLETION = 5000;
    uint256 internal constant MIN_GAS_FOR_FAILED_INTERACTION = 20000;
    uint256 internal constant MIN_GAS_FOR_EXPIRY_REMOVAL = 25000;
    event Convert(uint256 indexed nonce, uint256 totalInputValue);
    event Finalise(uint256 indexed nonce, bool success, string message);
    event PoolAdded(address poolAddress, address wrappedPositionAddress, uint64 expiry);
    constructor(
        address _rollupProcessor,
        address _trancheFactory,
        bytes32 _trancheBytecodeHash,
        address _balancerVaultAddress,
        address _elementDeploymentValidatorAddress
    ) {
        rollupProcessor = _rollupProcessor;
        trancheFactory = _trancheFactory;
        trancheBytecodeHash = _trancheBytecodeHash;
        balancerAddress = _balancerVaultAddress;
        elementDeploymentValidatorAddress = _elementDeploymentValidatorAddress;
        heap.initialise(100);
    }
    function getAssetExpiries(address asset) public view returns (uint64[] memory assetExpiries) {
        assetExpiries = assetToExpirys[asset];
    }
    function registerConvergentPoolAddress(
        address _convergentPool,
        address _wrappedPosition,
        uint64 _expiry
    ) external {
        checkAndStorePoolSpecification(_convergentPool, _wrappedPosition, _expiry);
    }
    function deriveTranche(address position, uint256 expiry) internal view virtual returns (address trancheContract) {
        bytes32 salt = keccak256(abi.encodePacked(position, expiry));
        bytes32 addressBytes = keccak256(abi.encodePacked(bytes1(0xff), trancheFactory, salt, trancheBytecodeHash));
        trancheContract = address(uint160(uint256(addressBytes)));
    }
    struct PoolSpec {
        uint256 poolExpiry;
        bytes32 poolId;
        address underlyingAsset;
        address trancheAddress;
        address tranchePosition;
        address trancheUnderlying;
        address poolUnderlying;
        address poolVaultAddress;
    }
    function checkAndStorePoolSpecification(
        address poolAddress,
        address wrappedPositionAddress,
        uint64 expiry        
    ) internal {
        PoolSpec memory poolSpec;
        IWrappedPosition wrappedPosition = IWrappedPosition(wrappedPositionAddress);
        try wrappedPosition.token() returns (IERC20 wrappedPositionToken) {
            poolSpec.underlyingAsset = address(wrappedPositionToken);
        } catch {
            revert("INVALID_WRAPPED_POSITION");
        }
        poolSpec.trancheAddress = deriveTranche(wrappedPositionAddress, expiry);
        ITranche tranche = ITranche(poolSpec.trancheAddress);
        try tranche.position() returns (IERC20 tranchePositionToken) {
            poolSpec.tranchePosition = address(tranchePositionToken);
        } catch {
            revert("INVALID_TRANCHE");
        }
        try tranche.underlying() returns (IERC20 trancheUnderlying) {
            poolSpec.trancheUnderlying = address(trancheUnderlying);
        } catch {
            revert("INVALID_TRANCHE");
        }
        uint64 trancheExpiry = 0;
        try tranche.unlockTimestamp() returns (uint256 trancheUnlock) {
            trancheExpiry = uint64(trancheUnlock);
        } catch {
            revert("INVALID_TRANCHE");
        }
        if (trancheExpiry != expiry) {
            revert("TRANCHE_EXPIRY_MISMATCH");
        }
        if (poolSpec.tranchePosition != wrappedPositionAddress) {
            revert("TRANCHE_POSITION_MISMATCH");
        }
        if (poolSpec.trancheUnderlying != poolSpec.underlyingAsset) {
            revert("TRANCHE_UNDERLYING_MISMATCH");
        }
        IPool pool = IPool(poolAddress);
        try pool.underlying() returns (IERC20 poolUnderlying) {
            poolSpec.poolUnderlying = address(poolUnderlying);
        } catch {
            revert("INVALID_POOL");
        }
        try pool.expiration() returns (uint256 poolExpiry) {
            poolSpec.poolExpiry = poolExpiry;
        } catch {
            revert("INVALID_POOL");
        }
        try pool.getVault() returns (IVault poolVault) {
            poolSpec.poolVaultAddress = address(poolVault);
        } catch {
            revert("INVALID_POOL");
        }
        try pool.getPoolId() returns (bytes32 poolId) {
            poolSpec.poolId = poolId;
        } catch {
            revert("INVALID_POOL");
        }
        if (poolSpec.poolUnderlying != poolSpec.underlyingAsset) {
            revert("POOL_UNDERLYING_MISMATCH");
        }
        if (poolSpec.poolExpiry != expiry) {
            revert("POOL_EXPIRY_MISMATCH");
        }
        if (poolSpec.poolVaultAddress != balancerAddress) {
            revert("VAULT_ADDRESS_VERIFICATION_FAILED");
        }
        IVault balancerVault = IVault(balancerAddress);
        (address balancersPoolAddress, ) = balancerVault.getPool(poolSpec.poolId);
        if (poolAddress != balancersPoolAddress) {
            revert("VAULT_ADDRESS_MISMATCH");
        }
        validatePositionAndPoolAddresses(wrappedPositionAddress, poolAddress);
        uint256 assetExpiryHash = hashAssetAndExpiry(poolSpec.underlyingAsset, trancheExpiry);
        pools[assetExpiryHash] = Pool(poolSpec.poolId, poolSpec.trancheAddress, poolAddress, wrappedPositionAddress);
        uint64[] storage expiriesForAsset = assetToExpirys[poolSpec.underlyingAsset];
        uint256 expiryIndex = 0;
        while (expiryIndex < expiriesForAsset.length && expiriesForAsset[expiryIndex] != trancheExpiry) {
            ++expiryIndex;
        }
        if (expiryIndex == expiriesForAsset.length) {
            expiriesForAsset.push(trancheExpiry);
        }
        setTrancheDeploymentBlockNumber(poolSpec.trancheAddress);
        uint256[] storage nonces = expiryToNonce[trancheExpiry];
        if (nonces.length == 0) {
            expiryToNonce[trancheExpiry].push(MAX_INT);
        }
        emit PoolAdded(poolAddress, wrappedPositionAddress, trancheExpiry);
    }
    function setTrancheDeploymentBlockNumber(address trancheAddress) internal {
        uint256 trancheDeploymentBlock = trancheDeploymentBlockNumbers[trancheAddress];
        if (trancheDeploymentBlock == 0) {
            trancheDeploymentBlockNumbers[trancheAddress] = block.number;
        }
    }
    function getTrancheDeploymentBlockNumber(uint256 interactionNonce) public view returns (uint256 blockNumber) {
        Interaction storage interaction = interactions[interactionNonce];
        if (interaction.expiry == 0) {
            revert("UNKNOWN_NONCE");
        }
        blockNumber = trancheDeploymentBlockNumbers[interaction.trancheAddress];
    }
    function validatePositionAndPoolAddresses(address wrappedPosition, address pool) internal {
        IDeploymentValidator validator = IDeploymentValidator(elementDeploymentValidatorAddress);
        if (!validator.checkPoolValidation(pool)) {
            revert("UNREGISTERED_POOL");
        }
        if (!validator.checkWPValidation(wrappedPosition)) {
            revert("UNREGISTERED_POSITION");
        }
        if (!validator.checkPairValidation(wrappedPosition, pool)) {
            revert("UNREGISTERED_PAIR");
        }
    }
    function hashAssetAndExpiry(address asset, uint64 expiry) public pure returns (uint256 hashValue) {
        hashValue = uint256(keccak256(abi.encodePacked(asset, uint256(expiry))));
    }
    function convert(
        AztecTypes.AztecAsset calldata inputAssetA,
        AztecTypes.AztecAsset calldata,
        AztecTypes.AztecAsset calldata outputAssetA,
        AztecTypes.AztecAsset calldata,
        uint256 totalInputValue,
        uint256 interactionNonce,
        uint64 auxData,
        address
    )
        external
        payable
        override
        returns (
            uint256 outputValueA,
            uint256 outputValueB,
            bool isAsync
        )
    {
        if (msg.sender != rollupProcessor) {
            revert("INVALID_CALLER");
        }
        if (inputAssetA.id != outputAssetA.id) {
            revert("ASSET_IDS_NOT_EQUAL");
        }
        if (inputAssetA.assetType != AztecTypes.AztecAssetType.ERC20) {
            revert("ASSET_NOT_ERC20");
        }
        if (interactions[interactionNonce].expiry != 0) {
            revert("INTERACTION_ALREADY_EXISTS");
        }
        isAsync = true;
        outputValueA = 0;
        outputValueB = 0;
        Pool storage pool = pools[hashAssetAndExpiry(inputAssetA.erc20Address, auxData)];
        if (pool.trancheAddress == address(0)) {
            revert("POOL_NOT_FOUND");
        }
        ITranche tranche = ITranche(pool.trancheAddress);
        if (block.timestamp >= tranche.unlockTimestamp()) {
            revert("TRANCHE_ALREADY_EXPIRED");
        }
        uint64 trancheExpiry = uint64(tranche.unlockTimestamp());
        ERC20(inputAssetA.erc20Address).approve(balancerAddress, totalInputValue);
        address inputAsset = inputAssetA.erc20Address;
        uint256 principalTokensAmount = IVault(balancerAddress).swap(
            IVault.SingleSwap({
                poolId: pool.poolId,
                kind: IVault.SwapKind.GIVEN_IN,
                assetIn: IAsset(inputAsset),
                assetOut: IAsset(pool.trancheAddress),
                amount: totalInputValue,
                userData: '0x00'
            }),
            IVault.FundManagement({
                sender: address(this),  
                fromInternalBalance: false,
                recipient: payable(address(this)),
                toInternalBalance: false
            }),
            totalInputValue,
            block.timestamp
        );
        Interaction storage newInteraction = interactions[interactionNonce];
        newInteraction.expiry = trancheExpiry;
        newInteraction.failed = false;
        newInteraction.finalised = false;
        newInteraction.quantityPT = principalTokensAmount;
        newInteraction.trancheAddress = pool.trancheAddress;
        addNonceAndExpiry(interactionNonce, trancheExpiry);
        TrancheAccount storage trancheAccount = trancheAccounts[newInteraction.trancheAddress];
        trancheAccount.numDeposits++;
        trancheAccount.quantityTokensHeld += newInteraction.quantityPT;
        emit Convert(interactionNonce, totalInputValue);
        finaliseExpiredInteractions(MIN_GAS_FOR_FUNCTION_COMPLETION);       
    }
    function finaliseExpiredInteractions(uint256 gasFloor) internal {
        uint256 gasLoopCondition = MIN_GAS_FOR_CHECK_AND_FINALISE + MIN_GAS_FOR_FUNCTION_COMPLETION + gasFloor;
        uint256 ourGasFloor = MIN_GAS_FOR_FUNCTION_COMPLETION + gasFloor;
        while (gasleft() > gasLoopCondition) {
            (bool expiryAvailable, uint256 nonce) = checkNextExpiry(ourGasFloor);
            if (!expiryAvailable) {
                break;
            }
            uint256 gasRemaining = gasleft();
            if (gasRemaining <= ourGasFloor) {
                break;
            }
            uint256 gasForFinalise = gasRemaining - ourGasFloor;
            try IRollupProcessor(rollupProcessor).processAsyncDefiInteraction{gas: gasForFinalise}(nonce) returns (bool interactionCompleted) {
            } catch {
                break;
            }
        }
    }
    function finalise(
        AztecTypes.AztecAsset calldata,
        AztecTypes.AztecAsset calldata,
        AztecTypes.AztecAsset calldata outputAssetA,
        AztecTypes.AztecAsset calldata,
        uint256 interactionNonce,
        uint64
    )
        external
        payable
        override
        returns (
            uint256 outputValueA,
            uint256 outputValueB,
            bool interactionCompleted
        )
    {
        if (msg.sender != rollupProcessor) {
            revert("INVALID_CALLER");
        }
        Interaction storage interaction = interactions[interactionNonce];
        if (interaction.expiry == 0) {
            revert("UNKNOWN_NONCE");
        }
        if (interaction.expiry > block.timestamp) {
            revert("BRIDGE_NOT_READY");
        }
        if (interaction.finalised) {
            revert("ALREADY_FINALISED");
        }
        TrancheAccount storage trancheAccount = trancheAccounts[interaction.trancheAddress];
        if (trancheAccount.numDeposits == 0) {
            setInteractionAsFailure(interaction, interactionNonce, 'NO_DEPOSITS_FOR_TRANCHE');
            popInteraction(interaction, interactionNonce);
            return (0, 0, false);
        }
        if (trancheAccount.redemptionStatus != TrancheRedemptionStatus.REDEMPTION_SUCCEEDED) {
            ITranche tranche = ITranche(interaction.trancheAddress);
            try tranche.withdrawPrincipal(trancheAccount.quantityTokensHeld, address(this)) returns (uint256 valueRedeemed) {
                trancheAccount.quantityAssetRedeemed = valueRedeemed;
                trancheAccount.quantityAssetRemaining = valueRedeemed;
                trancheAccount.redemptionStatus = TrancheRedemptionStatus.REDEMPTION_SUCCEEDED;
            } catch Error(string memory errorMessage) {
                setInteractionAsFailure(interaction, interactionNonce, errorMessage);
                trancheAccount.redemptionStatus = TrancheRedemptionStatus.REDEMPTION_FAILED;
                popInteraction(interaction, interactionNonce);
                return (0, 0, false);
            } catch {
                setInteractionAsFailure(interaction, interactionNonce, 'UNKNOWN_ERROR_FROM_TRANCHE_WITHDRAW');
                trancheAccount.redemptionStatus = TrancheRedemptionStatus.REDEMPTION_FAILED;
                popInteraction(interaction, interactionNonce);
                return (0, 0, false);
            }
        }
        uint256 amountToAllocate = 0;
        if (trancheAccount.quantityTokensHeld == 0) {
            amountToAllocate = trancheAccount.quantityAssetRedeemed / trancheAccount.numDeposits;
        } else {
            amountToAllocate = (trancheAccount.quantityAssetRedeemed * interaction.quantityPT) / trancheAccount.quantityTokensHeld;
        }
        int256 numRemainingInteractionsForTranche = int256(uint256(trancheAccount.numDeposits)) - int256(uint256(trancheAccount.numFinalised));
        if (numRemainingInteractionsForTranche <= 1 || amountToAllocate > trancheAccount.quantityAssetRemaining) {
            amountToAllocate = trancheAccount.quantityAssetRemaining;
        }
        trancheAccount.quantityAssetRemaining -= amountToAllocate;
        trancheAccount.numFinalised++;
        ERC20(outputAssetA.erc20Address).approve(rollupProcessor, amountToAllocate);
        interaction.finalised = true;
        popInteraction(interaction, interactionNonce);
        outputValueA = amountToAllocate;
        outputValueB = 0;
        interactionCompleted = true;
        emit Finalise(interactionNonce, interactionCompleted, '');
    }
    function setInteractionAsFailure(
        Interaction storage interaction,
        uint256 interactionNonce,
        string memory message
    ) internal {
        interaction.failed = true;
        emit Finalise(interactionNonce, false, message);
    }
    function addNonceAndExpiry(uint256 nonce, uint64 expiry) internal returns (bool expiryAdded) {
        expiryAdded = false;
        uint256[] storage nonces = expiryToNonce[expiry];
        if (nonces.length == 1 && nonces[0] == MAX_INT) {
            nonces[0] = nonce;
        } else {
            nonces.push(nonce);
        }
        if (nonces.length == 1) {
            heap.add(expiry);
            expiryAdded = true;
        }
    }
    function popInteraction(Interaction storage interaction, uint256 interactionNonce) internal returns (bool expiryRemoved) {
        uint256[] storage nonces = expiryToNonce[interaction.expiry];
        if (nonces.length == 0) {
            return (false);
        }
        uint256 index = nonces.length - 1;
        while (index > 0 && nonces[index] != interactionNonce) {
            --index;
        }
        if (nonces[index] != interactionNonce) {
            return (false);
        }
        if (index != nonces.length - 1) {
            nonces[index] = nonces[nonces.length - 1];
        }
        nonces.pop();
        if (nonces.length == 0) {
            heap.remove(interaction.expiry);
            delete expiryToNonce[interaction.expiry];
            return (true);
        }
        return (false);
    }
    function checkNextExpiry(uint256 gasFloor)
        internal
        returns (
            bool expiryAvailable,
            uint256 nonce
        )
    {
        if (heap.size() == 0) {
            return (false, 0);
        }
        uint64 nextExpiry = heap.min();
        if (nextExpiry > block.timestamp) {
            return (false, 0);
        }
        uint256[] storage nonces = expiryToNonce[nextExpiry];
        uint256 minGasForLoop = (gasFloor + MIN_GAS_FOR_FAILED_INTERACTION);
        while (nonces.length > 0 && gasleft() >= minGasForLoop) {
            uint256 nextNonce = nonces[nonces.length - 1];
            if (nextNonce == MAX_INT) {
                nonces.pop();
                continue;
            }
            Interaction storage interaction = interactions[nextNonce];
            if (interaction.expiry == 0 || interaction.finalised || interaction.failed) {
                nonces.pop();
                continue;
            }
            (bool canBeFinalised, string memory message) = interactionCanBeFinalised(interaction);
            if (!canBeFinalised) {
                setInteractionAsFailure(interaction, nextNonce, message);
                nonces.pop();
                continue;
            }
            return (true, nextNonce);
        }
        if (nonces.length == 0 && gasleft() >= (gasFloor + MIN_GAS_FOR_EXPIRY_REMOVAL)) {
            heap.remove(nextExpiry);
        }
        return (false, 0);
    }
    function interactionCanBeFinalised(Interaction storage interaction) internal returns (bool canBeFinalised, string memory message) {
        TrancheAccount storage trancheAccount = trancheAccounts[interaction.trancheAddress];
        if (trancheAccount.numDeposits == 0) {
            return (false, 'NO_DEPOSITS_FOR_TRANCHE');
        }
        if (trancheAccount.redemptionStatus == TrancheRedemptionStatus.REDEMPTION_FAILED) {
            return (false, 'TRANCHE_REDEMPTION_FAILED');
        }
        if (trancheAccount.redemptionStatus == TrancheRedemptionStatus.REDEMPTION_SUCCEEDED) {
            if (trancheAccount.quantityAssetRemaining == 0) {
                return (false, 'ASSET_ALREADY_FULLY_ALLOCATED');
            }
            return (true, '');
        }
        ITranche tranche = ITranche(interaction.trancheAddress);
        uint256 speedbump = tranche.speedbump();
        if (speedbump != 0) {
            uint256 newExpiry = speedbump + _FORTY_EIGHT_HOURS;
            if (newExpiry > block.timestamp) {
                trancheAccount.redemptionStatus = TrancheRedemptionStatus.REDEMPTION_FAILED;
                return (false, 'SPEEDBUMP');
            }
        }
        address wpAddress = address(tranche.position());
        IWrappedPosition wrappedPosition = IWrappedPosition(wpAddress);
        address underlyingAddress = address(wrappedPosition.token());
        address yearnVaultAddress = address(wrappedPosition.vault());
        uint256 vaultQuantity = ERC20(underlyingAddress).balanceOf(yearnVaultAddress);
        if (trancheAccount.quantityTokensHeld > vaultQuantity) {
            trancheAccount.redemptionStatus = TrancheRedemptionStatus.REDEMPTION_FAILED;
            return (false, 'VAULT_BALANCE');
        }
        return (true, '');
    }
}