pragma solidity 0.4.24;
library LibBytes { using LibBytes for bytes; function rawAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := input } return memoryAddress; } function contentAddress(bytes memory input) internal pure returns (uint256 memoryAddress) { assembly { memoryAddress := add(input, 32) } return memoryAddress; } function memCopy( uint256 dest, uint256 source, uint256 length ) internal pure { if (length < 32) { assembly { let mask := sub(exp(256, sub(32, length)), 1) let s := and(mload(source), not(mask)) let d := and(mload(dest), mask) mstore(dest, or(s, d)) } } else { if (source == dest) { return; } if (source > dest) { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let last := mload(sEnd) for {} lt(source, sEnd) {} { mstore(dest, mload(source)) source := add(source, 32) dest := add(dest, 32) } mstore(dEnd, last) } } else { assembly { length := sub(length, 32) let sEnd := add(source, length) let dEnd := add(dest, length) let first := mload(source) for {} slt(dest, dEnd) {} { mstore(dEnd, mload(sEnd)) sEnd := sub(sEnd, 32) dEnd := sub(dEnd, 32) } mstore(dest, first) } } } } function slice( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { require( from <= to, "FROM_LESS_THAN_TO_REQUIRED" ); require( to < b.length, "TO_LESS_THAN_LENGTH_REQUIRED" ); result = new bytes(to - from); memCopy( result.contentAddress(), b.contentAddress() + from, result.length); return result; } function sliceDestructive( bytes memory b, uint256 from, uint256 to ) internal pure returns (bytes memory result) { require( from <= to, "FROM_LESS_THAN_TO_REQUIRED" ); require( to < b.length, "TO_LESS_THAN_LENGTH_REQUIRED" ); assembly { result := add(b, from) mstore(result, sub(to, from)) } return result; } function popLastByte(bytes memory b) internal pure returns (bytes1 result) { require( b.length > 0, "GREATER_THAN_ZERO_LENGTH_REQUIRED" ); result = b[b.length - 1]; assembly { let newLen := sub(mload(b), 1) mstore(b, newLen) } return result; } function popLast20Bytes(bytes memory b) internal pure returns (address result) { require( b.length >= 20, "GREATER_OR_EQUAL_TO_20_LENGTH_REQUIRED" ); result = readAddress(b, b.length - 20); assembly { let newLen := sub(mload(b), 20) mstore(b, newLen) } return result; } function equals( bytes memory lhs, bytes memory rhs ) internal pure returns (bool equal) { return lhs.length == rhs.length && keccak256(lhs) == keccak256(rhs); } function readAddress( bytes memory b, uint256 index ) internal pure returns (address result) { require( b.length >= index + 20, "GREATER_OR_EQUAL_TO_20_LENGTH_REQUIRED" ); index += 20; assembly { result := and(mload(add(b, index)), 0xffffffffffffffffffffffffffffffffffffffff) } return result; } function writeAddress( bytes memory b, uint256 index, address input ) internal pure { require( b.length >= index + 20, "GREATER_OR_EQUAL_TO_20_LENGTH_REQUIRED" ); index += 20; assembly { let neighbors := and( mload(add(b, index)), 0xffffffffffffffffffffffff0000000000000000000000000000000000000000 ) input := and(input, 0xffffffffffffffffffffffffffffffffffffffff) mstore(add(b, index), xor(input, neighbors)) } } function readBytes32( bytes memory b, uint256 index ) internal pure returns (bytes32 result) { require( b.length >= index + 32, "GREATER_OR_EQUAL_TO_32_LENGTH_REQUIRED" ); index += 32; assembly { result := mload(add(b, index)) } return result; } function writeBytes32( bytes memory b, uint256 index, bytes32 input ) internal pure { require( b.length >= index + 32, "GREATER_OR_EQUAL_TO_32_LENGTH_REQUIRED" ); index += 32; assembly { mstore(add(b, index), input) } } function readUint256( bytes memory b, uint256 index ) internal pure returns (uint256 result) { return uint256(readBytes32(b, index)); } function writeUint256( bytes memory b, uint256 index, uint256 input ) internal pure { writeBytes32(b, index, bytes32(input)); } function readBytes4( bytes memory b, uint256 index ) internal pure returns (bytes4 result) { require( b.length >= index + 4, "GREATER_OR_EQUAL_TO_4_LENGTH_REQUIRED" ); assembly { result := mload(add(b, 32)) result := and(result, 0xFFFFFFFF00000000000000000000000000000000000000000000000000000000) } return result; } function readBytesWithLength( bytes memory b, uint256 index ) internal pure returns (bytes memory result) { uint256 nestedBytesLength = readUint256(b, index); index += 32; require( b.length >= index + nestedBytesLength, "GREATER_OR_EQUAL_TO_NESTED_BYTES_LENGTH_REQUIRED" ); assembly { result := add(b, index) } return result; } function writeBytesWithLength( bytes memory b, uint256 index, bytes memory input ) internal pure { require( b.length >= index + 32 + input.length, "GREATER_OR_EQUAL_TO_NESTED_BYTES_LENGTH_REQUIRED" ); memCopy( b.contentAddress() + index, input.rawAddress(), input.length + 32 ); } function deepCopyBytes( bytes memory dest, bytes memory source ) internal pure { uint256 sourceLen = source.length; require( dest.length >= sourceLen, "GREATER_OR_EQUAL_TO_SOURCE_BYTES_LENGTH_REQUIRED" ); memCopy( dest.contentAddress(), source.contentAddress(), sourceLen ); } } contract ISignatureValidator { function preSign( bytes32 hash, address signerAddress, bytes signature ) external; function setSignatureValidatorApproval( address validatorAddress, bool approval ) external; function isValidSignature( bytes32 hash, address signerAddress, bytes memory signature ) public view returns (bool isValid); } contract MSignatureValidator is ISignatureValidator { event SignatureValidatorApproval( address indexed signerAddress, address indexed validatorAddress, bool approved ); enum SignatureType { Illegal, Invalid, EIP712, EthSign, Caller, Wallet, Validator, PreSigned, Trezor, NSignatureTypes } } contract ITransactions { function executeTransaction( uint256 salt, address signerAddress, bytes data, bytes signature ) external; } contract MTransactions is ITransactions { function getCurrentContextAddress() internal view returns (address); } contract IWallet { function isValidSignature( bytes32 hash, bytes signature ) external view returns (bool isValid); } contract IValidator { function isValidSignature( bytes32 hash, address signerAddress, bytes signature ) external view returns (bool isValid); }




contract MixinSignatureValidator is
    MSignatureValidator,
    MTransactions
{
    using LibBytes for bytes;
    mapping (bytes32 => mapping (address => bool)) public preSigned;
    mapping (address => mapping (address => bool)) public allowedValidators;
    function preSign(
        bytes32 hash,
        address signerAddress,
        bytes signature
    )
        external
    {
        require(
            isValidSignature(
                hash,
                signerAddress,
                signature
            ),
            "INVALID_SIGNATURE"
        );
        preSigned[hash][signerAddress] = true;
    }
    function setSignatureValidatorApproval(
        address validatorAddress,
        bool approval
    )
        external
    {
        address signerAddress = getCurrentContextAddress();
        allowedValidators[signerAddress][validatorAddress] = approval;
        emit SignatureValidatorApproval(
            signerAddress,
            validatorAddress,
            approval
        );
    }
    function isValidSignature(
        bytes32 hash,
        address signerAddress,
        bytes memory signature
    )
        public
        view
        returns (bool isValid)
    {
        require(
            signature.length > 0,
            "LENGTH_GREATER_THAN_0_REQUIRED"
        );
        uint8 signatureTypeRaw = uint8(signature.popLastByte());
        require(
            signatureTypeRaw < uint8(SignatureType.NSignatureTypes),
            "SIGNATURE_UNSUPPORTED"
        );
        SignatureType signatureType = SignatureType(signatureTypeRaw);
        uint8 v;
        bytes32 r;
        bytes32 s;
        address recovered;
        if (signatureType == SignatureType.Illegal) {
            revert("SIGNATURE_ILLEGAL");
        } else if (signatureType == SignatureType.Invalid) {
            require(
                signature.length == 0,
                "LENGTH_0_REQUIRED"
            );
            isValid = false;
            return isValid;
        } else if (signatureType == SignatureType.EIP712) {
            require(
                signature.length == 65,
                "LENGTH_65_REQUIRED"
            );
            v = uint8(signature[0]);
            r = signature.readBytes32(1);
            s = signature.readBytes32(33);
            recovered = ecrecover(hash, v, r, s);
            isValid = signerAddress == recovered;
            return isValid;
        } else if (signatureType == SignatureType.EthSign) {
            require(
                signature.length == 65,
                "LENGTH_65_REQUIRED"
            );
            v = uint8(signature[0]);
            r = signature.readBytes32(1);
            s = signature.readBytes32(33);
            recovered = ecrecover(
                keccak256(abi.encodePacked(
                    "\x19Ethereum Signed Message:\n32",
                    hash
                )),
                v,
                r,
                s
            );
            isValid = signerAddress == recovered;
            return isValid;
        } else if (signatureType == SignatureType.Caller) {
            require(
                signature.length == 0,
                "LENGTH_0_REQUIRED"
            );
            isValid = signerAddress == msg.sender;
            return isValid;
        } else if (signatureType == SignatureType.Wallet) {
            isValid = IWallet(signerAddress).isValidSignature(hash, signature);
            return isValid;
        } else if (signatureType == SignatureType.Validator) {
            address validatorAddress = signature.popLast20Bytes();
            if (!allowedValidators[signerAddress][validatorAddress]) {
                return false;
            }
            isValid = IValidator(validatorAddress).isValidSignature(
                hash,
                signerAddress,
                signature
            );
            return isValid;
        } else if (signatureType == SignatureType.PreSigned) {
            isValid = preSigned[hash][signerAddress];
            return isValid;
        } else if (signatureType == SignatureType.Trezor) {
            require(
                signature.length == 65,
                "LENGTH_65_REQUIRED"
            );
            v = uint8(signature[0]);
            r = signature.readBytes32(1);
            s = signature.readBytes32(33);
            recovered = ecrecover(
                keccak256(abi.encodePacked(
                    "\x19Ethereum Signed Message:\n\x20",
                    hash
                )),
                v,
                r,
                s
            );
            isValid = signerAddress == recovered;
            return isValid;
        }
        revert("SIGNATURE_UNSUPPORTED");
    }
}