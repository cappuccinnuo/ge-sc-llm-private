pragma solidity ^0.4.25;
library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0); uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a); uint256 c = a - b; return c; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a); return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0); return a % b; } } interface ERC20 { function approve(address, uint256) external returns (bool); function balanceOf(address) external view returns (uint); function transfer(address, uint) external returns (bool); function transferFrom(address _from, address _to, uint256 _value) external returns (bool success); } contract Ownable { event TransferredOwnership(address _from, address _to); event LockedOwnership(address _locked); address private _owner; bool private _isTransferable; constructor(address _account_, bool _transferable_) internal { _owner = _account_; _isTransferable = _transferable_; if (!_isTransferable) { emit LockedOwnership(_account_); } emit TransferredOwnership(address(0), _account_); } modifier onlyOwner() { require(_isOwner(msg.sender), "sender is not an owner"); _; } function transferOwnership(address _account, bool _transferable) external onlyOwner { require(_isTransferable, "ownership is not transferable"); require(_account != address(0), "owner cannot be set to zero address"); _isTransferable = _transferable; if (!_transferable) { emit LockedOwnership(_account); } emit TransferredOwnership(_owner, _account); _owner = _account; } function isTransferable() external view returns (bool) { return _isTransferable; } function renounceOwnership() external onlyOwner { require(_isTransferable, "ownership is not transferable"); _owner = address(0); emit TransferredOwnership(_owner, address(0)); } function owner() public view returns (address) { return _owner; } function _isOwner(address _address) internal view returns (bool) { return _address == _owner; } } contract Claimable { event Claimed(address _to, address _asset, uint _amount); function _claim(address _to, address _asset, uint _amount) internal { if (_asset == address(0)) { _to.transfer(_amount); } else { require(ERC20(_asset).transfer(_to, _amount), "ERC20 token transfer was unsuccessful"); } emit Claimed(_to, _asset, _amount); } } interface ILicence { function load(address, uint) external payable; function updateLicenceAmount(uint) external; } contract Licence is Claimable, Ownable { using SafeMath for uint256; event Received(address _from, uint _amount); event UpdatedLicenceDAO(address _newDAO); event UpdatedCryptoFloat(address _newFloat); event UpdatedTokenHolder(address _newHolder); event UpdatedTKNContractAddress(address _newTKN); event UpdatedLicenceAmount(uint _newAmount); event TransferredToTokenHolder(address _from, address _to, address _asset, uint _amount); event TransferredToCryptoFloat(address _from, address _to, address _asset, uint _amount); event LogTokenTransfer(address _asset, address _to, uint _amount); uint constant public MAX_AMOUNT_SCALE = 1000; address private _tknContractAddress = 0xaAAf91D9b90dF800Df4F55c205fd6989c977E73a; address private _cryptoFloat; address private _tokenHolder; address private _licenceDAO; bool private _lockedCryptoFloat; bool private _lockedTokenHolder; bool private _lockedLicenceDAO; bool private _lockedTKNContractAddress; uint private _licenceAmountScaled; modifier onlyDAO() { require(msg.sender == _licenceDAO, "the sender isn't the DAO"); _; } constructor(address _owner_, bool _transferable_, uint _licence_, address _float_, address _holder_, address _tknAddress_) Ownable(_owner_, _transferable_) public { _licenceAmountScaled = _licence_; _cryptoFloat = _float_; _tokenHolder = _holder_; if (_tknAddress_ != address(0)) { _tknContractAddress = _tknAddress_; } } function() external payable { require(msg.data.length == 0, "msg data length should be 0"); emit Received(msg.sender, msg.value); } function licenceAmountScaled() external view returns (uint) { return _licenceAmountScaled; } function cryptoFloat() external view returns (address) { return _cryptoFloat; } function tokenHolder() external view returns (address) { return _tokenHolder; } function licenceDAO() external view returns (address) { return _licenceDAO; } function tknContractAddress() external view returns (address) { return _tknContractAddress; } function lockFloat() external onlyOwner { _lockedCryptoFloat = true; } function lockHolder() external onlyOwner { _lockedTokenHolder = true; } function lockLicenceDAO() external onlyOwner { _lockedLicenceDAO = true; } function lockTKNContractAddress() external onlyOwner { _lockedTKNContractAddress = true; } function updateFloat(address _newFloat) external onlyOwner { require(!floatLocked(), "float is locked"); _cryptoFloat = _newFloat; emit UpdatedCryptoFloat(_newFloat); } function updateHolder(address _newHolder) external onlyOwner { require(!holderLocked(), "holder contract is locked"); _tokenHolder = _newHolder; emit UpdatedTokenHolder(_newHolder); } function updateLicenceDAO(address _newDAO) external onlyOwner { require(!licenceDAOLocked(), "DAO is locked"); _licenceDAO = _newDAO; emit UpdatedLicenceDAO(_newDAO); } function updateTKNContractAddress(address _newTKN) external onlyOwner { require(!tknContractAddressLocked(), "TKN is locked"); _tknContractAddress = _newTKN; emit UpdatedTKNContractAddress(_newTKN); } function updateLicenceAmount(uint _newAmount) external onlyDAO { require(1 <= _newAmount && _newAmount <= MAX_AMOUNT_SCALE, "licence amount out of range"); _licenceAmountScaled = _newAmount; emit UpdatedLicenceAmount(_newAmount); } function load(address _asset, uint _amount) external payable { uint loadAmount = _amount; if (_asset == _tknContractAddress) { require(ERC20(_asset).transferFrom(msg.sender, _cryptoFloat, loadAmount), "TKN transfer from external account was unsuccessful"); } else { loadAmount = _amount.mul(MAX_AMOUNT_SCALE).div(_licenceAmountScaled + MAX_AMOUNT_SCALE); uint licenceAmount = _amount.sub(loadAmount); if (_asset != address(0)) { require(ERC20(_asset).transferFrom(msg.sender, _tokenHolder, licenceAmount), "ERC20 licenceAmount transfer from external account was unsuccessful"); require(ERC20(_asset).transferFrom(msg.sender, _cryptoFloat, loadAmount), "ERC20 token transfer from external account was unsuccessful"); } else { require(msg.value == _amount, "ETH sent is not equal to amount"); _tokenHolder.transfer(licenceAmount); _cryptoFloat.transfer(loadAmount); } emit TransferredToTokenHolder(msg.sender, _tokenHolder, _asset, licenceAmount); } emit TransferredToCryptoFloat(msg.sender, _cryptoFloat, _asset, loadAmount); } function claim(address _to, address _asset, uint _amount) external onlyOwner { _claim(_to, _asset, _amount); } function floatLocked() public view returns (bool) { return _lockedCryptoFloat; } function holderLocked() public view returns (bool) { return _lockedTokenHolder; } function licenceDAOLocked() public view returns (bool) { return _lockedLicenceDAO; } function tknContractAddressLocked() public view returns (bool) { return _lockedTKNContractAddress; } } interface IController { function isController(address) external view returns (bool); } contract Controller is IController, Ownable, Claimable { event AddedController(address _sender, address _controller); event RemovedController(address _sender, address _controller); event AddedAdmin(address _sender, address _admin); event RemovedAdmin(address _sender, address _admin); mapping (address => bool) private _isAdmin; uint private _adminCount; mapping (address => bool) private _isController; uint private _controllerCount; constructor(address _ownerAddress_, bool _transferable_) Ownable(_ownerAddress_, _transferable_) public { } modifier onlyAdmin() { require(isAdmin(msg.sender), "sender is not an admin"); _; } modifier onlyController() { require(isController(msg.sender), "sender is not a controller"); _; } function addAdmin(address _account) external onlyOwner { _addAdmin(_account); } function removeAdmin(address _account) external onlyOwner { _removeAdmin(_account); } function adminCount() external view returns (uint) { return _adminCount; } function addController(address _account) external onlyAdmin { _addController(_account); } function removeController(address _account) external onlyAdmin { _removeController(_account); } function controllerCount() external view returns (uint) { return _controllerCount; } function isAdmin(address _account) public view returns (bool) { return _isAdmin[_account]; } function isController(address _account) public view returns (bool) { return _isController[_account]; } function _addAdmin(address _account) private { require(!_isAdmin[_account], "provided account is already an admin"); require(!_isController[_account], "provided account is already a controller"); require(!_isOwner(_account), "provided account is already the owner"); require(_account != address(0), "provided account is the zero address"); _isAdmin[_account] = true; _adminCount++; emit AddedAdmin(msg.sender, _account); } function _removeAdmin(address _account) private { require(_isAdmin[_account], "provided account is not an admin"); _isAdmin[_account] = false; _adminCount--; emit RemovedAdmin(msg.sender, _account); } function _addController(address _account) private { require(!_isAdmin[_account], "provided account is already an admin"); require(!_isController[_account], "provided account is already a controller"); require(!_isOwner(_account), "provided account is already the owner"); require(_account != address(0), "provided account is the zero address"); _isController[_account] = true; _controllerCount++; emit AddedController(msg.sender, _account); } function _removeController(address _account) private { require(_isController[_account], "provided account is not a controller"); _isController[_account] = false; _controllerCount--; emit RemovedController(msg.sender, _account); } function claim(address _to, address _asset, uint _amount) external onlyOwner { _claim(_to, _asset, _amount); } } interface ENS { event NewOwner(bytes32 indexed node, bytes32 indexed label, address owner); event Transfer(bytes32 indexed node, address owner); event NewResolver(bytes32 indexed node, address resolver); event NewTTL(bytes32 indexed node, uint64 ttl); function setSubnodeOwner(bytes32 node, bytes32 label, address owner) external; function setResolver(bytes32 node, address resolver) external; function setOwner(bytes32 node, address owner) external; function setTTL(bytes32 node, uint64 ttl) external; function owner(bytes32 node) external view returns (address); function resolver(bytes32 node) external view returns (address); function ttl(bytes32 node) external view returns (uint64); } contract PublicResolver { bytes4 constant INTERFACE_META_ID = 0x01ffc9a7; bytes4 constant ADDR_INTERFACE_ID = 0x3b3b57de; bytes4 constant CONTENT_INTERFACE_ID = 0xd8389dc5; bytes4 constant NAME_INTERFACE_ID = 0x691f3431; bytes4 constant ABI_INTERFACE_ID = 0x2203ab56; bytes4 constant PUBKEY_INTERFACE_ID = 0xc8690233; bytes4 constant TEXT_INTERFACE_ID = 0x59d1d43c; bytes4 constant MULTIHASH_INTERFACE_ID = 0xe89401a1; event AddrChanged(bytes32 indexed node, address a); event ContentChanged(bytes32 indexed node, bytes32 hash); event NameChanged(bytes32 indexed node, string name); event ABIChanged(bytes32 indexed node, uint256 indexed contentType); event PubkeyChanged(bytes32 indexed node, bytes32 x, bytes32 y); event TextChanged(bytes32 indexed node, string indexedKey, string key); event MultihashChanged(bytes32 indexed node, bytes hash); struct PublicKey { bytes32 x; bytes32 y; } struct Record { address addr; bytes32 content; string name; PublicKey pubkey; mapping(string=>string) text; mapping(uint256=>bytes) abis; bytes multihash; } ENS ens; mapping (bytes32 => Record) records; modifier only_owner(bytes32 node) { require(ens.owner(node) == msg.sender); _; } constructor(ENS ensAddr) public { ens = ensAddr; } function setAddr(bytes32 node, address addr) public only_owner(node) { records[node].addr = addr; emit AddrChanged(node, addr); } function setContent(bytes32 node, bytes32 hash) public only_owner(node) { records[node].content = hash; emit ContentChanged(node, hash); } function setMultihash(bytes32 node, bytes hash) public only_owner(node) { records[node].multihash = hash; emit MultihashChanged(node, hash); } function setName(bytes32 node, string name) public only_owner(node) { records[node].name = name; emit NameChanged(node, name); } function setABI(bytes32 node, uint256 contentType, bytes data) public only_owner(node) { require(((contentType - 1) & contentType) == 0); records[node].abis[contentType] = data; emit ABIChanged(node, contentType); } function setPubkey(bytes32 node, bytes32 x, bytes32 y) public only_owner(node) { records[node].pubkey = PublicKey(x, y); emit PubkeyChanged(node, x, y); } function setText(bytes32 node, string key, string value) public only_owner(node) { records[node].text[key] = value; emit TextChanged(node, key, key); } function text(bytes32 node, string key) public view returns (string) { return records[node].text[key]; } function pubkey(bytes32 node) public view returns (bytes32 x, bytes32 y) { return (records[node].pubkey.x, records[node].pubkey.y); } function ABI(bytes32 node, uint256 contentTypes) public view returns (uint256 contentType, bytes data) { Record storage record = records[node]; for (contentType = 1; contentType <= contentTypes; contentType <<= 1) { if ((contentType & contentTypes) != 0 && record.abis[contentType].length > 0) { data = record.abis[contentType]; return; } } contentType = 0; } function name(bytes32 node) public view returns (string) { return records[node].name; } function content(bytes32 node) public view returns (bytes32) { return records[node].content; } function multihash(bytes32 node) public view returns (bytes) { return records[node].multihash; } function addr(bytes32 node) public view returns (address) { return records[node].addr; } function supportsInterface(bytes4 interfaceID) public pure returns (bool) { return interfaceID == ADDR_INTERFACE_ID || interfaceID == CONTENT_INTERFACE_ID || interfaceID == NAME_INTERFACE_ID || interfaceID == ABI_INTERFACE_ID || interfaceID == PUBKEY_INTERFACE_ID || interfaceID == TEXT_INTERFACE_ID || interfaceID == MULTIHASH_INTERFACE_ID || interfaceID == INTERFACE_META_ID; } } contract ENSResolvable { ENS private _ens; address private _ensRegistry; constructor(address _ensReg_) internal { _ensRegistry = _ensReg_; _ens = ENS(_ensRegistry); } function ensRegistry() external view returns (address) { return _ensRegistry; } function _ensResolve(bytes32 _nodeHash) internal view returns (address) { return PublicResolver(_ens.resolver(_nodeHash)).addr(_nodeHash); } } contract Controllable is ENSResolvable { bytes32 private _controllerNode; constructor(bytes32 _controllerNameHash_) internal { _controllerNode = _controllerNameHash_; } modifier onlyController() { require(_isController(msg.sender), "sender is not a controller"); _; } function controllerNode() external view returns (bytes32) { return _controllerNode; } function _isController(address _account) internal view returns (bool) { return IController(_ensResolve(_controllerNode)).isController(_account); } } library strings { struct slice { uint _len; uint _ptr; } function memcpy(uint dest, uint src, uint len) private pure { for(; len >= 32; len -= 32) { assembly { mstore(dest, mload(src)) } dest += 32; src += 32; } uint mask = 256 ** (32 - len) - 1; assembly { let srcpart := and(mload(src), not(mask)) let destpart := and(mload(dest), mask) mstore(dest, or(destpart, srcpart)) } } function toSlice(string memory self) internal pure returns (slice memory) { uint ptr; assembly { ptr := add(self, 0x20) } return slice(bytes(self).length, ptr); } function len(bytes32 self) internal pure returns (uint) { uint ret; if (self == 0) return 0; if (self & 0xffffffffffffffffffffffffffffffff == 0) { ret += 16; self = bytes32(uint(self) / 0x100000000000000000000000000000000); } if (self & 0xffffffffffffffff == 0) { ret += 8; self = bytes32(uint(self) / 0x10000000000000000); } if (self & 0xffffffff == 0) { ret += 4; self = bytes32(uint(self) / 0x100000000); } if (self & 0xffff == 0) { ret += 2; self = bytes32(uint(self) / 0x10000); } if (self & 0xff == 0) { ret += 1; } return 32 - ret; } function toSliceB32(bytes32 self) internal pure returns (slice memory ret) { assembly { let ptr := mload(0x40) mstore(0x40, add(ptr, 0x20)) mstore(ptr, self) mstore(add(ret, 0x20), ptr) } ret._len = len(self); } function copy(slice memory self) internal pure returns (slice memory) { return slice(self._len, self._ptr); } function toString(slice memory self) internal pure returns (string memory) { string memory ret = new string(self._len); uint retptr; assembly { retptr := add(ret, 32) } memcpy(retptr, self._ptr, self._len); return ret; } function len(slice memory self) internal pure returns (uint l) { uint ptr = self._ptr - 31; uint end = ptr + self._len; for (l = 0; ptr < end; l++) { uint8 b; assembly { b := and(mload(ptr), 0xFF) } if (b < 0x80) { ptr += 1; } else if(b < 0xE0) { ptr += 2; } else if(b < 0xF0) { ptr += 3; } else if(b < 0xF8) { ptr += 4; } else if(b < 0xFC) { ptr += 5; } else { ptr += 6; } } } function empty(slice memory self) internal pure returns (bool) { return self._len == 0; } function compare(slice memory self, slice memory other) internal pure returns (int) { uint shortest = self._len; if (other._len < self._len) shortest = other._len; uint selfptr = self._ptr; uint otherptr = other._ptr; for (uint idx = 0; idx < shortest; idx += 32) { uint a; uint b; assembly { a := mload(selfptr) b := mload(otherptr) } if (a != b) { uint256 mask = uint256(-1); if(shortest < 32) { mask = ~(2 ** (8 * (32 - shortest + idx)) - 1); } uint256 diff = (a & mask) - (b & mask); if (diff != 0) return int(diff); } selfptr += 32; otherptr += 32; } return int(self._len) - int(other._len); } function equals(slice memory self, slice memory other) internal pure returns (bool) { return compare(self, other) == 0; } function nextRune(slice memory self, slice memory rune) internal pure returns (slice memory) { rune._ptr = self._ptr; if (self._len == 0) { rune._len = 0; return rune; } uint l; uint b; assembly { b := and(mload(sub(mload(add(self, 32)), 31)), 0xFF) } if (b < 0x80) { l = 1; } else if(b < 0xE0) { l = 2; } else if(b < 0xF0) { l = 3; } else { l = 4; } if (l > self._len) { rune._len = self._len; self._ptr += self._len; self._len = 0; return rune; } self._ptr += l; self._len -= l; rune._len = l; return rune; } function nextRune(slice memory self) internal pure returns (slice memory ret) { nextRune(self, ret); } function ord(slice memory self) internal pure returns (uint ret) { if (self._len == 0) { return 0; } uint word; uint length; uint divisor = 2 ** 248; assembly { word:= mload(mload(add(self, 32))) } uint b = word / divisor; if (b < 0x80) { ret = b; length = 1; } else if(b < 0xE0) { ret = b & 0x1F; length = 2; } else if(b < 0xF0) { ret = b & 0x0F; length = 3; } else { ret = b & 0x07; length = 4; } if (length > self._len) { return 0; } for (uint i = 1; i < length; i++) { divisor = divisor / 256; b = (word / divisor) & 0xFF; if (b & 0xC0 != 0x80) { return 0; } ret = (ret * 64) | (b & 0x3F); } return ret; } function keccak(slice memory self) internal pure returns (bytes32 ret) { assembly { ret := keccak256(mload(add(self, 32)), mload(self)) } } function startsWith(slice memory self, slice memory needle) internal pure returns (bool) { if (self._len < needle._len) { return false; } if (self._ptr == needle._ptr) { return true; } bool equal; assembly { let length := mload(needle) let selfptr := mload(add(self, 0x20)) let needleptr := mload(add(needle, 0x20)) equal := eq(keccak256(selfptr, length), keccak256(needleptr, length)) } return equal; } function beyond(slice memory self, slice memory needle) internal pure returns (slice memory) { if (self._len < needle._len) { return self; } bool equal = true; if (self._ptr != needle._ptr) { assembly { let length := mload(needle) let selfptr := mload(add(self, 0x20)) let needleptr := mload(add(needle, 0x20)) equal := eq(keccak256(selfptr, length), keccak256(needleptr, length)) } } if (equal) { self._len -= needle._len; self._ptr += needle._len; } return self; } function endsWith(slice memory self, slice memory needle) internal pure returns (bool) { if (self._len < needle._len) { return false; } uint selfptr = self._ptr + self._len - needle._len; if (selfptr == needle._ptr) { return true; } bool equal; assembly { let length := mload(needle) let needleptr := mload(add(needle, 0x20)) equal := eq(keccak256(selfptr, length), keccak256(needleptr, length)) } return equal; } function until(slice memory self, slice memory needle) internal pure returns (slice memory) { if (self._len < needle._len) { return self; } uint selfptr = self._ptr + self._len - needle._len; bool equal = true; if (selfptr != needle._ptr) { assembly { let length := mload(needle) let needleptr := mload(add(needle, 0x20)) equal := eq(keccak256(selfptr, length), keccak256(needleptr, length)) } } if (equal) { self._len -= needle._len; } return self; } function findPtr(uint selflen, uint selfptr, uint needlelen, uint needleptr) private pure returns (uint) { uint ptr = selfptr; uint idx; if (needlelen <= selflen) { if (needlelen <= 32) { bytes32 mask = bytes32(~(2 ** (8 * (32 - needlelen)) - 1)); bytes32 needledata; assembly { needledata := and(mload(needleptr), mask) } uint end = selfptr + selflen - needlelen; bytes32 ptrdata; assembly { ptrdata := and(mload(ptr), mask) } while (ptrdata != needledata) { if (ptr >= end) return selfptr + selflen; ptr++; assembly { ptrdata := and(mload(ptr), mask) } } return ptr; } else { bytes32 hash; assembly { hash := keccak256(needleptr, needlelen) } for (idx = 0; idx <= selflen - needlelen; idx++) { bytes32 testHash; assembly { testHash := keccak256(ptr, needlelen) } if (hash == testHash) return ptr; ptr += 1; } } } return selfptr + selflen; } function rfindPtr(uint selflen, uint selfptr, uint needlelen, uint needleptr) private pure returns (uint) { uint ptr; if (needlelen <= selflen) { if (needlelen <= 32) { bytes32 mask = bytes32(~(2 ** (8 * (32 - needlelen)) - 1)); bytes32 needledata; assembly { needledata := and(mload(needleptr), mask) } ptr = selfptr + selflen - needlelen; bytes32 ptrdata; assembly { ptrdata := and(mload(ptr), mask) } while (ptrdata != needledata) { if (ptr <= selfptr) return selfptr; ptr--; assembly { ptrdata := and(mload(ptr), mask) } } return ptr + needlelen; } else { bytes32 hash; assembly { hash := keccak256(needleptr, needlelen) } ptr = selfptr + (selflen - needlelen); while (ptr >= selfptr) { bytes32 testHash; assembly { testHash := keccak256(ptr, needlelen) } if (hash == testHash) return ptr + needlelen; ptr -= 1; } } } return selfptr; } function find(slice memory self, slice memory needle) internal pure returns (slice memory) { uint ptr = findPtr(self._len, self._ptr, needle._len, needle._ptr); self._len -= ptr - self._ptr; self._ptr = ptr; return self; } function rfind(slice memory self, slice memory needle) internal pure returns (slice memory) { uint ptr = rfindPtr(self._len, self._ptr, needle._len, needle._ptr); self._len = ptr - self._ptr; return self; } function split(slice memory self, slice memory needle, slice memory token) internal pure returns (slice memory) { uint ptr = findPtr(self._len, self._ptr, needle._len, needle._ptr); token._ptr = self._ptr; token._len = ptr - self._ptr; if (ptr == self._ptr + self._len) { self._len = 0; } else { self._len -= token._len + needle._len; self._ptr = ptr + needle._len; } return token; } function split(slice memory self, slice memory needle) internal pure returns (slice memory token) { split(self, needle, token); } function rsplit(slice memory self, slice memory needle, slice memory token) internal pure returns (slice memory) { uint ptr = rfindPtr(self._len, self._ptr, needle._len, needle._ptr); token._ptr = ptr; token._len = self._len - (ptr - self._ptr); if (ptr == self._ptr) { self._len = 0; } else { self._len -= token._len + needle._len; } return token; } function rsplit(slice memory self, slice memory needle) internal pure returns (slice memory token) { rsplit(self, needle, token); } function count(slice memory self, slice memory needle) internal pure returns (uint cnt) { uint ptr = findPtr(self._len, self._ptr, needle._len, needle._ptr) + needle._len; while (ptr <= self._ptr + self._len) { cnt++; ptr = findPtr(self._len - (ptr - self._ptr), ptr, needle._len, needle._ptr) + needle._len; } } function contains(slice memory self, slice memory needle) internal pure returns (bool) { return rfindPtr(self._len, self._ptr, needle._len, needle._ptr) != self._ptr; } function concat(slice memory self, slice memory other) internal pure returns (string memory) { string memory ret = new string(self._len + other._len); uint retptr; assembly { retptr := add(ret, 32) } memcpy(retptr, self._ptr, self._len); memcpy(retptr + self._len, other._ptr, other._len); return ret; } function join(slice memory self, slice[] memory parts) internal pure returns (string memory) { if (parts.length == 0) return ""; uint length = self._len * (parts.length - 1); for(uint i = 0; i < parts.length; i++) length += parts[i]._len; string memory ret = new string(length); uint retptr; assembly { retptr := add(ret, 32) } for(i = 0; i < parts.length; i++) { memcpy(retptr, parts[i]._ptr, parts[i]._len); retptr += parts[i]._len; if (i < parts.length - 1) { memcpy(retptr, self._ptr, self._len); retptr += self._len; } } return ret; } } interface ITokenWhitelist { function getTokenInfo(address) external view returns (string, uint256, uint256, bool, bool, bool, uint256); function getStablecoinInfo() external view returns (string, uint256, uint256, bool, bool, bool, uint256); function tokenAddressArray() external view returns (address[]); function updateTokenRate(address, uint, uint) external; function stablecoin() external view returns (address); } contract TokenWhitelist is ENSResolvable, Controllable, Ownable, Claimable { using strings for *; using SafeMath for uint256; event UpdatedTokenRate(address _sender, address _token, uint _rate); event AddedToken(address _sender, address _token, string _symbol, uint _magnitude, bool _loadable, bool _burnable); event RemovedToken(address _sender, address _token); struct Token { string symbol; uint magnitude; uint rate; bool available; bool loadable; bool burnable; uint lastUpdate; } mapping(address => Token) private _tokenInfoMap; address[] private _tokenAddressArray; modifier onlyControllerOrOracle() { address oracleAddress = _ensResolve(_oracleNode); require (_isController(msg.sender) || msg.sender == oracleAddress, "either oracle or controller"); _; } address private _stablecoin; bytes32 private _oracleNode; constructor(address _ens_, bytes32 _oracleNameHash_, bytes32 _controllerNameHash_, address _owner_, bool _transferable_, address _stabelcoinAddress_) ENSResolvable(_ens_) Controllable(_controllerNameHash_) Ownable(_owner_, _transferable_) public { _oracleNode = _oracleNameHash_; _stablecoin = _stabelcoinAddress_; } function addTokens(address[] _tokens, bytes32[] _symbols, uint[] _magnitude, bool[] _loadable, bool[] _burnable, uint _lastUpdate) external onlyController { require(_tokens.length == _symbols.length && _tokens.length == _magnitude.length && _tokens.length == _loadable.length && _tokens.length == _loadable.length, "parameter lengths do not match"); for (uint i = 0; i < _tokens.length; i++) { require(!_tokenInfoMap[_tokens[i]].available, "token already available"); string memory symbol = _symbols[i].toSliceB32().toString(); _tokenInfoMap[_tokens[i]] = Token({ symbol : symbol, magnitude : _magnitude[i], rate : 0, available : true, loadable : _loadable[i], burnable: _burnable[i], lastUpdate : _lastUpdate }); _tokenAddressArray.push(_tokens[i]); emit AddedToken(msg.sender, _tokens[i], symbol, _magnitude[i], _loadable[i], _burnable[i]); } } function removeTokens(address[] _tokens) external onlyController { for (uint i = 0; i < _tokens.length; i++) { require(_tokenInfoMap[_tokens[i]].available, "token is not available"); address token = _tokens[i]; delete _tokenInfoMap[token]; for (uint j = 0; j < _tokenAddressArray.length.sub(1); j++) { if (_tokenAddressArray[j] == token) { _tokenAddressArray[j] = _tokenAddressArray[_tokenAddressArray.length.sub(1)]; break; } } _tokenAddressArray.length--; emit RemovedToken(msg.sender, token); } } function updateTokenRate(address _token, uint _rate, uint _updateDate) external onlyControllerOrOracle { require(_tokenInfoMap[_token].available, "token is not available"); _tokenInfoMap[_token].rate = _rate; _tokenInfoMap[_token].lastUpdate = _updateDate; emit UpdatedTokenRate(msg.sender, _token, _rate); } function claim(address _to, address _asset, uint _amount) external onlyOwner { _claim(_to, _asset, _amount); } function getTokenInfo(address _a) external view returns (string, uint256, uint256, bool, bool, bool, uint256) { Token storage tokenInfo = _tokenInfoMap[_a]; return (tokenInfo.symbol, tokenInfo.magnitude, tokenInfo.rate, tokenInfo.available, tokenInfo.loadable, tokenInfo.burnable, tokenInfo.lastUpdate); } function getStablecoinInfo() external view returns (string, uint256, uint256, bool, bool, bool, uint256) { Token storage stablecoinInfo = _tokenInfoMap[_stablecoin]; return (stablecoinInfo.symbol, stablecoinInfo.magnitude, stablecoinInfo.rate, stablecoinInfo.available, stablecoinInfo.loadable, stablecoinInfo.burnable, stablecoinInfo.lastUpdate); } function tokenAddressArray() external view returns (address[]) { return _tokenAddressArray; } function stablecoin() external view returns (address) { return _stablecoin; } function oracleNode() external view returns (bytes32) { return _oracleNode; } } contract TokenWhitelistable is ENSResolvable { bytes32 private _tokenWhitelistNode; constructor(bytes32 _tokenWhitelistNameHash_) internal { _tokenWhitelistNode = _tokenWhitelistNameHash_; } function tokenWhitelistNode() external view returns (bytes32) { return _tokenWhitelistNode; } function _getTokenInfo(address _a) internal view returns (string, uint256, uint256, bool, bool, bool, uint256) { return ITokenWhitelist(_ensResolve(_tokenWhitelistNode)).getTokenInfo(_a); } function _getStablecoinInfo() internal view returns (string, uint256, uint256, bool, bool, bool, uint256) { return ITokenWhitelist(_ensResolve(_tokenWhitelistNode)).getStablecoinInfo(); } function _tokenAddressArray() internal view returns (address[]) { return ITokenWhitelist(_ensResolve(_tokenWhitelistNode)).tokenAddressArray(); } function _updateTokenRate(address _token, uint _rate, uint _updateDate) internal { ITokenWhitelist(_ensResolve(_tokenWhitelistNode)).updateTokenRate(_token, _rate, _updateDate); } function _isTokenAvailable(address _a) internal view returns (bool) { ( , , , bool available, , , ) = _getTokenInfo(_a); return available; } function _isTokenBurnable(address _a) internal view returns (bool) { ( , , , , , bool burnable, ) = _getTokenInfo(_a); return burnable; } function _isTokenLoadable(address _a) internal view returns (bool) { ( , , , , bool loadable, , ) = _getTokenInfo(_a); return loadable; } function _stablecoin() internal view returns (address) { return ITokenWhitelist(_ensResolve(_tokenWhitelistNode)).stablecoin(); } } interface ERC165 { function supportsInterface(bytes4) external view returns (bool); }







contract ControllableOwnable is Controllable, Ownable {
    modifier onlyOwnerOrController() {
        require (_isOwner(msg.sender) || _isController(msg.sender), "either owner or controller");
        _;
    }
}
contract AddressWhitelist is ControllableOwnable {
    using SafeMath for uint256;
    event AddedToWhitelist(address _sender, address[] _addresses);
    event SubmittedWhitelistAddition(address[] _addresses, bytes32 _hash);
    event CancelledWhitelistAddition(address _sender, bytes32 _hash);
    event RemovedFromWhitelist(address _sender, address[] _addresses);
    event SubmittedWhitelistRemoval(address[] _addresses, bytes32 _hash);
    event CancelledWhitelistRemoval(address _sender, bytes32 _hash);
    mapping(address => bool) public whitelistMap;
    address[] public whitelistArray;
    address[] private _pendingWhitelistAddition;
    address[] private _pendingWhitelistRemoval;
    bool public submittedWhitelistAddition;
    bool public submittedWhitelistRemoval;
    bool public isSetWhitelist;
    modifier hasNoOwnerOrZeroAddress(address[] _addresses) {
        for (uint i = 0; i < _addresses.length; i++) {
            require(!_isOwner(_addresses[i]), "provided whitelist contains the owner address");
            require(_addresses[i] != address(0), "provided whitelist contains the zero address");
        }
        _;
    }
    modifier noActiveSubmission() {
        require(!submittedWhitelistAddition && !submittedWhitelistRemoval, "whitelist operation has already been submitted");
        _;
    }
    function pendingWhitelistAddition() external view returns (address[]) {
        return _pendingWhitelistAddition;
    }
    function pendingWhitelistRemoval() external view returns (address[]) {
        return _pendingWhitelistRemoval;
    }
    function setWhitelist(address[] _addresses) external onlyOwner hasNoOwnerOrZeroAddress(_addresses) {
        require(!isSetWhitelist, "whitelist has already been initialized");
        for (uint i = 0; i < _addresses.length; i++) {
            whitelistMap[_addresses[i]] = true;
            whitelistArray.push(_addresses[i]);
        }
        isSetWhitelist = true;
        emit AddedToWhitelist(msg.sender, _addresses);
    }
    function submitWhitelistAddition(address[] _addresses) external onlyOwner noActiveSubmission hasNoOwnerOrZeroAddress(_addresses) {
        require(isSetWhitelist, "whitelist has not been initialized");
        require(_addresses.length > 0, "pending whitelist addition is empty");
        _pendingWhitelistAddition = _addresses;
        submittedWhitelistAddition = true;
        emit SubmittedWhitelistAddition(_addresses, calculateHash(_addresses));
    }
    function confirmWhitelistAddition(bytes32 _hash) external onlyController {
        require(submittedWhitelistAddition, "whitelist addition has not been submitted");
        require(_hash == calculateHash(_pendingWhitelistAddition), "hash of the pending whitelist addition do not match");
        for (uint i = 0; i < _pendingWhitelistAddition.length; i++) {
            if (!whitelistMap[_pendingWhitelistAddition[i]]) {
                whitelistMap[_pendingWhitelistAddition[i]] = true;
                whitelistArray.push(_pendingWhitelistAddition[i]);
            }
        }
        emit AddedToWhitelist(msg.sender, _pendingWhitelistAddition);
        delete _pendingWhitelistAddition;
        submittedWhitelistAddition = false;
    }
    function cancelWhitelistAddition(bytes32 _hash) external onlyOwnerOrController {
        require(submittedWhitelistAddition, "whitelist addition has not been submitted");
        require(_hash == calculateHash(_pendingWhitelistAddition), "hash of the pending whitelist addition does not match");
        delete _pendingWhitelistAddition;
        submittedWhitelistAddition = false;
        emit CancelledWhitelistAddition(msg.sender, _hash);
    }
    function submitWhitelistRemoval(address[] _addresses) external onlyOwner noActiveSubmission {
        require(isSetWhitelist, "whitelist has not been initialized");
        require(_addresses.length > 0, "pending whitelist removal is empty");
        _pendingWhitelistRemoval = _addresses;
        submittedWhitelistRemoval = true;
        emit SubmittedWhitelistRemoval(_addresses, calculateHash(_addresses));
    }
    function confirmWhitelistRemoval(bytes32 _hash) external onlyController {
        require(submittedWhitelistRemoval, "whitelist removal has not been submitted");
        require(_hash == calculateHash(_pendingWhitelistRemoval), "hash of the pending whitelist removal does not match the confirmed hash");
        for (uint i = 0; i < _pendingWhitelistRemoval.length; i++) {
            if (whitelistMap[_pendingWhitelistRemoval[i]]) {
                whitelistMap[_pendingWhitelistRemoval[i]] = false;
                for (uint j = 0; j < whitelistArray.length.sub(1); j++) {
                    if (whitelistArray[j] == _pendingWhitelistRemoval[i]) {
                        whitelistArray[j] = whitelistArray[whitelistArray.length - 1];
                        break;
                    }
                }
                whitelistArray.length--;
            }
        }
        emit RemovedFromWhitelist(msg.sender, _pendingWhitelistRemoval);
        delete _pendingWhitelistRemoval;
        submittedWhitelistRemoval = false;
    }
    function cancelWhitelistRemoval(bytes32 _hash) external onlyOwnerOrController {
        require(submittedWhitelistRemoval, "whitelist removal has not been submitted");
        require(_hash == calculateHash(_pendingWhitelistRemoval), "hash of the pending whitelist removal do not match");
        delete _pendingWhitelistRemoval;
        submittedWhitelistRemoval = false;
        emit CancelledWhitelistRemoval(msg.sender, _hash);
    }
    function calculateHash(address[] _addresses) public pure returns (bytes32) {
        return keccak256(abi.encodePacked(_addresses));
    }
}
contract DailyLimitTrait {
    using SafeMath for uint256;
    struct DailyLimit {
        uint value;
        uint available;
        uint limitDay;
        uint pending;
        bool set;
    }
    function _getAvailableLimit(DailyLimit storage dl) internal view returns (uint) {
        if (now > dl.limitDay + 24 hours) {
            return dl.value;
        } else {
            return dl.available;
        }
    }
    function _enforceLimit(DailyLimit storage dl, uint _amount) internal {
        _updateAvailableLimit(dl);
        require(dl.available >= _amount, "available has to be greater or equal to use amount");
        dl.available = dl.available.sub(_amount);
    }
    function _setLimit(DailyLimit storage dl, uint _amount) internal {
        require(!dl.set, "daily limit has already been set");
        _modifyLimit(dl, _amount);
        dl.set = true;
    }
    function _submitLimitUpdate(DailyLimit storage dl, uint _amount) internal {
        require(dl.set, "limit has not been set");
        dl.pending = _amount;
    }
    function _confirmLimitUpdate(DailyLimit storage dl, uint _amount) internal {
        require(dl.pending == _amount, "confirmed and submitted limits dont match");
        _modifyLimit(dl, dl.pending);
    }
    function _updateAvailableLimit(DailyLimit storage dl) private {
        if (now > dl.limitDay.add(24 hours)) {
            uint extraDays = now.sub(dl.limitDay).div(24 hours);
            dl.limitDay = dl.limitDay.add(extraDays.mul(24 hours));
            dl.available = dl.value;
        }
    }
    function _modifyLimit(DailyLimit storage dl, uint _amount) private {
        _updateAvailableLimit(dl);
        dl.value = _amount;
        if (dl.available > dl.value) {
            dl.available = dl.value;
        }
    }
}
contract SpendLimit is ControllableOwnable, DailyLimitTrait {
    event SetSpendLimit(address _sender, uint _amount);
    event SubmittedSpendLimitUpdate(uint _amount);
    DailyLimit internal _spendLimit;
    constructor(uint _limit_) internal {
        _spendLimit = DailyLimit(_limit_, _limit_, now, 0, false);
    }
    function setSpendLimit(uint _amount) external onlyOwner {
        _setLimit(_spendLimit, _amount);
        emit SetSpendLimit(msg.sender, _amount);
    }
    function submitSpendLimitUpdate(uint _amount) external onlyOwner {
        _submitLimitUpdate(_spendLimit, _amount);
        emit SubmittedSpendLimitUpdate(_amount);
    }
    function confirmSpendLimitUpdate(uint _amount) external onlyController {
        _confirmLimitUpdate(_spendLimit, _amount);
        emit SetSpendLimit(msg.sender, _amount);
    }
    function spendLimitAvailable() external view returns (uint) {
        return _getAvailableLimit(_spendLimit);
    }
    function spendLimitValue() external view returns (uint) {
        return _spendLimit.value;
    }
    function spendLimitSet() external view returns (bool) {
        return _spendLimit.set;
    }
    function spendLimitPending() external view returns (uint) {
        return _spendLimit.pending;
    }
}
contract GasTopUpLimit is ControllableOwnable, DailyLimitTrait {
    event SetGasTopUpLimit(address _sender, uint _amount);
    event SubmittedGasTopUpLimitUpdate(uint _amount);
    uint constant private _MINIMUM_GAS_TOPUP_LIMIT = 1 finney;
    uint constant private _MAXIMUM_GAS_TOPUP_LIMIT = 500 finney;
    DailyLimit internal _gasTopUpLimit;
    constructor() internal {
        _gasTopUpLimit = DailyLimit(_MAXIMUM_GAS_TOPUP_LIMIT, _MAXIMUM_GAS_TOPUP_LIMIT, now, 0, false);
    }
    function setGasTopUpLimit(uint _amount) external onlyOwner {
        require(_MINIMUM_GAS_TOPUP_LIMIT <= _amount && _amount <= _MAXIMUM_GAS_TOPUP_LIMIT, "gas top up amount is outside the min/max range");
        _setLimit(_gasTopUpLimit, _amount);
        emit SetGasTopUpLimit(msg.sender, _amount);
    }
    function submitGasTopUpLimitUpdate(uint _amount) external onlyOwner {
        require(_MINIMUM_GAS_TOPUP_LIMIT <= _amount && _amount <= _MAXIMUM_GAS_TOPUP_LIMIT, "gas top up amount is outside the min/max range");
        _submitLimitUpdate(_gasTopUpLimit, _amount);
        emit SubmittedGasTopUpLimitUpdate(_amount);
    }
    function confirmGasTopUpLimitUpdate(uint _amount) external onlyController {
        _confirmLimitUpdate(_gasTopUpLimit, _amount);
        emit SetGasTopUpLimit(msg.sender, _amount);
    }
    function gasTopUpLimitAvailable() external view returns (uint) {
        return _getAvailableLimit(_gasTopUpLimit);
    }
    function gasTopUpLimitValue() external view returns (uint) {
        return _gasTopUpLimit.value;
    }
    function gasTopUpLimitSet() external view returns (bool) {
        return _gasTopUpLimit.set;
    }
    function gasTopUpLimitPending() external view returns (uint) {
        return _gasTopUpLimit.pending;
    }
}
contract LoadLimit is ControllableOwnable, DailyLimitTrait {
    event SetLoadLimit(address _sender, uint _amount);
    event SubmittedLoadLimitUpdate(uint _amount);
    uint constant private _MINIMUM_LOAD_LIMIT = 1 finney;
    uint private _maximumLoadLimit;
    DailyLimit internal _loadLimit;
    function setLoadLimit(uint _amount) external onlyOwner {
        require(_MINIMUM_LOAD_LIMIT <= _amount && _amount <= _maximumLoadLimit, "card load amount is outside the min/max range");
        _setLimit(_loadLimit, _amount);
        emit SetLoadLimit(msg.sender, _amount);
    }
    function submitLoadLimitUpdate(uint _amount) external onlyOwner {
        require(_MINIMUM_LOAD_LIMIT <= _amount && _amount <= _maximumLoadLimit, "card load amount is outside the min/max range");
        _submitLimitUpdate(_loadLimit, _amount);
        emit SubmittedLoadLimitUpdate(_amount);
    }
    function confirmLoadLimitUpdate(uint _amount) external onlyController {
        _confirmLimitUpdate(_loadLimit, _amount);
        emit SetLoadLimit(msg.sender, _amount);
    }
    function loadLimitAvailable() external view returns (uint) {
        return _getAvailableLimit(_loadLimit);
    }
    function loadLimitValue() external view returns (uint) {
        return _loadLimit.value;
    }
    function loadLimitSet() external view returns (bool) {
        return _loadLimit.set;
    }
    function loadLimitPending() external view returns (uint) {
        return _loadLimit.pending;
    }
    function _initializeLoadLimit(uint _maxLimit) internal {
        _maximumLoadLimit = _maxLimit;
        _loadLimit = DailyLimit(_maximumLoadLimit, _maximumLoadLimit, now, 0, false);
    }
}
contract Vault is AddressWhitelist, SpendLimit, ERC165, TokenWhitelistable {
    using SafeMath for uint256;
    event Received(address _from, uint _amount);
    event Transferred(address _to, address _asset, uint _amount);
    bytes4 private constant _ERC165_INTERFACE_ID = 0x01ffc9a7;  
    constructor(address _owner_, bool _transferable_, bytes32 _tokenWhitelistNameHash_, bytes32 _controllerNameHash_, uint _spendLimit_) SpendLimit(_spendLimit_) Ownable(_owner_, _transferable_) Controllable(_controllerNameHash_) TokenWhitelistable(_tokenWhitelistNameHash_) public {}
    modifier isNotZero(uint _value) {
        require(_value != 0, "provided value cannot be zero");
        _;
    }
    function() external payable {
        require(msg.data.length == 0, "msg data needs to be empty");
        emit Received(msg.sender, msg.value);
    }
    function balance(address _asset) external view returns (uint) {
        if (_asset != address(0)) {
            return ERC20(_asset).balanceOf(this);
        } else {
            return address(this).balance;
        }
    }
    function transfer(address _to, address _asset, uint _amount) external onlyOwner isNotZero(_amount) {
        require(_to != address(0), "_to address cannot be set to 0x0");
        if (!whitelistMap[_to]) {
            uint etherValue = _amount;
            if (_asset != address(0)) {
                etherValue = convertToEther(_asset, _amount);
            }
            _enforceLimit(_spendLimit, etherValue);
        }
        if (_asset != address(0)) {
            require(ERC20(_asset).transfer(_to, _amount), "ERC20 token transfer was unsuccessful");
        } else {
            _to.transfer(_amount);
        }
        emit Transferred(_to, _asset, _amount);
    }
    function supportsInterface(bytes4 interfaceID) external view returns (bool) {
        return interfaceID == _ERC165_INTERFACE_ID;
    }
    function convertToEther(address _token, uint _amount) public view returns (uint) {
        (,uint256 magnitude, uint256 rate, bool available, , , ) = _getTokenInfo(_token);
        if (available) {
            require(rate != 0, "token rate is 0");
            return _amount.mul(rate).div(magnitude);
        }
        return 0;
    }
}
contract Wallet is ENSResolvable, Vault, GasTopUpLimit, LoadLimit {
    event ToppedUpGas(address _sender, address _owner, uint _amount);
    event LoadedTokenCard(address _asset, uint _amount);
    event ExecutedTransaction(address _destination, uint _value, bytes _data);
    uint constant private _DEFAULT_MAX_STABLECOIN_LOAD_LIMIT = 10000;  
    bytes32 private _licenceNode;
    uint32 private constant _TRANSFER= 0xa9059cbb;
    uint32 private constant _APPROVE = 0x095ea7b3;
    constructor(address _owner_, bool _transferable_, address _ens_, bytes32 _tokenWhitelistNameHash_, bytes32 _controllerNameHash_, bytes32 _licenceNameHash_, uint _spendLimit_) ENSResolvable(_ens_) Vault(_owner_, _transferable_, _tokenWhitelistNameHash_, _controllerNameHash_, _spendLimit_) public {
        ( ,uint256 stablecoinMagnitude, , , , , ) = _getStablecoinInfo();
        require(stablecoinMagnitude > 0, "stablecoin not set");
        _initializeLoadLimit(_DEFAULT_MAX_STABLECOIN_LOAD_LIMIT * stablecoinMagnitude);
        _licenceNode = _licenceNameHash_;
    }
    function topUpGas(uint _amount) external isNotZero(_amount) onlyOwnerOrController {
        _enforceLimit(_gasTopUpLimit, _amount);
        owner().transfer(_amount);
        emit ToppedUpGas(msg.sender, owner(), _amount);
    }
    function loadTokenCard(address _asset, uint _amount) external payable onlyOwner {
        require(_isTokenLoadable(_asset), "token not loadable");
        uint stablecoinValue = convertToStablecoin(_asset, _amount);
        _enforceLimit(_loadLimit, stablecoinValue);
        address licenceAddress = _ensResolve(_licenceNode);
        if (_asset != address(0)) {
            require(ERC20(_asset).approve(licenceAddress, _amount), "ERC20 token approval was unsuccessful");
            ILicence(licenceAddress).load(_asset, _amount);
        } else {
            ILicence(licenceAddress).load.value(_amount)(_asset, _amount);
        }
        emit LoadedTokenCard(_asset, _amount);
    }
    function executeTransaction(address _destination, uint _value, bytes _data) external onlyOwner {
        if (_data.length >= 4) {
            uint32 signature = _bytesToUint32(_data, 0);
            if (signature == _TRANSFER || signature == _APPROVE) {
                require(_data.length >= 4 + 32 + 32, "invalid transfer / approve transaction data");
                uint amount = _sliceUint(_data, 4 + 32);
                address toOrSpender = _bytesToAddress(_data, 4 + 12);
                if (!whitelistMap[toOrSpender]) {
                    uint etherValue = convertToEther(_destination, amount);
                    _enforceLimit(_spendLimit, etherValue);
                }
            }
        }
        if (!whitelistMap[_destination]) {
            _enforceLimit(_spendLimit, _value);
        }
        require(_externalCall(_destination, _value, _data.length, _data), "executing transaction failed");
        emit ExecutedTransaction(_destination, _value, _data);
    }
    function licenceNode() external view returns (bytes32) {
        return _licenceNode;
    }
    function convertToStablecoin(address _token, uint _amount) public view returns (uint) {
        if (_token == _stablecoin()) {
            return _amount;
        }
        if (_token != address(0)) {
            (,uint256 magnitude, uint256 rate, bool available, , , ) = _getTokenInfo(_token);
            require(available, "token is not available");
            require(rate != 0, "token rate is 0");
            _amount = _amount.mul(rate).div(magnitude);
        }
        ( ,uint256 stablecoinMagnitude, uint256 stablecoinRate, bool stablecoinAvailable, , , ) = _getStablecoinInfo();
        require(stablecoinAvailable, "token is not available");
        require(stablecoinRate != 0, "stablecoin rate is 0");
        return _amount.mul(stablecoinMagnitude).div(stablecoinRate);
    }
    function _externalCall(address _destination, uint _value, uint _dataLength, bytes _data) private returns (bool) {
        bool result;
        assembly {
            let x := mload(0x40)    
            let d := add(_data, 32)  
            result := call(
                sub(gas, 34710),    
                _destination,
                _value,
                d,
                _dataLength,         
                x,
                0                   
            )
        }
        return result;
    }
    function _bytesToAddress(bytes _bts, uint _from) private pure returns (address) {
        require(_bts.length >= _from + 20, "slicing out of range");
        uint160 m = 0;
        uint160 b = 0;
        for (uint8 i = 0; i < 20; i++) {
            m *= 256;
            b = uint160 (_bts[_from + i]);
            m += (b);
        }
        return address(m);
    }
    function _bytesToUint32(bytes _bts, uint _from) private pure returns (uint32) {
        require(_bts.length >= _from + 4, "slicing out of range");
        uint32 m = 0;
        uint32 b = 0;
        for (uint8 i = 0; i < 4; i++) {
            m *= 256;
            b = uint32 (_bts[_from + i]);
            m += (b);
        }
        return m;
    }
    function _sliceUint(bytes _bts, uint _from) private pure returns (uint) {
        require(_bts.length >= _from + 32, "slicing out of range");
        uint x;
        assembly {
            x := mload(add(_bts, add(0x20, _from)))
        }
        return x;
    }
}