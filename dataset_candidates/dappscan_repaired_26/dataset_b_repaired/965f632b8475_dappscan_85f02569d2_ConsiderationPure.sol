pragma solidity 0.8.13;
enum OrderType { FULL_OPEN, PARTIAL_OPEN, FULL_RESTRICTED, PARTIAL_RESTRICTED } enum BasicOrderType { ETH_TO_ERC721_FULL_OPEN, ETH_TO_ERC721_PARTIAL_OPEN, ETH_TO_ERC721_FULL_RESTRICTED, ETH_TO_ERC721_PARTIAL_RESTRICTED, ETH_TO_ERC1155_FULL_OPEN, ETH_TO_ERC1155_PARTIAL_OPEN, ETH_TO_ERC1155_FULL_RESTRICTED, ETH_TO_ERC1155_PARTIAL_RESTRICTED, ERC20_TO_ERC721_FULL_OPEN, ERC20_TO_ERC721_PARTIAL_OPEN, ERC20_TO_ERC721_FULL_RESTRICTED, ERC20_TO_ERC721_PARTIAL_RESTRICTED, ERC20_TO_ERC1155_FULL_OPEN, ERC20_TO_ERC1155_PARTIAL_OPEN, ERC20_TO_ERC1155_FULL_RESTRICTED, ERC20_TO_ERC1155_PARTIAL_RESTRICTED, ERC721_TO_ERC20_FULL_OPEN, ERC721_TO_ERC20_PARTIAL_OPEN, ERC721_TO_ERC20_FULL_RESTRICTED0, ERC721_TO_ERC20_PARTIAL_RESTRICTED, ERC1155_TO_ERC20_FULL_OPEN, ERC1155_TO_ERC20_PARTIAL_OPEN, ERC1155_TO_ERC20_FULL_RESTRICTED, ERC1155_TO_ERC20_PARTIAL_RESTRICTED } enum BasicOrderRouteType { ETH_TO_ERC721, ETH_TO_ERC1155, ERC20_TO_ERC721, ERC20_TO_ERC1155, ERC721_TO_ERC20, ERC1155_TO_ERC20 } enum ItemType { NATIVE, ERC20, ERC721, ERC1155, ERC721_WITH_CRITERIA, ERC1155_WITH_CRITERIA } enum Side { OFFER, CONSIDERATION } struct OrderComponents { address offerer; address zone; OfferItem[] offer; ConsiderationItem[] consideration; OrderType orderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address conduit; uint256 nonce; } struct OfferItem { ItemType itemType; address token; uint256 identifierOrCriteria; uint256 startAmount; uint256 endAmount; } struct ConsiderationItem { ItemType itemType; address token; uint256 identifierOrCriteria; uint256 startAmount; uint256 endAmount; address payable recipient; } struct SpentItem { ItemType itemType; address token; uint256 identifier; uint256 amount; } struct ReceivedItem { ItemType itemType; address token; uint256 identifier; uint256 amount; address payable recipient; } struct BasicOrderParameters { address considerationToken; uint256 considerationIdentifier; uint256 considerationAmount; address payable offerer; address zone; address offerToken; uint256 offerIdentifier; uint256 offerAmount; BasicOrderType basicOrderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address offererConduit; address fulfillerConduit; uint256 totalOriginalAdditionalRecipients; AdditionalRecipient[] additionalRecipients; bytes signature; } struct AdditionalRecipient { uint256 amount; address payable recipient; } struct OrderParameters { address offerer; address zone; OfferItem[] offer; ConsiderationItem[] consideration; OrderType orderType; uint256 startTime; uint256 endTime; bytes32 zoneHash; uint256 salt; address conduit; uint256 totalOriginalConsiderationItems; } struct Order { OrderParameters parameters; bytes signature; } struct AdvancedOrder { OrderParameters parameters; uint120 numerator; uint120 denominator; bytes signature; bytes extraData; } struct OrderStatus { bool isValidated; bool isCancelled; uint120 numerator; uint120 denominator; } struct CriteriaResolver { uint256 orderIndex; Side side; uint256 index; uint256 identifier; bytes32[] criteriaProof; } struct Fulfillment { FulfillmentComponent[] offerComponents; FulfillmentComponent[] considerationComponents; } struct FulfillmentComponent { uint256 orderIndex; uint256 itemIndex; } struct Execution { ReceivedItem item; address offerer; address conduit; } struct BatchExecution { address token; address from; address to; uint256[] tokenIds; uint256[] amounts; address conduit; } struct Batch { bytes32 hash; uint256[] executionIndices; } interface ZoneInterface { function isValidOrder( bytes32 orderHash, address caller, address offerer, bytes32 zoneHash ) external view returns (bytes4 validOrderMagicValue); function isValidOrderIncludingExtraData( bytes32 orderHash, address caller, AdvancedOrder calldata order, bytes32[] calldata priorOrderHashes ) external view returns (bytes4 validOrderMagicValue); } interface ProxyRegistryInterface { function proxies(address user) external view returns (address proxy); } interface ProxyInterface { function proxyAssert( address dest, uint8 howToCall, bytes calldata callData ) external; function implementation() external view returns (address); } interface TokenTransferProxyInterface { function transferFrom( address token, address from, address to, uint256 amount ) external returns (bool); } interface ConsiderationEventsAndErrors { event OrderFulfilled( bytes32 orderHash, address indexed offerer, address indexed zone, address fulfiller, SpentItem[] offer, ReceivedItem[] consideration ); event OrderCancelled( bytes32 orderHash, address indexed offerer, address indexed zone ); event OrderValidated( bytes32 orderHash, address indexed offerer, address indexed zone ); event NonceIncremented(uint256 newNonce, address indexed offerer);                                         } contract ConsiderationBase is ConsiderationEventsAndErrors { string internal constant _NAME = "Consideration"; string internal constant _VERSION = "rc.1"; uint256 internal constant _NOT_ENTERED = 1; uint256 internal constant _ENTERED = 2; bytes32 internal immutable _NAME_HASH; bytes32 internal immutable _VERSION_HASH; bytes32 internal immutable _EIP_712_DOMAIN_TYPEHASH; bytes32 internal immutable _OFFER_ITEM_TYPEHASH; bytes32 internal immutable _CONSIDERATION_ITEM_TYPEHASH; bytes32 internal immutable _ORDER_TYPEHASH; uint256 internal immutable _CHAIN_ID; bytes32 internal immutable _DOMAIN_SEPARATOR; ProxyRegistryInterface internal immutable _LEGACY_PROXY_REGISTRY; TokenTransferProxyInterface internal immutable _LEGACY_TOKEN_TRANSFER_PROXY; address internal immutable _REQUIRED_PROXY_IMPLEMENTATION; uint256 internal _reentrancyGuard; mapping(bytes32 => OrderStatus) internal _orderStatus; mapping(address => uint256) internal _nonces; constructor( address legacyProxyRegistry, address legacyTokenTransferProxy, address requiredProxyImplementation ) { _NAME_HASH = keccak256(bytes(_NAME)); _VERSION_HASH = keccak256(bytes(_VERSION)); bytes memory offerItemTypeString = abi.encodePacked( "OfferItem(", "uint8 itemType,", "address token,", "uint256 identifierOrCriteria,", "uint256 startAmount,", "uint256 endAmount", ")" ); bytes memory considerationItemTypeString = abi.encodePacked( "ConsiderationItem(", "uint8 itemType,", "address token,", "uint256 identifierOrCriteria,", "uint256 startAmount,", "uint256 endAmount,", "address recipient", ")" ); bytes memory orderComponentsPartialTypeString = abi.encodePacked( "OrderComponents(", "address offerer,", "address zone,", "OfferItem[] offer,", "ConsiderationItem[] consideration,", "uint8 orderType,", "uint256 startTime,", "uint256 endTime,", "bytes32 zoneHash,", "uint256 salt,", "address conduit,", "uint256 nonce", ")" ); _EIP_712_DOMAIN_TYPEHASH = keccak256( abi.encodePacked( "EIP712Domain(", "string name,", "string version,", "uint256 chainId,", "address verifyingContract", ")" ) ); _OFFER_ITEM_TYPEHASH = keccak256(offerItemTypeString); _CONSIDERATION_ITEM_TYPEHASH = keccak256(considerationItemTypeString); _ORDER_TYPEHASH = keccak256( abi.encodePacked( orderComponentsPartialTypeString, considerationItemTypeString, offerItemTypeString ) ); _CHAIN_ID = block.chainid; _DOMAIN_SEPARATOR = _deriveInitialDomainSeparator(); _LEGACY_PROXY_REGISTRY = ProxyRegistryInterface(legacyProxyRegistry); _LEGACY_TOKEN_TRANSFER_PROXY = TokenTransferProxyInterface( legacyTokenTransferProxy ); _REQUIRED_PROXY_IMPLEMENTATION = requiredProxyImplementation; _reentrancyGuard = _NOT_ENTERED; } function _deriveInitialDomainSeparator() internal view virtual returns (bytes32) { return _deriveDomainSeparator(); } function _deriveDomainSeparator() internal view virtual returns (bytes32) { return keccak256( abi.encode( _EIP_712_DOMAIN_TYPEHASH, _NAME_HASH, _VERSION_HASH, block.chainid, address(this) ) ); } } uint256 constant Common_token_offset = 0x20; uint256 constant Common_identifier_offset = 0x40; uint256 constant Common_amount_offset = 0x60; uint256 constant ReceivedItem_size = 0xa0; uint256 constant ReceivedItem_amount_offset = 0x60; uint256 constant ReceivedItem_recipient_offset = 0x80; uint256 constant ConsiderationItem_recipient_offset = 0xa0; uint256 constant ConsiderItem_recipient_offset = 0xa0; uint256 constant Execution_offerer_offset = 0x20; uint256 constant Execution_conduit_offset = 0x40; uint256 constant OrderParameters_offer_head_offset = 0x40; uint256 constant OrderParameters_consideration_head_offset = 0x60; uint256 constant OrderParameters_conduit_offset = 0x120; uint256 constant Fulfillment_itemIndex_offset = 0x20; uint256 constant AdvancedOrder_numerator_offset = 0x20; uint256 constant OneWord = 0x20; uint256 constant TwoWords = 0x40; uint256 constant ThreeWords = 0x60; uint256 constant FreeMemoryPointerSlot = 0x40; uint256 constant ZeroSlot = 0x60; uint256 constant DefaultFreeMemoryPointer = 0x80; uint256 constant BasicOrder_endAmount_cdPtr = 0x104; uint256 constant BasicOrder_considerationHashesArray_ptr = 0x160; uint256 constant EIP712_Order_size = 0x180; uint256 constant EIP712_OfferItem_size = 0xc0; uint256 constant EIP712_ConsiderationItem_size = 0xe0; uint256 constant AdditionalRecipients_size = 0x40; uint256 constant receivedItemsHash_ptr = 0x60; uint256 constant OrderFulfilled_baseSize = 0x1e0; uint256 constant OrderFulfilled_selector = ( 0x9d9af8e38d66c62e2c12f0225249fd9d721c54b83f48d9352c97c6cacdcb6f31 ); uint256 constant OrderFulfilled_baseOffset = 0x180; uint256 constant OrderFulfilled_consideration_length_baseOffset = 0x2a0; uint256 constant OrderFulfilled_offer_length_baseOffset = 0x200; uint256 constant OrderFulfilled_fulfiller_offset = 0x20; uint256 constant OrderFulfilled_offer_head_offset = 0x40; uint256 constant OrderFulfilled_offer_body_offset = 0x80; uint256 constant OrderFulfilled_consideration_head_offset = 0x60; uint256 constant OrderFulfilled_consideration_body_offset = 0x120; uint256 constant BasicOrder_considerationToken_cdPtr = 0x24; uint256 constant BasicOrder_considerationAmount_cdPtr = 0x64; uint256 constant BasicOrder_offerer_cdPtr = 0x84; uint256 constant BasicOrder_zone_cdPtr = 0xa4; uint256 constant BasicOrder_offerToken_cdPtr = 0xc4; uint256 constant BasicOrder_offerAmount_cdPtr = 0x104; uint256 constant BasicOrder_startTime_cdPtr = 0x144; uint256 constant BasicOrder_totalOriginalAdditionalRecipients_cdPtr = 0x204; uint256 constant BasicOrder_additionalRecipients_length_cdPtr = 0x264; uint256 constant BasicOrder_additionalRecipients_data_cdPtr = 0x284; uint256 constant BasicOrder_considerationItem_typeHash_ptr = 0x80; uint256 constant BasicOrder_considerationItem_itemType_ptr = 0xa0; uint256 constant BasicOrder_considerationItem_token_ptr = 0xc0; uint256 constant BasicOrder_considerationItem_identifier_ptr = 0xe0; uint256 constant BasicOrder_considerationItem_startAmount_ptr = 0x100; uint256 constant BasicOrder_considerationItem_endAmount_ptr = 0x120; uint256 constant BasicOrder_offerItem_typeHash_ptr = DefaultFreeMemoryPointer; uint256 constant BasicOrder_offerItem_itemType_ptr = 0xa0; uint256 constant BasicOrder_offerItem_token_ptr = 0xc0; uint256 constant BasicOrder_offerItem_endAmount_ptr = 0x120; uint256 constant BasicOrder_order_typeHash_ptr = 0x80; uint256 constant BasicOrder_order_offerer_ptr = 0xa0; uint256 constant BasicOrder_order_offerHashes_ptr = 0xe0; uint256 constant BasicOrder_order_considerationHashes_ptr = 0x100; uint256 constant BasicOrder_order_orderType_ptr = 0x120; uint256 constant BasicOrder_order_startTime_ptr = 0x140; uint256 constant BasicOrder_order_nonce_ptr = 0x1e0; bytes32 constant EIP2098_allButHighestBitMask = ( 0x7fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff ); uint256 constant ERC20_transferFrom_signature = ( 0x23b872dd00000000000000000000000000000000000000000000000000000000 ); uint256 constant ERC20_transferFrom_sig_ptr = 0x0; uint256 constant ERC20_transferFrom_from_ptr = 0x04; uint256 constant ERC20_transferFrom_to_ptr = 0x24; uint256 constant ERC20_transferFrom_amount_ptr = 0x44; uint256 constant ERC20_transferFrom_length = 0x64; uint256 constant ERC1155_safeTransferFrom_signature = ( 0xf242432a00000000000000000000000000000000000000000000000000000000 ); uint256 constant ERC1155_safeTransferFrom_sig_ptr = 0x0; uint256 constant ERC1155_safeTransferFrom_from_ptr = 0x04; uint256 constant ERC1155_safeTransferFrom_to_ptr = 0x24; uint256 constant ERC1155_safeTransferFrom_id_ptr = 0x44; uint256 constant ERC1155_safeTransferFrom_amount_ptr = 0x64; uint256 constant ERC1155_safeTransferFrom_data_offset_ptr = 0x84; uint256 constant ERC1155_safeTransferFrom_data_length_ptr = 0xa4; uint256 constant ERC1155_safeTransferFrom_length = 0xc4; uint256 constant ERC1155_safeTransferFrom_data_length_offset = 0xa0; uint256 constant ERC721_transferFrom_signature = ERC20_transferFrom_signature; uint256 constant ERC721_transferFrom_sig_ptr = 0x0; uint256 constant ERC721_transferFrom_from_ptr = 0x04; uint256 constant ERC721_transferFrom_to_ptr = 0x24; uint256 constant ERC721_transferFrom_id_ptr = 0x44; uint256 constant ERC721_transferFrom_length = 0x64; uint256 constant NoContract_error_signature = ( 0x5f15d67200000000000000000000000000000000000000000000000000000000 ); uint256 constant NoContract_error_sig_ptr = 0x0; uint256 constant NoContract_error_token_ptr = 0x4; uint256 constant NoContract_error_length = 0x24; uint256 constant TokenTransferGenericFailure_error_signature = ( 0xf486bc8700000000000000000000000000000000000000000000000000000000 ); uint256 constant TokenTransferGenericFailure_error_sig_ptr = 0x0; uint256 constant TokenTransferGenericFailure_error_token_ptr = 0x4; uint256 constant TokenTransferGenericFailure_error_from_ptr = 0x24; uint256 constant TokenTransferGenericFailure_error_to_ptr = 0x44; uint256 constant TokenTransferGenericFailure_error_id_ptr = 0x64; uint256 constant TokenTransferGenericFailure_error_amount_ptr = 0x84; uint256 constant TokenTransferGenericFailure_error_length = 0xa4; uint256 constant BadReturnValueFromERC20OnTransfer_error_signature = ( 0x9889192300000000000000000000000000000000000000000000000000000000 ); uint256 constant BadReturnValueFromERC20OnTransfer_error_sig_ptr = 0x0; uint256 constant BadReturnValueFromERC20OnTransfer_error_token_ptr = 0x4; uint256 constant BadReturnValueFromERC20OnTransfer_error_from_ptr = 0x24; uint256 constant BadReturnValueFromERC20OnTransfer_error_to_ptr = 0x44; uint256 constant BadReturnValueFromERC20OnTransfer_error_amount_ptr = 0x64; uint256 constant BadReturnValueFromERC20OnTransfer_error_length = 0x84;



















contract ConsiderationPure is ConsiderationBase {
    constructor(
        address legacyProxyRegistry,
        address legacyTokenTransferProxy,
        address requiredProxyImplementation
    )
        ConsiderationBase(
            legacyProxyRegistry,
            legacyTokenTransferProxy,
            requiredProxyImplementation
        )
    {}
    function _applyCriteriaResolvers(
        AdvancedOrder[] memory advancedOrders,
        CriteriaResolver[] memory criteriaResolvers
    ) internal pure {
        unchecked {
            for (uint256 i = 0; i < criteriaResolvers.length; ++i) {
                CriteriaResolver memory criteriaResolver = criteriaResolvers[i];
                uint256 orderIndex = criteriaResolver.orderIndex;
                if (orderIndex >= advancedOrders.length) {
                    revert("OrderCriteriaResolverOutOfRange");
                }
                if (advancedOrders[orderIndex].numerator == 0) {
                    continue;
                }
                OrderParameters memory orderParameters = (
                    advancedOrders[orderIndex].parameters
                );
                uint256 componentIndex = criteriaResolver.index;
                ItemType itemType;
                uint256 identifierOrCriteria;
                if (criteriaResolver.side == Side.OFFER) {
                    if (componentIndex >= orderParameters.offer.length) {
                        revert("OfferCriteriaResolverOutOfRange");
                    }
                    OfferItem memory offer = (
                        orderParameters.offer[componentIndex]
                    );
                    itemType = offer.itemType;
                    identifierOrCriteria = offer.identifierOrCriteria;
                    ItemType newItemType;
                    assembly {
                        newItemType := sub(3, eq(itemType, 4))
                    }
                    offer.itemType = newItemType;
                    offer.identifierOrCriteria = criteriaResolver.identifier;
                } else {
                    if (
                        componentIndex >= orderParameters.consideration.length
                    ) {
                        revert("ConsiderationCriteriaResolverOutOfRange");
                    }
                    ConsiderationItem memory consideration = (
                        orderParameters.consideration[componentIndex]
                    );
                    itemType = consideration.itemType;
                    identifierOrCriteria = consideration.identifierOrCriteria;
                    ItemType newItemType;
                    assembly {
                        newItemType := sub(3, eq(itemType, 4))
                    }
                    consideration.itemType = newItemType;
                    consideration.identifierOrCriteria = (
                        criteriaResolver.identifier
                    );
                }
                if (!_isItemWithCriteria(itemType)) {
                    revert("CriteriaNotEnabledForItem");
                }
                if (identifierOrCriteria != uint256(0)) {
                    _verifyProof(
                        criteriaResolver.identifier,
                        identifierOrCriteria,
                        criteriaResolver.criteriaProof
                    );
                }
            }
            for (uint256 i = 0; i < advancedOrders.length; ++i) {
                AdvancedOrder memory advancedOrder = advancedOrders[i];
                if (advancedOrder.numerator == 0) {
                    continue;
                }
                uint256 totalItems = (
                    advancedOrder.parameters.consideration.length
                );
                for (uint256 j = 0; j < totalItems; ++j) {
                    if (
                        _isItemWithCriteria(
                            advancedOrder.parameters.consideration[j].itemType
                        )
                    ) {
                        revert("UnresolvedConsiderationCriteria");
                    }
                }
                totalItems = advancedOrder.parameters.offer.length;
                for (uint256 j = 0; j < totalItems; ++j) {
                    if (
                        _isItemWithCriteria(
                            advancedOrder.parameters.offer[j].itemType
                        )
                    ) {
                        revert("UnresolvedOfferCriteria");
                    }
                }
            }
        }
    }
    function _locateCurrentAmount(
        uint256 startAmount,
        uint256 endAmount,
        uint256 elapsed,
        uint256 remaining,
        uint256 duration,
        bool roundUp
    ) internal pure returns (uint256) {
        if (startAmount != endAmount) {
            uint256 extraCeiling = 0;
            if (roundUp) {
                unchecked {
                    extraCeiling = duration - 1;
                }
            }
            uint256 totalBeforeDivision = ((startAmount * remaining) +
                (endAmount * elapsed) +
                extraCeiling);
            uint256 newAmount;
            assembly {
                newAmount := div(totalBeforeDivision, duration)
            }
            return newAmount;
        }
        return endAmount;
    }
    function _getFraction(
        uint256 numerator,
        uint256 denominator,
        uint256 value
    ) internal pure returns (uint256 newValue) {
        if (numerator == denominator) {
            return value;
        }
        uint256 valueTimesNumerator = value * numerator;
        bool exact;
        assembly {
            newValue := div(valueTimesNumerator, denominator)
            exact := iszero(mulmod(value, numerator, denominator))
        }
        if (!exact) {
            revert("InexactFraction");
        }
    }
    function _compressExecutions(Execution[] memory executions)
        internal
        pure
        returns (
            Execution[] memory standardExecutions,
            BatchExecution[] memory batchExecutions
        )
    {
        unchecked {
            uint256 totalExecutions = executions.length;
            if (totalExecutions <= 1) {
                return (executions, new BatchExecution[](0));
            }
            uint256 total1155Executions = 0;
            uint256[] memory indexBy1155 = new uint256[](totalExecutions);
            for (uint256 i = 0; i < executions.length; ++i) {
                if (executions[i].item.itemType == ItemType.ERC1155) {
                    indexBy1155[total1155Executions++] = i;
                }
            }
            if (total1155Executions <= 1) {
                return (executions, new BatchExecution[](0));
            }
            Batch[] memory batches = new Batch[](total1155Executions);
            uint256 initialExecutionIndex = indexBy1155[0];
            bytes32 hash = _getHashByExecutionIndex(
                executions,
                initialExecutionIndex
            );
            uint256[] memory executionIndices = new uint256[](1);
            executionIndices[0] = initialExecutionIndex;
            batches[0].hash = hash;
            batches[0].executionIndices = executionIndices;
            uint256 uniqueHashes = 1;
            for (uint256 i = 1; i < total1155Executions; ++i) {
                uint256 executionIndex = indexBy1155[i];
                hash = _getHashByExecutionIndex(executions, executionIndex);
                bool foundMatchingHash = false;
                for (uint256 j = 0; j < uniqueHashes; ++j) {
                    if (hash == batches[j].hash) {
                        uint256[] memory oldExecutionIndices = (
                            batches[j].executionIndices
                        );
                        uint256 originalLength = oldExecutionIndices.length;
                        uint256[] memory newExecutionIndices = (
                            new uint256[](originalLength + 1)
                        );
                        for (uint256 k = 0; k < originalLength; ++k) {
                            newExecutionIndices[k] = oldExecutionIndices[k];
                        }
                        newExecutionIndices[originalLength] = executionIndex;
                        batches[j].executionIndices = newExecutionIndices;
                        foundMatchingHash = true;
                        break;
                    }
                }
                if (!foundMatchingHash) {
                    executionIndices[0] = executionIndex;
                    batches[uniqueHashes].hash = hash;
                    batches[uniqueHashes++].executionIndices = executionIndices;
                }
            }
            if (uniqueHashes == total1155Executions) {
                return (executions, new BatchExecution[](0));
            }
            uint256[] memory usedInBatch = new uint256[](totalExecutions);
            uint256[] memory totals = new uint256[](2);
            for (uint256 i = 0; i < uniqueHashes; ++i) {
                uint256[] memory indices = batches[i].executionIndices;
                uint256 indicesLength = indices.length;
                if (indicesLength >= 2) {
                    ++totals[1];
                    totals[0] += indicesLength;
                    for (uint256 j = 0; j < indicesLength; ++j) {
                        usedInBatch[indices[j]] = i + 1;
                    }
                }
            }
            return _splitExecution(
                    executions,
                    batches,
                    usedInBatch,
                    totals[0],
                    totals[1]
                );
        }
    }
    function _splitExecution(
        Execution[] memory executions,
        Batch[] memory batches,
        uint256[] memory batchExecutionPointers,
        uint256 totalUsedInBatch,
        uint256 totalBatches
    ) internal pure returns (Execution[] memory, BatchExecution[] memory) {
        unchecked {
            uint256 totalExecutions = executions.length;
            Execution[] memory standardExecutions = new Execution[](
                totalExecutions - totalUsedInBatch
            );
            BatchExecution[] memory batchExecutions = new BatchExecution[](
                totalBatches
            );
            uint256 nextStandardExecutionIndex = 0;
            uint256[] memory batchElementIndices = new uint256[](totalBatches);
            for (uint256 i = 0; i < totalExecutions; ++i) {
                uint256 batchExecutionPointer = batchExecutionPointers[i];
                Execution memory execution = executions[i];
                if (batchExecutionPointer == 0) {
                    standardExecutions[nextStandardExecutionIndex++] = (
                        execution
                    );
                } else {
                    uint256 batchIndex = batchExecutionPointer - 1;
                    if (batchExecutions[batchIndex].token == address(0)) {
                        uint256 totalElements = (
                            batches[batchIndex].executionIndices.length
                        );
                        batchExecutions[batchIndex] = BatchExecution(
                            execution.item.token,  
                            execution.offerer,  
                            execution.item.recipient,  
                            new uint256[](totalElements),  
                            new uint256[](totalElements),  
                            execution.conduit  
                        );
                    }
                    uint256 batchElementIndex = (
                        batchElementIndices[batchIndex]++
                    );
                    batchExecutions[batchIndex].tokenIds[batchElementIndex] = (
                        execution.item.identifier
                    );
                    uint256 amount = execution.item.amount;
                    _assertNonZeroAmount(amount);
                    batchExecutions[batchIndex].amounts[batchElementIndex] = (
                        amount
                    );
                }
            }
            return (standardExecutions, batchExecutions);
        }
    }
    function _applyFraction(
        uint256 startAmount,
        uint256 endAmount,
        uint256 numerator,
        uint256 denominator,
        uint256 elapsed,
        uint256 remaining,
        uint256 duration,
        bool roundUp
    ) internal pure returns (uint256 amount) {
        if (startAmount == endAmount) {
            amount = _getFraction(numerator, denominator, endAmount);
        } else {
            amount = _locateCurrentAmount(
                _getFraction(numerator, denominator, startAmount),
                _getFraction(numerator, denominator, endAmount),
                elapsed,
                remaining,
                duration,
                roundUp
            );
        }
    }
    function _aggregateValidFulfillmentConsiderationItems(
        AdvancedOrder[] memory advancedOrders,
        FulfillmentComponent[] memory considerationComponents,
        uint256 startIndex
    ) internal pure returns (ReceivedItem memory receivedItem) {
        bool invalidFulfillment;
        assembly {
            let totalOrders := mload(advancedOrders)
            let i := startIndex
            let fulfillmentPtr := mload(
                add(add(considerationComponents, 0x20), mul(i, 0x20))
            )
            let orderIndex := mload(fulfillmentPtr)
            let itemIndex := mload(add(fulfillmentPtr, 0x20))
            invalidFulfillment := iszero(lt(orderIndex, totalOrders))
            if iszero(invalidFulfillment) {
                let orderPtr := mload(
                    mload(
                        add(add(advancedOrders, 0x20), mul(orderIndex, 0x20))
                    )
                )
                let considerationArrPtr := mload(
                    add(orderPtr, OrderParameters_consideration_head_offset)
                )
                invalidFulfillment := iszero(
                    lt(itemIndex, mload(considerationArrPtr))
                )
                if iszero(invalidFulfillment) {
                    let considerationItemPtr := mload(
                        add(
                            add(considerationArrPtr, 0x20),
                            mul(itemIndex, 0x20)
                        )
                    )
                    mstore(receivedItem, mload(considerationItemPtr))
                    mstore(
                        add(receivedItem, Common_token_offset),
                        mload(add(considerationItemPtr, Common_token_offset))
                    )
                    mstore(
                        add(receivedItem, Common_identifier_offset),
                        mload(
                            add(considerationItemPtr, Common_identifier_offset)
                        )
                    )
                    let amountPtr := add(
                        considerationItemPtr,
                        Common_amount_offset
                    )
                    mstore(
                        add(receivedItem, Common_amount_offset),
                        mload(amountPtr)
                    )
                    mstore(amountPtr, 0)
                    mstore(
                        add(receivedItem, ReceivedItem_recipient_offset),
                        mload(
                            add(
                                considerationItemPtr,
                                ConsiderationItem_recipient_offset
                            )
                        )
                    )
                    i := add(i, 1)
                    for {} lt(i, mload(considerationComponents)) {
                        i := add(i, 1)
                    } {
                        fulfillmentPtr := mload(
                            add(
                                add(considerationComponents, 0x20),
                                mul(i, 0x20)
                            )
                        )
                        orderIndex := mload(fulfillmentPtr)
                        itemIndex := mload(add(fulfillmentPtr, 0x20))
                        invalidFulfillment := iszero(
                            lt(orderIndex, totalOrders)
                        )
                        if invalidFulfillment {
                            break
                        }
                        orderPtr := mload(
                            add(
                                add(advancedOrders, 0x20),
                                mul(orderIndex, 0x20)
                            )
                        )
                        if mload(
                            add(orderPtr, AdvancedOrder_numerator_offset)
                        ) {
                            orderPtr := mload(orderPtr)
                            considerationArrPtr := mload(
                                add(
                                    orderPtr,
                                    OrderParameters_consideration_head_offset
                                )
                            )
                            invalidFulfillment := iszero(
                                lt(itemIndex, mload(considerationArrPtr))
                            )
                            if invalidFulfillment {
                                break
                            }
                            considerationItemPtr := mload(
                                add(
                                    add(considerationArrPtr, 0x20),
                                    mul(itemIndex, 0x20)
                                )
                            )
                            amountPtr := add(
                                considerationItemPtr,
                                Common_amount_offset
                            )
                            mstore(
                                add(receivedItem, Common_amount_offset),
                                add(
                                    mload(
                                        add(receivedItem, Common_amount_offset)
                                    ),
                                    mload(amountPtr)
                                )
                            )
                            mstore(amountPtr, 0)
                            invalidFulfillment := iszero(
                                and(
                                    eq(
                                        mload(
                                            add(
                                                considerationItemPtr,
                                                ConsiderItem_recipient_offset
                                            )
                                        ),
                                        mload(
                                            add(
                                                receivedItem,
                                                ReceivedItem_recipient_offset
                                            )
                                        )
                                    ),
                                    and(
                                        eq(
                                            mload(considerationItemPtr),
                                            mload(receivedItem)
                                        ),
                                        and(
                                            eq(
                                                mload(
                                                    add(
                                                        considerationItemPtr,
                                                        Common_token_offset
                                                    )
                                                ),
                                                mload(
                                                    add(
                                                        receivedItem,
                                                        Common_token_offset
                                                    )
                                                )
                                            ),
                                            eq(
                                                mload(
                                                    add(
                                                        considerationItemPtr,
                                                        Common_identifier_offset
                                                    )
                                                ),
                                                mload(
                                                    add(
                                                        receivedItem,
                                                        Common_identifier_offset
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                            if invalidFulfillment {
                                break
                            }
                        }
                    }
                }
            }
        }
        if (invalidFulfillment) {
            revert("InvalidFulfillmentComponentData");
        }
    }
    function _assertIsValidOrderStaticcallSuccess(
        bool success,
        bytes32 orderHash
    ) internal pure {
        if (!success) {
            _revertWithReasonIfOneIsReturned();
            revert("InvalidRestrictedOrder");
        }
        bytes4 result;
        assembly {
            if eq(returndatasize(), 0x20) {
                returndatacopy(0, 0, 0x20)
                result := mload(0)
            }
        }
        if (result != ZoneInterface.isValidOrder.selector) {
            revert("InvalidRestrictedOrder");
        }
    }
    function _verifyOrderStatus(
        bytes32 orderHash,
        OrderStatus memory orderStatus,
        bool onlyAllowUnused,
        bool revertOnInvalid
    ) internal pure returns (bool valid) {
        if (orderStatus.isCancelled) {
            if (revertOnInvalid) {
                revert("OrderIsCancelled");
            }
            return false;
        }
        if (orderStatus.numerator != 0) {
            if (onlyAllowUnused) {
                revert("OrderPartiallyFilled");
            } else if (orderStatus.numerator >= orderStatus.denominator) {
                if (revertOnInvalid) {
                    revert("OrderAlreadyFilled");
                }
                return false;
            }
        }
        valid = true;
    }
    function _getHashByExecutionIndex(
        Execution[] memory executions,
        uint256 executionIndex
    ) internal pure returns (bytes32) {
        Execution memory execution = executions[executionIndex];
        ReceivedItem memory item = execution.item;
        return _hashBatchableItemIdentifier(
            item.token,
            execution.offerer,
            item.recipient,
            execution.conduit
        );
    }
    function _hashBatchableItemIdentifier(
        address token,
        address from,
        address to,
        address conduit
    ) internal pure returns (bytes32 value) {
        assembly {
            mstore(0x20, conduit)  
            mstore(0x1c, to)  
            mstore(0x08, from)  
            mstore(0x00, or(shl(0x60, token), shr(0x40, from)))
            value := keccak256(0x00, 0x40)  
        }
    }
    function _hashDigest(bytes32 domainSeparator, bytes32 orderHash)
        internal
        pure
        returns (bytes32 value)
    {
        assembly {
            mstore(
                0x00,
                0x1901000000000000000000000000000000000000000000000000000000000000  
            )
            mstore(0x02, domainSeparator)
            mstore(0x22, orderHash)
            value := keccak256(0x00, 0x42)  
            mstore(0x22, 0)  
        }
    }
    function _isItemWithCriteria(ItemType itemType)
        internal
        pure
        returns (bool withCriteria)
    {
        assembly {
            withCriteria := gt(itemType, 3)
        }
    }
    function _doesNotSupportPartialFills(OrderType orderType)
        internal
        pure
        returns (bool isFullOrder)
    {
        assembly {
            isFullOrder := iszero(and(orderType, 1))
        }
    }
    function _convertOrderToAdvanced(Order calldata order)
        internal
        pure
        returns (AdvancedOrder memory advancedOrder)
    {
        advancedOrder = AdvancedOrder(
            order.parameters,
            1,
            1,
            order.signature,
            ""
        );
    }
    function _convertOrdersToAdvanced(Order[] calldata orders)
        internal
        pure
        returns (AdvancedOrder[] memory advancedOrders)
    {
        uint256 totalOrders = orders.length;
        advancedOrders = new AdvancedOrder[](totalOrders);
        unchecked {
            for (uint256 i = 0; i < totalOrders; ++i) {
                advancedOrders[i] = _convertOrderToAdvanced(orders[i]);
            }
        }
        return advancedOrders;
    }
    function _revertWithReasonIfOneIsReturned() internal pure {
        assembly {
            if returndatasize() {
                returndatacopy(0, 0, returndatasize())
                revert(0, returndatasize())
            }
        }
    }
    function _verifyProof(
        uint256 leaf,
        uint256 root,
        bytes32[] memory proof
    ) internal pure {
        bytes32 computedHash = bytes32(leaf);
        unchecked {
            for (uint256 i = 0; i < proof.length; ++i) {
                bytes32 proofElement = proof[i];
                if (computedHash <= proofElement) {
                    computedHash = _efficientHash(computedHash, proofElement);
                } else {
                    computedHash = _efficientHash(proofElement, computedHash);
                }
            }
        }
        if (computedHash != bytes32(root)) {
            revert("InvalidProof");
        }
    }
    function _efficientHash(bytes32 a, bytes32 b)
        internal
        pure
        returns (bytes32 value)
    {
        assembly {
            mstore(0x00, a)  
            mstore(0x20, b)  
            value := keccak256(0x00, 0x40)  
        }
    }
    function _assertConsiderationLengthIsNotLessThanOriginalConsiderationLength(
        uint256 suppliedConsiderationItemTotal,
        uint256 originalConsiderationItemTotal
    ) internal pure {
        if (suppliedConsiderationItemTotal < originalConsiderationItemTotal) {
            revert("MissingOriginalConsiderationItems");
        }
    }
    function _assertNonZeroAmount(uint256 amount) internal pure {
        if (amount == 0) {
            revert("MissingItemAmount");
        }
    }
    function _assertValidBasicOrderParameterOffsets() internal pure {
        bool validOffsets;
        assembly {
            validOffsets := and(
                eq(calldataload(0x04), 0x20),
                eq(calldataload(0x224), 0x240)
            )
            validOffsets := and(
                validOffsets,
                eq(
                    calldataload(0x244),
                    add(0x260, mul(calldataload(0x264), 0x40))
                )
            )
        }
        if (!validOffsets) {
            revert("InvalidBasicOrderParameterEncoding");
        }
    }
}