pragma solidity 0.6.9;
pragma experimental ABIEncoderV2;
library LibRichErrorsV06 { bytes4 internal constant STANDARD_ERROR_SELECTOR = 0x08c379a0; function StandardError(string memory message) internal pure returns (bytes memory) { return abi.encodeWithSelector( STANDARD_ERROR_SELECTOR, bytes(message) ); } function rrevert(bytes memory errorData) internal pure { assembly { revert(add(errorData, 0x20), mload(errorData)) } } } library LibBytesRichErrorsV06 { enum InvalidByteOperationErrorCodes { FromLessThanOrEqualsToRequired, ToLessThanOrEqualsLengthRequired, LengthGreaterThanZeroRequired, LengthGreaterThanOrEqualsFourRequired, LengthGreaterThanOrEqualsTwentyRequired, LengthGreaterThanOrEqualsThirtyTwoRequired, LengthGreaterThanOrEqualsNestedBytesLengthRequired, DestinationLengthGreaterThanOrEqualSourceLengthRequired } bytes4 internal constant INVALID_BYTE_OPERATION_ERROR_SELECTOR = 0x28006595; function InvalidByteOperationError( InvalidByteOperationErrorCodes errorCode, uint256 offset, uint256 required ) internal pure returns (bytes memory) { return abi.encodeWithSelector( INVALID_BYTE_OPERATION_ERROR_SELECTOR, errorCode, offset, required ); } } library LibBytesV06 { using LibBytesV06 for bytes; function rawAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := input } return memoryAddress; } function contentAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := add(input, 32) } return memoryAddress; } function memCopy( uint256 dest, uint256 source, uint256 length ) internal pure { if (length < 32) { assembly { let mask := sub(exp(256, sub(32, length)), 1) let s := and(mload(source), not(mask)) let d := and(mload(dest), mask) mstore(dest, or(s, d)) } } else { if (source == dest) { return; } if (source > dest) { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let last := mload(sEnd) for {} lt(source, sEnd) {} { mstore(dest, mload(source)) source := add(source, 32) dest := add(dest, 32) } mstore(dEnd, last) } } else { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let first := mload(source) for {} slt(dest, dEnd) {} { mstore(dEnd, mload(sEnd)) sEnd := sub(sEnd, 32) dEnd := sub(dEnd, 32) } mstore(dest, first) } } } } function slice( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { if (from > to) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.FromLessThanOrEqualsToRequired, from, to )); } if (to > b.length) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.ToLessThanOrEqualsLengthRequired, to, b.length )); } result = new bytes(to - from); memCopy( result.contentAddress(), b.contentAddress() + from, result.length ); return result; } function sliceDestructive( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { if (from > to) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.FromLessThanOrEqualsToRequired, from, to )); } if (to > b.length) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.ToLessThanOrEqualsLengthRequired, to, b.length )); } assembly { result := add(b, from) mstore(result, sub(to, from)) } return result; } function popLastByte(bytes memory b) internal pure returns (bytes1 result) { if (b.length == 0) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanZeroRequired, b.length, 0 )); } result = b[b.length - 1]; assembly { let newLen := sub(mload(b), 1) mstore(b, newLen) } return result; } function equals( bytes memory lhs, bytes memory rhs ) internal pure returns (bool equal) { return lhs.length == rhs.length && keccak256(lhs) == keccak256(rhs); } function readAddress( bytes memory b, uint256 index ) internal pure returns (address result) { if (b.length < index + 20) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsTwentyRequired, b.length, index + 20 )); } index += 20; assembly { result := and(mload(add(b, index)), 0xffffffffffffffffffffffffffffffffffffffff) } return result; } function writeAddress( bytes memory b, uint256 index, address input ) internal pure { if (b.length < index + 20) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsTwentyRequired, b.length, index + 20 )); } index += 20; assembly { let neighbors := and( mload(add(b, index)), 0xffffffffffffffffffffffff0000000000000000000000000000000000000000 ) input := and(input, 0xffffffffffffffffffffffffffffffffffffffff) mstore(add(b, index), xor(input, neighbors)) } } function readBytes32( bytes memory b, uint256 index ) internal pure returns (bytes32 result) { if (b.length < index + 32) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsThirtyTwoRequired, b.length, index + 32 )); } index += 32; assembly { result := mload(add(b, index)) } return result; } function writeBytes32( bytes memory b, uint256 index, bytes32 input ) internal pure { if (b.length < index + 32) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsThirtyTwoRequired, b.length, index + 32 )); } index += 32; assembly { mstore(add(b, index), input) } } function readUint256( bytes memory b, uint256 index ) internal pure returns (uint256 result) { result = uint256(readBytes32(b, index)); return result; } function writeUint256( bytes memory b, uint256 index, uint256 input ) internal pure { writeBytes32(b, index, bytes32(input)); } function readBytes4( bytes memory b, uint256 index ) internal pure returns (bytes4 result) { if (b.length < index + 4) { LibRichErrorsV06.rrevert(LibBytesRichErrorsV06.InvalidByteOperationError( LibBytesRichErrorsV06.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsFourRequired, b.length, index + 4 )); } index += 32; assembly { result := mload(add(b, index)) result := and(result, 0xFFFFFFFF00000000000000000000000000000000000000000000000000000000) } return result; } function writeLength(bytes memory b, uint256 length) internal pure { assembly { mstore(b, length) } } } library LibSafeMathRichErrorsV06 { bytes4 internal constant UINT256_BINOP_ERROR_SELECTOR = 0xe946c1bb; bytes4 internal constant UINT256_DOWNCAST_ERROR_SELECTOR = 0xc996af7b; enum BinOpErrorCodes { ADDITION_OVERFLOW, MULTIPLICATION_OVERFLOW, SUBTRACTION_UNDERFLOW, DIVISION_BY_ZERO } enum DowncastErrorCodes { VALUE_TOO_LARGE_TO_DOWNCAST_TO_UINT32, VALUE_TOO_LARGE_TO_DOWNCAST_TO_UINT64, VALUE_TOO_LARGE_TO_DOWNCAST_TO_UINT96 } function Uint256BinOpError( BinOpErrorCodes errorCode, uint256 a, uint256 b ) internal pure returns (bytes memory) { return abi.encodeWithSelector( UINT256_BINOP_ERROR_SELECTOR, errorCode, a, b ); } function Uint256DowncastError( DowncastErrorCodes errorCode, uint256 a ) internal pure returns (bytes memory) { return abi.encodeWithSelector( UINT256_DOWNCAST_ERROR_SELECTOR, errorCode, a ); } } library LibSafeMathV06 { function safeMul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; if (c / a != b) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.MULTIPLICATION_OVERFLOW, a, b )); } return c; } function safeDiv(uint256 a, uint256 b) internal pure returns (uint256) { if (b == 0) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.DIVISION_BY_ZERO, a, b )); } uint256 c = a / b; return c; } function safeSub(uint256 a, uint256 b) internal pure returns (uint256) { if (b > a) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.SUBTRACTION_UNDERFLOW, a, b )); } return a - b; } function safeAdd(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; if (c < a) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.ADDITION_OVERFLOW, a, b )); } return c; } function max256(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min256(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function safeMul128(uint128 a, uint128 b) internal pure returns (uint128) { if (a == 0) { return 0; } uint128 c = a * b; if (c / a != b) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.MULTIPLICATION_OVERFLOW, a, b )); } return c; } function safeDiv128(uint128 a, uint128 b) internal pure returns (uint128) { if (b == 0) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.DIVISION_BY_ZERO, a, b )); } uint128 c = a / b; return c; } function safeSub128(uint128 a, uint128 b) internal pure returns (uint128) { if (b > a) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.SUBTRACTION_UNDERFLOW, a, b )); } return a - b; } function safeAdd128(uint128 a, uint128 b) internal pure returns (uint128) { uint128 c = a + b; if (c < a) { LibRichErrorsV06.rrevert(LibSafeMathRichErrorsV06.Uint256BinOpError( LibSafeMathRichErrorsV06.BinOpErrorCodes.ADDITION_OVERFLOW, a, b )); } return c; } function max128(uint128 a, uint128 b) internal pure returns (uint128) { return a >= b ? a : b; } function min128(uint128 a, uint128 b) internal pure returns (uint128) { return a < b ? a : b; } } library LibMetaTransactionsRichErrors { function InvalidMetaTransactionsArrayLengthsError( uint256 mtxCount, uint256 signatureCount ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("InvalidMetaTransactionsArrayLengthsError(uint256,uint256)")), mtxCount, signatureCount ); } function MetaTransactionUnsupportedFunctionError( bytes32 mtxHash, bytes4 selector ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionUnsupportedFunctionError(bytes32,bytes4)")), mtxHash, selector ); } function MetaTransactionWrongSenderError( bytes32 mtxHash, address sender, address expectedSender ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionWrongSenderError(bytes32,address,address)")), mtxHash, sender, expectedSender ); } function MetaTransactionExpiredError( bytes32 mtxHash, uint256 time, uint256 expirationTime ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionExpiredError(bytes32,uint256,uint256)")), mtxHash, time, expirationTime ); } function MetaTransactionGasPriceError( bytes32 mtxHash, uint256 gasPrice, uint256 minGasPrice, uint256 maxGasPrice ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionGasPriceError(bytes32,uint256,uint256,uint256)")), mtxHash, gasPrice, minGasPrice, maxGasPrice ); } function MetaTransactionInsufficientEthError( bytes32 mtxHash, uint256 ethBalance, uint256 ethRequired ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionInsufficientEthError(bytes32,uint256,uint256)")), mtxHash, ethBalance, ethRequired ); } function MetaTransactionInvalidSignatureError( bytes32 mtxHash, bytes memory signature, bytes memory errData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionInvalidSignatureError(bytes32,bytes,bytes)")), mtxHash, signature, errData ); } function MetaTransactionAlreadyExecutedError( bytes32 mtxHash, uint256 executedBlockNumber ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionAlreadyExecutedError(bytes32,uint256)")), mtxHash, executedBlockNumber ); } function MetaTransactionCallFailedError( bytes32 mtxHash, bytes memory callData, bytes memory returnData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MetaTransactionCallFailedError(bytes32,bytes,bytes)")), mtxHash, callData, returnData ); } } library LibCommonRichErrors { function OnlyCallableBySelfError(address sender) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("OnlyCallableBySelfError(address)")), sender ); } function IllegalReentrancyError(bytes4 selector, uint256 reentrancyFlags) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("IllegalReentrancyError(bytes4,uint256)")), selector, reentrancyFlags ); } } library LibOwnableRichErrors { function OnlyOwnerError( address sender, address owner ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("OnlyOwnerError(address,address)")), sender, owner ); } function TransferOwnerToZeroError() internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("TransferOwnerToZeroError()")) ); } function MigrateCallFailedError(address target, bytes memory resultData) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("MigrateCallFailedError(address,bytes)")), target, resultData ); } } interface IOwnableV06 { event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function transferOwnership(address newOwner) external; function owner() external view returns (address ownerAddress); }   interface IOwnableFeature is IOwnableV06 { event Migrated(address caller, address migrator, address newOwner); function migrate(address target, bytes calldata data, address newOwner) external; }   interface ISimpleFunctionRegistryFeature { event ProxyFunctionUpdated(bytes4 indexed selector, address oldImpl, address newImpl); function rollback(bytes4 selector, address targetImpl) external; function extend(bytes4 selector, address impl) external; function getRollbackLength(bytes4 selector) external view returns (uint256 rollbackLength); function getRollbackEntryAtIndex(bytes4 selector, uint256 idx) external view returns (address impl); }   abstract contract FixinCommon { using LibRichErrorsV06 for bytes; address internal immutable _implementation; modifier onlySelf() virtual { if (msg.sender != address(this)) { LibCommonRichErrors.OnlyCallableBySelfError(msg.sender).rrevert(); } _; } modifier onlyOwner() virtual { { address owner = IOwnableFeature(address(this)).owner(); if (msg.sender != owner) { LibOwnableRichErrors.OnlyOwnerError( msg.sender, owner ).rrevert(); } } _; } constructor() internal { _implementation = address(this); } function _registerFeatureFunction(bytes4 selector) internal { ISimpleFunctionRegistryFeature(address(this)).extend(selector, _implementation); } function _encodeVersion(uint32 major, uint32 minor, uint32 revision) internal pure returns (uint256 encodedVersion) { return (uint256(major) << 64) | (uint256(minor) << 32) | uint256(revision); } }   library LibStorage { uint256 private constant STORAGE_SLOT_EXP = 128; enum StorageId { Proxy, SimpleFunctionRegistry, Ownable, TokenSpender, TransformERC20, MetaTransactions, ReentrancyGuard, NativeOrders } function getStorageSlot(StorageId storageId) internal pure returns (uint256 slot) { return (uint256(storageId) + 1) << STORAGE_SLOT_EXP; } }   interface IFlashWallet { function executeCall( address payable target, bytes calldata callData, uint256 value ) external payable returns (bytes memory resultData); function executeDelegateCall( address payable target, bytes calldata callData ) external payable returns (bytes memory resultData); receive() external payable; function owner() external view returns (address owner_); }   library LibReentrancyGuardStorage { struct Storage { uint256 reentrancyFlags; } function getStorage() internal pure returns (Storage storage stor) { uint256 storageSlot = LibStorage.getStorageSlot( LibStorage.StorageId.ReentrancyGuard ); assembly { stor_slot := storageSlot } } }   abstract contract FixinReentrancyGuard { using LibRichErrorsV06 for bytes; using LibBytesV06 for bytes; uint256 constant internal REENTRANCY_MTX = 0x1; modifier nonReentrant(uint256 reentrancyFlags) virtual { LibReentrancyGuardStorage.Storage storage stor = LibReentrancyGuardStorage.getStorage(); { uint256 currentFlags = stor.reentrancyFlags; if ((currentFlags & reentrancyFlags) != 0) { LibCommonRichErrors.IllegalReentrancyError( msg.data.readBytes4(0), reentrancyFlags ).rrevert(); } stor.reentrancyFlags = currentFlags | reentrancyFlags; } _; stor.reentrancyFlags = stor.reentrancyFlags & (~reentrancyFlags); } } interface IERC20TokenV06 { event Transfer( address indexed from, address indexed to, uint256 value ); event Approval( address indexed owner, address indexed spender, uint256 value ); function transfer(address to, uint256 value) external returns (bool); function transferFrom( address from, address to, uint256 value ) external returns (bool); function approve(address spender, uint256 value) external returns (bool); function totalSupply() external view returns (uint256); function balanceOf(address owner) external view returns (uint256); function allowance(address owner, address spender) external view returns (uint256); function decimals() external view returns (uint8); } interface IEtherTokenV06 is IERC20TokenV06 { function deposit() external payable; function withdraw(uint256 amount) external; }   interface ITokenSpenderFeature { function _spendERC20Tokens( IERC20TokenV06 token, address owner, address to, uint256 amount ) external; function getSpendableERC20BalanceOf(IERC20TokenV06 token, address owner) external view returns (uint256 amount); function getAllowanceTarget() external view returns (address target); } library LibSpenderRichErrors { function SpenderERC20TransferFromFailedError( address token, address owner, address to, uint256 amount, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("SpenderERC20TransferFromFailedError(address,address,address,uint256,bytes)")), token, owner, to, amount, errorData ); } } interface IAuthorizableV06 is IOwnableV06 { event AuthorizedAddressAdded( address indexed target, address indexed caller ); event AuthorizedAddressRemoved( address indexed target, address indexed caller ); function addAuthorizedAddress(address target) external; function removeAuthorizedAddress(address target) external; function removeAuthorizedAddressAtIndex( address target, uint256 index ) external; function getAuthorizedAddresses() external view returns (address[] memory authorizedAddresses); function authorized(address addr) external view returns (bool isAuthorized); function authorities(uint256 idx) external view returns (address addr); } library LibAuthorizableRichErrorsV06 { bytes4 internal constant AUTHORIZED_ADDRESS_MISMATCH_ERROR_SELECTOR = 0x140a84db; bytes4 internal constant INDEX_OUT_OF_BOUNDS_ERROR_SELECTOR = 0xe9f83771; bytes4 internal constant SENDER_NOT_AUTHORIZED_ERROR_SELECTOR = 0xb65a25b9; bytes4 internal constant TARGET_ALREADY_AUTHORIZED_ERROR_SELECTOR = 0xde16f1a0; bytes4 internal constant TARGET_NOT_AUTHORIZED_ERROR_SELECTOR = 0xeb5108a2; bytes internal constant ZERO_CANT_BE_AUTHORIZED_ERROR_BYTES = hex"57654fe4"; function AuthorizedAddressMismatchError( address authorized, address target ) internal pure returns (bytes memory) { return abi.encodeWithSelector( AUTHORIZED_ADDRESS_MISMATCH_ERROR_SELECTOR, authorized, target ); } function IndexOutOfBoundsError( uint256 index, uint256 length ) internal pure returns (bytes memory) { return abi.encodeWithSelector( INDEX_OUT_OF_BOUNDS_ERROR_SELECTOR, index, length ); } function SenderNotAuthorizedError(address sender) internal pure returns (bytes memory) { return abi.encodeWithSelector( SENDER_NOT_AUTHORIZED_ERROR_SELECTOR, sender ); } function TargetAlreadyAuthorizedError(address target) internal pure returns (bytes memory) { return abi.encodeWithSelector( TARGET_ALREADY_AUTHORIZED_ERROR_SELECTOR, target ); } function TargetNotAuthorizedError(address target) internal pure returns (bytes memory) { return abi.encodeWithSelector( TARGET_NOT_AUTHORIZED_ERROR_SELECTOR, target ); } function ZeroCantBeAuthorizedError() internal pure returns (bytes memory) { return ZERO_CANT_BE_AUTHORIZED_ERROR_BYTES; } } library LibOwnableRichErrorsV06 { bytes4 internal constant ONLY_OWNER_ERROR_SELECTOR = 0x1de45ad1; bytes internal constant TRANSFER_OWNER_TO_ZERO_ERROR_BYTES = hex"e69edc3e"; function OnlyOwnerError( address sender, address owner ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ONLY_OWNER_ERROR_SELECTOR, sender, owner ); } function TransferOwnerToZeroError() internal pure returns (bytes memory) { return TRANSFER_OWNER_TO_ZERO_ERROR_BYTES; } } contract OwnableV06 is IOwnableV06 { address public override owner; constructor() public { owner = msg.sender; } modifier onlyOwner() { _assertSenderIsOwner(); _; } function transferOwnership(address newOwner) public override onlyOwner { if (newOwner == address(0)) { LibRichErrorsV06.rrevert(LibOwnableRichErrorsV06.TransferOwnerToZeroError()); } else { owner = newOwner; emit OwnershipTransferred(msg.sender, newOwner); } } function _assertSenderIsOwner() internal view { if (msg.sender != owner) { LibRichErrorsV06.rrevert(LibOwnableRichErrorsV06.OnlyOwnerError( msg.sender, owner )); } } } contract AuthorizableV06 is OwnableV06, IAuthorizableV06 { modifier onlyAuthorized { _assertSenderIsAuthorized(); _; } mapping (address => bool) public override authorized; address[] public override authorities; constructor() public OwnableV06() {} function addAuthorizedAddress(address target) external override onlyOwner { _addAuthorizedAddress(target); } function removeAuthorizedAddress(address target) external override onlyOwner { if (!authorized[target]) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.TargetNotAuthorizedError(target)); } for (uint256 i = 0; i < authorities.length; i++) { if (authorities[i] == target) { _removeAuthorizedAddressAtIndex(target, i); break; } } } function removeAuthorizedAddressAtIndex( address target, uint256 index ) external override onlyOwner { _removeAuthorizedAddressAtIndex(target, index); } function getAuthorizedAddresses() external override view returns (address[] memory) { return authorities; } function _assertSenderIsAuthorized() internal view { if (!authorized[msg.sender]) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.SenderNotAuthorizedError(msg.sender)); } } function _addAuthorizedAddress(address target) internal { if (target == address(0)) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.ZeroCantBeAuthorizedError()); } if (authorized[target]) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.TargetAlreadyAuthorizedError(target)); } authorized[target] = true; authorities.push(target); emit AuthorizedAddressAdded(target, msg.sender); } function _removeAuthorizedAddressAtIndex( address target, uint256 index ) internal { if (!authorized[target]) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.TargetNotAuthorizedError(target)); } if (index >= authorities.length) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.IndexOutOfBoundsError( index, authorities.length )); } if (authorities[index] != target) { LibRichErrorsV06.rrevert(LibAuthorizableRichErrorsV06.AuthorizedAddressMismatchError( authorities[index], target )); } delete authorized[target]; authorities[index] = authorities[authorities.length - 1]; authorities.pop(); emit AuthorizedAddressRemoved(target, msg.sender); } } interface IStaking { function joinStakingPoolAsMaker(bytes32) external; function payProtocolFee(address, address, uint256) external payable; }   contract FeeCollector is AuthorizableV06 { receive() external payable { } constructor() public { _addAuthorizedAddress(msg.sender); } function initialize( IEtherTokenV06 weth, IStaking staking, bytes32 poolId ) external onlyAuthorized { weth.approve(address(staking), type(uint256).max); staking.joinStakingPoolAsMaker(poolId); } function convertToWeth( IEtherTokenV06 weth ) external onlyAuthorized { if (address(this).balance > 0) { weth.deposit{value: address(this).balance}(); } } }   abstract contract FixinTokenSpender { using LibRichErrorsV06 for bytes; uint256 constant private ADDRESS_MASK = 0x000000000000000000000000ffffffffffffffffffffffffffffffffffffffff; bytes32 public immutable GREEDY_TOKENS_BLOOM_FILTER; constructor(bytes32 greedyTokensBloomFilter) internal { GREEDY_TOKENS_BLOOM_FILTER = greedyTokensBloomFilter; } function _transferERC20Tokens( IERC20TokenV06 token, address owner, address to, uint256 amount ) internal { bool success; bytes memory revertData; require(address(token) != address(this), "FixinTokenSpender/CANNOT_INVOKE_SELF"); if (_isTokenPossiblyGreedy(token)) { if (token.allowance(owner, address(this)) < amount) { _transferFromLegacyAllowanceTarget( token, owner, to, amount, "" ); return; } } assembly { let ptr := mload(0x40) mstore(ptr, 0x23b872dd00000000000000000000000000000000000000000000000000000000) mstore(add(ptr, 0x04), and(owner, ADDRESS_MASK)) mstore(add(ptr, 0x24), and(to, ADDRESS_MASK)) mstore(add(ptr, 0x44), amount) success := call( gas(), and(token, ADDRESS_MASK), 0, ptr, 0x64, 0, 0 ) let rdsize := returndatasize() returndatacopy(add(ptr, 0x20), 0, rdsize) success := and( success, or( iszero(rdsize), and( iszero(lt(rdsize, 32)), eq(mload(add(ptr, 0x20)), 1) ) ) ) if iszero(success) { mstore(ptr, rdsize) revertData := ptr mstore(0x40, add(add(ptr, 0x20), rdsize)) } } if (!success) { _transferFromLegacyAllowanceTarget( token, owner, to, amount, revertData ); } } function _getSpendableERC20BalanceOf( IERC20TokenV06 token, address owner ) internal view returns (uint256) { return LibSafeMathV06.min256( token.allowance(owner, address(this)), token.balanceOf(owner) ); } function _isTokenPossiblyGreedy(IERC20TokenV06 token) internal view returns (bool isPossiblyGreedy) { bytes32 h; assembly { mstore(0, token) h := or(shl(mod(keccak256(0, 32), 256), 1), shl(mod(token, 256), 1)) } return (h & GREEDY_TOKENS_BLOOM_FILTER) == h; } function _transferFromLegacyAllowanceTarget( IERC20TokenV06 token, address owner, address to, uint256 amount, bytes memory initialRevertData ) private { try ITokenSpenderFeature(address(this))._spendERC20Tokens( token, owner, to, amount ) { } catch (bytes memory revertData) { LibSpenderRichErrors.SpenderERC20TransferFromFailedError( address(token), owner, to, amount, initialRevertData.length != 0 ? initialRevertData : revertData ).rrevert(); } } }   abstract contract FixinEIP712 { bytes32 public immutable EIP712_DOMAIN_SEPARATOR; constructor(address zeroExAddress) internal { { uint256 chainId; assembly { chainId := chainid() } EIP712_DOMAIN_SEPARATOR = keccak256( abi.encode( keccak256( "EIP712Domain(" "string name," "string version," "uint256 chainId," "address verifyingContract" ")" ), keccak256("ZeroEx"), keccak256("1.0.0"), chainId, zeroExAddress ) ); } } function _getEIP712Hash(bytes32 structHash) internal view returns (bytes32 eip712Hash) { return keccak256(abi.encodePacked( hex"1901", EIP712_DOMAIN_SEPARATOR, structHash )); } }   library LibMigrate { bytes4 internal constant MIGRATE_SUCCESS = 0x2c64c5ef; using LibRichErrorsV06 for bytes; function delegatecallMigrateFunction( address target, bytes memory data ) internal { (bool success, bytes memory resultData) = target.delegatecall(data); if (!success || resultData.length != 32 || abi.decode(resultData, (bytes4)) != MIGRATE_SUCCESS) { LibOwnableRichErrors.MigrateCallFailedError(target, resultData).rrevert(); } } }   library LibMetaTransactionsStorage { struct Storage { mapping (bytes32 => uint256) mtxHashToExecutedBlockNumber; } function getStorage() internal pure returns (Storage storage stor) { uint256 storageSlot = LibStorage.getStorageSlot( LibStorage.StorageId.MetaTransactions ); assembly { stor_slot := storageSlot } } } library LibSignatureRichErrors { enum SignatureValidationErrorCodes { ALWAYS_INVALID, INVALID_LENGTH, UNSUPPORTED, ILLEGAL, WRONG_SIGNER, BAD_SIGNATURE_DATA } function SignatureValidationError( SignatureValidationErrorCodes code, bytes32 hash, address signerAddress, bytes memory signature ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("SignatureValidationError(uint8,bytes32,address,bytes)")), code, hash, signerAddress, signature ); } function SignatureValidationError( SignatureValidationErrorCodes code, bytes32 hash ) internal pure returns (bytes memory) { return abi.encodeWithSelector( bytes4(keccak256("SignatureValidationError(uint8,bytes32)")), code, hash ); } }   library LibSignature { using LibRichErrorsV06 for bytes; uint256 private constant ETH_SIGN_HASH_PREFIX = 0x19457468657265756d205369676e6564204d6573736167653a0a333200000000; uint256 private constant ECDSA_SIGNATURE_R_LIMIT = uint256(0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141); uint256 private constant ECDSA_SIGNATURE_S_LIMIT = ECDSA_SIGNATURE_R_LIMIT / 2 + 1; enum SignatureType { ILLEGAL, INVALID, EIP712, ETHSIGN } struct Signature { SignatureType signatureType; uint8 v; bytes32 r; bytes32 s; } function getSignerOfHash( bytes32 hash, Signature memory signature ) internal pure returns (address recovered) { _validateHashCompatibleSignature(hash, signature); if (signature.signatureType == SignatureType.EIP712) { recovered = ecrecover( hash, signature.v, signature.r, signature.s ); } else if (signature.signatureType == SignatureType.ETHSIGN) { bytes32 ethSignHash; assembly { mstore(0, ETH_SIGN_HASH_PREFIX) mstore(28, hash) ethSignHash := keccak256(0, 60) } recovered = ecrecover( ethSignHash, signature.v, signature.r, signature.s ); } if (recovered == address(0)) { LibSignatureRichErrors.SignatureValidationError( LibSignatureRichErrors.SignatureValidationErrorCodes.BAD_SIGNATURE_DATA, hash ).rrevert(); } } function _validateHashCompatibleSignature( bytes32 hash, Signature memory signature ) private pure { if (uint256(signature.r) >= ECDSA_SIGNATURE_R_LIMIT || uint256(signature.s) >= ECDSA_SIGNATURE_S_LIMIT) { LibSignatureRichErrors.SignatureValidationError( LibSignatureRichErrors.SignatureValidationErrorCodes.BAD_SIGNATURE_DATA, hash ).rrevert(); } if (signature.signatureType == SignatureType.ILLEGAL) { LibSignatureRichErrors.SignatureValidationError( LibSignatureRichErrors.SignatureValidationErrorCodes.ILLEGAL, hash ).rrevert(); } if (signature.signatureType == SignatureType.INVALID) { LibSignatureRichErrors.SignatureValidationError( LibSignatureRichErrors.SignatureValidationErrorCodes.ALWAYS_INVALID, hash ).rrevert(); } } }   interface IMetaTransactionsFeature { struct MetaTransactionData { address payable signer; address sender; uint256 minGasPrice; uint256 maxGasPrice; uint256 expirationTimeSeconds; uint256 salt; bytes callData; uint256 value; IERC20TokenV06 feeToken; uint256 feeAmount; } event MetaTransactionExecuted( bytes32 hash, bytes4 indexed selector, address signer, address sender ); function executeMetaTransaction( MetaTransactionData calldata mtx, LibSignature.Signature calldata signature ) external payable returns (bytes memory returnResult); function batchExecuteMetaTransactions( MetaTransactionData[] calldata mtxs, LibSignature.Signature[] calldata signatures ) external payable returns (bytes[] memory returnResults); function _executeMetaTransaction( address sender, MetaTransactionData memory mtx, LibSignature.Signature memory signature ) external payable returns (bytes memory returnResult); function getMetaTransactionExecutedBlock(MetaTransactionData calldata mtx) external view returns (uint256 blockNumber); function getMetaTransactionHashExecutedBlock(bytes32 mtxHash) external view returns (uint256 blockNumber); function getMetaTransactionHash(MetaTransactionData calldata mtx) external view returns (bytes32 mtxHash); }   interface IERC20Transformer { struct TransformContext { address payable sender; address payable taker; bytes data; } function transform(TransformContext calldata context) external returns (bytes4 success); }   interface ITransformERC20Feature { struct Transformation { uint32 deploymentNonce; bytes data; } struct TransformERC20Args { address payable taker; IERC20TokenV06 inputToken; IERC20TokenV06 outputToken; uint256 inputTokenAmount; uint256 minOutputTokenAmount; Transformation[] transformations; } event TransformedERC20( address indexed taker, address inputToken, address outputToken, uint256 inputTokenAmount, uint256 outputTokenAmount ); event TransformerDeployerUpdated(address transformerDeployer); event QuoteSignerUpdated(address quoteSigner); function setTransformerDeployer(address transformerDeployer) external; function setQuoteSigner(address quoteSigner) external; function createTransformWallet() external returns (IFlashWallet wallet); function transformERC20( IERC20TokenV06 inputToken, IERC20TokenV06 outputToken, uint256 inputTokenAmount, uint256 minOutputTokenAmount, Transformation[] calldata transformations ) external payable returns (uint256 outputTokenAmount); function _transformERC20(TransformERC20Args calldata args) external payable returns (uint256 outputTokenAmount); function getTransformWallet() external view returns (IFlashWallet wallet); function getTransformerDeployer() external view returns (address deployer); function getQuoteSigner() external view returns (address signer); }   interface ISignatureValidatorFeature { enum SignatureType { Illegal, Invalid, EIP712, EthSign, NSignatureTypes } function validateHashSignature( bytes32 hash, address signer, bytes calldata signature ) external view; function isValidHashSignature( bytes32 hash, address signer, bytes calldata signature ) external view returns (bool isValid); }   interface IFeature { function FEATURE_NAME() external view returns (string memory name); function FEATURE_VERSION() external view returns (uint256 version); }   library LibNativeOrder { enum OrderStatus { INVALID, FILLABLE, FILLED, CANCELLED, EXPIRED } struct LimitOrder { IERC20TokenV06 makerToken; IERC20TokenV06 takerToken; uint128 makerAmount; uint128 takerAmount; uint128 takerTokenFeeAmount; address maker; address taker; address sender; address feeRecipient; bytes32 pool; uint64 expiry; uint256 salt; } struct RfqOrder { IERC20TokenV06 makerToken; IERC20TokenV06 takerToken; uint128 makerAmount; uint128 takerAmount; address maker; address taker; address txOrigin; bytes32 pool; uint64 expiry; uint256 salt; } struct OrderInfo { bytes32 orderHash; OrderStatus status; uint128 takerTokenFilledAmount; } uint256 private constant UINT_128_MASK = (1 << 128) - 1; uint256 private constant UINT_64_MASK = (1 << 64) - 1; uint256 private constant ADDRESS_MASK = (1 << 160) - 1; uint256 private constant _LIMIT_ORDER_TYPEHASH = 0xce918627cb55462ddbb85e73de69a8b322f2bc88f4507c52fcad6d4c33c29d49; uint256 private constant _RFQ_ORDER_TYPEHASH = 0xe593d3fdfa8b60e5e17a1b2204662ecbe15c23f2084b9ad5bae40359540a7da9; function getLimitOrderStructHash(LimitOrder memory order) internal pure returns (bytes32 structHash) { assembly { let mem := mload(0x40) mstore(mem, _LIMIT_ORDER_TYPEHASH) mstore(add(mem, 0x20), and(ADDRESS_MASK, mload(order))) mstore(add(mem, 0x40), and(ADDRESS_MASK, mload(add(order, 0x20)))) mstore(add(mem, 0x60), and(UINT_128_MASK, mload(add(order, 0x40)))) mstore(add(mem, 0x80), and(UINT_128_MASK, mload(add(order, 0x60)))) mstore(add(mem, 0xA0), and(UINT_128_MASK, mload(add(order, 0x80)))) mstore(add(mem, 0xC0), and(ADDRESS_MASK, mload(add(order, 0xA0)))) mstore(add(mem, 0xE0), and(ADDRESS_MASK, mload(add(order, 0xC0)))) mstore(add(mem, 0x100), and(ADDRESS_MASK, mload(add(order, 0xE0)))) mstore(add(mem, 0x120), and(ADDRESS_MASK, mload(add(order, 0x100)))) mstore(add(mem, 0x140), mload(add(order, 0x120))) mstore(add(mem, 0x160), and(UINT_64_MASK, mload(add(order, 0x140)))) mstore(add(mem, 0x180), mload(add(order, 0x160))) structHash := keccak256(mem, 0x1A0) } } function getRfqOrderStructHash(RfqOrder memory order) internal pure returns (bytes32 structHash) { assembly { let mem := mload(0x40) mstore(mem, _RFQ_ORDER_TYPEHASH) mstore(add(mem, 0x20), and(ADDRESS_MASK, mload(order))) mstore(add(mem, 0x40), and(ADDRESS_MASK, mload(add(order, 0x20)))) mstore(add(mem, 0x60), and(UINT_128_MASK, mload(add(order, 0x40)))) mstore(add(mem, 0x80), and(UINT_128_MASK, mload(add(order, 0x60)))) mstore(add(mem, 0xA0), and(ADDRESS_MASK, mload(add(order, 0x80)))) mstore(add(mem, 0xC0), and(ADDRESS_MASK, mload(add(order, 0xA0)))) mstore(add(mem, 0xE0), and(ADDRESS_MASK, mload(add(order, 0xC0)))) mstore(add(mem, 0x100), mload(add(order, 0xE0))) mstore(add(mem, 0x120), and(UINT_64_MASK, mload(add(order, 0x100)))) mstore(add(mem, 0x140), mload(add(order, 0x120))) structHash := keccak256(mem, 0x160) } } }   interface INativeOrdersFeature { event LimitOrderFilled( bytes32 orderHash, address maker, address taker, address feeRecipient, address makerToken, address takerToken, uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount, uint128 takerTokenFeeFilledAmount, uint256 protocolFeePaid, bytes32 pool ); event RfqOrderFilled( bytes32 orderHash, address maker, address taker, address makerToken, address takerToken, uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount, bytes32 pool ); event OrderCancelled( bytes32 orderHash, address maker ); event PairCancelledLimitOrders( address maker, address makerToken, address takerToken, uint256 minValidSalt ); event PairCancelledRfqOrders( address maker, address makerToken, address takerToken, uint256 minValidSalt ); event RfqOrderOriginsAllowed( address origin, address[] addrs, bool allowed ); function transferProtocolFeesForPools(bytes32[] calldata poolIds) external; function fillLimitOrder( LibNativeOrder.LimitOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount ) external payable returns (uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount); function fillRfqOrder( LibNativeOrder.RfqOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount ) external returns (uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount); function fillOrKillLimitOrder( LibNativeOrder.LimitOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount ) external payable returns (uint128 makerTokenFilledAmount); function fillOrKillRfqOrder( LibNativeOrder.RfqOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount ) external returns (uint128 makerTokenFilledAmount); function _fillLimitOrder( LibNativeOrder.LimitOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount, address taker, address sender ) external payable returns (uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount); function _fillRfqOrder( LibNativeOrder.RfqOrder calldata order, LibSignature.Signature calldata signature, uint128 takerTokenFillAmount, address taker ) external returns (uint128 takerTokenFilledAmount, uint128 makerTokenFilledAmount); function cancelLimitOrder(LibNativeOrder.LimitOrder calldata order) external; function cancelRfqOrder(LibNativeOrder.RfqOrder calldata order) external; function registerAllowedRfqOrigins(address[] memory origins, bool allowed) external; function batchCancelLimitOrders(LibNativeOrder.LimitOrder[] calldata orders) external; function batchCancelRfqOrders(LibNativeOrder.RfqOrder[] calldata orders) external; function cancelPairLimitOrders( IERC20TokenV06 makerToken, IERC20TokenV06 takerToken, uint256 minValidSalt ) external; function batchCancelPairLimitOrders( IERC20TokenV06[] calldata makerTokens, IERC20TokenV06[] calldata takerTokens, uint256[] calldata minValidSalts ) external; function cancelPairRfqOrders( IERC20TokenV06 makerToken, IERC20TokenV06 takerToken, uint256 minValidSalt ) external; function batchCancelPairRfqOrders( IERC20TokenV06[] calldata makerTokens, IERC20TokenV06[] calldata takerTokens, uint256[] calldata minValidSalts ) external; function getLimitOrderInfo(LibNativeOrder.LimitOrder calldata order) external view returns (LibNativeOrder.OrderInfo memory orderInfo); function getRfqOrderInfo(LibNativeOrder.RfqOrder calldata order) external view returns (LibNativeOrder.OrderInfo memory orderInfo); function getLimitOrderHash(LibNativeOrder.LimitOrder calldata order) external view returns (bytes32 orderHash); function getRfqOrderHash(LibNativeOrder.RfqOrder calldata order) external view returns (bytes32 orderHash); function getProtocolFeeMultiplier() external view returns (uint32 multiplier); }















contract MetaTransactionsFeature is
    IFeature,
    IMetaTransactionsFeature,
    FixinCommon,
    FixinReentrancyGuard,
    FixinEIP712,
    FixinTokenSpender
{
    using LibBytesV06 for bytes;
    using LibRichErrorsV06 for bytes;
    struct ExecuteState {
        address sender;
        bytes32 hash;
        MetaTransactionData mtx;
        LibSignature.Signature signature;
        bytes4 selector;
        uint256 selfBalance;
        uint256 executedBlockNumber;
    }
    struct ExternalTransformERC20Args {
        IERC20TokenV06 inputToken;
        IERC20TokenV06 outputToken;
        uint256 inputTokenAmount;
        uint256 minOutputTokenAmount;
        ITransformERC20Feature.Transformation[] transformations;
    }
    string public constant override FEATURE_NAME = "MetaTransactions";
    uint256 public immutable override FEATURE_VERSION = _encodeVersion(1, 1, 0);
    bytes32 public immutable MTX_EIP712_TYPEHASH = keccak256(
        "MetaTransactionData("
            "address signer,"
            "address sender,"
            "uint256 minGasPrice,"
            "uint256 maxGasPrice,"
            "uint256 expirationTimeSeconds,"
            "uint256 salt,"
            "bytes callData,"
            "uint256 value,"
            "address feeToken,"
            "uint256 feeAmount"
        ")"
    );
    modifier refundsAttachedEth() {
        _;
        uint256 remainingBalance =
            LibSafeMathV06.min256(msg.value, address(this).balance);
        if (remainingBalance > 0) {
            msg.sender.transfer(remainingBalance);
        }
    }
    constructor(address zeroExAddress, bytes32 greedyTokensBloomFilter)
        public
        FixinCommon()
        FixinEIP712(zeroExAddress)
        FixinTokenSpender(greedyTokensBloomFilter)
    {
    }
    function migrate()
        external
        returns (bytes4 success)
    {
        _registerFeatureFunction(this.executeMetaTransaction.selector);
        _registerFeatureFunction(this.batchExecuteMetaTransactions.selector);
        _registerFeatureFunction(this._executeMetaTransaction.selector);
        _registerFeatureFunction(this.getMetaTransactionExecutedBlock.selector);
        _registerFeatureFunction(this.getMetaTransactionHashExecutedBlock.selector);
        _registerFeatureFunction(this.getMetaTransactionHash.selector);
        return LibMigrate.MIGRATE_SUCCESS;
    }
    function executeMetaTransaction(
        MetaTransactionData memory mtx,
        LibSignature.Signature memory signature
    )
        public
        payable
        override
        nonReentrant(REENTRANCY_MTX)
        refundsAttachedEth
        returns (bytes memory returnResult)
    {
        ExecuteState memory state;
        state.sender = msg.sender;
        state.mtx = mtx;
        state.hash = getMetaTransactionHash(mtx);
        state.signature = signature;
        returnResult = _executeMetaTransactionPrivate(state);
    }
    function batchExecuteMetaTransactions(
        MetaTransactionData[] memory mtxs,
        LibSignature.Signature[] memory signatures
    )
        public
        payable
        override
        nonReentrant(REENTRANCY_MTX)
        refundsAttachedEth
        returns (bytes[] memory returnResults)
    {
        if (mtxs.length != signatures.length) {
            LibMetaTransactionsRichErrors.InvalidMetaTransactionsArrayLengthsError(
                mtxs.length,
                signatures.length
            ).rrevert();
        }
        returnResults = new bytes[](mtxs.length);
        for (uint256 i = 0; i < mtxs.length; ++i) {
            ExecuteState memory state;
            state.sender = msg.sender;
            state.mtx = mtxs[i];
            state.hash = getMetaTransactionHash(mtxs[i]);
            state.signature = signatures[i];
            returnResults[i] = _executeMetaTransactionPrivate(state);
        }
    }
    function _executeMetaTransaction(
        address sender,
        MetaTransactionData memory mtx,
        LibSignature.Signature memory signature
    )
        public
        payable
        override
        onlySelf
        returns (bytes memory returnResult)
    {
        ExecuteState memory state;
        state.sender = sender;
        state.mtx = mtx;
        state.hash = getMetaTransactionHash(mtx);
        state.signature = signature;
        return _executeMetaTransactionPrivate(state);
    }
    function getMetaTransactionExecutedBlock(MetaTransactionData memory mtx)
        public
        override
        view
        returns (uint256 blockNumber)
    {
        return getMetaTransactionHashExecutedBlock(getMetaTransactionHash(mtx));
    }
    function getMetaTransactionHashExecutedBlock(bytes32 mtxHash)
        public
        override
        view
        returns (uint256 blockNumber)
    {
        return LibMetaTransactionsStorage.getStorage().mtxHashToExecutedBlockNumber[mtxHash];
    }
    function getMetaTransactionHash(MetaTransactionData memory mtx)
        public
        override
        view
        returns (bytes32 mtxHash)
    {
        return _getEIP712Hash(keccak256(abi.encode(
            MTX_EIP712_TYPEHASH,
            mtx.signer,
            mtx.sender,
            mtx.minGasPrice,
            mtx.maxGasPrice,
            mtx.expirationTimeSeconds,
            mtx.salt,
            keccak256(mtx.callData),
            mtx.value,
            mtx.feeToken,
            mtx.feeAmount
        )));
    }
    function _executeMetaTransactionPrivate(ExecuteState memory state)
        private
        returns (bytes memory returnResult)
    {
        _validateMetaTransaction(state);
        LibMetaTransactionsStorage.getStorage()
            .mtxHashToExecutedBlockNumber[state.hash] = block.number;
        if (state.mtx.feeAmount > 0) {
            _transferERC20Tokens(
                state.mtx.feeToken,
                state.mtx.signer,
                state.sender,
                state.mtx.feeAmount
            );
        }
        state.selector = state.mtx.callData.readBytes4(0);
        if (state.selector == ITransformERC20Feature.transformERC20.selector) {
            returnResult = _executeTransformERC20Call(state);
        } else if (state.selector == INativeOrdersFeature.fillLimitOrder.selector) {
            returnResult = _executeFillLimitOrderCall(state);
        } else if (state.selector == INativeOrdersFeature.fillRfqOrder.selector) {
            returnResult = _executeFillRfqOrderCall(state);
        } else {
            LibMetaTransactionsRichErrors
                .MetaTransactionUnsupportedFunctionError(state.hash, state.selector)
                .rrevert();
        }
        emit MetaTransactionExecuted(
            state.hash,
            state.selector,
            state.mtx.signer,
            state.mtx.sender
        );
    }
    function _validateMetaTransaction(ExecuteState memory state)
        private
        view
    {
        if (state.mtx.sender != address(0) && state.mtx.sender != state.sender) {
            LibMetaTransactionsRichErrors
                .MetaTransactionWrongSenderError(
                    state.hash,
                    state.sender,
                    state.mtx.sender
                ).rrevert();
        }
        if (state.mtx.expirationTimeSeconds <= block.timestamp) {
            LibMetaTransactionsRichErrors
                .MetaTransactionExpiredError(
                    state.hash,
                    block.timestamp,
                    state.mtx.expirationTimeSeconds
                ).rrevert();
        }
        if (state.mtx.minGasPrice > tx.gasprice || state.mtx.maxGasPrice < tx.gasprice) {
            LibMetaTransactionsRichErrors
                .MetaTransactionGasPriceError(
                    state.hash,
                    tx.gasprice,
                    state.mtx.minGasPrice,
                    state.mtx.maxGasPrice
                ).rrevert();
        }
        state.selfBalance  = address(this).balance;
        if (state.mtx.value > state.selfBalance) {
            LibMetaTransactionsRichErrors
                .MetaTransactionInsufficientEthError(
                    state.hash,
                    state.selfBalance,
                    state.mtx.value
                ).rrevert();
        }
        if (LibSignature.getSignerOfHash(state.hash, state.signature) !=
                state.mtx.signer) {
            LibSignatureRichErrors.SignatureValidationError(
                LibSignatureRichErrors.SignatureValidationErrorCodes.WRONG_SIGNER,
                state.hash,
                state.mtx.signer,
                ""
            ).rrevert();
        }
        state.executedBlockNumber = LibMetaTransactionsStorage
            .getStorage().mtxHashToExecutedBlockNumber[state.hash];
        if (state.executedBlockNumber != 0) {
            LibMetaTransactionsRichErrors
                .MetaTransactionAlreadyExecutedError(
                    state.hash,
                    state.executedBlockNumber
                ).rrevert();
        }
    }
    function _executeTransformERC20Call(ExecuteState memory state)
        private
        returns (bytes memory returnResult)
    {
        ExternalTransformERC20Args memory args;
        {
            bytes memory encodedStructArgs = new bytes(state.mtx.callData.length - 4 + 32);
            bytes memory fromCallData = state.mtx.callData;
            assert(fromCallData.length >= 160);
            uint256 fromMem;
            uint256 toMem;
            assembly {
                mstore(add(encodedStructArgs, 32), 32)
                fromMem := add(fromCallData, 36)
                toMem := add(encodedStructArgs, 64)
            }
            LibBytesV06.memCopy(toMem, fromMem, fromCallData.length - 4);
            args = abi.decode(encodedStructArgs, (ExternalTransformERC20Args));
        }
        return _callSelf(
            state.hash,
            abi.encodeWithSelector(
                ITransformERC20Feature._transformERC20.selector,
                ITransformERC20Feature.TransformERC20Args({
                    taker: state.mtx.signer,  
                    inputToken: args.inputToken,
                    outputToken: args.outputToken,
                    inputTokenAmount: args.inputTokenAmount,
                    minOutputTokenAmount: args.minOutputTokenAmount,
                    transformations: args.transformations
              })
            ),
            state.mtx.value
        );
    }
    function _extractArgumentsFromCallData(
        bytes memory callData
    )
        private
        pure
        returns (bytes memory args)
    {
        args = new bytes(callData.length - 4);
        uint256 fromMem;
        uint256 toMem;
        assembly {
            fromMem := add(callData, 36)  
            toMem := add(args, 32)        
        }
        LibBytesV06.memCopy(toMem, fromMem, args.length);
        return args;
    }
    function _executeFillLimitOrderCall(ExecuteState memory state)
        private
        returns (bytes memory returnResult)
    {
        LibNativeOrder.LimitOrder memory order;
        LibSignature.Signature memory signature;
        uint128 takerTokenFillAmount;
        bytes memory args = _extractArgumentsFromCallData(state.mtx.callData);
        (order, signature, takerTokenFillAmount) = abi.decode(args, (LibNativeOrder.LimitOrder, LibSignature.Signature, uint128));
        return _callSelf(
            state.hash,
            abi.encodeWithSelector(
                INativeOrdersFeature._fillLimitOrder.selector,
                order,
                signature,
                takerTokenFillAmount,
                state.mtx.signer,  
                msg.sender
            ),
            state.mtx.value
        );
    }
    function _executeFillRfqOrderCall(ExecuteState memory state)
        private
        returns (bytes memory returnResult)
    {
        LibNativeOrder.RfqOrder memory order;
        LibSignature.Signature memory signature;
        uint128 takerTokenFillAmount;
        bytes memory args = _extractArgumentsFromCallData(state.mtx.callData);
        (order, signature, takerTokenFillAmount) = abi.decode(args, (LibNativeOrder.RfqOrder, LibSignature.Signature, uint128));
        return _callSelf(
            state.hash,
            abi.encodeWithSelector(
                INativeOrdersFeature._fillRfqOrder.selector,
                order,
                signature,
                takerTokenFillAmount,
                state.mtx.signer  
            ),
            state.mtx.value
        );
    }
    function _callSelf(bytes32 hash, bytes memory callData, uint256 value)
        private
        returns (bytes memory returnResult)
    {
        bool success;
        (success, returnResult) = address(this).call{value: value}(callData);
        if (!success) {
            LibMetaTransactionsRichErrors.MetaTransactionCallFailedError(
                hash,
                callData,
                returnResult
            ).rrevert();
        }
    }
}