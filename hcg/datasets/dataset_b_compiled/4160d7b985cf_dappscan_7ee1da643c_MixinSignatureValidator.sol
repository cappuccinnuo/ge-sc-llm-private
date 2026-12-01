pragma solidity ^0.5.9;
pragma experimental ABIEncoderV2;
library LibBytesRichErrors { enum InvalidByteOperationErrorCodes { FromLessThanOrEqualsToRequired, ToLessThanOrEqualsLengthRequired, LengthGreaterThanZeroRequired, LengthGreaterThanOrEqualsFourRequired, LengthGreaterThanOrEqualsTwentyRequired, LengthGreaterThanOrEqualsThirtyTwoRequired, LengthGreaterThanOrEqualsNestedBytesLengthRequired, DestinationLengthGreaterThanOrEqualSourceLengthRequired } bytes4 internal constant INVALID_BYTE_OPERATION_ERROR_SELECTOR = 0x28006595; function InvalidByteOperationError( InvalidByteOperationErrorCodes errorCode, uint256 offset, uint256 required ) internal pure returns (bytes memory) { return abi.encodeWithSelector( INVALID_BYTE_OPERATION_ERROR_SELECTOR, errorCode, offset, required ); } } library LibRichErrors { bytes4 internal constant STANDARD_ERROR_SELECTOR = 0x08c379a0; function StandardError( string memory message ) internal pure returns (bytes memory) { return abi.encodeWithSelector( STANDARD_ERROR_SELECTOR, bytes(message) ); } function rrevert(bytes memory errorData) internal pure { assembly { revert(add(errorData, 0x20), mload(errorData)) } } } library LibBytes { using LibBytes for bytes; function rawAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := input } return memoryAddress; } function contentAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := add(input, 32) } return memoryAddress; } function memCopy( uint256 dest, uint256 source, uint256 length ) internal pure { if (length < 32) { assembly { let mask := sub(exp(256, sub(32, length)), 1) let s := and(mload(source), not(mask)) let d := and(mload(dest), mask) mstore(dest, or(s, d)) } } else { if (source == dest) { return; } if (source > dest) { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let last := mload(sEnd) for {} lt(source, sEnd) {} { mstore(dest, mload(source)) source := add(source, 32) dest := add(dest, 32) } mstore(dEnd, last) } } else { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let first := mload(source) for {} slt(dest, dEnd) {} { mstore(dEnd, mload(sEnd)) sEnd := sub(sEnd, 32) dEnd := sub(dEnd, 32) } mstore(dest, first) } } } } function slice( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { if (from > to) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.FromLessThanOrEqualsToRequired, from, to )); } if (to > b.length) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.ToLessThanOrEqualsLengthRequired, to, b.length )); } result = new bytes(to - from); memCopy( result.contentAddress(), b.contentAddress() + from, result.length ); return result; } function sliceDestructive( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { if (from > to) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.FromLessThanOrEqualsToRequired, from, to )); } if (to > b.length) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.ToLessThanOrEqualsLengthRequired, to, b.length )); } assembly { result := add(b, from) mstore(result, sub(to, from)) } return result; } function popLastByte(bytes memory b) internal pure returns (bytes1 result) { if (b.length == 0) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanZeroRequired, b.length, 0 )); } result = b[b.length - 1]; assembly { let newLen := sub(mload(b), 1) mstore(b, newLen) } return result; } function popLast20Bytes(bytes memory b) internal pure returns (address result) { if (b.length < 20) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsTwentyRequired, b.length, 20 )); } result = readAddress(b, b.length - 20); assembly { let newLen := sub(mload(b), 20) mstore(b, newLen) } return result; } function equals( bytes memory lhs, bytes memory rhs ) internal pure returns (bool equal) { return lhs.length == rhs.length && keccak256(lhs) == keccak256(rhs); } function readAddress( bytes memory b, uint256 index ) internal pure returns (address result) { if (b.length < index + 20) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsTwentyRequired, b.length, index + 20 )); } index += 20; assembly { result := and(mload(add(b, index)), 0xffffffffffffffffffffffffffffffffffffffff) } return result; } function writeAddress( bytes memory b, uint256 index, address input ) internal pure { if (b.length < index + 20) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsTwentyRequired, b.length, index + 20 )); } index += 20; assembly { let neighbors := and( mload(add(b, index)), 0xffffffffffffffffffffffff0000000000000000000000000000000000000000 ) input := and(input, 0xffffffffffffffffffffffffffffffffffffffff) mstore(add(b, index), xor(input, neighbors)) } } function readBytes32( bytes memory b, uint256 index ) internal pure returns (bytes32 result) { if (b.length < index + 32) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsThirtyTwoRequired, b.length, index + 32 )); } index += 32; assembly { result := mload(add(b, index)) } return result; } function writeBytes32( bytes memory b, uint256 index, bytes32 input ) internal pure { if (b.length < index + 32) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsThirtyTwoRequired, b.length, index + 32 )); } index += 32; assembly { mstore(add(b, index), input) } } function readUint256( bytes memory b, uint256 index ) internal pure returns (uint256 result) { result = uint256(readBytes32(b, index)); return result; } function writeUint256( bytes memory b, uint256 index, uint256 input ) internal pure { writeBytes32(b, index, bytes32(input)); } function readBytes4( bytes memory b, uint256 index ) internal pure returns (bytes4 result) { if (b.length < index + 4) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors.InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsFourRequired, b.length, index + 4 )); } index += 32; assembly { result := mload(add(b, index)) result := and(result, 0xFFFFFFFF00000000000000000000000000000000000000000000000000000000) } return result; } function readBytesWithLength( bytes memory b, uint256 index ) internal pure returns (bytes memory result) { uint256 nestedBytesLength = readUint256(b, index); index += 32; if (b.length < index + nestedBytesLength) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors .InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsNestedBytesLengthRequired, b.length, index + nestedBytesLength )); } assembly { result := add(b, index) } return result; } function writeBytesWithLength( bytes memory b, uint256 index, bytes memory input ) internal pure { if (b.length < index + 32 + input.length) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors .InvalidByteOperationErrorCodes.LengthGreaterThanOrEqualsNestedBytesLengthRequired, b.length, index + 32 + input.length )); } memCopy( b.contentAddress() + index, input.rawAddress(), input.length + 32 ); } function deepCopyBytes( bytes memory dest, bytes memory source ) internal pure { uint256 sourceLen = source.length; if (dest.length < sourceLen) { LibRichErrors.rrevert(LibBytesRichErrors.InvalidByteOperationError( LibBytesRichErrors .InvalidByteOperationErrorCodes.DestinationLengthGreaterThanOrEqualSourceLengthRequired, dest.length, sourceLen )); } memCopy( dest.contentAddress(), source.contentAddress(), sourceLen ); } function writeLength(bytes memory b, uint256 length) internal pure { assembly { mstore(b, length) } } } contract LibEIP1271 { bytes4 constant public EIP1271_MAGIC_VALUE = 0x20c13b0b; } library LibReentrancyGuardRichErrors { bytes internal constant ILLEGAL_REENTRANCY_ERROR_SELECTOR_BYTES = hex"0c3b823f"; function IllegalReentrancyError() internal pure returns (bytes memory) { return ILLEGAL_REENTRANCY_ERROR_SELECTOR_BYTES; } } contract ReentrancyGuard { bool private _locked = false; modifier nonReentrant() { _lockMutexOrThrowIfAlreadyLocked(); _; _unlockMutex(); } function _lockMutexOrThrowIfAlreadyLocked() internal { if (_locked) { LibRichErrors.rrevert( LibReentrancyGuardRichErrors.IllegalReentrancyError() ); } _locked = true; } function _unlockMutex() internal { _locked = false; } } library LibEIP712 { bytes32 constant internal _EIP712_DOMAIN_SEPARATOR_SCHEMA_HASH = 0xb1b295f2c1ed6b459ddeb95701466e4e0b385527a6cfa3873ae72a63c08466b6; function hashEIP712Domain( string memory name, string memory version, uint256 chainId, address verifyingContractAddress ) internal pure returns (bytes32 result) { bytes32 schemaHash = _EIP712_DOMAIN_SEPARATOR_SCHEMA_HASH; assembly { let nameHash := keccak256(add(name, 32), mload(name)) let versionHash := keccak256(add(version, 32), mload(version)) let memPtr := mload(64) mstore(memPtr, schemaHash) mstore(add(memPtr, 32), nameHash) mstore(add(memPtr, 64), versionHash) mstore(add(memPtr, 96), chainId) mstore(add(memPtr, 128), verifyingContractAddress) result := keccak256(memPtr, 160) } return result; } function hashEIP712Message(bytes32 eip712DomainHash, bytes32 hashStruct) internal pure returns (bytes32 result) { assembly { let memPtr := mload(64) mstore(memPtr, 0x1901000000000000000000000000000000000000000000000000000000000000) mstore(add(memPtr, 2), eip712DomainHash) mstore(add(memPtr, 34), hashStruct) result := keccak256(memPtr, 66) } return result; } } library LibOrder { using LibOrder for Order; bytes32 constant internal _EIP712_ORDER_SCHEMA_HASH = 0xf80322eb8376aafb64eadf8f0d7623f22130fd9491a221e902b713cb984a7534; enum OrderStatus { INVALID, INVALID_MAKER_ASSET_AMOUNT, INVALID_TAKER_ASSET_AMOUNT, FILLABLE, EXPIRED, FULLY_FILLED, CANCELLED } struct Order { address makerAddress; address takerAddress; address feeRecipientAddress; address senderAddress; uint256 makerAssetAmount; uint256 takerAssetAmount; uint256 makerFee; uint256 takerFee; uint256 expirationTimeSeconds; uint256 salt; bytes makerAssetData; bytes takerAssetData; bytes makerFeeAssetData; bytes takerFeeAssetData; } struct OrderInfo { uint8 orderStatus; bytes32 orderHash; uint256 orderTakerAssetFilledAmount; } function getTypedDataHash(Order memory order, bytes32 eip712ExchangeDomainHash) internal pure returns (bytes32 orderHash) { orderHash = LibEIP712.hashEIP712Message( eip712ExchangeDomainHash, order.getStructHash() ); return orderHash; } function getStructHash(Order memory order) internal pure returns (bytes32 result) { bytes32 schemaHash = _EIP712_ORDER_SCHEMA_HASH; bytes memory makerAssetData = order.makerAssetData; bytes memory takerAssetData = order.takerAssetData; bytes memory makerFeeAssetData = order.makerFeeAssetData; bytes memory takerFeeAssetData = order.takerFeeAssetData; assembly { if lt(order, 32) { invalid() } let pos1 := sub(order, 32) let pos2 := add(order, 320) let pos3 := add(order, 352) let pos4 := add(order, 384) let pos5 := add(order, 416) let temp1 := mload(pos1) let temp2 := mload(pos2) let temp3 := mload(pos3) let temp4 := mload(pos4) let temp5 := mload(pos5) mstore(pos1, schemaHash) mstore(pos2, keccak256(add(makerAssetData, 32), mload(makerAssetData))) mstore(pos3, keccak256(add(takerAssetData, 32), mload(takerAssetData))) mstore(pos4, keccak256(add(makerFeeAssetData, 32), mload(makerFeeAssetData))) mstore(pos5, keccak256(add(takerFeeAssetData, 32), mload(takerFeeAssetData))) result := keccak256(pos1, 480) mstore(pos1, temp1) mstore(pos2, temp2) mstore(pos3, temp3) mstore(pos4, temp4) mstore(pos5, temp5) } return result; } }   library LibZeroExTransaction { using LibZeroExTransaction for ZeroExTransaction; bytes32 constant internal _EIP712_ZEROEX_TRANSACTION_SCHEMA_HASH = 0xec69816980a3a3ca4554410e60253953e9ff375ba4536a98adfa15cc71541508; struct ZeroExTransaction { uint256 salt; uint256 expirationTimeSeconds; uint256 gasPrice; address signerAddress; bytes data; } function getTypedDataHash(ZeroExTransaction memory transaction, bytes32 eip712ExchangeDomainHash) internal pure returns (bytes32 transactionHash) { transactionHash = LibEIP712.hashEIP712Message( eip712ExchangeDomainHash, transaction.getStructHash() ); return transactionHash; } function getStructHash(ZeroExTransaction memory transaction) internal pure returns (bytes32 result) { bytes32 schemaHash = _EIP712_ZEROEX_TRANSACTION_SCHEMA_HASH; bytes memory data = transaction.data; uint256 salt = transaction.salt; uint256 expirationTimeSeconds = transaction.expirationTimeSeconds; uint256 gasPrice = transaction.gasPrice; address signerAddress = transaction.signerAddress; assembly { let dataHash := keccak256(add(data, 32), mload(data)) let memPtr := mload(64) mstore(memPtr, schemaHash) mstore(add(memPtr, 32), salt) mstore(add(memPtr, 64), expirationTimeSeconds) mstore(add(memPtr, 96), gasPrice) mstore(add(memPtr, 128), and(signerAddress, 0xffffffffffffffffffffffffffffffffffffffff)) mstore(add(memPtr, 160), dataHash) result := keccak256(memPtr, 192) } return result; } } contract LibEIP712ExchangeDomain { string constant internal _EIP712_EXCHANGE_DOMAIN_NAME = "0x Protocol"; string constant internal _EIP712_EXCHANGE_DOMAIN_VERSION = "3.0.0"; bytes32 public EIP712_EXCHANGE_DOMAIN_HASH; constructor ( uint256 chainId, address verifyingContractAddressIfExists ) public { address verifyingContractAddress = verifyingContractAddressIfExists == address(0) ? address(this) : verifyingContractAddressIfExists; EIP712_EXCHANGE_DOMAIN_HASH = LibEIP712.hashEIP712Domain( _EIP712_EXCHANGE_DOMAIN_NAME, _EIP712_EXCHANGE_DOMAIN_VERSION, chainId, verifyingContractAddress ); } } library LibExchangeRichErrors { enum AssetProxyDispatchErrorCodes { INVALID_ASSET_DATA_LENGTH, UNKNOWN_ASSET_PROXY } enum BatchMatchOrdersErrorCodes { ZERO_LEFT_ORDERS, ZERO_RIGHT_ORDERS, INVALID_LENGTH_LEFT_SIGNATURES, INVALID_LENGTH_RIGHT_SIGNATURES } enum ExchangeContextErrorCodes { INVALID_MAKER, INVALID_TAKER, INVALID_SENDER } enum FillErrorCodes { INVALID_TAKER_AMOUNT, TAKER_OVERPAY, OVERFILL, INVALID_FILL_PRICE } enum SignatureErrorCodes { BAD_ORDER_SIGNATURE, BAD_TRANSACTION_SIGNATURE, INVALID_LENGTH, UNSUPPORTED, ILLEGAL, INAPPROPRIATE_SIGNATURE_TYPE, INVALID_SIGNER } enum TransactionErrorCodes { ALREADY_EXECUTED, EXPIRED } enum IncompleteFillErrorCode { INCOMPLETE_MARKET_BUY_ORDERS, INCOMPLETE_MARKET_SELL_ORDERS, INCOMPLETE_FILL_ORDER } bytes4 internal constant SIGNATURE_ERROR_SELECTOR = 0x7e5a2318; bytes4 internal constant SIGNATURE_VALIDATOR_NOT_APPROVED_ERROR_SELECTOR = 0xa15c0d06; bytes4 internal constant EIP1271_SIGNATURE_ERROR_SELECTOR = 0x5bd0428d; bytes4 internal constant SIGNATURE_WALLET_ERROR_SELECTOR = 0x1b8388f7; bytes4 internal constant ORDER_STATUS_ERROR_SELECTOR = 0xfdb6ca8d; bytes4 internal constant EXCHANGE_INVALID_CONTEXT_ERROR_SELECTOR = 0xe53c76c8; bytes4 internal constant FILL_ERROR_SELECTOR = 0xe94a7ed0; bytes4 internal constant ORDER_EPOCH_ERROR_SELECTOR = 0x4ad31275; bytes4 internal constant ASSET_PROXY_EXISTS_ERROR_SELECTOR = 0x11c7b720; bytes4 internal constant ASSET_PROXY_DISPATCH_ERROR_SELECTOR = 0x488219a6; bytes4 internal constant ASSET_PROXY_TRANSFER_ERROR_SELECTOR = 0x4678472b; bytes4 internal constant NEGATIVE_SPREAD_ERROR_SELECTOR = 0xb6555d6f; bytes4 internal constant TRANSACTION_ERROR_SELECTOR = 0xf5985184; bytes4 internal constant TRANSACTION_EXECUTION_ERROR_SELECTOR = 0x20d11f61; bytes4 internal constant TRANSACTION_GAS_PRICE_ERROR_SELECTOR = 0xa26dac09; bytes4 internal constant TRANSACTION_INVALID_CONTEXT_ERROR_SELECTOR = 0xdec4aedf; bytes4 internal constant INCOMPLETE_FILL_ERROR_SELECTOR = 0x18e4b141; bytes4 internal constant BATCH_MATCH_ORDERS_ERROR_SELECTOR = 0xd4092f4f; bytes4 internal constant PAY_PROTOCOL_FEE_ERROR_SELECTOR = 0x87cb1e75; function SignatureErrorSelector() internal pure returns (bytes4) { return SIGNATURE_ERROR_SELECTOR; } function SignatureValidatorNotApprovedErrorSelector() internal pure returns (bytes4) { return SIGNATURE_VALIDATOR_NOT_APPROVED_ERROR_SELECTOR; } function EIP1271SignatureErrorSelector() internal pure returns (bytes4) { return EIP1271_SIGNATURE_ERROR_SELECTOR; } function SignatureWalletErrorSelector() internal pure returns (bytes4) { return SIGNATURE_WALLET_ERROR_SELECTOR; } function OrderStatusErrorSelector() internal pure returns (bytes4) { return ORDER_STATUS_ERROR_SELECTOR; } function ExchangeInvalidContextErrorSelector() internal pure returns (bytes4) { return EXCHANGE_INVALID_CONTEXT_ERROR_SELECTOR; } function FillErrorSelector() internal pure returns (bytes4) { return FILL_ERROR_SELECTOR; } function OrderEpochErrorSelector() internal pure returns (bytes4) { return ORDER_EPOCH_ERROR_SELECTOR; } function AssetProxyExistsErrorSelector() internal pure returns (bytes4) { return ASSET_PROXY_EXISTS_ERROR_SELECTOR; } function AssetProxyDispatchErrorSelector() internal pure returns (bytes4) { return ASSET_PROXY_DISPATCH_ERROR_SELECTOR; } function AssetProxyTransferErrorSelector() internal pure returns (bytes4) { return ASSET_PROXY_TRANSFER_ERROR_SELECTOR; } function NegativeSpreadErrorSelector() internal pure returns (bytes4) { return NEGATIVE_SPREAD_ERROR_SELECTOR; } function TransactionErrorSelector() internal pure returns (bytes4) { return TRANSACTION_ERROR_SELECTOR; } function TransactionExecutionErrorSelector() internal pure returns (bytes4) { return TRANSACTION_EXECUTION_ERROR_SELECTOR; } function IncompleteFillErrorSelector() internal pure returns (bytes4) { return INCOMPLETE_FILL_ERROR_SELECTOR; } function BatchMatchOrdersErrorSelector() internal pure returns (bytes4) { return BATCH_MATCH_ORDERS_ERROR_SELECTOR; } function TransactionGasPriceErrorSelector() internal pure returns (bytes4) { return TRANSACTION_GAS_PRICE_ERROR_SELECTOR; } function TransactionInvalidContextErrorSelector() internal pure returns (bytes4) { return TRANSACTION_INVALID_CONTEXT_ERROR_SELECTOR; } function PayProtocolFeeErrorSelector() internal pure returns (bytes4) { return PAY_PROTOCOL_FEE_ERROR_SELECTOR; } function BatchMatchOrdersError( BatchMatchOrdersErrorCodes errorCode ) internal pure returns (bytes memory) { return abi.encodeWithSelector( BATCH_MATCH_ORDERS_ERROR_SELECTOR, errorCode ); } function SignatureError( SignatureErrorCodes errorCode, bytes32 hash, address signerAddress, bytes memory signature ) internal pure returns (bytes memory) { return abi.encodeWithSelector( SIGNATURE_ERROR_SELECTOR, errorCode, hash, signerAddress, signature ); } function SignatureValidatorNotApprovedError( address signerAddress, address validatorAddress ) internal pure returns (bytes memory) { return abi.encodeWithSelector( SIGNATURE_VALIDATOR_NOT_APPROVED_ERROR_SELECTOR, signerAddress, validatorAddress ); } function EIP1271SignatureError( address verifyingContractAddress, bytes memory data, bytes memory signature, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( EIP1271_SIGNATURE_ERROR_SELECTOR, verifyingContractAddress, data, signature, errorData ); } function SignatureWalletError( bytes32 hash, address walletAddress, bytes memory signature, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( SIGNATURE_WALLET_ERROR_SELECTOR, hash, walletAddress, signature, errorData ); } function OrderStatusError( bytes32 orderHash, LibOrder.OrderStatus orderStatus ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ORDER_STATUS_ERROR_SELECTOR, orderHash, orderStatus ); } function ExchangeInvalidContextError( ExchangeContextErrorCodes errorCode, bytes32 orderHash, address contextAddress ) internal pure returns (bytes memory) { return abi.encodeWithSelector( EXCHANGE_INVALID_CONTEXT_ERROR_SELECTOR, errorCode, orderHash, contextAddress ); } function FillError( FillErrorCodes errorCode, bytes32 orderHash ) internal pure returns (bytes memory) { return abi.encodeWithSelector( FILL_ERROR_SELECTOR, errorCode, orderHash ); } function OrderEpochError( address makerAddress, address orderSenderAddress, uint256 currentEpoch ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ORDER_EPOCH_ERROR_SELECTOR, makerAddress, orderSenderAddress, currentEpoch ); } function AssetProxyExistsError( bytes4 assetProxyId, address assetProxyAddress ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ASSET_PROXY_EXISTS_ERROR_SELECTOR, assetProxyId, assetProxyAddress ); } function AssetProxyDispatchError( AssetProxyDispatchErrorCodes errorCode, bytes32 orderHash, bytes memory assetData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ASSET_PROXY_DISPATCH_ERROR_SELECTOR, errorCode, orderHash, assetData ); } function AssetProxyTransferError( bytes32 orderHash, bytes memory assetData, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( ASSET_PROXY_TRANSFER_ERROR_SELECTOR, orderHash, assetData, errorData ); } function NegativeSpreadError( bytes32 leftOrderHash, bytes32 rightOrderHash ) internal pure returns (bytes memory) { return abi.encodeWithSelector( NEGATIVE_SPREAD_ERROR_SELECTOR, leftOrderHash, rightOrderHash ); } function TransactionError( TransactionErrorCodes errorCode, bytes32 transactionHash ) internal pure returns (bytes memory) { return abi.encodeWithSelector( TRANSACTION_ERROR_SELECTOR, errorCode, transactionHash ); } function TransactionExecutionError( bytes32 transactionHash, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( TRANSACTION_EXECUTION_ERROR_SELECTOR, transactionHash, errorData ); } function TransactionGasPriceError( bytes32 transactionHash, uint256 actualGasPrice, uint256 requiredGasPrice ) internal pure returns (bytes memory) { return abi.encodeWithSelector( TRANSACTION_GAS_PRICE_ERROR_SELECTOR, transactionHash, actualGasPrice, requiredGasPrice ); } function TransactionInvalidContextError( bytes32 transactionHash, address currentContextAddress ) internal pure returns (bytes memory) { return abi.encodeWithSelector( TRANSACTION_INVALID_CONTEXT_ERROR_SELECTOR, transactionHash, currentContextAddress ); } function IncompleteFillError( IncompleteFillErrorCode errorCode, uint256 expectedAssetFillAmount, uint256 actualAssetFillAmount ) internal pure returns (bytes memory) { return abi.encodeWithSelector( INCOMPLETE_FILL_ERROR_SELECTOR, errorCode, expectedAssetFillAmount, actualAssetFillAmount ); } function PayProtocolFeeError( bytes32 orderHash, uint256 protocolFee, address makerAddress, address takerAddress, bytes memory errorData ) internal pure returns (bytes memory) { return abi.encodeWithSelector( PAY_PROTOCOL_FEE_ERROR_SELECTOR, orderHash, protocolFee, makerAddress, takerAddress, errorData ); } }   contract IWallet { function isValidSignature( bytes32 hash, bytes calldata signature ) external view returns (bytes4 magicValue); } contract IEIP1271Wallet is LibEIP1271 { function isValidSignature( bytes calldata data, bytes calldata signature ) external view returns (bytes4 magicValue); }   contract ISignatureValidator { enum SignatureType { Illegal, Invalid, EIP712, EthSign, Wallet, Validator, PreSigned, EIP1271Wallet, NSignatureTypes } event SignatureValidatorApproval( address indexed signerAddress, address indexed validatorAddress, bool isApproved ); function preSign(bytes32 hash) external payable; function setSignatureValidatorApproval( address validatorAddress, bool approval ) external payable; function isValidHashSignature( bytes32 hash, address signerAddress, bytes memory signature ) public view returns (bool isValid); function isValidOrderSignature( LibOrder.Order memory order, bytes memory signature ) public view returns (bool isValid); function isValidTransactionSignature( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes memory signature ) public view returns (bool isValid); function _isValidOrderWithHashSignature( LibOrder.Order memory order, bytes32 orderHash, bytes memory signature ) internal view returns (bool isValid); function _isValidTransactionWithHashSignature( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes32 transactionHash, bytes memory signature ) internal view returns (bool isValid); }   contract IEIP1271Data { function OrderWithHash( LibOrder.Order calldata order, bytes32 orderHash ) external pure; function ZeroExTransactionWithHash( LibZeroExTransaction.ZeroExTransaction calldata transaction, bytes32 transactionHash ) external pure; } contract Refundable { bool internal _shouldNotRefund; modifier refundFinalBalance { _; _refundNonZeroBalanceIfEnabled(); } modifier disableRefundUntilEnd { if (_areRefundsDisabled()) { _; } else { _disableRefund(); _; _enableAndRefundNonZeroBalance(); } } function _refundNonZeroBalanceIfEnabled() internal { if (!_areRefundsDisabled()) { _refundNonZeroBalance(); } } function _refundNonZeroBalance() internal { uint256 balance = address(this).balance; if (balance > 0) { msg.sender.transfer(balance); } } function _disableRefund() internal { _shouldNotRefund = true; } function _enableAndRefundNonZeroBalance() internal { _shouldNotRefund = false; _refundNonZeroBalance(); } function _areRefundsDisabled() internal view returns (bool) { return _shouldNotRefund; } }   contract ITransactions { event TransactionExecution(bytes32 indexed transactionHash); function executeTransaction( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes memory signature ) public payable returns (bytes memory); function batchExecuteTransactions( LibZeroExTransaction.ZeroExTransaction[] memory transactions, bytes[] memory signatures ) public payable returns (bytes[] memory); function _getCurrentContextAddress() internal view returns (address); }   contract MixinTransactions is Refundable, LibEIP712ExchangeDomain, ISignatureValidator, ITransactions { using LibZeroExTransaction for LibZeroExTransaction.ZeroExTransaction; mapping (bytes32 => bool) public transactionsExecuted; address public currentContextAddress; function executeTransaction( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes memory signature ) public payable disableRefundUntilEnd returns (bytes memory) { return _executeTransaction(transaction, signature); } function batchExecuteTransactions( LibZeroExTransaction.ZeroExTransaction[] memory transactions, bytes[] memory signatures ) public payable disableRefundUntilEnd returns (bytes[] memory) { uint256 length = transactions.length; bytes[] memory returnData = new bytes[](length); for (uint256 i = 0; i != length; i++) { returnData[i] = _executeTransaction(transactions[i], signatures[i]); } return returnData; } function _executeTransaction( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes memory signature ) internal returns (bytes memory) { bytes32 transactionHash = transaction.getTypedDataHash(EIP712_EXCHANGE_DOMAIN_HASH); _assertExecutableTransaction( transaction, signature, transactionHash ); address signerAddress = transaction.signerAddress; _setCurrentContextAddressIfRequired(signerAddress, signerAddress); transactionsExecuted[transactionHash] = true; (bool didSucceed, bytes memory returnData) = address(this).delegatecall(transaction.data); if (!didSucceed) { LibRichErrors.rrevert(LibExchangeRichErrors.TransactionExecutionError( transactionHash, returnData )); } _setCurrentContextAddressIfRequired(signerAddress, address(0)); emit TransactionExecution(transactionHash); return returnData; } function _assertExecutableTransaction( LibZeroExTransaction.ZeroExTransaction memory transaction, bytes memory signature, bytes32 transactionHash ) internal view { if (block.timestamp >= transaction.expirationTimeSeconds) { LibRichErrors.rrevert(LibExchangeRichErrors.TransactionError( LibExchangeRichErrors.TransactionErrorCodes.EXPIRED, transactionHash )); } uint256 requiredGasPrice = transaction.gasPrice; if (tx.gasprice != requiredGasPrice) { LibRichErrors.rrevert(LibExchangeRichErrors.TransactionGasPriceError( transactionHash, tx.gasprice, requiredGasPrice )); } address currentContextAddress_ = currentContextAddress; if (currentContextAddress_ != address(0)) { LibRichErrors.rrevert(LibExchangeRichErrors.TransactionInvalidContextError( transactionHash, currentContextAddress_ )); } if (transactionsExecuted[transactionHash]) { LibRichErrors.rrevert(LibExchangeRichErrors.TransactionError( LibExchangeRichErrors.TransactionErrorCodes.ALREADY_EXECUTED, transactionHash )); } address signerAddress = transaction.signerAddress; if (signerAddress != msg.sender && !_isValidTransactionWithHashSignature( transaction, transactionHash, signature ) ) { LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError( LibExchangeRichErrors.SignatureErrorCodes.BAD_TRANSACTION_SIGNATURE, transactionHash, signerAddress, signature )); } } function _setCurrentContextAddressIfRequired( address signerAddress, address contextAddress ) internal { if (signerAddress != msg.sender) { currentContextAddress = contextAddress; } } function _getCurrentContextAddress() internal view returns (address) { address currentContextAddress_ = currentContextAddress; address contextAddress = currentContextAddress_ == address(0) ? msg.sender : currentContextAddress_; return contextAddress; } }












contract MixinSignatureValidator is
    ReentrancyGuard,
    LibEIP712ExchangeDomain,
    LibEIP1271,
    ISignatureValidator,
    MixinTransactions
{
    using LibBytes for bytes;
    using LibOrder for LibOrder.Order;
    using LibZeroExTransaction for LibZeroExTransaction.ZeroExTransaction;
    bytes4 private constant LEGACY_WALLET_MAGIC_VALUE = 0xb0671381;
    mapping (bytes32 => mapping (address => bool)) public preSigned;
    mapping (address => mapping (address => bool)) public allowedValidators;
    function preSign(bytes32 hash)
        external
        payable
        nonReentrant
        refundFinalBalance
    {
        address signerAddress = _getCurrentContextAddress();
        preSigned[hash][signerAddress] = true;
    }
    function setSignatureValidatorApproval(
        address validatorAddress,
        bool approval
    )
        external
        payable
        nonReentrant
        refundFinalBalance
    {
        address signerAddress = _getCurrentContextAddress();
        allowedValidators[signerAddress][validatorAddress] = approval;
        emit SignatureValidatorApproval(
            signerAddress,
            validatorAddress,
            approval
        );
    }
    function isValidHashSignature(
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        public
        view
        returns (bool isValid)
    {
        SignatureType signatureType = _readValidSignatureType(
            hash,
            signerAddress,
            signature
        );
        if (
            signatureType == SignatureType.Validator ||
            signatureType == SignatureType.EIP1271Wallet
        ) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.INAPPROPRIATE_SIGNATURE_TYPE,
                hash,
                signerAddress,
                signature
            ));
        }
        isValid = _validateHashSignatureTypes(
            signatureType,
            hash,
            signerAddress,
            signature
        );
        return isValid;
    }
    function isValidOrderSignature(
        LibOrder.Order memory order,
        bytes memory signature
    )
        public
        view
        returns (bool isValid)
    {
        bytes32 orderHash = order.getTypedDataHash(EIP712_EXCHANGE_DOMAIN_HASH);
        isValid = _isValidOrderWithHashSignature(
            order,
            orderHash,
            signature
        );
        return isValid;
    }
    function isValidTransactionSignature(
        LibZeroExTransaction.ZeroExTransaction memory transaction,
        bytes memory signature
    )
        public
        view
        returns (bool isValid)
    {
        bytes32 transactionHash = transaction.getTypedDataHash(EIP712_EXCHANGE_DOMAIN_HASH);
        isValid = _isValidTransactionWithHashSignature(
            transaction,
            transactionHash,
            signature
        );
        return isValid;
    }
    function _doesSignatureRequireRegularValidation(
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        internal
        pure
        returns (bool needsRegularValidation)
    {
        SignatureType signatureType = _readSignatureType(
            hash,
            signerAddress,
            signature
        );
        needsRegularValidation =
            signatureType == SignatureType.Wallet ||
            signatureType == SignatureType.Validator ||
            signatureType == SignatureType.EIP1271Wallet;
        return needsRegularValidation;
    }
    function _isValidOrderWithHashSignature(
        LibOrder.Order memory order,
        bytes32 orderHash,
        bytes memory signature
    )
        internal
        view
        returns (bool isValid)
    {
        address signerAddress = order.makerAddress;
        SignatureType signatureType = _readValidSignatureType(
            orderHash,
            signerAddress,
            signature
        );
        if (signatureType == SignatureType.Validator) {
            isValid = _validateBytesWithValidator(
                _encodeEIP1271OrderWithHash(order, orderHash),
                orderHash,
                signerAddress,
                signature
            );
        } else if (signatureType == SignatureType.EIP1271Wallet) {
            isValid = _validateBytesWithWallet(
                _encodeEIP1271OrderWithHash(order, orderHash),
                signerAddress,
                signature
            );
        } else {
            isValid = _validateHashSignatureTypes(
                signatureType,
                orderHash,
                signerAddress,
                signature
            );
        }
        return isValid;
    }
    function _isValidTransactionWithHashSignature(
        LibZeroExTransaction.ZeroExTransaction memory transaction,
        bytes32 transactionHash,
        bytes memory signature
    )
        internal
        view
        returns (bool isValid)
    {
        address signerAddress = transaction.signerAddress;
        SignatureType signatureType = _readValidSignatureType(
            transactionHash,
            signerAddress,
            signature
        );
        if (signatureType == SignatureType.Validator) {
            isValid = _validateBytesWithValidator(
                _encodeEIP1271TransactionWithHash(transaction, transactionHash),
                transactionHash,
                signerAddress,
                signature
            );
        } else if (signatureType == SignatureType.EIP1271Wallet) {
            isValid = _validateBytesWithWallet(
                _encodeEIP1271TransactionWithHash(transaction, transactionHash),
                signerAddress,
                signature
            );
        } else {
            isValid = _validateHashSignatureTypes(
                signatureType,
                transactionHash,
                signerAddress,
                signature
            );
        }
        return isValid;
    }
    function _validateHashSignatureTypes(
        SignatureType signatureType,
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        private
        view
        returns (bool isValid)
    {
        if (signatureType == SignatureType.Invalid) {
            if (signature.length != 1) {
                LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                    LibExchangeRichErrors.SignatureErrorCodes.INVALID_LENGTH,
                    hash,
                    signerAddress,
                    signature
                ));
            }
            isValid = false;
        } else if (signatureType == SignatureType.EIP712) {
            if (signature.length != 66) {
                LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                    LibExchangeRichErrors.SignatureErrorCodes.INVALID_LENGTH,
                    hash,
                    signerAddress,
                    signature
                ));
            }
            uint8 v = uint8(signature[0]);
            bytes32 r = signature.readBytes32(1);
            bytes32 s = signature.readBytes32(33);
            address recovered = ecrecover(
                hash,
                v,
                r,
                s
            );
            isValid = signerAddress == recovered;
        } else if (signatureType == SignatureType.EthSign) {
            if (signature.length != 66) {
                LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                    LibExchangeRichErrors.SignatureErrorCodes.INVALID_LENGTH,
                    hash,
                    signerAddress,
                    signature
                ));
            }
            uint8 v = uint8(signature[0]);
            bytes32 r = signature.readBytes32(1);
            bytes32 s = signature.readBytes32(33);
            address recovered = ecrecover(
                keccak256(abi.encodePacked(
                    "\x19Ethereum Signed Message:\n32",
                    hash
                )),
                v,
                r,
                s
            );
            isValid = signerAddress == recovered;
        } else if (signatureType == SignatureType.Wallet) {
            isValid = _validateHashWithWallet(
                hash,
                signerAddress,
                signature
            );
        } else {
            assert(signatureType == SignatureType.PreSigned);
            isValid = preSigned[hash][signerAddress];
        }
        return isValid;
    }
    function _readSignatureType(
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        private
        pure
        returns (SignatureType)
    {
        if (signature.length == 0) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.INVALID_LENGTH,
                hash,
                signerAddress,
                signature
            ));
        }
        return SignatureType(uint8(signature[signature.length - 1]));
    }
    function _readValidSignatureType(
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        private
        pure
        returns (SignatureType signatureType)
    {
        signatureType = _readSignatureType(
            hash,
            signerAddress,
            signature
        );
        if (signerAddress == address(0)) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.INVALID_SIGNER,
                hash,
                signerAddress,
                signature
            ));
        }
        if (uint8(signatureType) >= uint8(SignatureType.NSignatureTypes)) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.UNSUPPORTED,
                hash,
                signerAddress,
                signature
            ));
        }
        if (signatureType == SignatureType.Illegal) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.ILLEGAL,
                hash,
                signerAddress,
                signature
            ));
        }
        return signatureType;
    }
    function _encodeEIP1271OrderWithHash(
        LibOrder.Order memory order,
        bytes32 orderHash
    )
        private
        pure
        returns (bytes memory encoded)
    {
        return abi.encodeWithSelector(
            IEIP1271Data(address(0)).OrderWithHash.selector,
            order,
            orderHash
        );
    }
    function _encodeEIP1271TransactionWithHash(
        LibZeroExTransaction.ZeroExTransaction memory transaction,
        bytes32 transactionHash
    )
        private
        pure
        returns (bytes memory encoded)
    {
        return abi.encodeWithSelector(
            IEIP1271Data(address(0)).ZeroExTransactionWithHash.selector,
            transaction,
            transactionHash
        );
    }
    function _validateHashWithWallet(
        bytes32 hash,
        address walletAddress,
        bytes memory signature
    )
        private
        view
        returns (bool)
    {
        uint256 signatureLength = signature.length;
        signature.writeLength(signatureLength - 1);
        bytes memory callData = abi.encodeWithSelector(
            IWallet(address(0)).isValidSignature.selector,
            hash,
            signature
        );
        signature.writeLength(signatureLength);
        (bool didSucceed, bytes memory returnData) = walletAddress.staticcall(callData);
        if (didSucceed && returnData.length == 32) {
            return returnData.readBytes4(0) == LEGACY_WALLET_MAGIC_VALUE;
        }
        LibRichErrors.rrevert(LibExchangeRichErrors.SignatureWalletError(
            hash,
            walletAddress,
            signature,
            returnData
        ));
    }
    function _validateBytesWithWallet(
        bytes memory data,
        address walletAddress,
        bytes memory signature
    )
        private
        view
        returns (bool isValid)
    {
        isValid = _staticCallEIP1271WalletWithReducedSignatureLength(
            walletAddress,
            data,
            signature,
            1   
        );
        return isValid;
    }
    function _validateBytesWithValidator(
        bytes memory data,
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        private
        view
        returns (bool isValid)
    {
        uint256 signatureLength = signature.length;
        if (signatureLength < 21) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureError(
                LibExchangeRichErrors.SignatureErrorCodes.INVALID_LENGTH,
                hash,
                signerAddress,
                signature
            ));
        }
        address validatorAddress = signature.readAddress(signatureLength - 21);
        if (!allowedValidators[signerAddress][validatorAddress]) {
            LibRichErrors.rrevert(LibExchangeRichErrors.SignatureValidatorNotApprovedError(
                signerAddress,
                validatorAddress
            ));
        }
        isValid = _staticCallEIP1271WalletWithReducedSignatureLength(
            validatorAddress,
            data,
            signature,
            21   
        );
        return isValid;
    }
    function _staticCallEIP1271WalletWithReducedSignatureLength(
        address verifyingContractAddress,
        bytes memory data,
        bytes memory signature,
        uint256 ignoredSignatureBytesLen
    )
        private
        view
        returns (bool)
    {
        uint256 signatureLength = signature.length;
        signature.writeLength(signatureLength - ignoredSignatureBytesLen);
        bytes memory callData = abi.encodeWithSelector(
            IEIP1271Wallet(address(0)).isValidSignature.selector,
            data,
            signature
        );
        signature.writeLength(signatureLength);
        (bool didSucceed, bytes memory returnData) = verifyingContractAddress.staticcall(callData);
        if (didSucceed && returnData.length == 32) {
            return returnData.readBytes4(0) == EIP1271_MAGIC_VALUE;
        }
        LibRichErrors.rrevert(LibExchangeRichErrors.EIP1271SignatureError(
            verifyingContractAddress,
            data,
            signature,
            returnData
        ));
    }
}