pragma solidity 0.5.1;
library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0, "SafeMath: modulo by zero"); return a % b; } } contract Ownable { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { _owner = msg.sender; emit OwnershipTransferred(address(0), _owner); } function owner() public view returns (address) { return _owner; } modifier onlyOwner() { require(isOwner(), "Ownable: caller is not the owner"); _; } function isOwner() public view returns (bool) { return msg.sender == _owner; } function renounceOwnership() public onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public onlyOwner { _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } contract ERC20 is IERC20 { using SafeMath for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; function totalSupply() public view returns (uint256) { return _totalSupply; } function balanceOf(address account) public view returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public returns (bool) { _transfer(msg.sender, recipient, amount); return true; } function allowance(address owner, address spender) public view returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 value) public returns (bool) { _approve(msg.sender, spender, value); return true; } function transferFrom(address sender, address recipient, uint256 amount) public returns (bool) { _transfer(sender, recipient, amount); _approve(sender, msg.sender, _allowances[sender][msg.sender].sub(amount)); return true; } function increaseAllowance(address spender, uint256 addedValue) public returns (bool) { _approve(msg.sender, spender, _allowances[msg.sender][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public returns (bool) { _approve(msg.sender, spender, _allowances[msg.sender][spender].sub(subtractedValue)); return true; } function _transfer(address sender, address recipient, uint256 amount) internal { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _balances[sender] = _balances[sender].sub(amount); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal { require(account != address(0), "ERC20: mint to the zero address"); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 value) internal { require(account != address(0), "ERC20: burn from the zero address"); _totalSupply = _totalSupply.sub(value); _balances[account] = _balances[account].sub(value); emit Transfer(account, address(0), value); } function _approve(address owner, address spender, uint256 value) internal { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = value; emit Approval(owner, spender, value); } function _burnFrom(address account, uint256 amount) internal { _burn(account, amount); _approve(account, msg.sender, _allowances[account][msg.sender].sub(amount)); } } contract IAZTEC { enum ProofCategory { NULL, BALANCED, MINT, BURN, UTILITY } enum NoteStatus { DOES_NOT_EXIST, UNSPENT, SPENT } uint24 public constant JOIN_SPLIT_PROOF = 65793; uint24 public constant MINT_PROOF = 66049; uint24 public constant BURN_PROOF = 66305; uint24 public constant PRIVATE_RANGE_PROOF = 66562; uint24 public constant PUBLIC_RANGE_PROOF = 66563; uint24 public constant DIVIDEND_PROOF = 66561; bytes32 public constant ZERO_VALUE_NOTE_HASH = 0xcbc417524e52b95c42a4c42d357938497e3d199eb9b4a0139c92551d4000bc3c; } library VersioningUtils { function getVersionComponents(uint24 version) internal pure returns (uint8 first, uint8 second, uint8 third) { assembly { third := and(version, 0xff) second := and(div(version, 0x100), 0xff) first := and(div(version, 0x10000), 0xff) } return (first, second, third); } } contract NoteRegistryBehaviour is Ownable, IAZTEC { using SafeMath for uint256; bool public isActiveBehaviour; bool public initialised; address public dataLocation; constructor () Ownable() public { isActiveBehaviour = true; } function initialise( address _newOwner, uint256 _scalingFactor, bool _canAdjustSupply, bool _canConvert ) public; function getRegistry() public view returns ( uint256 scalingFactor, bytes32 confidentialTotalMinted, bytes32 confidentialTotalBurned, bool canConvert, bool canAdjustSupply ); function burn(bytes calldata _proofOutputs) external; function mint(bytes calldata _proofOutputs) external; function updateNoteRegistry( uint24 _proof, bytes memory _proofOutput ) public returns ( address publicOwner, uint256 transferValue, int256 publicValue ); function setConfidentialTotalMinted(bytes32 _newTotalNoteHash) internal returns (bytes32); function setConfidentialTotalBurned(bytes32 _newTotalNoteHash) internal returns (bytes32); function getNote(bytes32 _noteHash) public view returns ( uint8 status, uint40 createdOn, uint40 destroyedOn, address noteOwner ); function updateInputNotes(bytes memory _inputNotes) internal; function updateOutputNotes(bytes memory _outputNotes) internal; function createNote(bytes32 _noteHash, address _noteOwner) internal; function deleteNote(bytes32 _noteHash, address _noteOwner) internal; } contract ProxyAdmin { function admin() external returns (address); function upgradeTo(address _newImplementation) external; function changeAdmin(address _newAdmin) external; } contract NoteRegistryFactory is IAZTEC, Ownable { event NoteRegistryDeployed(address behaviourContract); constructor(address _aceAddress) public Ownable() { transferOwnership(_aceAddress); } function deployNewBehaviourInstance() public returns (address); function handoverBehaviour(address _proxy, address _newImplementation, address _newProxyAdmin) public onlyOwner { require(ProxyAdmin(_proxy).admin() == address(this), "this is not the admin of the proxy"); ProxyAdmin(_proxy).upgradeTo(_newImplementation); ProxyAdmin(_proxy).changeAdmin(_newProxyAdmin); } } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } } contract Proxy { function () payable external { _fallback(); } function _implementation() internal view returns (address); function _delegate(address implementation) internal { assembly { calldatacopy(0, 0, calldatasize) let result := delegatecall(gas, implementation, 0, calldatasize, 0, 0) returndatacopy(0, 0, returndatasize) switch result case 0 { revert(0, returndatasize) } default { return(0, returndatasize) } } } function _willFallback() internal { } function _fallback() internal { _willFallback(); _delegate(_implementation()); } } contract BaseUpgradeabilityProxy is Proxy { event Upgraded(address indexed implementation); bytes32 internal constant IMPLEMENTATION_SLOT = 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc; function _implementation() internal view returns (address impl) { bytes32 slot = IMPLEMENTATION_SLOT; assembly { impl := sload(slot) } } function _upgradeTo(address newImplementation) internal { _setImplementation(newImplementation); emit Upgraded(newImplementation); } function _setImplementation(address newImplementation) internal { require(Address.isContract(newImplementation), "Cannot set a proxy implementation to a non-contract address"); bytes32 slot = IMPLEMENTATION_SLOT; assembly { sstore(slot, newImplementation) } } } contract UpgradeabilityProxy is BaseUpgradeabilityProxy { constructor(address _logic, bytes memory _data) public payable { assert(IMPLEMENTATION_SLOT == bytes32(uint256(keccak256('eip1967.proxy.implementation')) - 1)); _setImplementation(_logic); if(_data.length > 0) { (bool success,) = _logic.delegatecall(_data); require(success); } } } contract BaseAdminUpgradeabilityProxy is BaseUpgradeabilityProxy { event AdminChanged(address previousAdmin, address newAdmin); bytes32 internal constant ADMIN_SLOT = 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103; modifier ifAdmin() { if (msg.sender == _admin()) { _; } else { _fallback(); } } function admin() external ifAdmin returns (address) { return _admin(); } function implementation() external ifAdmin returns (address) { return _implementation(); } function changeAdmin(address newAdmin) external ifAdmin { require(newAdmin != address(0), "Cannot change the admin of a proxy to the zero address"); emit AdminChanged(_admin(), newAdmin); _setAdmin(newAdmin); } function upgradeTo(address newImplementation) external ifAdmin { _upgradeTo(newImplementation); } function upgradeToAndCall(address newImplementation, bytes calldata data) payable external ifAdmin { _upgradeTo(newImplementation); (bool success,) = newImplementation.delegatecall(data); require(success); } function _admin() internal view returns (address adm) { bytes32 slot = ADMIN_SLOT; assembly { adm := sload(slot) } } function _setAdmin(address newAdmin) internal { bytes32 slot = ADMIN_SLOT; assembly { sstore(slot, newAdmin) } } function _willFallback() internal { require(msg.sender != _admin(), "Cannot call fallback function from the proxy admin"); super._willFallback(); } } contract AdminUpgradeabilityProxy is BaseAdminUpgradeabilityProxy, UpgradeabilityProxy { constructor(address _logic, address _admin, bytes memory _data) UpgradeabilityProxy(_logic, _data) public payable { assert(ADMIN_SLOT == bytes32(uint256(keccak256('eip1967.proxy.admin')) - 1)); _setAdmin(_admin); } } contract NoteRegistryManager is IAZTEC, Ownable { using SafeMath for uint256; using VersioningUtils for uint24; event SetFactory( uint8 indexed epoch, uint8 indexed cryptoSystem, uint8 indexed assetType, address factoryAddress ); event CreateNoteRegistry( address registryOwner, address registryAddress, uint256 scalingFactor, address linkedTokenAddress, bool canAdjustSupply, bool canConvert ); event UpgradeNoteRegistry( address registryOwner, address proxyAddress, address newBehaviourAddress ); struct NoteRegistry { NoteRegistryBehaviour behaviour; IERC20 linkedToken; uint24 latestFactory; uint256 totalSupply; uint256 totalSupplemented; mapping(address => mapping(bytes32 => uint256)) publicApprovals; } mapping(address => NoteRegistry) public registries; address[256][256][65536] factories; uint8 public defaultRegistryEpoch = 1; uint8 public defaultCryptoSystem = 1; mapping(bytes32 => bool) public validatedProofs; function incrementDefaultRegistryEpoch() public onlyOwner { defaultRegistryEpoch = defaultRegistryEpoch + 1; } function setDefaultCryptoSystem(uint8 _defaultCryptoSystem) public onlyOwner { defaultCryptoSystem = _defaultCryptoSystem; } function setFactory(uint24 _factoryId, address _factoryAddress) public onlyOwner { require(_factoryAddress != address(0x0), "expected the factory contract to exist"); (uint8 epoch, uint8 cryptoSystem, uint8 assetType) = _factoryId.getVersionComponents(); require(factories[epoch][cryptoSystem][assetType] == address(0x0), "existing factories cannot be modified"); factories[epoch][cryptoSystem][assetType] = _factoryAddress; emit SetFactory(epoch, cryptoSystem, assetType, _factoryAddress); } function getFactoryAddress(uint24 _factoryId) public view returns (address factoryAddress) { bool queryInvalid; assembly { factoryAddress := sload(add(_factoryId, factories_slot)) queryInvalid := iszero(factoryAddress) } if (queryInvalid) { require(factoryAddress != address(0x0), "expected the factory address to exist"); } } function supplementTokens(uint256 _value) external { NoteRegistry storage registry = registries[msg.sender]; require(address(registry.behaviour) != address(0x0), "note registry does not exist"); registry.totalSupply = registry.totalSupply.add(_value); registry.totalSupplemented = registry.totalSupplemented.add(_value); ( uint256 scalingFactor, ,, bool canConvert, bool canAdjustSupply ) = registry.behaviour.getRegistry(); require(canConvert == true, "note registry does not have conversion rights"); require(canAdjustSupply == true, "note registry does not have mint and burn rights"); registry.linkedToken.transferFrom(msg.sender, address(this), _value.mul(scalingFactor)); } function validateProofByHash(uint24 _proof, bytes32 _proofHash, address _sender) public view returns (bool); function createNoteRegistry( address _linkedTokenAddress, uint256 _scalingFactor, bool _canAdjustSupply, bool _canConvert ) public { uint8 assetType = getAssetTypeFromFlags(_canConvert, _canAdjustSupply); uint24 factoryId = computeVersionFromComponents(defaultRegistryEpoch, defaultCryptoSystem, assetType); createNoteRegistry( _linkedTokenAddress, _scalingFactor, _canAdjustSupply, _canConvert, factoryId ); } function createNoteRegistry( address _linkedTokenAddress, uint256 _scalingFactor, bool _canAdjustSupply, bool _canConvert, uint24 _factoryId ) public { require(address(registries[msg.sender].behaviour) == address(0x0), "address already has a linked note registry"); if (_canConvert) { require(_linkedTokenAddress != address(0x0), "expected the linked token address to exist"); } (,, uint8 assetType) = _factoryId.getVersionComponents(); uint8 flagAssetType = getAssetTypeFromFlags(_canConvert, _canAdjustSupply); require (flagAssetType != uint8(0), "can not create asset with convert and adjust flags set to false"); require (flagAssetType == assetType, "expected note registry to match flags"); address factory = getFactoryAddress(_factoryId); address behaviourAddress = NoteRegistryFactory(factory).deployNewBehaviourInstance(); bytes memory behaviourInitialisation = abi.encodeWithSignature( "initialise(address,uint256,bool,bool)", address(this), _scalingFactor, _canAdjustSupply, _canConvert ); address proxy = address(new AdminUpgradeabilityProxy( behaviourAddress, factory, behaviourInitialisation )); registries[msg.sender] = NoteRegistry({ behaviour: NoteRegistryBehaviour(proxy), linkedToken: IERC20(_linkedTokenAddress), latestFactory: _factoryId, totalSupply: 0, totalSupplemented: 0 }); emit CreateNoteRegistry( msg.sender, proxy, _scalingFactor, _linkedTokenAddress, _canAdjustSupply, _canConvert ); } function upgradeNoteRegistry( uint24 _factoryId ) public { NoteRegistry storage registry = registries[msg.sender]; require(address(registry.behaviour) != address(0x0), "note registry for sender doesn't exist"); (uint8 epoch,, uint8 assetType) = _factoryId.getVersionComponents(); uint24 oldFactoryId = registry.latestFactory; (uint8 oldEpoch,, uint8 oldAssetType) = oldFactoryId.getVersionComponents(); require(epoch >= oldEpoch, "expected new registry to be of epoch equal or greater than existing registry"); require(assetType == oldAssetType, "expected assetType to be the same for old and new registry"); address factory = getFactoryAddress(_factoryId); address newBehaviour = NoteRegistryFactory(factory).deployNewBehaviourInstance(); address oldFactory = getFactoryAddress(oldFactoryId); registry.latestFactory = _factoryId; NoteRegistryFactory(oldFactory).handoverBehaviour(address(registry.behaviour), newBehaviour, factory); emit UpgradeNoteRegistry( msg.sender, address(registry.behaviour), newBehaviour ); } function transferPublicTokens( address _publicOwner, uint256 _transferValue, int256 _publicValue, bytes32 _proofHash ) internal { NoteRegistry storage registry = registries[msg.sender]; if (_publicValue < 0) { uint256 approvalForAddressForHash = registry.publicApprovals[_publicOwner][_proofHash]; registry.totalSupply = registry.totalSupply.add(uint256(-_publicValue)); require( approvalForAddressForHash >= uint256(-_publicValue), "public owner has not validated a transfer of tokens" ); registry.publicApprovals[_publicOwner][_proofHash] = approvalForAddressForHash.sub(uint256(-_publicValue)); registry.linkedToken.transferFrom( _publicOwner, address(this), _transferValue); } else { registry.totalSupply = registry.totalSupply.sub(uint256(_publicValue)); registry.linkedToken.transfer( _publicOwner, _transferValue ); } } function updateNoteRegistry( uint24 _proof, bytes memory _proofOutput, address _proofSender ) public { NoteRegistry memory registry = registries[msg.sender]; require(address(registry.behaviour) != address(0x0), "note registry does not exist"); bytes32 proofHash = keccak256(_proofOutput); require( validateProofByHash(_proof, proofHash, _proofSender) == true, "ACE has not validated a matching proof" ); validatedProofs[proofHash] = false; ( address publicOwner, uint256 transferValue, int256 publicValue ) = registry.behaviour.updateNoteRegistry(_proof, _proofOutput); if (publicValue != 0) { transferPublicTokens(publicOwner, transferValue, publicValue, proofHash); } } function publicApprove(address _registryOwner, bytes32 _proofHash, uint256 _value) public { NoteRegistry storage registry = registries[_registryOwner]; require(address(registry.behaviour) != address(0x0), "note registry does not exist"); registry.publicApprovals[msg.sender][_proofHash] = _value; } function getRegistry(address _registryOwner) public view returns ( address linkedToken, uint256 scalingFactor, bytes32 confidentialTotalMinted, bytes32 confidentialTotalBurned, uint256 totalSupply, uint256 totalSupplemented, bool canConvert, bool canAdjustSupply ) { NoteRegistry memory registry = registries[_registryOwner]; ( scalingFactor, confidentialTotalMinted, confidentialTotalBurned, canConvert, canAdjustSupply ) = registry.behaviour.getRegistry(); linkedToken = address(registry.linkedToken); totalSupply = registry.totalSupply; totalSupplemented = registry.totalSupplemented; } function getNote(address _registryOwner, bytes32 _noteHash) public view returns ( uint8 status, uint40 createdOn, uint40 destroyedOn, address noteOwner ) { NoteRegistry memory registry = registries[_registryOwner]; return registry.behaviour.getNote(_noteHash); } function getAssetTypeFromFlags(bool _canConvert, bool _canAdjust) internal pure returns (uint8 assetType) { uint8 convert = _canConvert ? 1 : 0; uint8 adjust = _canAdjust ? 2 : 0; assetType = convert + adjust; } function computeVersionFromComponents( uint8 _first, uint8 _second, uint8 _third ) internal pure returns (uint24 version) { assembly { version := or(mul(_first, 0x10000), or(mul(_second, 0x100), _third)) } } } library NoteUtils { function getLength(bytes memory _proofOutputsOrNotes) internal pure returns ( uint len ) { assembly { len := mload(add(_proofOutputsOrNotes, 0x20)) } } function get(bytes memory _proofOutputsOrNotes, uint _i) internal pure returns ( bytes memory out ) { bool valid; assembly { valid := lt( _i, mload(add(_proofOutputsOrNotes, 0x20)) ) out := add( mload( add( add(_proofOutputsOrNotes, 0x40), mul(_i, 0x20) ) ), _proofOutputsOrNotes ) } require(valid, "AZTEC array index is out of bounds"); } function extractProofOutput(bytes memory _proofOutput) internal pure returns ( bytes memory inputNotes, bytes memory outputNotes, address publicOwner, int256 publicValue ) { assembly { inputNotes := add(_proofOutput, mload(add(_proofOutput, 0x20))) outputNotes := add(_proofOutput, mload(add(_proofOutput, 0x40))) publicOwner := and( mload(add(_proofOutput, 0x60)), 0xffffffffffffffffffffffffffffffffffffffff ) publicValue := mload(add(_proofOutput, 0x80)) } } function extractChallenge(bytes memory _proofOutput) internal pure returns ( bytes32 challenge ) { assembly { challenge := mload(add(_proofOutput, 0xa0)) } } function extractNote(bytes memory _note) internal pure returns ( address owner, bytes32 noteHash, bytes memory metadata ) { assembly { owner := and( mload(add(_note, 0x40)), 0xffffffffffffffffffffffffffffffffffffffff ) noteHash := mload(add(_note, 0x60)) metadata := add(_note, 0x80) } } function getNoteType(bytes memory _note) internal pure returns ( uint256 noteType ) { assembly { noteType := mload(add(_note, 0x20)) } } } library ProofUtils { function getProofComponents(uint24 proof) internal pure returns (uint8 epoch, uint8 category, uint8 id) { assembly { id := and(proof, 0xff) category := and(div(proof, 0x100), 0xff) epoch := and(div(proof, 0x10000), 0xff) } return (epoch, category, id); } } library SafeMath8 { function mul(uint8 a, uint8 b) internal pure returns (uint8) { uint256 c = uint256(a) * uint256(b); require(c < 256, "uint8 mul triggered integer overflow"); return uint8(c); } function div(uint8 a, uint8 b) internal pure returns (uint8) { return a / b; } function sub(uint8 a, uint8 b) internal pure returns (uint8) { require(b <= a, "uint8 sub triggered integer underflow"); return a - b; } function add(uint8 a, uint8 b) internal pure returns (uint8) { uint8 c = a + b; require(c >= a, "uint8 add triggered integer overflow"); return c; } } contract ACE is IAZTEC, Ownable, NoteRegistryManager { using NoteUtils for bytes; using ProofUtils for uint24; using SafeMath for uint256; using SafeMath8 for uint8; event SetCommonReferenceString(bytes32[6] _commonReferenceString); event SetProof( uint8 indexed epoch, uint8 indexed category, uint8 indexed id, address validatorAddress ); event IncrementLatestEpoch(uint8 newLatestEpoch); bytes32[6] private commonReferenceString; address[256][256][65536] public validators; bool[256][256][65536] public disabledValidators; uint8 public latestEpoch = 1; constructor() public Ownable() {} function mint( uint24 _proof, bytes calldata _proofData, address _proofSender ) external returns (bytes memory) { NoteRegistry memory registry = registries[msg.sender]; require(address(registry.behaviour) != address(0x0), "note registry does not exist for the given address"); (, uint8 category, ) = _proof.getProofComponents(); require(category == uint8(ProofCategory.MINT), "this is not a mint proof"); bytes memory _proofOutputs = this.validateProof(_proof, _proofSender, _proofData); require(_proofOutputs.getLength() > 0, "call to validateProof failed"); registry.behaviour.mint(_proofOutputs); return(_proofOutputs); } function burn( uint24 _proof, bytes calldata _proofData, address _proofSender ) external returns (bytes memory) { NoteRegistry memory registry = registries[msg.sender]; require(address(registry.behaviour) != address(0x0), "note registry does not exist for the given address"); (, uint8 category, ) = _proof.getProofComponents(); require(category == uint8(ProofCategory.BURN), "this is not a burn proof"); bytes memory _proofOutputs = this.validateProof(_proof, _proofSender, _proofData); require(_proofOutputs.getLength() > 0, "call to validateProof failed"); registry.behaviour.burn(_proofOutputs); return _proofOutputs; } function validateProof(uint24 _proof, address _sender, bytes calldata) external returns (bytes memory) { require(_proof != 0, "expected the proof to be valid"); address validatorAddress = getValidatorAddress(_proof); bytes memory proofOutputs; assembly { let proofDataLocation := add(0x04, calldataload(0x44)) let memPtr := mload(0x40) mstore(add(memPtr, 0x04), 0x100) mstore(add(memPtr, 0x24), _sender) mstore(add(memPtr, 0x44), sload(commonReferenceString_slot)) mstore(add(memPtr, 0x64), sload(add(0x01, commonReferenceString_slot))) mstore(add(memPtr, 0x84), sload(add(0x02, commonReferenceString_slot))) mstore(add(memPtr, 0xa4), sload(add(0x03, commonReferenceString_slot))) mstore(add(memPtr, 0xc4), sload(add(0x04, commonReferenceString_slot))) mstore(add(memPtr, 0xe4), sload(add(0x05, commonReferenceString_slot))) let destination := add(memPtr, 0x104) let proofDataSize := add(calldataload(proofDataLocation), 0x20) calldatacopy(destination, proofDataLocation, proofDataSize) let callSize := add(proofDataSize, 0x104) switch staticcall(gas, validatorAddress, memPtr, callSize, 0x00, 0x00) case 0 { mstore(0x00, 400) revert(0x00, 0x20) } returndatacopy(memPtr, 0x00, returndatasize) mstore(0x40, add(memPtr, returndatasize)) proofOutputs := add(memPtr, mload(memPtr)) } if (((_proof >> 8) & 0xff) == uint8(ProofCategory.BALANCED)) { uint256 length = proofOutputs.getLength(); for (uint256 i = 0; i < length; i += 1) { bytes32 proofHash = keccak256(proofOutputs.get(i)); bytes32 validatedProofHash = keccak256(abi.encode(proofHash, _proof, msg.sender)); validatedProofs[validatedProofHash] = true; } } return proofOutputs; } function clearProofByHashes(uint24 _proof, bytes32[] calldata _proofHashes) external { uint256 length = _proofHashes.length; for (uint256 i = 0; i < length; i += 1) { bytes32 proofHash = _proofHashes[i]; require(proofHash != bytes32(0x0), "expected no empty proof hash"); bytes32 validatedProofHash = keccak256(abi.encode(proofHash, _proof, msg.sender)); require(validatedProofs[validatedProofHash] == true, "can only clear previously validated proofs"); validatedProofs[validatedProofHash] = false; } } function setCommonReferenceString(bytes32[6] memory _commonReferenceString) public { require(isOwner(), "only the owner can set the common reference string"); commonReferenceString = _commonReferenceString; emit SetCommonReferenceString(_commonReferenceString); } function invalidateProof(uint24 _proof) public { require(isOwner(), "only the owner can invalidate a proof"); (uint8 epoch, uint8 category, uint8 id) = _proof.getProofComponents(); require(validators[epoch][category][id] != address(0x0), "can only invalidate proofs that exist"); disabledValidators[epoch][category][id] = true; } function validateProofByHash( uint24 _proof, bytes32 _proofHash, address _sender ) public view returns (bool) { bytes32 validatedProofHash; bool isValidatorDisabled; assembly { isValidatorDisabled := shr( shl( 0x03, and(_proof, 0x1f) ), sload(add(shr(5, _proof), disabledValidators_slot)) ) let memPtr := mload(0x40) mstore(0x00, _proofHash) mstore(0x20, _proof) mstore(0x40, _sender) validatedProofHash := keccak256(0x00, 0x60) mstore(0x40, memPtr) } require(isValidatorDisabled == false, "proof id has been invalidated"); return validatedProofs[validatedProofHash]; } function setProof( uint24 _proof, address _validatorAddress ) public { require(isOwner(), "only the owner can set a proof"); require(_validatorAddress != address(0x0), "expected the validator address to exist"); (uint8 epoch, uint8 category, uint8 id) = _proof.getProofComponents(); require(epoch <= latestEpoch, "the proof epoch cannot be bigger than the latest epoch"); require(validators[epoch][category][id] == address(0x0), "existing proofs cannot be modified"); validators[epoch][category][id] = _validatorAddress; emit SetProof(epoch, category, id, _validatorAddress); } function incrementLatestEpoch() public { require(isOwner(), "only the owner can update the latest epoch"); latestEpoch = latestEpoch.add(1); emit IncrementLatestEpoch(latestEpoch); } function getCommonReferenceString() public view returns (bytes32[6] memory) { return commonReferenceString; } function getValidatorAddress(uint24 _proof) public view returns (address validatorAddress) { bool isValidatorDisabled; bool queryInvalid; assembly { validatorAddress := sload(add(_proof, validators_slot)) isValidatorDisabled := shr( shl(0x03, and(_proof, 0x1f)), sload(add(shr(5, _proof), disabledValidators_slot)) ) queryInvalid := or(iszero(validatorAddress), isValidatorDisabled) } if (queryInvalid) { require(validatorAddress != address(0x0), "expected the validator address to exist"); require(isValidatorDisabled == false, "expected the validator address to not be disabled"); } } } contract IZkAsset { event CreateZkAsset( address indexed aceAddress, address indexed linkedTokenAddress, uint256 scalingFactor, bool indexed _canAdjustSupply, bool _canConvert ); event ApprovedAddress(address indexed addressApproved, bytes32 indexed noteHash); event CreateNoteRegistry(uint256 noteRegistryId); event CreateNote(address indexed owner, bytes32 indexed noteHash, bytes metadata); event DestroyNote(address indexed owner, bytes32 indexed noteHash, bytes metadata); event ConvertTokens(address indexed owner, uint256 value); event RedeemTokens(address indexed owner, uint256 value); event UpdateNoteMetaData(address indexed owner, bytes32 indexed noteHash, bytes metadata); function confidentialApprove( bytes32 _noteHash, address _spender, bool _status, bytes calldata _signature ) external; function confidentialTransferFrom(uint24 _proof, bytes calldata _proofOutput) external; function confidentialTransfer(bytes memory _proofData, bytes memory _signatures) public; } contract LibEIP712 { string constant internal EIP712_DOMAIN_NAME = "AZTEC_CRYPTOGRAPHY_ENGINE"; string constant internal EIP712_DOMAIN_VERSION = "1"; bytes32 constant internal EIP712_DOMAIN_SEPARATOR_SCHEMA_HASH = keccak256(abi.encodePacked( "EIP712Domain(", "string name,", "string version,", "address verifyingContract", ")" )); bytes32 public EIP712_DOMAIN_HASH; constructor () public { EIP712_DOMAIN_HASH = keccak256(abi.encode( EIP712_DOMAIN_SEPARATOR_SCHEMA_HASH, keccak256(bytes(EIP712_DOMAIN_NAME)), keccak256(bytes(EIP712_DOMAIN_VERSION)), address(this) )); } function hashEIP712Message(bytes32 _hashStruct) internal view returns (bytes32 _result) { bytes32 eip712DomainHash = EIP712_DOMAIN_HASH; assembly { let memPtr := mload(0x40) mstore(0x00, 0x1901) mstore(0x20, eip712DomainHash) mstore(0x40, _hashStruct) _result := keccak256(0x1e, 0x42) mstore(0x40, memPtr) } } function recoverSignature( bytes32 _message, bytes memory _signature ) internal view returns (address _signer) { bool result; assembly { let byteLength := mload(_signature) mstore(_signature, _message) let v := mload(add(_signature, 0x60)) v := shr(248, v) mstore(add(_signature, 0x60), mload(add(_signature, 0x40))) mstore(add(_signature, 0x40), mload(add(_signature, 0x20))) mstore(add(_signature, 0x20), v) result := and( and( or(eq(byteLength, 0x41), eq(byteLength, 0x60)), or(eq(v, 27), eq(v, 28)) ), staticcall(gas, 0x01, _signature, 0x80, _signature, 0x20) ) switch eq(_message, mload(_signature)) case 0 { _signer := mload(_signature) } mstore(_signature, byteLength) } if (!(result && (_signer != address(0x0)))) { require(_signer != address(0x0), "signer address cannot be 0"); require(result, "signature recovery failed"); } } } library MetaDataUtils { event MetaData(bytes data); function extractAddresses(bytes memory metaData) internal returns ( address addressToApprove ) { emit MetaData(metaData); assembly { addressToApprove := mload(add(metaData, 0x20)) } } }






contract ZkAssetBase is IZkAsset, IAZTEC, LibEIP712 {
    using NoteUtils for bytes;
    using SafeMath for uint256;
    string constant internal EIP712_DOMAIN_NAME = "ZK_ASSET";
    bytes32 constant internal NOTE_SIGNATURE_TYPEHASH = keccak256(abi.encodePacked(
        "NoteSignature(",
            "bytes32 noteHash,",
            "address spender,",
            "bool status",
        ")"
    ));
    bytes32 constant internal JOIN_SPLIT_SIGNATURE_TYPE_HASH = keccak256(abi.encodePacked(
        "JoinSplitSignature(",
            "uint24 proof,",
            "bytes32 noteHash,",
            "uint256 challenge,",
            "address sender",
        ")"
    ));
    ACE public ace;
    IERC20 public linkedToken;
    mapping(bytes32 => mapping(address => bool)) public confidentialApproved;
    mapping(address => bytes32) noteAccess;
    constructor(
        address _aceAddress,
        address _linkedTokenAddress,
        uint256 _scalingFactor,
        bool _canAdjustSupply
    ) public {
        bool canConvert = (_linkedTokenAddress == address(0x0)) ? false : true;
        EIP712_DOMAIN_HASH = keccak256(abi.encodePacked(
            EIP712_DOMAIN_SEPARATOR_SCHEMA_HASH,
            keccak256(bytes(EIP712_DOMAIN_NAME)),
            keccak256(bytes(EIP712_DOMAIN_VERSION)),
            bytes32(uint256(address(this)))
        ));
        ace = ACE(_aceAddress);
        linkedToken = IERC20(_linkedTokenAddress);
        ace.createNoteRegistry(
            _linkedTokenAddress,
            _scalingFactor,
            _canAdjustSupply,
            canConvert
        );
        emit CreateZkAsset(
            _aceAddress,
            _linkedTokenAddress,
            _scalingFactor,
            _canAdjustSupply,
            canConvert
        );
    }
    function confidentialTransfer(bytes memory _proofData, bytes memory _signatures) public {
        bytes memory proofOutputs = ace.validateProof(JOIN_SPLIT_PROOF, msg.sender, _proofData);
        confidentialTransferInternal(proofOutputs, _signatures, _proofData);
    }
    function confidentialApprove(
        bytes32 _noteHash,
        address _spender,
        bool _status,
        bytes memory _signature
    ) public {
        ( uint8 status, , , ) = ace.getNote(address(this), _noteHash);
        require(status == 1, "only unspent notes can be approved");
        bytes32 _hashStruct = keccak256(abi.encode(
                NOTE_SIGNATURE_TYPEHASH,
                _noteHash,
                _spender,
                status
        ));
        validateSignature(_hashStruct, _noteHash, _signature);
        confidentialApproved[_noteHash][_spender] = _status;
    }
    function validateSignature(
        bytes32 _hashStruct,
        bytes32 _noteHash,
        bytes memory _signature
    ) internal view {
        (, , , address noteOwner ) = ace.getNote(address(this), _noteHash);
        address signer;
        if (_signature.length != 0) {
            bytes32 msgHash = hashEIP712Message(_hashStruct);
            signer = recoverSignature(
                msgHash,
                _signature
            );
        } else {
            signer = msg.sender;
        }
        require(signer == noteOwner, "the note owner did not sign this message");
    }
    function extractSignature(bytes memory _signatures, uint _i) internal pure returns (
        bytes memory _signature
    ){
        bytes32 v;
        bytes32 r;
        bytes32 s;
        assembly {
            v := mload(add(add(_signatures, 0x20), mul(_i, 0x60)))
            r := mload(add(add(_signatures, 0x40), mul(_i, 0x60)))
            s := mload(add(add(_signatures, 0x60), mul(_i, 0x60)))
        }
        _signature = abi.encode(v, r, s);
    }
    function confidentialTransferFrom(uint24 _proof, bytes memory _proofOutput) public {
        (bytes memory inputNotes,
        bytes memory outputNotes,
        address publicOwner,
        int256 publicValue) = _proofOutput.extractProofOutput();
        uint256 length = inputNotes.getLength();
        for (uint i = 0; i < length; i += 1) {
            (, bytes32 noteHash, ) = inputNotes.get(i).extractNote();
            require(
                confidentialApproved[noteHash][msg.sender] == true,
                "sender does not have approval to spend input note"
            );
        }
        ace.updateNoteRegistry(_proof, _proofOutput, msg.sender);
        logInputNotes(inputNotes);
        logOutputNotes(outputNotes);
        if (publicValue < 0) {
            emit ConvertTokens(publicOwner, uint256(-publicValue));
        }
        if (publicValue > 0) {
            emit RedeemTokens(publicOwner, uint256(publicValue));
        }
    }
    function confidentialTransferInternal(
        bytes memory proofOutputs,
        bytes memory _signatures,
        bytes memory _proofData
    ) internal {
        bytes32 _challenge;
        assembly {
            _challenge := mload(add(_proofData, 0x40))
        }
        for (uint i = 0; i < proofOutputs.getLength(); i += 1) {
            bytes memory proofOutput = proofOutputs.get(i);
            ace.updateNoteRegistry(JOIN_SPLIT_PROOF, proofOutput, address(this));
            (bytes memory inputNotes,
            bytes memory outputNotes,
            address publicOwner,
            int256 publicValue) = proofOutput.extractProofOutput();
            if (inputNotes.getLength() > uint(0)) {
                for (uint j = 0; j < inputNotes.getLength(); j += 1) {
                    bytes memory _signature = extractSignature(_signatures, j);
                    (, bytes32 noteHash, ) = inputNotes.get(j).extractNote();
                    bytes32 hashStruct = keccak256(abi.encode(
                        JOIN_SPLIT_SIGNATURE_TYPE_HASH,
                        JOIN_SPLIT_PROOF,
                        noteHash,
                        _challenge,
                        msg.sender
                    ));
                    validateSignature(hashStruct, noteHash, _signature);
                }
            }
            logInputNotes(inputNotes);
            logOutputNotes(outputNotes);
            if (publicValue < 0) {
                emit ConvertTokens(publicOwner, uint256(-publicValue));
            }
            if (publicValue > 0) {
                emit RedeemTokens(publicOwner, uint256(publicValue));
            }
        }
    }
    function updateNoteMetaData(bytes32 noteHash, bytes calldata metaData) external {
        ( uint8 status, , , address noteOwner ) = ace.getNote(address(this), noteHash);
        require(status == 1, "only unspent notes can be approved");
        require(
            noteAccess[msg.sender] == noteHash || noteOwner == msg.sender,
            'caller does not have permission to update metaData'
        );
        address addressToApprove = MetaDataUtils.extractAddresses(metaData);
        noteAccess[addressToApprove] = noteHash;
        emit ApprovedAddress(addressToApprove, noteHash);
        emit UpdateNoteMetaData(noteOwner, noteHash, metaData);
    }
    function logInputNotes(bytes memory inputNotes) internal {
        for (uint i = 0; i < inputNotes.getLength(); i += 1) {
            (address noteOwner, bytes32 noteHash, bytes memory metadata) = inputNotes.get(i).extractNote();
            emit DestroyNote(noteOwner, noteHash, metadata);
        }
    }
    function logOutputNotes(bytes memory outputNotes) internal {
        for (uint i = 0; i < outputNotes.getLength(); i += 1) {
            (address noteOwner, bytes32 noteHash, bytes memory metadata) = outputNotes.get(i).extractNote();
            emit CreateNote(noteOwner, noteHash, metadata);
        }
    }
}