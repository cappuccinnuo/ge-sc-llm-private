pragma solidity 0.8.13;
enum OrderType { FULL_OPEN, PARTIAL_OPEN, FULL_RESTRICTED, PARTIAL_RESTRICTED } enum BasicOrderType { ETH_TO_ERC721_FULL_OPEN, ETH_TO_ERC721_PARTIAL_OPEN, ETH_TO_ERC721_FULL_RESTRICTED, ETH_TO_ERC721_PARTIAL_RESTRICTED, ETH_TO_ERC1155_FULL_OPEN, ETH_TO_ERC1155_PARTIAL_OPEN, ETH_TO_ERC1155_FULL_RESTRICTED, ETH_TO_ERC1155_PARTIAL_RESTRICTED, ERC20_TO_ERC721_FULL_OPEN, ERC20_TO_ERC721_PARTIAL_OPEN, ERC20_TO_ERC721_FULL_RESTRICTED, ERC20_TO_ERC721_PARTIAL_RESTRICTED, ERC20_TO_ERC1155_FULL_OPEN, ERC20_TO_ERC1155_PARTIAL_OPEN, ERC20_TO_ERC1155_FULL_RESTRICTED, ERC20_TO_ERC1155_PARTIAL_RESTRICTED, ERC721_TO_ERC20_FULL_OPEN, ERC721_TO_ERC20_PARTIAL_OPEN, ERC721_TO_ERC20_FULL_RESTRICTED0, ERC721_TO_ERC20_PARTIAL_RESTRICTED, ERC1155_TO_ERC20_FULL_OPEN, ERC1155_TO_ERC20_PARTIAL_OPEN, ERC1155_TO_ERC20_FULL_RESTRICTED, ERC1155_TO_ERC20_PARTIAL_RESTRICTED } enum BasicOrderRouteType { ETH_TO_ERC721, ETH_TO_ERC1155, ERC20_TO_ERC721, ERC20_TO_ERC1155, ERC721_TO_ERC20, ERC1155_TO_ERC20 } enum ItemType { NATIVE, ERC20, ERC721, ERC1155, ERC721_WITH_CRITERIA, ERC1155_WITH_CRITERIA } enum Side { OFFER, CONSIDERATION } struct OrderComponents { address offerer; address zone; OfferItem[] offer; ConsiderationItem[] consideration; OrderType orderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address conduit; uint256 nonce; } struct OfferItem { ItemType itemType; address token; uint256 identifierOrCriteria; uint256 startAmount; uint256 endAmount; } struct ConsiderationItem { ItemType itemType; address token; uint256 identifierOrCriteria; uint256 startAmount; uint256 endAmount; address payable recipient; } struct SpentItem { ItemType itemType; address token; uint256 identifier; uint256 amount; } struct ReceivedItem { ItemType itemType; address token; uint256 identifier; uint256 amount; address payable recipient; } struct BasicOrderParameters { address considerationToken; uint256 considerationIdentifier; uint256 considerationAmount; address payable offerer; address zone; address offerToken; uint256 offerIdentifier; uint256 offerAmount; BasicOrderType basicOrderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address offererConduit; address fulfillerConduit; uint256 totalOriginalAdditionalRecipients; AdditionalRecipient[] additionalRecipients; bytes signature; } struct AdditionalRecipient { uint256 amount; address payable recipient; } struct OrderParameters { address offerer; address zone; OfferItem[] offer; ConsiderationItem[] consideration; OrderType orderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address conduit; uint256 totalOriginalConsiderationItems; } struct Order { OrderParameters parameters; bytes signature; } struct AdvancedOrder { OrderParameters parameters; uint120 numerator; uint120 denominator; bytes signature; bytes extraData; } struct OrderStatus { bool isValidated; bool isCancelled; uint120 numerator; uint120 denominator; } struct CriteriaResolver { uint256 orderIndex; Side side; uint256 index; uint256 identifier; bytes32[] criteriaProof; } struct Fulfillment { FulfillmentComponent[] offerComponents; FulfillmentComponent[] considerationComponents; } struct FulfillmentComponent { uint256 orderIndex; uint256 itemIndex; } struct Execution { ReceivedItem item; address offerer; address conduit; } struct BatchExecution { address token; address from; address to; uint256[] tokenIds; uint256[] amounts; address conduit; } struct Batch { bytes32 hash; uint256[] executionIndices; } interface ConsiderationInterface { function fulfillBasicOrder(BasicOrderParameters calldata parameters) external payable returns (bool); function fulfillOrder(Order calldata order, address fulfillerConduit) external payable returns (bool); function fulfillAdvancedOrder( AdvancedOrder calldata advancedOrder, CriteriaResolver[] calldata criteriaResolvers, address fulfillerConduit ) external payable returns (bool); function fulfillAvailableAdvancedOrders( AdvancedOrder[] calldata advancedOrders, CriteriaResolver[] calldata criteriaResolvers, FulfillmentComponent[][] calldata offerFulfillments, FulfillmentComponent[][] calldata considerationFulfillments, address fulfillerConduit ) external payable returns ( bool[] memory availableOrders, Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ); function matchOrders( Order[] calldata orders, Fulfillment[] calldata fulfillments ) external payable returns ( Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ); function matchAdvancedOrders( AdvancedOrder[] calldata orders, CriteriaResolver[] calldata criteriaResolvers, Fulfillment[] calldata fulfillments ) external payable returns ( Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ); function cancel(OrderComponents[] calldata orders) external returns (bool); function validate(Order[] calldata orders) external returns (bool); function incrementNonce() external returns (uint256 newNonce); function getOrderHash(OrderComponents calldata order) external view returns (bytes32); function getOrderStatus(bytes32 orderHash) external view returns ( bool isValidated, bool isCancelled, uint256 totalFilled, uint256 totalSize ); function getNonce(address offerer) external view returns (uint256); function name() external view returns (string memory); function version() external view returns (string memory); function DOMAIN_SEPARATOR() external view returns (bytes32); } interface ERC20Interface { function transferFrom( address, address, uint256 ) external returns (bool); } interface ERC721Interface { function transferFrom( address, address, uint256 ) external; } interface ERC1155Interface { function safeTransferFrom( address from, address to, uint256 id, uint256 amount, bytes calldata data ) external; function safeBatchTransferFrom( address from, address to, uint256[] calldata ids, uint256[] calldata amounts, bytes calldata data ) external; } interface ProxyRegistryInterface { function proxies(address user) external view returns (address proxy); } interface ProxyInterface { function proxyAssert( address dest, uint8 howToCall, bytes calldata callData ) external; function implementation() external view returns (address); } interface TokenTransferProxyInterface { function transferFrom( address token, address from, address to, uint256 amount ) external returns (bool); } interface EIP1271Interface { function isValidSignature(bytes32 digest, bytes calldata signature) external view returns (bytes4); } interface ZoneInterface { function isValidOrder( bytes32 orderHash, address caller, address offerer, bytes32 zoneHash ) external view returns (bytes4 validOrderMagicValue); function isValidOrderIncludingExtraData( bytes32 orderHash, address caller, AdvancedOrder calldata order, bytes32[] calldata priorOrderHashes ) external view returns (bytes4 validOrderMagicValue); } interface ConsiderationEventsAndErrors { event OrderFulfilled( bytes32 orderHash, address indexed offerer, address indexed zone, address fulfiller, SpentItem[] offer, ReceivedItem[] consideration ); event OrderCancelled( bytes32 orderHash, address indexed offerer, address indexed zone ); event OrderValidated( bytes32 orderHash, address indexed offerer, address indexed zone ); event NonceIncremented(uint256 newNonce, address indexed offerer);                                         } contract ConsiderationBase is ConsiderationEventsAndErrors { string internal constant _NAME = "Consideration"; string internal constant _VERSION = "rc.1"; uint256 internal constant _NOT_ENTERED = 1; uint256 internal constant _ENTERED = 2; bytes32 internal immutable _NAME_HASH; bytes32 internal immutable _VERSION_HASH; bytes32 internal immutable _EIP_712_DOMAIN_TYPEHASH; bytes32 internal immutable _OFFER_ITEM_TYPEHASH; bytes32 internal immutable _CONSIDERATION_ITEM_TYPEHASH; bytes32 internal immutable _ORDER_TYPEHASH; uint256 internal immutable _CHAIN_ID; bytes32 internal immutable _DOMAIN_SEPARATOR; ProxyRegistryInterface internal immutable _LEGACY_PROXY_REGISTRY; TokenTransferProxyInterface internal immutable _LEGACY_TOKEN_TRANSFER_PROXY; address internal immutable _REQUIRED_PROXY_IMPLEMENTATION; uint256 internal _reentrancyGuard; mapping(bytes32 => OrderStatus) internal _orderStatus; mapping(address => uint256) internal _nonces; constructor( address legacyProxyRegistry, address legacyTokenTransferProxy, address requiredProxyImplementation ) { _NAME_HASH = keccak256(bytes(_NAME)); _VERSION_HASH = keccak256(bytes(_VERSION)); bytes memory offerItemTypeString = abi.encodePacked( "OfferItem(", "uint8 itemType,", "address token,", "uint256 identifierOrCriteria,", "uint256 startAmount,", "uint256 endAmount", ")" ); bytes memory considerationItemTypeString = abi.encodePacked( "ConsiderationItem(", "uint8 itemType,", "address token,", "uint256 identifierOrCriteria,", "uint256 startAmount,", "uint256 endAmount,", "address recipient", ")" ); bytes memory orderComponentsPartialTypeString = abi.encodePacked( "OrderComponents(", "address offerer,", "address zone,", "OfferItem[] offer,", "ConsiderationItem[] consideration,", "uint8 orderType,", "uint256 startTime,", "uint256 endTime,", "bytes32 zoneHash,", "uint256 salt,", "address conduit,", "uint256 nonce", ")" ); _EIP_712_DOMAIN_TYPEHASH = keccak256( abi.encodePacked( "EIP712Domain(", "string name,", "string version,", "uint256 chainId,", "address verifyingContract", ")" ) ); _OFFER_ITEM_TYPEHASH = keccak256(offerItemTypeString); _CONSIDERATION_ITEM_TYPEHASH = keccak256(considerationItemTypeString); _ORDER_TYPEHASH = keccak256( abi.encodePacked( orderComponentsPartialTypeString, considerationItemTypeString, offerItemTypeString ) ); _CHAIN_ID = block.chainid; _DOMAIN_SEPARATOR = _deriveInitialDomainSeparator(); _LEGACY_PROXY_REGISTRY = ProxyRegistryInterface(legacyProxyRegistry); _LEGACY_TOKEN_TRANSFER_PROXY = TokenTransferProxyInterface( legacyTokenTransferProxy ); _REQUIRED_PROXY_IMPLEMENTATION = requiredProxyImplementation; _reentrancyGuard = _NOT_ENTERED; } function _deriveInitialDomainSeparator() internal view virtual returns (bytes32) { return _deriveDomainSeparator(); } function _deriveDomainSeparator() internal view virtual returns (bytes32) { return keccak256( abi.encode( _EIP_712_DOMAIN_TYPEHASH, _NAME_HASH, _VERSION_HASH, block.chainid, address(this) ) ); } } uint256 constant Common_token_offset = 0x20; uint256 constant Common_identifier_offset = 0x40; uint256 constant Common_amount_offset = 0x60; uint256 constant ReceivedItem_size = 0xa0; uint256 constant ReceivedItem_amount_offset = 0x60; uint256 constant ReceivedItem_recipient_offset = 0x80; uint256 constant ConsiderationItem_recipient_offset = 0xa0; uint256 constant ConsiderItem_recipient_offset = 0xa0; uint256 constant Execution_offerer_offset = 0x20; uint256 constant Execution_conduit_offset = 0x40; uint256 constant OrderParameters_offer_head_offset = 0x40; uint256 constant OrderParameters_consideration_head_offset = 0x60; uint256 constant OrderParameters_conduit_offset = 0x120; uint256 constant Fulfillment_itemIndex_offset = 0x20; uint256 constant AdvancedOrder_numerator_offset = 0x20; uint256 constant OneWord = 0x20; uint256 constant TwoWords = 0x40; uint256 constant ThreeWords = 0x60; uint256 constant FreeMemoryPointerSlot = 0x40; uint256 constant ZeroSlot = 0x60; uint256 constant DefaultFreeMemoryPointer = 0x80; uint256 constant BasicOrder_endAmount_cdPtr = 0x104; uint256 constant BasicOrder_considerationHashesArray_ptr = 0x160; uint256 constant EIP712_Order_size = 0x180; uint256 constant EIP712_OfferItem_size = 0xc0; uint256 constant EIP712_ConsiderationItem_size = 0xe0; uint256 constant AdditionalRecipients_size = 0x40; uint256 constant receivedItemsHash_ptr = 0x60; uint256 constant OrderFulfilled_baseSize = 0x1e0; uint256 constant OrderFulfilled_selector = ( 0x9d9af8e38d66c62e2c12f0225249fd9d721c54b83f48d9352c97c6cacdcb6f31 ); uint256 constant OrderFulfilled_baseOffset = 0x180; uint256 constant OrderFulfilled_consideration_length_baseOffset = 0x2a0; uint256 constant OrderFulfilled_offer_length_baseOffset = 0x200; uint256 constant OrderFulfilled_fulfiller_offset = 0x20; uint256 constant OrderFulfilled_offer_head_offset = 0x40; uint256 constant OrderFulfilled_offer_body_offset = 0x80; uint256 constant OrderFulfilled_consideration_head_offset = 0x60; uint256 constant OrderFulfilled_consideration_body_offset = 0x120; uint256 constant BasicOrder_considerationToken_cdPtr = 0x24; uint256 constant BasicOrder_considerationAmount_cdPtr = 0x64; uint256 constant BasicOrder_offerer_cdPtr = 0x84; uint256 constant BasicOrder_zone_cdPtr = 0xa4; uint256 constant BasicOrder_offerToken_cdPtr = 0xc4; uint256 constant BasicOrder_offerAmount_cdPtr = 0x104; uint256 constant BasicOrder_startTime_cdPtr = 0x144; uint256 constant BasicOrder_totalOriginalAdditionalRecipients_cdPtr = 0x204; uint256 constant BasicOrder_additionalRecipients_length_cdPtr = 0x264; uint256 constant BasicOrder_additionalRecipients_data_cdPtr = 0x284; uint256 constant BasicOrder_considerationItem_typeHash_ptr = 0x80; uint256 constant BasicOrder_considerationItem_itemType_ptr = 0xa0; uint256 constant BasicOrder_considerationItem_token_ptr = 0xc0; uint256 constant BasicOrder_considerationItem_identifier_ptr = 0xe0; uint256 constant BasicOrder_considerationItem_startAmount_ptr = 0x100; uint256 constant BasicOrder_considerationItem_endAmount_ptr = 0x120; uint256 constant BasicOrder_offerItem_typeHash_ptr = DefaultFreeMemoryPointer; uint256 constant BasicOrder_offerItem_itemType_ptr = 0xa0; uint256 constant BasicOrder_offerItem_token_ptr = 0xc0; uint256 constant BasicOrder_offerItem_endAmount_ptr = 0x120; uint256 constant BasicOrder_order_typeHash_ptr = 0x80; uint256 constant BasicOrder_order_offerer_ptr = 0xa0; uint256 constant BasicOrder_order_offerHashes_ptr = 0xe0; uint256 constant BasicOrder_order_considerationHashes_ptr = 0x100; uint256 constant BasicOrder_order_orderType_ptr = 0x120; uint256 constant BasicOrder_order_startTime_ptr = 0x140; uint256 constant BasicOrder_order_nonce_ptr = 0x1e0; bytes32 constant EIP2098_allButHighestBitMask = ( 0x7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff ); uint256 constant ERC20_transferFrom_signature = ( 0x23b872dd00000000000000000000000000000000000000000000000000000000 ); uint256 constant ERC20_transferFrom_sig_ptr = 0x0; uint256 constant ERC20_transferFrom_from_ptr = 0x04; uint256 constant ERC20_transferFrom_to_ptr = 0x24; uint256 constant ERC20_transferFrom_amount_ptr = 0x44; uint256 constant ERC20_transferFrom_length = 0x64; uint256 constant ERC1155_safeTransferFrom_signature = ( 0xf242432a00000000000000000000000000000000000000000000000000000000 ); uint256 constant ERC1155_safeTransferFrom_sig_ptr = 0x0; uint256 constant ERC1155_safeTransferFrom_from_ptr = 0x04; uint256 constant ERC1155_safeTransferFrom_to_ptr = 0x24; uint256 constant ERC1155_safeTransferFrom_id_ptr = 0x44; uint256 constant ERC1155_safeTransferFrom_amount_ptr = 0x64; uint256 constant ERC1155_safeTransferFrom_data_offset_ptr = 0x84; uint256 constant ERC1155_safeTransferFrom_data_length_ptr = 0xa4; uint256 constant ERC1155_safeTransferFrom_length = 0xc4; uint256 constant ERC1155_safeTransferFrom_data_length_offset = 0xa0; uint256 constant ERC721_transferFrom_signature = ERC20_transferFrom_signature; uint256 constant ERC721_transferFrom_sig_ptr = 0x0; uint256 constant ERC721_transferFrom_from_ptr = 0x04; uint256 constant ERC721_transferFrom_to_ptr = 0x24; uint256 constant ERC721_transferFrom_id_ptr = 0x44; uint256 constant ERC721_transferFrom_length = 0x64; uint256 constant NoContract_error_signature = ( 0x5f15d67200000000000000000000000000000000000000000000000000000000 ); uint256 constant NoContract_error_sig_ptr = 0x0; uint256 constant NoContract_error_token_ptr = 0x4; uint256 constant NoContract_error_length = 0x24; uint256 constant TokenTransferGenericFailure_error_signature = ( 0xf486bc8700000000000000000000000000000000000000000000000000000000 ); uint256 constant TokenTransferGenericFailure_error_sig_ptr = 0x0; uint256 constant TokenTransferGenericFailure_error_token_ptr = 0x4; uint256 constant TokenTransferGenericFailure_error_from_ptr = 0x24; uint256 constant TokenTransferGenericFailure_error_to_ptr = 0x44; uint256 constant TokenTransferGenericFailure_error_id_ptr = 0x64; uint256 constant TokenTransferGenericFailure_error_amount_ptr = 0x84; uint256 constant TokenTransferGenericFailure_error_length = 0xa4; uint256 constant BadReturnValueFromERC20OnTransfer_error_signature = ( 0x9889192300000000000000000000000000000000000000000000000000000000 ); uint256 constant BadReturnValueFromERC20OnTransfer_error_sig_ptr = 0x0; uint256 constant BadReturnValueFromERC20OnTransfer_error_token_ptr = 0x4; uint256 constant BadReturnValueFromERC20OnTransfer_error_from_ptr = 0x24; uint256 constant BadReturnValueFromERC20OnTransfer_error_to_ptr = 0x44; uint256 constant BadReturnValueFromERC20OnTransfer_error_amount_ptr = 0x64; uint256 constant BadReturnValueFromERC20OnTransfer_error_length = 0x84; contract ConsiderationPure is ConsiderationBase { constructor( address legacyProxyRegistry, address legacyTokenTransferProxy, address requiredProxyImplementation ) ConsiderationBase( legacyProxyRegistry, legacyTokenTransferProxy, requiredProxyImplementation ) {} function _applyCriteriaResolvers( AdvancedOrder[] memory advancedOrders, CriteriaResolver[] memory criteriaResolvers ) internal pure { unchecked { for (uint256 i = 0; i < criteriaResolvers.length; ++i) { CriteriaResolver memory criteriaResolver = criteriaResolvers[i]; uint256 orderIndex = criteriaResolver.orderIndex; if (orderIndex >= advancedOrders.length) { revert("OrderCriteriaResolverOutOfRange"); } if (advancedOrders[orderIndex].numerator == 0) { continue; } OrderParameters memory orderParameters = ( advancedOrders[orderIndex].parameters ); uint256 componentIndex = criteriaResolver.index; ItemType itemType; uint256 identifierOrCriteria; if (criteriaResolver.side == Side.OFFER) { if (componentIndex >= orderParameters.offer.length) { revert("OfferCriteriaResolverOutOfRange"); } OfferItem memory offer = ( orderParameters.offer[componentIndex] ); itemType = offer.itemType; identifierOrCriteria = offer.identifierOrCriteria; ItemType newItemType; assembly { newItemType := sub(3, eq(itemType, 4)) } offer.itemType = newItemType; offer.identifierOrCriteria = criteriaResolver.identifier; } else { if ( componentIndex >= orderParameters.consideration.length ) { revert("ConsiderationCriteriaResolverOutOfRange"); } ConsiderationItem memory consideration = ( orderParameters.consideration[componentIndex] ); itemType = consideration.itemType; identifierOrCriteria = consideration.identifierOrCriteria; ItemType newItemType; assembly { newItemType := sub(3, eq(itemType, 4)) } consideration.itemType = newItemType; consideration.identifierOrCriteria = ( criteriaResolver.identifier ); } if (!_isItemWithCriteria(itemType)) { revert("CriteriaNotEnabledForItem"); } if (identifierOrCriteria != uint256(0)) { _verifyProof( criteriaResolver.identifier, identifierOrCriteria, criteriaResolver.criteriaProof ); } } for (uint256 i = 0; i < advancedOrders.length; ++i) { AdvancedOrder memory advancedOrder = advancedOrders[i]; if (advancedOrder.numerator == 0) { continue; } uint256 totalItems = ( advancedOrder.parameters.consideration.length ); for (uint256 j = 0; j < totalItems; ++j) { if ( _isItemWithCriteria( advancedOrder.parameters.consideration[j].itemType ) ) { revert("UnresolvedConsiderationCriteria"); } } totalItems = advancedOrder.parameters.offer.length; for (uint256 j = 0; j < totalItems; ++j) { if ( _isItemWithCriteria( advancedOrder.parameters.offer[j].itemType ) ) { revert("UnresolvedOfferCriteria"); } } } } } function _locateCurrentAmount( uint256 startAmount, uint256 endAmount, uint256 elapsed, uint256 remaining, uint256 duration, bool roundUp ) internal pure returns (uint256) { if (startAmount != endAmount) { uint256 extraCeiling = 0; if (roundUp) { unchecked { extraCeiling = duration - 1; } } uint256 totalBeforeDivision = ((startAmount * remaining) + (endAmount * elapsed) + extraCeiling); uint256 newAmount; assembly { newAmount := div(totalBeforeDivision, duration) } return newAmount; } return endAmount; } function _getFraction( uint256 numerator, uint256 denominator, uint256 value ) internal pure returns (uint256 newValue) { if (numerator == denominator) { return value; } uint256 valueTimesNumerator = value * numerator; bool exact; assembly { newValue := div(valueTimesNumerator, denominator) exact := iszero(mulmod(value, numerator, denominator)) } if (!exact) { revert("InexactFraction"); } } function _compressExecutions(Execution[] memory executions) internal pure returns ( Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ) { unchecked { uint256 totalExecutions = executions.length; if (totalExecutions <= 1) { return (executions, new BatchExecution[](0)); } uint256 total1155Executions = 0; uint256[] memory indexBy1155 = new uint256[](totalExecutions); for (uint256 i = 0; i < executions.length; ++i) { if (executions[i].item.itemType == ItemType.ERC1155) { indexBy1155[total1155Executions++] = i; } } if (total1155Executions <= 1) { return (executions, new BatchExecution[](0)); } Batch[] memory batches = new Batch[](total1155Executions); uint256 initialExecutionIndex = indexBy1155[0]; bytes32 hash = _getHashByExecutionIndex( executions, initialExecutionIndex ); uint256[] memory executionIndices = new uint256[](1); executionIndices[0] = initialExecutionIndex; batches[0].hash = hash; batches[0].executionIndices = executionIndices; uint256 uniqueHashes = 1; for (uint256 i = 1; i < total1155Executions; ++i) { uint256 executionIndex = indexBy1155[i]; hash = _getHashByExecutionIndex(executions, executionIndex); bool foundMatchingHash = false; for (uint256 j = 0; j < uniqueHashes; ++j) { if (hash == batches[j].hash) { uint256[] memory oldExecutionIndices = ( batches[j].executionIndices ); uint256 originalLength = oldExecutionIndices.length; uint256[] memory newExecutionIndices = ( new uint256[](originalLength + 1) ); for (uint256 k = 0; k < originalLength; ++k) { newExecutionIndices[k] = oldExecutionIndices[k]; } newExecutionIndices[originalLength] = executionIndex; batches[j].executionIndices = newExecutionIndices; foundMatchingHash = true; break; } } if (!foundMatchingHash) { executionIndices[0] = executionIndex; batches[uniqueHashes].hash = hash; batches[uniqueHashes++].executionIndices = executionIndices; } } if (uniqueHashes == total1155Executions) { return (executions, new BatchExecution[](0)); } uint256[] memory usedInBatch = new uint256[](totalExecutions); uint256[] memory totals = new uint256[](2); for (uint256 i = 0; i < uniqueHashes; ++i) { uint256[] memory indices = batches[i].executionIndices; uint256 indicesLength = indices.length; if (indicesLength >= 2) { ++totals[1]; totals[0] += indicesLength; for (uint256 j = 0; j < indicesLength; ++j) { usedInBatch[indices[j]] = i + 1; } } } return _splitExecution( executions, batches, usedInBatch, totals[0], totals[1] ); } } function _splitExecution( Execution[] memory executions, Batch[] memory batches, uint256[] memory batchExecutionPointers, uint256 totalUsedInBatch, uint256 totalBatches ) internal pure returns (Execution[] memory, BatchExecution[] memory) { unchecked { uint256 totalExecutions = executions.length; Execution[] memory standardExecutions = new Execution[]( totalExecutions - totalUsedInBatch ); BatchExecution[] memory batchExecutions = new BatchExecution[]( totalBatches ); uint256 nextStandardExecutionIndex = 0; uint256[] memory batchElementIndices = new uint256[](totalBatches); for (uint256 i = 0; i < totalExecutions; ++i) { uint256 batchExecutionPointer = batchExecutionPointers[i]; Execution memory execution = executions[i]; if (batchExecutionPointer == 0) { standardExecutions[nextStandardExecutionIndex++] = ( execution ); } else { uint256 batchIndex = batchExecutionPointer - 1; if (batchExecutions[batchIndex].token == address(0)) { uint256 totalElements = ( batches[batchIndex].executionIndices.length ); batchExecutions[batchIndex] = BatchExecution( execution.item.token, execution.offerer, execution.item.recipient, new uint256[](totalElements), new uint256[](totalElements), execution.conduit ); } uint256 batchElementIndex = ( batchElementIndices[batchIndex]++ ); batchExecutions[batchIndex].tokenIds[batchElementIndex] = ( execution.item.identifier ); uint256 amount = execution.item.amount; _assertNonZeroAmount(amount); batchExecutions[batchIndex].amounts[batchElementIndex] = ( amount ); } } return (standardExecutions, batchExecutions); } } function _applyFraction( uint256 startAmount, uint256 endAmount, uint256 numerator, uint256 denominator, uint256 elapsed, uint256 remaining, uint256 duration, bool roundUp ) internal pure returns (uint256 amount) { if (startAmount == endAmount) { amount = _getFraction(numerator, denominator, endAmount); } else { amount = _locateCurrentAmount( _getFraction(numerator, denominator, startAmount), _getFraction(numerator, denominator, endAmount), elapsed, remaining, duration, roundUp ); } } function _aggregateValidFulfillmentConsiderationItems( AdvancedOrder[] memory advancedOrders, FulfillmentComponent[] memory considerationComponents, uint256 startIndex ) internal pure returns (ReceivedItem memory receivedItem) { bool invalidFulfillment; assembly { let totalOrders := mload(advancedOrders) let i := startIndex let fulfillmentPtr := mload( add(add(considerationComponents, 0x20), mul(i, 0x20)) ) let orderIndex := mload(fulfillmentPtr) let itemIndex := mload(add(fulfillmentPtr, 0x20)) invalidFulfillment := iszero(lt(orderIndex, totalOrders)) if iszero(invalidFulfillment) { let orderPtr := mload( mload( add(add(advancedOrders, 0x20), mul(orderIndex, 0x20)) ) ) let considerationArrPtr := mload( add(orderPtr, 0x60) ) invalidFulfillment := iszero( lt(itemIndex, mload(considerationArrPtr)) ) if iszero(invalidFulfillment) { let considerationItemPtr := mload( add( add(considerationArrPtr, 0x20), mul(itemIndex, 0x20) ) ) mstore(receivedItem, mload(considerationItemPtr)) mstore( add(receivedItem, 0x20), mload(add(considerationItemPtr, 0x20)) ) mstore( add(receivedItem, 0x40), mload( add(considerationItemPtr, 0x40) ) ) let amountPtr := add( considerationItemPtr, 0x60 ) mstore( add(receivedItem, 0x60), mload(amountPtr) ) mstore(amountPtr, 0) mstore( add(receivedItem, 0x80), mload( add( considerationItemPtr, 0xa0 ) ) ) i := add(i, 1) for {} lt(i, mload(considerationComponents)) { i := add(i, 1) } { fulfillmentPtr := mload( add( add(considerationComponents, 0x20), mul(i, 0x20) ) ) orderIndex := mload(fulfillmentPtr) itemIndex := mload(add(fulfillmentPtr, 0x20)) invalidFulfillment := iszero( lt(orderIndex, totalOrders) ) if invalidFulfillment { break } orderPtr := mload( add( add(advancedOrders, 0x20), mul(orderIndex, 0x20) ) ) if mload( add(orderPtr, 0x20) ) { orderPtr := mload(orderPtr) considerationArrPtr := mload( add( orderPtr, 0x60 ) ) invalidFulfillment := iszero( lt(itemIndex, mload(considerationArrPtr)) ) if invalidFulfillment { break } considerationItemPtr := mload( add( add(considerationArrPtr, 0x20), mul(itemIndex, 0x20) ) ) amountPtr := add( considerationItemPtr, 0x60 ) mstore( add(receivedItem, 0x60), add( mload( add(receivedItem, 0x60) ), mload(amountPtr) ) ) mstore(amountPtr, 0) invalidFulfillment := iszero( and( eq( mload( add( considerationItemPtr, 0xa0 ) ), mload( add( receivedItem, 0x80 ) ) ), and( eq( mload(considerationItemPtr), mload(receivedItem) ), and( eq( mload( add( considerationItemPtr, 0x20 ) ), mload( add( receivedItem, 0x20 ) ) ), eq( mload( add( considerationItemPtr, 0x40 ) ), mload( add( receivedItem, 0x40 ) ) ) ) ) ) ) if invalidFulfillment { break } } } } } } if (invalidFulfillment) { revert("InvalidFulfillmentComponentData"); } } function _assertIsValidOrderStaticcallSuccess( bool success, bytes32 orderHash ) internal pure { if (!success) { _revertWithReasonIfOneIsReturned(); revert("InvalidRestrictedOrder"); } bytes4 result; assembly { if eq(returndatasize(), 0x20) { returndatacopy(0, 0, 0x20) result := mload(0) } } if (result != ZoneInterface.isValidOrder.selector) { revert("InvalidRestrictedOrder"); } } function _verifyOrderStatus( bytes32 orderHash, OrderStatus memory orderStatus, bool onlyAllowUnused, bool revertOnInvalid ) internal pure returns (bool valid) { if (orderStatus.isCancelled) { if (revertOnInvalid) { revert("OrderIsCancelled"); } return false; } if (orderStatus.numerator != 0) { if (onlyAllowUnused) { revert("OrderPartiallyFilled"); } else if (orderStatus.numerator >= orderStatus.denominator) { if (revertOnInvalid) { revert("OrderAlreadyFilled"); } return false; } } valid = true; } function _getHashByExecutionIndex( Execution[] memory executions, uint256 executionIndex ) internal pure returns (bytes32) { Execution memory execution = executions[executionIndex]; ReceivedItem memory item = execution.item; return _hashBatchableItemIdentifier( item.token, execution.offerer, item.recipient, execution.conduit ); } function _hashBatchableItemIdentifier( address token, address from, address to, address conduit ) internal pure returns (bytes32 value) { assembly { mstore(0x20, conduit) mstore(0x1c, to) mstore(0x08, from) mstore(0x00, or(shl(0x60, token), shr(0x40, from))) value := keccak256(0x00, 0x40) } } function _hashDigest(bytes32 domainSeparator, bytes32 orderHash) internal pure returns (bytes32 value) { assembly { mstore( 0x00, 0x1901000000000000000000000000000000000000000000000000000000000000 ) mstore(0x02, domainSeparator) mstore(0x22, orderHash) value := keccak256(0x00, 0x42) mstore(0x22, 0) } } function _isItemWithCriteria(ItemType itemType) internal pure returns (bool withCriteria) { assembly { withCriteria := gt(itemType, 3) } } function _doesNotSupportPartialFills(OrderType orderType) internal pure returns (bool isFullOrder) { assembly { isFullOrder := iszero(and(orderType, 1)) } } function _convertOrderToAdvanced(Order calldata order) internal pure returns (AdvancedOrder memory advancedOrder) { advancedOrder = AdvancedOrder( order.parameters, 1, 1, order.signature, "" ); } function _convertOrdersToAdvanced(Order[] calldata orders) internal pure returns (AdvancedOrder[] memory advancedOrders) { uint256 totalOrders = orders.length; advancedOrders = new AdvancedOrder[](totalOrders); unchecked { for (uint256 i = 0; i < totalOrders; ++i) { advancedOrders[i] = _convertOrderToAdvanced(orders[i]); } } return advancedOrders; } function _revertWithReasonIfOneIsReturned() internal pure { assembly { if returndatasize() { returndatacopy(0, 0, returndatasize()) revert(0, returndatasize()) } } } function _verifyProof( uint256 leaf, uint256 root, bytes32[] memory proof ) internal pure { bytes32 computedHash = bytes32(leaf); unchecked { for (uint256 i = 0; i < proof.length; ++i) { bytes32 proofElement = proof[i]; if (computedHash <= proofElement) { computedHash = _efficientHash(computedHash, proofElement); } else { computedHash = _efficientHash(proofElement, computedHash); } } } if (computedHash != bytes32(root)) { revert("InvalidProof"); } } function _efficientHash(bytes32 a, bytes32 b) internal pure returns (bytes32 value) { assembly { mstore(0x00, a) mstore(0x20, b) value := keccak256(0x00, 0x40) } } function _assertConsiderationLengthIsNotLessThanOriginalConsiderationLength( uint256 suppliedConsiderationItemTotal, uint256 originalConsiderationItemTotal ) internal pure { if (suppliedConsiderationItemTotal < originalConsiderationItemTotal) { revert("MissingOriginalConsiderationItems"); } } function _assertNonZeroAmount(uint256 amount) internal pure { if (amount == 0) { revert("MissingItemAmount"); } } function _assertValidBasicOrderParameterOffsets() internal pure { bool validOffsets; assembly { validOffsets := and( eq(calldataload(0x04), 0x20), eq(calldataload(0x224), 0x240) ) validOffsets := and( validOffsets, eq( calldataload(0x244), add(0x260, mul(calldataload(0x264), 0x40)) ) ) } if (!validOffsets) { revert("InvalidBasicOrderParameterEncoding"); } } } contract ConsiderationInternalView is ConsiderationPure { constructor( address legacyProxyRegistry, address legacyTokenTransferProxy, address requiredProxyImplementation ) ConsiderationPure( legacyProxyRegistry, legacyTokenTransferProxy, requiredProxyImplementation ) {} function _assertNonReentrant() internal view { if (_reentrancyGuard != _NOT_ENTERED) { revert("NoReentrantCalls"); } } function _verifyTime( uint256 startTime, uint256 endTime, bool revertOnInvalid ) internal view returns (bool valid) { if (startTime > block.timestamp || endTime <= block.timestamp) { if (revertOnInvalid) { revert("InvalidTime"); } return false; } valid = true; } function _assertValidTokenTransfer( bool success, address token, address from, address to, uint256 tokenId, uint256 amount ) internal view { if (!success) { _revertWithReasonIfOneIsReturned(); revert("TokenTransferGenericFailure"); } _assertContractIsDeployed(token); } function _assertContractIsDeployed(address account) internal view { uint256 returnDataSize; assembly { returnDataSize := returndatasize() } if (returnDataSize == 0 && account.code.length == 0) { revert("NoContract"); } } function _verifySignature( address offerer, bytes32 orderHash, bytes memory signature ) internal view { if (offerer == msg.sender) { return; } bytes32 digest = _hashDigest(_domainSeparator(), orderHash); bytes32 r; bytes32 s; uint8 v; if (signature.length == 64) { bytes32 vs; assembly { r := mload(add(signature, 0x20)) vs := mload(add(signature, 0x40)) s := and(vs, 0x7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff) v := add(shr(255, vs), 27) } } else if (signature.length == 65) { assembly { r := mload(add(signature, 0x20)) s := mload(add(signature, 0x40)) v := byte(0, mload(add(signature, 0x60))) } if (v != 27 && v != 28) { revert("BadSignatureV"); } } else { _verifySignatureViaERC1271(offerer, digest, signature); return; } address signer = ecrecover(digest, v, r, s); if (signer == address(0)) { revert("InvalidSignature"); } else if (signer != offerer) { _verifySignatureViaERC1271(offerer, digest, signature); } } function _verifySignatureViaERC1271( address offerer, bytes32 digest, bytes memory signature ) internal view { bool success = _staticcall( offerer, abi.encodeWithSelector( EIP1271Interface.isValidSignature.selector, digest, signature ) ); if (!success) { _revertWithReasonIfOneIsReturned(); revert("BadContractSignature"); } bytes4 result; assembly { if eq(returndatasize(), 0x20) { returndatacopy(0, 0, 0x20) result := mload(0) } } if (result != EIP1271Interface.isValidSignature.selector) { revert("InvalidSigner"); } } function _staticcall(address target, bytes memory callData) internal view returns (bool success) { (success, ) = target.staticcall(callData); } function _domainSeparator() internal view returns (bytes32) { return block.chainid == _CHAIN_ID ? _DOMAIN_SEPARATOR : _deriveDomainSeparator(); } function _getOrderHash( OrderParameters memory orderParameters, uint256 nonce ) internal view returns (bytes32 orderHash) { uint256 originalConsiderationLength = ( orderParameters.totalOriginalConsiderationItems ); bytes32 offerHash; bytes32 typeHash = _OFFER_ITEM_TYPEHASH; assembly { let hashArrPtr := mload(0x40) let offerArrPtr := mload(add(orderParameters, 0x40)) let offerLength := mload(offerArrPtr) offerArrPtr := add(offerArrPtr, 0x20) for { let i := 0 } lt(i, offerLength) { i := add(i, 1) } { let ptr := sub(mload(offerArrPtr), 0x20) let value := mload(ptr) mstore(ptr, typeHash) mstore(hashArrPtr, keccak256(ptr, 0xc0)) mstore(ptr, value) offerArrPtr := add(offerArrPtr, 0x20) hashArrPtr := add(hashArrPtr, 0x20) } offerHash := keccak256( mload(0x40), mul(offerLength, 0x20) ) } bytes32 considerationHash; typeHash = _CONSIDERATION_ITEM_TYPEHASH; assembly { let hashArrPtr := mload(0x40) let considerationArrPtr := add( mload(add(orderParameters, 0x60)), 0x20 ) for { let i := 0 } lt(i, originalConsiderationLength) { i := add(i, 1) } { let ptr := sub(mload(considerationArrPtr), 0x20) let value := mload(ptr) mstore(ptr, typeHash) mstore(hashArrPtr, keccak256(ptr, 0xe0)) mstore(ptr, value) considerationArrPtr := add(considerationArrPtr, 0x20) hashArrPtr := add(hashArrPtr, 0x20) } considerationHash := keccak256( mload(0x40), mul(originalConsiderationLength, 0x20) ) } typeHash = _ORDER_TYPEHASH; assembly { let typeHashPtr := sub(orderParameters, 0x20) let previousValue := mload(typeHashPtr) mstore(typeHashPtr, typeHash) let offerHeadPtr := add(orderParameters, 0x40) let offerDataPtr := mload(offerHeadPtr) mstore(offerHeadPtr, offerHash) let considerationHeadPtr := add(orderParameters, 0x60) let considerationDataPtr := mload(considerationHeadPtr) mstore(considerationHeadPtr, considerationHash) let noncePtr := add(orderParameters, 0x140) mstore(noncePtr, nonce) orderHash := keccak256(typeHashPtr, 0x180) mstore(typeHashPtr, previousValue) mstore(offerHeadPtr, offerDataPtr) mstore(considerationHeadPtr, considerationDataPtr) mstore(noncePtr, originalConsiderationLength) } } function _assertConsiderationLengthAndGetNoncedOrderHash( OrderParameters memory orderParameters ) internal view returns (bytes32) { _assertConsiderationLengthIsNotLessThanOriginalConsiderationLength( orderParameters.consideration.length, orderParameters.totalOriginalConsiderationItems ); return _getOrderHash(orderParameters, _nonces[orderParameters.offerer]); } function _assertRestrictedBasicOrderValidity( bytes32 orderHash, bytes32 zoneHash, OrderType orderType, address offerer, address zone ) internal view { if ( uint256(orderType) > 1 && msg.sender != zone && msg.sender != offerer ) { bool success = _staticcall( zone, abi.encodeWithSelector( ZoneInterface.isValidOrder.selector, orderHash, msg.sender, offerer, zoneHash ) ); _assertIsValidOrderStaticcallSuccess(success, orderHash); } } function _assertRestrictedAdvancedOrderValidity( AdvancedOrder memory advancedOrder, bytes32[] memory priorOrderHashes, bytes32 orderHash, bytes32 zoneHash, OrderType orderType, address offerer, address zone ) internal view { if ( uint256(orderType) > 1 && msg.sender != zone && msg.sender != offerer ) { bool success; if (advancedOrder.extraData.length == 0) { success = _staticcall( zone, abi.encodeWithSelector( ZoneInterface.isValidOrder.selector, orderHash, msg.sender, offerer, zoneHash ) ); } else { success = _staticcall( zone, abi.encodeWithSelector( ZoneInterface.isValidOrderIncludingExtraData.selector, orderHash, msg.sender, advancedOrder, priorOrderHashes ) ); } _assertIsValidOrderStaticcallSuccess(success, orderHash); } } function _applyFulfillment( AdvancedOrder[] memory advancedOrders, FulfillmentComponent[] memory offerComponents, FulfillmentComponent[] memory considerationComponents ) internal view returns (Execution memory execution) { if ( offerComponents.length == 0 || considerationComponents.length == 0 ) { revert("OfferAndConsiderationRequiredOnFulfillment"); } ReceivedItem memory considerationItem = ( _aggregateValidFulfillmentConsiderationItems( advancedOrders, considerationComponents, 0 ) ); ( execution ) = _aggregateValidFulfillmentOfferItems( advancedOrders, offerComponents, 0 ); if ( execution.item.itemType != considerationItem.itemType || execution.item.token != considerationItem.token || execution.item.identifier != considerationItem.identifier ) { revert("MismatchedFulfillmentOfferAndConsiderationComponents"); } if (considerationItem.amount > execution.item.amount) { FulfillmentComponent memory targetComponent = ( considerationComponents[0] ); advancedOrders[targetComponent.orderIndex] .parameters .consideration[targetComponent.itemIndex] .startAmount = considerationItem.amount - execution.item.amount; considerationItem.amount = execution.item.amount; } else { FulfillmentComponent memory targetComponent = (offerComponents[0]); advancedOrders[targetComponent.orderIndex] .parameters .offer[targetComponent.itemIndex] .startAmount = execution.item.amount - considerationItem.amount; } execution.item.amount = considerationItem.amount; execution.item.recipient = considerationItem.recipient; return execution; } function _aggregateAvailable( AdvancedOrder[] memory advancedOrders, Side side, FulfillmentComponent[] memory fulfillmentComponents, address fulfillerConduit ) internal view returns (Execution memory execution) { if (fulfillmentComponents.length == 0) { revert("MissingFulfillmentComponentOnAggregation"); } uint256 nextComponentIndex = 0; unchecked { for (uint256 i = 0; i < fulfillmentComponents.length; ++i) { uint256 orderIndex = fulfillmentComponents[i].orderIndex; if (orderIndex >= advancedOrders.length) { revert("FulfilledOrderIndexOutOfRange"); } if (advancedOrders[orderIndex].numerator != 0) { nextComponentIndex = i + 1; break; } } } if (nextComponentIndex == 0) { return Execution( ReceivedItem( ItemType.NATIVE, address(0), 0, 0, payable(address(0)) ), address(0), address(0) ); } if (side == Side.OFFER) { return _aggregateValidFulfillmentOfferItems( advancedOrders, fulfillmentComponents, nextComponentIndex - 1 ); } else { return _aggregateConsiderationItems( advancedOrders, fulfillmentComponents, nextComponentIndex - 1, fulfillerConduit ); } } function _aggregateValidFulfillmentOfferItems( AdvancedOrder[] memory advancedOrders, FulfillmentComponent[] memory offerComponents, uint256 startIndex ) internal view returns (Execution memory execution) { uint256 amount; bool invalidFulfillment; assembly { let fulfillmentPtr := mload( add(add(offerComponents, 0x20), mul(startIndex, 0x20)) ) let orderIndex := mload(fulfillmentPtr) let itemIndex := mload( add(fulfillmentPtr, 0x20) ) invalidFulfillment := iszero(lt(orderIndex, mload(advancedOrders))) let orderPtr := mload( mload( add( add(advancedOrders, 0x20), mul(orderIndex, 0x20) ) ) ) let offerArrPtr := mload( add(orderPtr, 0x40) ) invalidFulfillment := or( iszero(lt(itemIndex, mload(offerArrPtr))), invalidFulfillment ) let offerItemPtr := mload( add( add(offerArrPtr, 0x20), mul(itemIndex, 0x20) ) ) let receivedItemPtr := mload(execution) mstore(receivedItemPtr, mload(offerItemPtr)) mstore( add(receivedItemPtr, 0x20), mload(add(offerItemPtr, 0x20)) ) mstore( add(receivedItemPtr, 0x40), mload(add(offerItemPtr, 0x40)) ) let amountPtr := add(offerItemPtr, 0x60) amount := mload(amountPtr) mstore( add(receivedItemPtr, 0x80), caller() ) mstore(amountPtr, 0) mstore(add(execution, 0x20), mload(orderPtr)) mstore( add(execution, 0x40), mload(add(orderPtr, 0x120)) ) } assembly { let receivedItemPtr := mload(execution) for { let i := add(startIndex, 1) } and(iszero(invalidFulfillment), lt(i, mload(offerComponents))) { i := add(i, 1) } { let fulfillmentPtr := mload( add(add(offerComponents, 0x20), mul(i, 0x20)) ) let orderIndex := mload(fulfillmentPtr) let itemIndex := mload( add(fulfillmentPtr, 0x20) ) invalidFulfillment := iszero( lt(orderIndex, mload(advancedOrders)) ) if invalidFulfillment { break } let orderPtr := mload( add(add(advancedOrders, 0x20), mul(orderIndex, 0x20)) ) if mload(add(orderPtr, 0x20)) { orderPtr := mload(orderPtr) let offerArrPtr := mload( add(orderPtr, 0x40) ) invalidFulfillment := iszero( lt(itemIndex, mload(offerArrPtr)) ) if invalidFulfillment { break } let offerItemPtr := mload( add( add(offerArrPtr, 0x20), mul(itemIndex, 0x20) ) ) let amountPtr := add(offerItemPtr, 0x60) amount := add(amount, mload(amountPtr)) mstore(amountPtr, 0) invalidFulfillment := iszero( and( eq( mload( add(offerItemPtr, 0x40) ), mload( add( receivedItemPtr, 0x40 ) ) ), and( and( eq( mload(orderPtr), mload( add(execution, 0x20) ) ), eq( mload( add( orderPtr, 0x120 ) ), mload( add( execution, 0x40 ) ) ) ), and( eq( mload(offerItemPtr), mload(receivedItemPtr) ), eq( mload( add( offerItemPtr, 0x20 ) ), mload( add( receivedItemPtr, 0x20 ) ) ) ) ) ) ) } } mstore(add(receivedItemPtr, 0x60), amount) } if (invalidFulfillment) { revert("InvalidFulfillmentComponentData"); } } function _aggregateConsiderationItems( AdvancedOrder[] memory advancedOrders, FulfillmentComponent[] memory considerationComponents, uint256 nextComponentIndex, address fulfillerConduit ) internal view returns (Execution memory execution) { ReceivedItem memory receiveConsiderationItem = ( _aggregateValidFulfillmentConsiderationItems( advancedOrders, considerationComponents, nextComponentIndex ) ); execution = Execution( receiveConsiderationItem, msg.sender, fulfillerConduit ); } } contract ConsiderationInternal is ConsiderationInternalView { constructor( address legacyProxyRegistry, address legacyTokenTransferProxy, address requiredProxyImplementation ) ConsiderationInternalView( legacyProxyRegistry, legacyTokenTransferProxy, requiredProxyImplementation ) {} function _prepareBasicFulfillmentFromCalldata( BasicOrderParameters calldata parameters, OrderType orderType, ItemType receivedItemType, ItemType additionalRecipientsItemType, address additionalRecipientsToken, ItemType offeredItemType ) internal { _setReentrancyGuard(); _verifyTime(parameters.startTime, parameters.endTime, true); _assertValidBasicOrderParameterOffsets(); _assertConsiderationLengthIsNotLessThanOriginalConsiderationLength( parameters.additionalRecipients.length + 1, parameters.totalOriginalAdditionalRecipients ); bytes32 orderHash; { bytes32 typeHash = _CONSIDERATION_ITEM_TYPEHASH; assembly { mstore(0x80, typeHash) mstore( 0xa0, receivedItemType ) calldatacopy( 0xc0, 0x24, 0x60 ) calldatacopy( 0x120, 0x64, 0x40 ) mstore( 0x160, keccak256( 0x80, 0xe0 ) ) let len := calldataload( 0x264 ) let eventConsiderationArrPtr := add( 0x2a0, mul(0x20, len) ) mstore( eventConsiderationArrPtr, add( calldataload( 0x264 ), 1 ) ) eventConsiderationArrPtr := add(eventConsiderationArrPtr, 0x20) mstore(eventConsiderationArrPtr, receivedItemType) calldatacopy( add(eventConsiderationArrPtr, 0x20), 0x24, 0x80 ) let considerationHashesPtr := 0x160 mstore( 0xa0, additionalRecipientsItemType ) mstore( 0xc0, additionalRecipientsToken ) mstore(0xe0, 0) len := calldataload( 0x204 ) let i := 0 for {} lt(i, len) { i := add(i, 1) } { let additionalRecipientCdPtr := add( 0x284, mul(0x40, i) ) calldatacopy( 0x100, additionalRecipientCdPtr, 0x20 ) calldatacopy( 0x120, additionalRecipientCdPtr, 0x40 ) considerationHashesPtr := add(considerationHashesPtr, 0x20) mstore( considerationHashesPtr, keccak256( 0x80, 0xe0 ) ) eventConsiderationArrPtr := add( eventConsiderationArrPtr, 0xa0 ) mstore( eventConsiderationArrPtr, additionalRecipientsItemType ) mstore( add(eventConsiderationArrPtr, 0x20), additionalRecipientsToken ) calldatacopy( add( eventConsiderationArrPtr, 0x60 ), additionalRecipientCdPtr, 0x40 ) } mstore( 0x60, keccak256( 0x160, mul(add(len, 1), 32) ) ) len := calldataload( 0x264 ) for {} lt(i, len) { i := add(i, 1) } { let additionalRecipientCdPtr := add( 0x284, mul(0x40, i) ) eventConsiderationArrPtr := add( eventConsiderationArrPtr, 0xa0 ) mstore( eventConsiderationArrPtr, additionalRecipientsItemType ) mstore( add(eventConsiderationArrPtr, 0x20), additionalRecipientsToken ) calldatacopy( add( eventConsiderationArrPtr, 0x60 ), additionalRecipientCdPtr, 0x40 ) } } } { bytes32 typeHash = _OFFER_ITEM_TYPEHASH; assembly { mstore(0x80, typeHash) mstore(0xa0, offeredItemType) calldatacopy( 0xc0, 0xc4, 0x60 ) calldatacopy( 0x120, 0x104, 0x20 ) mstore( 0x00, keccak256( 0x80, 0xc0 ) ) mstore(0xe0, keccak256(0x00, 0x20)) let eventConsiderationArrPtr := add( 0x200, mul( 0x20, calldataload( 0x264 ) ) ) mstore(eventConsiderationArrPtr, 1) mstore(add(eventConsiderationArrPtr, 0x20), offeredItemType) calldatacopy( add(eventConsiderationArrPtr, 0x40), 0xc4, 0x60 ) } } { address offerer; assembly { offerer := calldataload(0x84) } uint256 nonce = _nonces[offerer]; bytes32 typeHash = _ORDER_TYPEHASH; assembly { mstore(0x80, typeHash) calldatacopy( 0xa0, 0x84, 0x40 ) mstore( 0x100, mload(0x60) ) mstore(0x120, orderType) calldatacopy( 0x140, 0x144, 0xa0 ) mstore(0x1e0, nonce) orderHash := keccak256( 0x80, 0x180 ) } } assembly { let eventDataPtr := add( 0x180, mul( 0x20, calldataload(0x264) ) ) mstore(eventDataPtr, orderHash) mstore(add(eventDataPtr, 0x20), caller()) mstore( add(eventDataPtr, 0x40), 0x80 ) mstore( add(eventDataPtr, 0x60), 0x120 ) let dataSize := add( 0x1e0, mul( calldataload(0x264), 0xa0 ) ) log3( eventDataPtr, dataSize, 0x9d9af8e38d66c62e2c12f0225249fd9d721c54b83f48d9352c97c6cacdcb6f31, calldataload(0x84), calldataload(0xa4) ) mstore(0x60, 0) } _assertRestrictedBasicOrderValidity( orderHash, parameters.zoneHash, orderType, parameters.offerer, parameters.zone ); _validateBasicOrderAndUpdateStatus( orderHash, parameters.offerer, parameters.signature ); } function _validateBasicOrderAndUpdateStatus( bytes32 orderHash, address offerer, bytes memory signature ) internal { OrderStatus memory orderStatus = _orderStatus[orderHash]; _verifyOrderStatus( orderHash, orderStatus, true, true ); if (!orderStatus.isValidated) { _verifySignature(offerer, orderHash, signature); } _orderStatus[orderHash].isValidated = true; _orderStatus[orderHash].isCancelled = false; _orderStatus[orderHash].numerator = 1; _orderStatus[orderHash].denominator = 1; } function _validateOrderAndUpdateStatus( AdvancedOrder memory advancedOrder, bool revertOnInvalid, bytes32[] memory priorOrderHashes ) internal returns ( bytes32 orderHash, uint256 newNumerator, uint256 newDenominator ) { OrderParameters memory orderParameters = advancedOrder.parameters; if ( !_verifyTime( orderParameters.startTime, orderParameters.endTime, revertOnInvalid ) ) { return (bytes32(0), 0, 0); } uint256 numerator = uint256(advancedOrder.numerator); uint256 denominator = uint256(advancedOrder.denominator); if (numerator > denominator || numerator == 0) { revert("BadFraction"); } if ( numerator < denominator && _doesNotSupportPartialFills(orderParameters.orderType) ) { revert("PartialFillsNotEnabledForOrder"); } orderHash = _assertConsiderationLengthAndGetNoncedOrderHash( orderParameters ); _assertRestrictedAdvancedOrderValidity( advancedOrder, priorOrderHashes, orderHash, orderParameters.zoneHash, orderParameters.orderType, orderParameters.offerer, orderParameters.zone ); OrderStatus memory orderStatus = _orderStatus[orderHash]; if ( !_verifyOrderStatus( orderHash, orderStatus, false, revertOnInvalid ) ) { return (orderHash, 0, 0); } if (!orderStatus.isValidated) { _verifySignature( orderParameters.offerer, orderHash, advancedOrder.signature ); } uint256 filledNumerator = orderStatus.numerator; uint256 filledDenominator = orderStatus.denominator; if (filledDenominator != 0) { if (denominator == 1) { numerator = filledDenominator; denominator = filledDenominator; } else if (filledDenominator != denominator) { filledNumerator *= denominator; numerator *= filledDenominator; denominator *= filledDenominator; } if (filledNumerator + numerator > denominator) { unchecked { numerator = denominator - filledNumerator; } } unchecked { _orderStatus[orderHash].isValidated = true; _orderStatus[orderHash].isCancelled = false; _orderStatus[orderHash].numerator = uint120( filledNumerator + numerator ); _orderStatus[orderHash].denominator = uint120(denominator); } } else { _orderStatus[orderHash].isValidated = true; _orderStatus[orderHash].isCancelled = false; _orderStatus[orderHash].numerator = uint120(numerator); _orderStatus[orderHash].denominator = uint120(denominator); } return (orderHash, numerator, denominator); } function _validateAndFulfillAdvancedOrder( AdvancedOrder memory advancedOrder, CriteriaResolver[] memory criteriaResolvers, address fulfillerConduit ) internal returns (bool) { _setReentrancyGuard(); bytes32[] memory priorOrderHashes; ( bytes32 orderHash, uint256 fillNumerator, uint256 fillDenominator ) = _validateOrderAndUpdateStatus( advancedOrder, true, priorOrderHashes ); AdvancedOrder[] memory advancedOrders = new AdvancedOrder[](1); advancedOrders[0] = advancedOrder; _applyCriteriaResolvers(advancedOrders, criteriaResolvers); OrderParameters memory orderParameters = advancedOrders[0].parameters; _applyFractionsAndTransferEach( orderParameters, fillNumerator, fillDenominator, orderParameters.conduit, fulfillerConduit ); _emitOrderFulfilledEvent( orderHash, orderParameters.offerer, orderParameters.zone, msg.sender, orderParameters.offer, orderParameters.consideration ); _reentrancyGuard = _NOT_ENTERED; return true; } function _applyFractionsAndTransferEach( OrderParameters memory orderParameters, uint256 numerator, uint256 denominator, address offererConduit, address fulfillerConduit ) internal { uint256 duration = orderParameters.endTime - orderParameters.startTime; uint256 elapsed = block.timestamp - orderParameters.startTime; uint256 remaining = duration - elapsed; uint256 etherRemaining = msg.value; { function(OfferItem memory, address, address) internal _transferOfferItem; function(ReceivedItem memory, address, address) internal _transferReceivedItem = _transfer; assembly { _transferOfferItem := _transferReceivedItem } for (uint256 i = 0; i < orderParameters.offer.length; ) { OfferItem memory offerItem = orderParameters.offer[i]; uint256 amount = _applyFraction( offerItem.startAmount, offerItem.endAmount, numerator, denominator, elapsed, remaining, duration, false ); assembly { mstore(add(offerItem, 0x60), amount) mstore(add(offerItem, 0x80), caller()) } if (offerItem.itemType == ItemType.NATIVE) { if (amount > etherRemaining) { revert("InsufficientEtherSupplied"); } unchecked { etherRemaining -= amount; } } _transferOfferItem( offerItem, orderParameters.offerer, offererConduit ); unchecked { ++i; } } } { function(ConsiderationItem memory, address, address) internal _transferConsiderationItem; function(ReceivedItem memory, address, address) internal _transferReceivedItem = _transfer; assembly { _transferConsiderationItem := _transferReceivedItem } for (uint256 i = 0; i < orderParameters.consideration.length; ) { ConsiderationItem memory considerationItem = ( orderParameters.consideration[i] ); uint256 amount = _applyFraction( considerationItem.startAmount, considerationItem.endAmount, numerator, denominator, elapsed, remaining, duration, true ); assembly { mstore(add(considerationItem, 0x60), amount) mstore( add(considerationItem, 0x80), mload(add(considerationItem, 0xa0)) ) } if (considerationItem.itemType == ItemType.NATIVE) { if (amount > etherRemaining) { revert("InsufficientEtherSupplied"); } unchecked { etherRemaining -= amount; } } _transferConsiderationItem( considerationItem, msg.sender, fulfillerConduit ); unchecked { ++i; } } } if (etherRemaining != 0) { _transferEth(payable(msg.sender), etherRemaining); } } function _validateOrdersAndPrepareToFulfill( AdvancedOrder[] memory advancedOrders, CriteriaResolver[] memory criteriaResolvers, bool revertOnInvalid ) internal { _setReentrancyGuard(); uint256 totalOrders = advancedOrders.length; bytes32[] memory orderHashes = new bytes32[](totalOrders); assembly { mstore(orderHashes, 0) } unchecked { for (uint256 i = 0; i < totalOrders; ++i) { AdvancedOrder memory advancedOrder = advancedOrders[i]; ( bytes32 orderHash, uint256 numerator, uint256 denominator ) = _validateOrderAndUpdateStatus( advancedOrder, revertOnInvalid, orderHashes ); assembly { mstore(orderHashes, add(i, 1)) } uint256 startTime = advancedOrder.parameters.startTime; uint256 duration = advancedOrder.parameters.endTime - startTime; uint256 elapsed = block.timestamp - startTime; uint256 remaining = duration - elapsed; if (numerator == 0) { advancedOrder.numerator = 0; continue; } orderHashes[i] = orderHash; OfferItem[] memory offer = advancedOrder.parameters.offer; for (uint256 j = 0; j < offer.length; ++j) { OfferItem memory offerItem = offer[j]; uint256 endAmount = _getFraction( numerator, denominator, offerItem.endAmount ); if (offerItem.startAmount == offerItem.endAmount) { offerItem.startAmount = endAmount; } else { offerItem.startAmount = _getFraction( numerator, denominator, offerItem.startAmount ); } offerItem.endAmount = endAmount; offerItem.startAmount = _locateCurrentAmount( offerItem.startAmount, offerItem.endAmount, elapsed, remaining, duration, false ); } ConsiderationItem[] memory consideration = ( advancedOrder.parameters.consideration ); for (uint256 j = 0; j < consideration.length; ++j) { ConsiderationItem memory considerationItem = ( consideration[j] ); uint256 endAmount = _getFraction( numerator, denominator, considerationItem.endAmount ); if ( considerationItem.startAmount == considerationItem.endAmount ) { considerationItem.startAmount = endAmount; } else { considerationItem.startAmount = _getFraction( numerator, denominator, considerationItem.startAmount ); } considerationItem.endAmount = endAmount; considerationItem.startAmount = ( _locateCurrentAmount( considerationItem.startAmount, considerationItem.endAmount, elapsed, remaining, duration, true ) ); assembly { mstore( add(considerationItem, 0x80), mload(add(considerationItem, 0xa0)) ) } } } } _applyCriteriaResolvers(advancedOrders, criteriaResolvers); address fulfiller; assembly { fulfiller := mul(iszero(revertOnInvalid), caller()) } unchecked { for (uint256 i = 0; i < totalOrders; ++i) { if (orderHashes[i] == bytes32(0)) { continue; } OrderParameters memory orderParameters = ( advancedOrders[i].parameters ); _emitOrderFulfilledEvent( orderHashes[i], orderParameters.offerer, orderParameters.zone, fulfiller, orderParameters.offer, orderParameters.consideration ); } } } function _fulfillAdvancedOrders( AdvancedOrder[] memory advancedOrders, Fulfillment[] calldata fulfillments ) internal returns ( Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ) { Execution[] memory executions = new Execution[](fulfillments.length); unchecked { uint256 totalFilteredExecutions = 0; for (uint256 i = 0; i < fulfillments.length; ++i) { Fulfillment memory fulfillment = fulfillments[i]; Execution memory execution = _applyFulfillment( advancedOrders, fulfillment.offerComponents, fulfillment.considerationComponents ); if (execution.item.recipient == execution.offerer) { totalFilteredExecutions += 1; } else { executions[i - totalFilteredExecutions] = execution; } } if (totalFilteredExecutions != 0) { assembly { mstore( executions, sub(mload(executions), totalFilteredExecutions) ) } } } ( , standardExecutions, batchExecutions ) = _performFinalChecksAndExecuteOrders(advancedOrders, executions); return (standardExecutions, batchExecutions); } function _fulfillAvailableOrders( AdvancedOrder[] memory advancedOrders, FulfillmentComponent[][] memory offerFulfillments, FulfillmentComponent[][] memory considerationFulfillments, address fulfillerConduit ) internal returns ( bool[] memory availableOrders, Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ) { Execution[] memory executions = new Execution[]( offerFulfillments.length + considerationFulfillments.length ); unchecked { uint256 totalFilteredExecutions = 0; for (uint256 i = 0; i < offerFulfillments.length; ++i) { FulfillmentComponent[] memory components = offerFulfillments[i]; Execution memory execution = _aggregateAvailable( advancedOrders, Side.OFFER, components, fulfillerConduit ); if (execution.item.recipient == execution.offerer) { totalFilteredExecutions += 1; } else { executions[i - totalFilteredExecutions] = execution; } } for (uint256 i = 0; i < considerationFulfillments.length; ++i) { FulfillmentComponent[] memory components = ( considerationFulfillments[i] ); Execution memory execution = _aggregateAvailable( advancedOrders, Side.CONSIDERATION, components, fulfillerConduit ); if (execution.item.recipient == execution.offerer) { totalFilteredExecutions += 1; } else { executions[ i + offerFulfillments.length - totalFilteredExecutions ] = execution; } } if (totalFilteredExecutions != 0) { assembly { mstore( executions, sub(mload(executions), totalFilteredExecutions) ) } } } if (executions.length == 0) { revert("NoSpecifiedOrdersAvailable"); } return _performFinalChecksAndExecuteOrders(advancedOrders, executions); } function _performFinalChecksAndExecuteOrders( AdvancedOrder[] memory advancedOrders, Execution[] memory executions ) internal returns ( bool[] memory availableOrders, Execution[] memory standardExecutions, BatchExecution[] memory batchExecutions ) { uint256 totalOrders = advancedOrders.length; availableOrders = new bool[](totalOrders); unchecked { for (uint256 i = 0; i < totalOrders; ++i) { AdvancedOrder memory advancedOrder = advancedOrders[i]; if (advancedOrder.numerator == 0) { continue; } availableOrders[i] = true; ConsiderationItem[] memory consideration = ( advancedOrder.parameters.consideration ); for (uint256 j = 0; j < consideration.length; ++j) { uint256 unmetAmount = consideration[j].startAmount; if (unmetAmount != 0) { revert("ConsiderationNotMet"); } } } } (standardExecutions, batchExecutions) = _compressExecutions(executions); uint256 etherRemaining = msg.value; for (uint256 i = 0; i < standardExecutions.length; ) { Execution memory execution = standardExecutions[i]; ReceivedItem memory item = execution.item; if (item.itemType == ItemType.NATIVE) { if (item.amount > etherRemaining) { revert("InsufficientEtherSupplied"); } unchecked { etherRemaining -= item.amount; } } _transfer(item, execution.offerer, execution.conduit); unchecked { ++i; } } unchecked { for (uint256 i = 0; i < batchExecutions.length; ++i) { _batchTransferERC1155(batchExecutions[i]); } } if (etherRemaining != 0) { _transferEth(payable(msg.sender), etherRemaining); } _reentrancyGuard = _NOT_ENTERED; return (availableOrders, standardExecutions, batchExecutions); } function _transfer( ReceivedItem memory item, address offerer, address conduit ) internal { if (item.itemType == ItemType.NATIVE) { _transferEth(item.recipient, item.amount); } else if (item.itemType == ItemType.ERC20) { _transferERC20( item.token, offerer, item.recipient, item.amount, conduit ); } else if (item.itemType == ItemType.ERC721) { _transferERC721( item.token, offerer, item.recipient, item.identifier, item.amount, conduit ); } else { _transferERC1155( item.token, offerer, item.recipient, item.identifier, item.amount, conduit ); } } function _transferEth(address payable to, uint256 amount) internal { _assertNonZeroAmount(amount); bool success; assembly { success := call(gas(), to, amount, 0, 0, 0, 0) } if (!success) { _revertWithReasonIfOneIsReturned(); revert("EtherTransferGenericFailure"); } } function _transferERC20( address token, address from, address to, uint256 amount, address conduit ) internal { _assertNonZeroAmount(amount); if (conduit == address(0)) { _performDirectERC20Transfer(token, from, to, amount); } else if (conduit == address(1)) { bool success = _LEGACY_TOKEN_TRANSFER_PROXY.transferFrom( token, from, to, amount ); if (!success) { revert("BadReturnValueFromERC20OnTransfer"); } } else { revert("Not yet implemented"); } } function _performDirectERC20Transfer( address token, address from, address to, uint256 amount ) internal { assembly { let memPointer := mload(0x40) mstore(0x0, 0x23b872dd00000000000000000000000000000000000000000000000000000000) mstore(0x04, from) mstore(0x24, to) mstore(0x44, amount) let callStatus := call( gas(), token, 0, 0x0, 0x64, 0, 0x20 ) let success := and( or( and(eq(mload(0), 1), gt(returndatasize(), 31)), iszero(returndatasize()) ), callStatus ) if iszero(and(success, iszero(iszero(returndatasize())))) { if iszero(and(iszero(iszero(extcodesize(token))), success)) { if iszero(success) { if iszero(callStatus) { if returndatasize() { returndatacopy(0, 0, returndatasize()) revert(0, returndatasize()) } mstore( 0x0, 0xf486bc8700000000000000000000000000000000000000000000000000000000 ) mstore( 0x4, token ) mstore( 0x24, from ) mstore(0x44, to) mstore(0x64, 0) mstore( 0x84, amount ) revert( 0x0, 0xa4 ) } mstore( 0x0, 0x9889192300000000000000000000000000000000000000000000000000000000 ) mstore( 0x4, token ) mstore( 0x24, from ) mstore( 0x44, to ) mstore( 0x64, amount ) revert( 0x0, 0xa4 ) } mstore(0x0, 0x5f15d67200000000000000000000000000000000000000000000000000000000) mstore(0x4, token) revert(0x0, 0x24) } } mstore(0x40, memPointer) mstore(0x60, 0) } } function _transferERC721( address token, address from, address to, uint256 identifier, uint256 amount, address conduit ) internal { if (amount != 1) { revert("InvalidERC721TransferAmount"); } if (conduit == address(0)) { assembly { if iszero(extcodesize(token)) { mstore(0x0, 0x5f15d67200000000000000000000000000000000000000000000000000000000) mstore(0x4, token) revert(0x0, 0x24) } let memPointer := mload(0x40) mstore( 0x0, 0x23b872dd00000000000000000000000000000000000000000000000000000000 ) mstore(0x04, from) mstore(0x24, to) mstore(0x44, identifier) let success := call( gas(), token, 0, 0x0, 0x64, 0, 0 ) if iszero(success) { if returndatasize() { returndatacopy(0, 0, returndatasize()) revert(0, returndatasize()) } mstore( 0x0, 0xf486bc8700000000000000000000000000000000000000000000000000000000 ) mstore(0x4, token) mstore(0x24, from) mstore(0x44, to) mstore(0x64, identifier) mstore(0x84, amount) revert( 0x0, 0xa4 ) } mstore(0x40, memPointer) mstore(0x60, 0) } } else if (conduit == address(1)) { bool success = _callProxy( from, token, abi.encodeCall( ERC721Interface.transferFrom, (from, to, identifier) ) ); _assertValidTokenTransfer( success, token, from, to, identifier, amount ); } else { revert("Not yet implemented"); } } function _transferERC1155( address token, address from, address to, uint256 identifier, uint256 amount, address conduit ) internal { _assertNonZeroAmount(amount); if (conduit == address(0)) { assembly { if iszero(extcodesize(token)) { mstore(0x0, 0x5f15d67200000000000000000000000000000000000000000000000000000000) mstore(0x4, token) revert(0x0, 0x24) } let memPointer := mload(0x40) let slot0x80 := mload(0x80) let slot0xA0 := mload(0xA0) mstore( 0x0, 0xf242432a00000000000000000000000000000000000000000000000000000000 ) mstore(0x04, from) mstore(0x24, to) mstore(0x44, identifier) mstore(0x64, amount) mstore( 0x84, 0xa0 ) mstore(0xa4, 0) let success := call( gas(), token, 0, 0x0, 0xc4, 0, 0 ) if iszero(success) { if returndatasize() { returndatacopy(0, 0, returndatasize()) revert(0, returndatasize()) } mstore( 0x0, 0xf486bc8700000000000000000000000000000000000000000000000000000000 ) mstore(0x4, token) mstore(0x24, from) mstore(0x44, to) mstore(0x64, identifier) mstore(0x84, amount) revert( 0x0, 0xa4 ) } mstore(0x80, slot0x80) mstore(0xA0, slot0xA0) mstore(0x40, memPointer) mstore(0x60, 0) } } else if (conduit == address(1)) { bool success = _callProxy( from, token, abi.encodeWithSelector( ERC1155Interface.safeTransferFrom.selector, from, to, identifier, amount, "" ) ); _assertValidTokenTransfer( success, token, from, to, identifier, amount ); } else { revert("Not yet implemented"); } } function _batchTransferERC1155(BatchExecution memory batchExecution) internal { address conduit = batchExecution.conduit; address token = batchExecution.token; address from = batchExecution.from; address to = batchExecution.to; uint256[] memory tokenIds = batchExecution.tokenIds; uint256[] memory amounts = batchExecution.amounts; bool success; if (conduit == address(0)) { (success, ) = token.call( abi.encodeWithSelector( ERC1155Interface.safeBatchTransferFrom.selector, from, to, tokenIds, amounts, "" ) ); } else if (conduit == address(1)) { success = _callProxy( from, token, abi.encodeWithSelector( ERC1155Interface.safeBatchTransferFrom.selector, from, to, tokenIds, amounts, "" ) ); } else { revert("Not yet implemented"); } if (!success) { _revertWithReasonIfOneIsReturned(); revert("ERC1155BatchTransferGenericFailure"); } _assertContractIsDeployed(token); } function _callProxy( address proxyOwner, address target, bytes memory callData ) internal returns (bool success) { address proxy = _LEGACY_PROXY_REGISTRY.proxies(proxyOwner); if ( ProxyInterface(proxy).implementation() != _REQUIRED_PROXY_IMPLEMENTATION ) { revert("InvalidProxyImplementation"); } (success, ) = proxy.call( abi.encodeWithSelector( ProxyInterface.proxyAssert.selector, target, 0, callData ) ); } function _transferEthAndFinalize( uint256 amount, BasicOrderParameters calldata parameters ) internal { uint256 etherRemaining = msg.value; for (uint256 i = 0; i < parameters.additionalRecipients.length; ) { AdditionalRecipient calldata additionalRecipient = ( parameters.additionalRecipients[i] ); uint256 additionalRecipientAmount = additionalRecipient.amount; if (additionalRecipientAmount > etherRemaining) { revert("InsufficientEtherSupplied"); } _transferEth( additionalRecipient.recipient, additionalRecipientAmount ); unchecked { etherRemaining -= additionalRecipientAmount; } unchecked { ++i; } } if (amount > etherRemaining) { revert("InsufficientEtherSupplied"); } _transferEth(parameters.offerer, amount); if (etherRemaining > amount) { unchecked { _transferEth(payable(msg.sender), etherRemaining - amount); } } _reentrancyGuard = _NOT_ENTERED; } function _transferERC20AndFinalize( address from, address to, address erc20Token, uint256 amount, BasicOrderParameters calldata parameters, bool fromOfferer ) internal { address conduit = fromOfferer ? parameters.offererConduit : parameters.fulfillerConduit; for (uint256 i = 0; i < parameters.additionalRecipients.length; ) { AdditionalRecipient calldata additionalRecipient = ( parameters.additionalRecipients[i] ); if (fromOfferer) { amount -= additionalRecipient.amount; } _transferERC20( erc20Token, from, additionalRecipient.recipient, additionalRecipient.amount, conduit ); unchecked { ++i; } } _transferERC20(erc20Token, from, to, amount, conduit); _reentrancyGuard = _NOT_ENTERED; } function _setReentrancyGuard() internal { _assertNonReentrant(); _reentrancyGuard = _ENTERED; } function _emitOrderFulfilledEvent( bytes32 orderHash, address offerer, address zone, address fulfiller, OfferItem[] memory offer, ConsiderationItem[] memory consideration ) internal { SpentItem[] memory spentItems; assembly { spentItems := offer } ReceivedItem[] memory receivedItems; assembly { receivedItems := consideration } emit OrderFulfilled( orderHash, offerer, zone, fulfiller, spentItems, receivedItems ); } }























contract Consideration is ConsiderationInterface, ConsiderationInternal {
    constructor(
        address legacyProxyRegistry,
        address legacyTokenTransferProxy,
        address requiredProxyImplementation
    )
        ConsiderationInternal(
            legacyProxyRegistry,
            legacyTokenTransferProxy,
            requiredProxyImplementation
        )
    {}
    function fulfillBasicOrder(BasicOrderParameters calldata parameters)
        external
        payable
        override
        returns (bool)
    {
        BasicOrderRouteType route;
        OrderType orderType;
        ItemType additionalRecipientsItemType;
        assembly {
            orderType := and(calldataload(0x124), 3)
            route := div(calldataload(0x124), 4)
            additionalRecipientsItemType := gt(route, 1)
        }
        {
            bool correctPayableStatus;
            assembly {
                correctPayableStatus := eq(
                    additionalRecipientsItemType,
                    iszero(callvalue())
                )
            }
            if (!correctPayableStatus) {
                revert("InvalidMsgValue");
            }
        }
        address additionalRecipientsToken;
        ItemType receivedItemType;
        ItemType offeredItemType;
        assembly {
            let offerTypeIsAdditionalRecipientsType := gt(route, 3)
            additionalRecipientsToken := calldataload(
                add(0x24, mul(0xa0, offerTypeIsAdditionalRecipientsType))
            )
            receivedItemType := add(
                mul(sub(route, 2), gt(route, 2)),
                eq(route, 2)
            )
            offeredItemType := sub(
                add(route, mul(iszero(additionalRecipientsItemType), 2)),
                mul(
                    offerTypeIsAdditionalRecipientsType,
                    add(receivedItemType, 1)
                )
            )
        }
        _prepareBasicFulfillmentFromCalldata(
            parameters,
            orderType,
            receivedItemType,
            additionalRecipientsItemType,
            additionalRecipientsToken,
            offeredItemType
        );
        address payable offerer = parameters.offerer;
        address conduit;
        assembly {
            conduit := calldataload(add(0x1c4, mul(gt(route, 3), 0x20)))
        }
        if (route == BasicOrderRouteType.ETH_TO_ERC721) {
            _transferERC721(
                parameters.offerToken,
                offerer,
                msg.sender,
                parameters.offerIdentifier,
                parameters.offerAmount,
                conduit
            );
            _transferEthAndFinalize(parameters.considerationAmount, parameters);
        } else if (route == BasicOrderRouteType.ETH_TO_ERC1155) {
            _transferERC1155(
                parameters.offerToken,
                offerer,
                msg.sender,
                parameters.offerIdentifier,
                parameters.offerAmount,
                conduit
            );
            _transferEthAndFinalize(parameters.considerationAmount, parameters);
        } else if (route == BasicOrderRouteType.ERC20_TO_ERC721) {
            _transferERC721(
                parameters.offerToken,
                offerer,
                msg.sender,
                parameters.offerIdentifier,
                parameters.offerAmount,
                conduit
            );
            _transferERC20AndFinalize(
                msg.sender,
                offerer,
                parameters.considerationToken,
                parameters.considerationAmount,
                parameters,
                false  
            );
        } else if (route == BasicOrderRouteType.ERC20_TO_ERC1155) {
            _transferERC1155(
                parameters.offerToken,
                offerer,
                msg.sender,
                parameters.offerIdentifier,
                parameters.offerAmount,
                conduit
            );
            _transferERC20AndFinalize(
                msg.sender,
                offerer,
                parameters.considerationToken,
                parameters.considerationAmount,
                parameters,
                false  
            );
        } else if (route == BasicOrderRouteType.ERC721_TO_ERC20) {
            _transferERC721(
                parameters.considerationToken,
                msg.sender,
                offerer,
                parameters.considerationIdentifier,
                parameters.considerationAmount,
                conduit
            );
            _transferERC20AndFinalize(
                offerer,
                msg.sender,
                parameters.offerToken,
                parameters.offerAmount,
                parameters,
                true  
            );
        } else {
            _transferERC1155(
                parameters.considerationToken,
                msg.sender,
                offerer,
                parameters.considerationIdentifier,
                parameters.considerationAmount,
                conduit
            );
            _transferERC20AndFinalize(
                offerer,
                msg.sender,
                parameters.offerToken,
                parameters.offerAmount,
                parameters,
                true  
            );
        }
        return true;
    }
    function fulfillOrder(Order calldata order, address fulfillerConduit)
        external
        payable
        override
        returns (bool)
    {
        return _validateAndFulfillAdvancedOrder(
            _convertOrderToAdvanced(order),
            new CriteriaResolver[](0),  
            fulfillerConduit
        );
    }
    function fulfillAdvancedOrder(
        AdvancedOrder calldata advancedOrder,
        CriteriaResolver[] calldata criteriaResolvers,
        address fulfillerConduit
    ) external payable override returns (bool) {
        return
            _validateAndFulfillAdvancedOrder(
                advancedOrder,
                criteriaResolvers,
                fulfillerConduit
            );
    }
    function fulfillAvailableAdvancedOrders(
        AdvancedOrder[] memory advancedOrders,
        CriteriaResolver[] memory criteriaResolvers,
        FulfillmentComponent[][] memory offerFulfillments,
        FulfillmentComponent[][] memory considerationFulfillments,
        address fulfillerConduit
    )
        external
        payable
        override
        returns (
            bool[] memory availableOrders,
            Execution[] memory standardExecutions,
            BatchExecution[] memory batchExecutions
        )
    {
        _validateOrdersAndPrepareToFulfill(
            advancedOrders,
            criteriaResolvers,
            false  
        );
        (
            availableOrders,
            standardExecutions,
            batchExecutions
        ) = _fulfillAvailableOrders(
            advancedOrders,
            offerFulfillments,
            considerationFulfillments,
            fulfillerConduit
        );
        return (availableOrders, standardExecutions, batchExecutions);
    }
    function matchOrders(
        Order[] calldata orders,
        Fulfillment[] calldata fulfillments
    )
        external
        payable
        override
        returns (
            Execution[] memory standardExecutions,
            BatchExecution[] memory batchExecutions
        )
    {
        AdvancedOrder[] memory advancedOrders = _convertOrdersToAdvanced(
            orders
        );
        _validateOrdersAndPrepareToFulfill(
            advancedOrders,
            new CriteriaResolver[](0),  
            true  
        );
        return _fulfillAdvancedOrders(advancedOrders, fulfillments);
    }
    function matchAdvancedOrders(
        AdvancedOrder[] memory advancedOrders,
        CriteriaResolver[] memory criteriaResolvers,
        Fulfillment[] calldata fulfillments
    )
        external
        payable
        override
        returns (
            Execution[] memory standardExecutions,
            BatchExecution[] memory batchExecutions
        )
    {
        _validateOrdersAndPrepareToFulfill(
            advancedOrders,
            criteriaResolvers,
            true  
        );
        return _fulfillAdvancedOrders(advancedOrders, fulfillments);
    }
    function cancel(OrderComponents[] calldata orders)
        external
        override
        returns (bool)
    {
        _assertNonReentrant();
        address offerer;
        address zone;
        unchecked {
            uint256 totalOrders = orders.length;
            for (uint256 i = 0; i < totalOrders; ) {
                OrderComponents calldata order = orders[i];
                offerer = order.offerer;
                zone = order.zone;
                if (msg.sender != offerer && msg.sender != zone) {
                    revert("InvalidCanceller");
                }
                bytes32 orderHash = _getOrderHash(
                    OrderParameters(
                        offerer,
                        zone,
                        order.offer,
                        order.consideration,
                        order.orderType,
                        order.startTime,
                        order.endTime,
                        order.zoneHash,
                        order.salt,
                        order.conduit,
                        order.consideration.length
                    ),
                    order.nonce
                );
                _orderStatus[orderHash].isValidated = false;
                _orderStatus[orderHash].isCancelled = true;
                emit OrderCancelled(orderHash, offerer, zone);
                ++i;
            }
        }
        return true;
    }
    function validate(Order[] calldata orders)
        external
        override
        returns (bool)
    {
        _assertNonReentrant();
        bytes32 orderHash;
        address offerer;
        unchecked {
            uint256 totalOrders = orders.length;
            for (uint256 i = 0; i < totalOrders; ) {
                Order calldata order = orders[i];
                OrderParameters calldata orderParameters = order.parameters;
                offerer = orderParameters.offerer;
                orderHash = _assertConsiderationLengthAndGetNoncedOrderHash(
                    orderParameters
                );
                OrderStatus memory orderStatus = _orderStatus[orderHash];
                _verifyOrderStatus(
                    orderHash,
                    orderStatus,
                    false,  
                    true  
                );
                if (!orderStatus.isValidated) {
                    _verifySignature(offerer, orderHash, order.signature);
                    _orderStatus[orderHash].isValidated = true;
                    emit OrderValidated(
                        orderHash,
                        offerer,
                        orderParameters.zone
                    );
                }
                ++i;
            }
        }
        return true;
    }
    function incrementNonce() external override returns (uint256 newNonce) {
        _assertNonReentrant();
        unchecked {
            newNonce = ++_nonces[msg.sender];
        }
        emit NonceIncremented(newNonce, msg.sender);
    }
    function getOrderHash(OrderComponents memory order)
        external
        view
        override
        returns (bytes32)
    {
        return _getOrderHash(
            OrderParameters(
                order.offerer,
                order.zone,
                order.offer,
                order.consideration,
                order.orderType,
                order.startTime,
                order.endTime,
                order.zoneHash,
                order.salt,
                order.conduit,
                order.consideration.length
            ),
            order.nonce
        );
    }
    function getOrderStatus(bytes32 orderHash)
        external
        view
        override
        returns (
            bool isValidated,
            bool isCancelled,
            uint256 totalFilled,
            uint256 totalSize
        )
    {
        OrderStatus memory orderStatus = _orderStatus[orderHash];
        return (
            orderStatus.isValidated,
            orderStatus.isCancelled,
            orderStatus.numerator,
            orderStatus.denominator
        );
    }
    function getNonce(address offerer)
        external
        view
        override
        returns (uint256)
    {
        return _nonces[offerer];
    }
    function DOMAIN_SEPARATOR() external view override returns (bytes32) {
        return _domainSeparator();
    }
    function name() external pure override returns (string memory) {
        return _NAME;
    }
    function version() external pure override returns (string memory) {
        return _VERSION;
    }
}