pragma solidity 0.8.10;
abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom( address sender, address recipient, uint256 amount ) public virtual override returns (bool) { uint256 currentAllowance = _allowances[sender][_msgSender()]; if (currentAllowance != type(uint256).max) { require(currentAllowance >= amount, "ERC20: transfer amount exceeds allowance"); unchecked { _approve(sender, _msgSender(), currentAllowance - amount); } } _transfer(sender, recipient, amount); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender] + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { uint256 currentAllowance = _allowances[_msgSender()][spender]; require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(_msgSender(), spender, currentAllowance - subtractedValue); } return true; } function _transfer( address sender, address recipient, uint256 amount ) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); uint256 senderBalance = _balances[sender]; require(senderBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[sender] = senderBalance - amount; } _balances[recipient] += amount; emit Transfer(sender, recipient, amount); _afterTokenTransfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; _balances[account] += amount; emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; } _totalSupply -= amount; emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve( address owner, address spender, uint256 amount ) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _beforeTokenTransfer( address from, address to, uint256 amount ) internal virtual {} function _afterTokenTransfer( address from, address to, uint256 amount ) internal virtual {} } interface IERC165 { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface IERC721 is IERC165 { event Transfer(address indexed from, address indexed to, uint256 indexed tokenId); event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId); event ApprovalForAll(address indexed owner, address indexed operator, bool approved); function balanceOf(address owner) external view returns (uint256 balance); function ownerOf(uint256 tokenId) external view returns (address owner); function safeTransferFrom( address from, address to, uint256 tokenId ) external; function transferFrom( address from, address to, uint256 tokenId ) external; function approve(address to, uint256 tokenId) external; function getApproved(uint256 tokenId) external view returns (address operator); function setApprovalForAll(address operator, bool _approved) external; function isApprovedForAll(address owner, address operator) external view returns (bool); function safeTransferFrom( address from, address to, uint256 tokenId, bytes calldata data ) external; } interface IERC721Receiver { function onERC721Received( address operator, address from, uint256 tokenId, bytes calldata data ) external returns (bytes4); } interface IERC721Metadata is IERC721 { function name() external view returns (string memory); function symbol() external view returns (string memory); function tokenURI(uint256 tokenId) external view returns (string memory); } library Address { function isContract(address account) internal view returns (bool) { return account.code.length > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue( address target, bytes memory data, uint256 value ) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{value: value}(data); return verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return verifyCallResult(success, returndata, errorMessage); } function verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) internal pure returns (bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library Strings { bytes16 private constant _HEX_SYMBOLS = "0123456789abcdef"; function toString(uint256 value) internal pure returns (string memory) { if (value == 0) { return "0"; } uint256 temp = value; uint256 digits; while (temp != 0) { digits++; temp /= 10; } bytes memory buffer = new bytes(digits); while (value != 0) { digits -= 1; buffer[digits] = bytes1(uint8(48 + uint256(value % 10))); value /= 10; } return string(buffer); } function toHexString(uint256 value) internal pure returns (string memory) { if (value == 0) { return "0x00"; } uint256 temp = value; uint256 length = 0; while (temp != 0) { length++; temp >>= 8; } return toHexString(value, length); } function toHexString(uint256 value, uint256 length) internal pure returns (string memory) { bytes memory buffer = new bytes(2 * length + 2); buffer[0] = "0"; buffer[1] = "x"; for (uint256 i = 2 * length + 1; i > 1; --i) { buffer[i] = _HEX_SYMBOLS[value & 0xf]; value >>= 4; } require(value == 0, "Strings: hex length insufficient"); return string(buffer); } } abstract contract ERC165 is IERC165 { function supportsInterface(bytes4 interfaceId) public view virtual override returns (bool) { return interfaceId == type(IERC165).interfaceId; } } contract ERC721 is Context, ERC165, IERC721, IERC721Metadata { using Address for address; using Strings for uint256; string private _name; string private _symbol; mapping(uint256 => address) private _owners; mapping(address => uint256) private _balances; mapping(uint256 => address) private _tokenApprovals; mapping(address => mapping(address => bool)) private _operatorApprovals; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function supportsInterface(bytes4 interfaceId) public view virtual override(ERC165, IERC165) returns (bool) { return interfaceId == type(IERC721).interfaceId || interfaceId == type(IERC721Metadata).interfaceId || super.supportsInterface(interfaceId); } function balanceOf(address owner) public view virtual override returns (uint256) { require(owner != address(0), "ERC721: balance query for the zero address"); return _balances[owner]; } function ownerOf(uint256 tokenId) public view virtual override returns (address) { address owner = _owners[tokenId]; require(owner != address(0), "ERC721: owner query for nonexistent token"); return owner; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function tokenURI(uint256 tokenId) public view virtual override returns (string memory) { require(_exists(tokenId), "ERC721Metadata: URI query for nonexistent token"); string memory baseURI = _baseURI(); return bytes(baseURI).length > 0 ? string(abi.encodePacked(baseURI, tokenId.toString())) : ""; } function _baseURI() internal view virtual returns (string memory) { return ""; } function approve(address to, uint256 tokenId) public virtual override { address owner = ERC721.ownerOf(tokenId); require(to != owner, "ERC721: approval to current owner"); require( _msgSender() == owner || isApprovedForAll(owner, _msgSender()), "ERC721: approve caller is not owner nor approved for all" ); _approve(to, tokenId); } function getApproved(uint256 tokenId) public view virtual override returns (address) { require(_exists(tokenId), "ERC721: approved query for nonexistent token"); return _tokenApprovals[tokenId]; } function setApprovalForAll(address operator, bool approved) public virtual override { _setApprovalForAll(_msgSender(), operator, approved); } function isApprovedForAll(address owner, address operator) public view virtual override returns (bool) { return _operatorApprovals[owner][operator]; } function transferFrom( address from, address to, uint256 tokenId ) public virtual override { require(_isApprovedOrOwner(_msgSender(), tokenId), "ERC721: transfer caller is not owner nor approved"); _transfer(from, to, tokenId); } function safeTransferFrom( address from, address to, uint256 tokenId ) public virtual override { safeTransferFrom(from, to, tokenId, ""); } function safeTransferFrom( address from, address to, uint256 tokenId, bytes memory _data ) public virtual override { require(_isApprovedOrOwner(_msgSender(), tokenId), "ERC721: transfer caller is not owner nor approved"); _safeTransfer(from, to, tokenId, _data); } function _safeTransfer( address from, address to, uint256 tokenId, bytes memory _data ) internal virtual { _transfer(from, to, tokenId); require(_checkOnERC721Received(from, to, tokenId, _data), "ERC721: transfer to non ERC721Receiver implementer"); } function _exists(uint256 tokenId) internal view virtual returns (bool) { return _owners[tokenId] != address(0); } function _isApprovedOrOwner(address spender, uint256 tokenId) internal view virtual returns (bool) { require(_exists(tokenId), "ERC721: operator query for nonexistent token"); address owner = ERC721.ownerOf(tokenId); return (spender == owner || getApproved(tokenId) == spender || isApprovedForAll(owner, spender)); } function _safeMint(address to, uint256 tokenId) internal virtual { _safeMint(to, tokenId, ""); } function _safeMint( address to, uint256 tokenId, bytes memory _data ) internal virtual { _mint(to, tokenId); require( _checkOnERC721Received(address(0), to, tokenId, _data), "ERC721: transfer to non ERC721Receiver implementer" ); } function _mint(address to, uint256 tokenId) internal virtual { require(to != address(0), "ERC721: mint to the zero address"); require(!_exists(tokenId), "ERC721: token already minted"); _beforeTokenTransfer(address(0), to, tokenId); _balances[to] += 1; _owners[tokenId] = to; emit Transfer(address(0), to, tokenId); _afterTokenTransfer(address(0), to, tokenId); } function _burn(uint256 tokenId) internal virtual { address owner = ERC721.ownerOf(tokenId); _beforeTokenTransfer(owner, address(0), tokenId); _approve(address(0), tokenId); _balances[owner] -= 1; delete _owners[tokenId]; emit Transfer(owner, address(0), tokenId); _afterTokenTransfer(owner, address(0), tokenId); } function _transfer( address from, address to, uint256 tokenId ) internal virtual { require(ERC721.ownerOf(tokenId) == from, "ERC721: transfer from incorrect owner"); require(to != address(0), "ERC721: transfer to the zero address"); _beforeTokenTransfer(from, to, tokenId); _approve(address(0), tokenId); _balances[from] -= 1; _balances[to] += 1; _owners[tokenId] = to; emit Transfer(from, to, tokenId); _afterTokenTransfer(from, to, tokenId); } function _approve(address to, uint256 tokenId) internal virtual { _tokenApprovals[tokenId] = to; emit Approval(ERC721.ownerOf(tokenId), to, tokenId); } function _setApprovalForAll( address owner, address operator, bool approved ) internal virtual { require(owner != operator, "ERC721: approve to caller"); _operatorApprovals[owner][operator] = approved; emit ApprovalForAll(owner, operator, approved); } function _checkOnERC721Received( address from, address to, uint256 tokenId, bytes memory _data ) private returns (bool) { if (to.isContract()) { try IERC721Receiver(to).onERC721Received(_msgSender(), from, tokenId, _data) returns (bytes4 retval) { return retval == IERC721Receiver.onERC721Received.selector; } catch (bytes memory reason) { if (reason.length == 0) { revert("ERC721: transfer to non ERC721Receiver implementer"); } else { assembly { revert(add(32, reason), mload(reason)) } } } } else { return true; } } function _beforeTokenTransfer( address from, address to, uint256 tokenId ) internal virtual {} function _afterTokenTransfer( address from, address to, uint256 tokenId ) internal virtual {} } interface IERC1155 is IERC165 { event TransferSingle(address indexed operator, address indexed from, address indexed to, uint256 id, uint256 value); event TransferBatch( address indexed operator, address indexed from, address indexed to, uint256[] ids, uint256[] values ); event ApprovalForAll(address indexed account, address indexed operator, bool approved); event URI(string value, uint256 indexed id); function balanceOf(address account, uint256 id) external view returns (uint256); function balanceOfBatch(address[] calldata accounts, uint256[] calldata ids) external view returns (uint256[] memory); function setApprovalForAll(address operator, bool approved) external; function isApprovedForAll(address account, address operator) external view returns (bool); function safeTransferFrom( address from, address to, uint256 id, uint256 amount, bytes calldata data ) external; function safeBatchTransferFrom( address from, address to, uint256[] calldata ids, uint256[] calldata amounts, bytes calldata data ) external; } interface IERC1155Receiver is IERC165 { function onERC1155Received( address operator, address from, uint256 id, uint256 value, bytes calldata data ) external returns (bytes4); function onERC1155BatchReceived( address operator, address from, uint256[] calldata ids, uint256[] calldata values, bytes calldata data ) external returns (bytes4); } interface IERC1155MetadataURI is IERC1155 { function uri(uint256 id) external view returns (string memory); } contract ERC1155 is Context, ERC165, IERC1155, IERC1155MetadataURI { using Address for address; mapping(uint256 => mapping(address => uint256)) private _balances; mapping(address => mapping(address => bool)) private _operatorApprovals; string private _uri; constructor(string memory uri_) { _setURI(uri_); } function supportsInterface(bytes4 interfaceId) public view virtual override(ERC165, IERC165) returns (bool) { return interfaceId == type(IERC1155).interfaceId || interfaceId == type(IERC1155MetadataURI).interfaceId || super.supportsInterface(interfaceId); } function uri(uint256) public view virtual override returns (string memory) { return _uri; } function balanceOf(address account, uint256 id) public view virtual override returns (uint256) { require(account != address(0), "ERC1155: balance query for the zero address"); return _balances[id][account]; } function balanceOfBatch(address[] memory accounts, uint256[] memory ids) public view virtual override returns (uint256[] memory) { require(accounts.length == ids.length, "ERC1155: accounts and ids length mismatch"); uint256[] memory batchBalances = new uint256[](accounts.length); for (uint256 i = 0; i < accounts.length; ++i) { batchBalances[i] = balanceOf(accounts[i], ids[i]); } return batchBalances; } function setApprovalForAll(address operator, bool approved) public virtual override { _setApprovalForAll(_msgSender(), operator, approved); } function isApprovedForAll(address account, address operator) public view virtual override returns (bool) { return _operatorApprovals[account][operator]; } function safeTransferFrom( address from, address to, uint256 id, uint256 amount, bytes memory data ) public virtual override { require( from == _msgSender() || isApprovedForAll(from, _msgSender()), "ERC1155: caller is not owner nor approved" ); _safeTransferFrom(from, to, id, amount, data); } function safeBatchTransferFrom( address from, address to, uint256[] memory ids, uint256[] memory amounts, bytes memory data ) public virtual override { require( from == _msgSender() || isApprovedForAll(from, _msgSender()), "ERC1155: transfer caller is not owner nor approved" ); _safeBatchTransferFrom(from, to, ids, amounts, data); } function _safeTransferFrom( address from, address to, uint256 id, uint256 amount, bytes memory data ) internal virtual { require(to != address(0), "ERC1155: transfer to the zero address"); address operator = _msgSender(); _beforeTokenTransfer(operator, from, to, _asSingletonArray(id), _asSingletonArray(amount), data); uint256 fromBalance = _balances[id][from]; require(fromBalance >= amount, "ERC1155: insufficient balance for transfer"); unchecked { _balances[id][from] = fromBalance - amount; } _balances[id][to] += amount; emit TransferSingle(operator, from, to, id, amount); _doSafeTransferAcceptanceCheck(operator, from, to, id, amount, data); } function _safeBatchTransferFrom( address from, address to, uint256[] memory ids, uint256[] memory amounts, bytes memory data ) internal virtual { require(ids.length == amounts.length, "ERC1155: ids and amounts length mismatch"); require(to != address(0), "ERC1155: transfer to the zero address"); address operator = _msgSender(); _beforeTokenTransfer(operator, from, to, ids, amounts, data); for (uint256 i = 0; i < ids.length; ++i) { uint256 id = ids[i]; uint256 amount = amounts[i]; uint256 fromBalance = _balances[id][from]; require(fromBalance >= amount, "ERC1155: insufficient balance for transfer"); unchecked { _balances[id][from] = fromBalance - amount; } _balances[id][to] += amount; } emit TransferBatch(operator, from, to, ids, amounts); _doSafeBatchTransferAcceptanceCheck(operator, from, to, ids, amounts, data); } function _setURI(string memory newuri) internal virtual { _uri = newuri; } function _mint( address to, uint256 id, uint256 amount, bytes memory data ) internal virtual { require(to != address(0), "ERC1155: mint to the zero address"); address operator = _msgSender(); _beforeTokenTransfer(operator, address(0), to, _asSingletonArray(id), _asSingletonArray(amount), data); _balances[id][to] += amount; emit TransferSingle(operator, address(0), to, id, amount); _doSafeTransferAcceptanceCheck(operator, address(0), to, id, amount, data); } function _mintBatch( address to, uint256[] memory ids, uint256[] memory amounts, bytes memory data ) internal virtual { require(to != address(0), "ERC1155: mint to the zero address"); require(ids.length == amounts.length, "ERC1155: ids and amounts length mismatch"); address operator = _msgSender(); _beforeTokenTransfer(operator, address(0), to, ids, amounts, data); for (uint256 i = 0; i < ids.length; i++) { _balances[ids[i]][to] += amounts[i]; } emit TransferBatch(operator, address(0), to, ids, amounts); _doSafeBatchTransferAcceptanceCheck(operator, address(0), to, ids, amounts, data); } function _burn( address from, uint256 id, uint256 amount ) internal virtual { require(from != address(0), "ERC1155: burn from the zero address"); address operator = _msgSender(); _beforeTokenTransfer(operator, from, address(0), _asSingletonArray(id), _asSingletonArray(amount), ""); uint256 fromBalance = _balances[id][from]; require(fromBalance >= amount, "ERC1155: burn amount exceeds balance"); unchecked { _balances[id][from] = fromBalance - amount; } emit TransferSingle(operator, from, address(0), id, amount); } function _burnBatch( address from, uint256[] memory ids, uint256[] memory amounts ) internal virtual { require(from != address(0), "ERC1155: burn from the zero address"); require(ids.length == amounts.length, "ERC1155: ids and amounts length mismatch"); address operator = _msgSender(); _beforeTokenTransfer(operator, from, address(0), ids, amounts, ""); for (uint256 i = 0; i < ids.length; i++) { uint256 id = ids[i]; uint256 amount = amounts[i]; uint256 fromBalance = _balances[id][from]; require(fromBalance >= amount, "ERC1155: burn amount exceeds balance"); unchecked { _balances[id][from] = fromBalance - amount; } } emit TransferBatch(operator, from, address(0), ids, amounts); } function _setApprovalForAll( address owner, address operator, bool approved ) internal virtual { require(owner != operator, "ERC1155: setting approval status for self"); _operatorApprovals[owner][operator] = approved; emit ApprovalForAll(owner, operator, approved); } function _beforeTokenTransfer( address operator, address from, address to, uint256[] memory ids, uint256[] memory amounts, bytes memory data ) internal virtual {} function _doSafeTransferAcceptanceCheck( address operator, address from, address to, uint256 id, uint256 amount, bytes memory data ) private { if (to.isContract()) { try IERC1155Receiver(to).onERC1155Received(operator, from, id, amount, data) returns (bytes4 response) { if (response != IERC1155Receiver.onERC1155Received.selector) { revert("ERC1155: ERC1155Receiver rejected tokens"); } } catch Error(string memory reason) { revert(reason); } catch { revert("ERC1155: transfer to non ERC1155Receiver implementer"); } } } function _doSafeBatchTransferAcceptanceCheck( address operator, address from, address to, uint256[] memory ids, uint256[] memory amounts, bytes memory data ) private { if (to.isContract()) { try IERC1155Receiver(to).onERC1155BatchReceived(operator, from, ids, amounts, data) returns ( bytes4 response ) { if (response != IERC1155Receiver.onERC1155BatchReceived.selector) { revert("ERC1155: ERC1155Receiver rejected tokens"); } } catch Error(string memory reason) { revert(reason); } catch { revert("ERC1155: transfer to non ERC1155Receiver implementer"); } } } function _asSingletonArray(uint256 element) private pure returns (uint256[] memory) { uint256[] memory array = new uint256[](1); array[0] = element; return array; } } library Errors { string constant ZERO_ADDRESS = "Zero address"; string constant TEAM_NOT_INIT = "Team isn't initialized"; string constant REG_STARTED = "Registration is already active"; string constant REG_NOT_STARTED = "Registration isn't active"; string constant ALREADY_REGISTERED = "Caller is already registered"; string constant INVALID_DEADLINE = "Invalid deadline"; string constant INVALID_PASS = "Invalid pass"; string constant NOT_RIGHT_PASS = "Caller doesn't have the right pass"; string constant LATE_FOR_QUEUE = "Caller is late for entering queue"; string constant NO_TOURNAMENTS = "There are no tournaments to assign"; string constant TOURNAMENT_LIMIT = "Tournament player limit reached"; string constant TOURNAMENT_NOT_FINISHED = "Tournament isn't finished"; string constant TOURNAMENT_EMPTY = "Tournament is empty"; string constant NOT_COACH = "Caller is not coach of player"; string constant NOT_CORE = "Caller is not a core account"; string constant NOT_AUTHORIZED = "Caller is not an authorized contract"; string constant NOT_ENOUGH_PLAYERS_STAKED = "Not enough players staked"; string constant NOT_IN_TOURNAMENT = "Caller isn't in the tournament"; string constant NEXT_MATCH_NOT_READY = "Next match is not ready"; string constant TOKEN_CHECKOUT_FAIL = "Token checkout failed"; string constant TOKEN_APPROVE_FAIL = "Token approve failed"; string constant DUP_PLAYER = "Duplicate players"; string constant INVALID_PLAYER = "Invalid player"; string constant CALLABLE_IN_TOURNAMENT = "Only callable in tournaments"; string constant PLAYER_LOCKED = "Player is already locked"; string constant PLAYER_NOT_LOCKED = "Player is not locked"; string constant PLAYER_NOT_VETERAN = "Player is not veteran"; string constant PLAYER_NOT_RETIRED = "Player is not retired"; string constant REQ_LATE = "Late request for random"; string constant REQ_ALR_FULFILLED = "Request is already fulfilled"; string constant REQ_NOT_FULFILLED = "Request isn't fulfilled"; string constant RAND_NOT_READY = "Random number isn't ready"; string constant RAND_EMPTY = "Random number is empty, request again"; string constant ENOUGH_LINK = "Not enough LINK in contract"; string constant SALE_NOT_ACTIVE = "Sale not active"; } interface IRNG { function requestBlockRandom(address caller) external; function checkBlockRandom(address caller) external; function getBlockRandom(address caller) external view returns(uint256); function resetBlockRandom(address caller) external; function requestChainlinkRandom(address caller) external returns(bytes32 requestId); function getChainlinkRandom(address caller) external view returns(uint256); function resetChainlinkRandom(address caller) external; } abstract contract ISP20 is ERC20 { function mint(address to, uint256 amount) virtual external; } interface ISP721 is IERC721 { function safeMint(address to, uint256 id) external; } interface ISP1155 is IERC1155 { function mint(address to, uint256 id, uint256 amount, bytes memory data) external; function burn(address owner, uint256 id, uint256 number) external; } struct PassRequirement { uint8 veteranCount; uint8 retiredCount; uint48 stakeTime; uint256 stakeAmount; } interface IStaking { function getPass(address user) external view returns(uint8); function getPassRequirements(uint8 pass) external view returns(PassRequirement memory requirements); function getCoefficient(address user) external view returns(int128); } struct Team { bool initialized; uint8 morale; uint16 wins; uint48 lastChallenge; uint256[5] defaultFive; } struct Player { bool locked; uint8 status; uint16 academyType; uint24 potential; uint48 rentFinish; uint48 lastChallenge; uint48 leftToExpire; uint24[10] stats; } interface IManagement { function getTeamOf(address user) external view returns (Team memory); function getAtkAndDef(address user) external view returns (uint256, uint256); function checkStarters(address user) external view; function checkStarters(address user, uint256 matchCount, uint48 endTime) external view; function checkForSale(address user, uint256 playerId) external view; function checkForBuy(address user, uint256 playerId) external view; function upgradeAllPlayers(address user, uint256 nthField, uint24 atkAmount, uint24 defAmount) external; function afterTraining(address user, bool won) external; function afterTournamentRound(address userOne, address userTwo) external; function lockDefaultFive(address user) external; function lockVeteranBatch(address user, uint256[] calldata ids) external; function lockRetiredBatch(address user, uint256[] calldata ids) external; function unlockVeteranBatch(address user, uint256[] calldata ids) external; function unlockRetiredBatch(address user, uint256[] calldata ids) external; function unlockDefaultFive(address user) external; function transferPlayerFrom(address from, address to, uint256 playerId) external; function rentPlayerFrom(address from, address to, uint256 playerId, uint48 duration) external; } interface IRegistry { function rng() external view returns(IRNG); function sp20() external view returns(ISP20); function sp721() external view returns(ISP721); function sp1155() external view returns(ISP1155); function staking() external view returns(IStaking); function management() external view returns(IManagement); function core(address user) external view returns(bool); function authorized(address contractAddress) external view returns(bool); } abstract contract MatchMaker { IRegistry internal registry; uint256 constant UPGRADE_AMOUNT = 1000; constructor(IRegistry registryAddress) { registry = IRegistry(registryAddress); } function matchMaker( bool enableMorale, address playerOne, address playerTwo, uint256 randomness ) internal view returns ( uint8 score, uint256 atkUpgrade, uint256 defUpgrade ) { Team memory teamOne = registry.management().getTeamOf(playerOne); require(teamOne.initialized, Errors.TEAM_NOT_INIT); (uint256 atkOne, uint256 defOne) = registry.management().getAtkAndDef(playerOne); (uint256 atkTwo, uint256 defTwo) = registry.management().getAtkAndDef(playerTwo); for (uint256 i = 0; i < 7; i++) { if ( _lineWinner( muldiv((i < 4 ? atkOne : defOne), (enableMorale ? teamOne.morale : 100), 100), (i < 4 ? defTwo : atkTwo), randomness, i )) { score++; } } atkUpgrade = (UPGRADE_AMOUNT * atkOne) / (atkOne + atkTwo); defUpgrade = (UPGRADE_AMOUNT * defOne) / (defOne + defTwo); } function _lineWinner( uint256 ap, uint256 dp, uint256 randomness, uint256 round ) private pure returns (bool) { uint256 roundRandom = uint256(keccak256(abi.encodePacked(randomness, round))); return roundRandom % (muldiv(ap, 100, dp) + 100) >= 100; } function muldiv( uint256 a, uint256 b, uint256 denominator ) private pure returns (uint256 result) { require(denominator > 0); uint256 prod0; uint256 prod1; assembly { let mm := mulmod(a, b, not(0)) prod0 := mul(a, b) prod1 := sub(sub(mm, prod0), lt(mm, prod0)) } if (prod1 == 0) { assembly { result := div(prod0, denominator) } return result; } require(prod1 < denominator); uint256 remainder; assembly { remainder := mulmod(a, b, denominator) } assembly { prod1 := sub(prod1, gt(remainder, prod0)) prod0 := sub(prod0, remainder) } uint256 twos = denominator & (~denominator + 1); assembly { denominator := div(denominator, twos) } assembly { prod0 := div(prod0, twos) } assembly { twos := add(div(sub(0, twos), twos), 1) } prod0 |= prod1 * twos; uint256 inv = (3 * denominator) ^ 2; inv *= 2 - denominator * inv; inv *= 2 - denominator * inv; inv *= 2 - denominator * inv; inv *= 2 - denominator * inv; inv *= 2 - denominator * inv; inv *= 2 - denominator * inv; result = prod0 * inv; return result; } }






enum Reward { ERC20, ERC721, ERC1155 }
struct TournamentDetails {
  Reward  rewardType;
  uint8   matchCount;
  address rewardAddress;
  uint256 rewardId;
  uint256 rewardAmount;
}
struct Tournament {
  bool   active;
  uint16 j;
  uint16 k;
  uint48 start;
  uint48 interval;
  TournamentDetails details;
}
struct TournamentRegistration {
  bool   active;
  uint8  cost;
  uint16 playerCount;
  uint16 tournamentCount;
  uint16 maxTournamentCount;
  uint48 entryDeadline;
  TournamentDetails details;
}
struct UserRegistration {
  bool registered;
}
contract PaidTournaments is Ownable, MatchMaker {
  uint48 constant TOURNAMENT_INTERVAL = 0 seconds;
  uint256 constant TIME_CAP = 4 weeks;
  uint128 private _tournamentTypeNonce;
  uint128 private _tournamentNonce;
  event NewTournament           (uint128 tournamentType);
  event TournamentRegistered    (address user, uint128 tournamentType);
  event TournamentFull          (uint128 tournamentType, uint16 tournamentIndex);
  event TournamentCreated       (uint128 tournamentId, uint128 tournamentType);
  event TournamentFinished      (uint128 tournamentId);
  mapping(uint128 => TournamentRegistration)      public  typeToRegistry;
  mapping(uint128 => Tournament)                  public  idToTournament;
  mapping(uint128 => mapping(uint16 => address))  public  tournamentToPlayers;
  mapping(uint128 => mapping(uint16 => address))  public  typeToQueue;
  mapping(address => UserRegistration)            private userToRegistry;
  modifier onlyCore() {
    require(registry.core(msg.sender), Errors.NOT_CORE);
    _;
  }
  modifier checkStarters() {
    registry.management().checkStarters(msg.sender);
    _;
  }
  constructor(IRegistry registryAddress) MatchMaker(registryAddress) { }
  function startTournamentRegistration(
    TournamentDetails calldata details,
    uint8 cost,
    uint48 deadline, 
    uint16 maxTournamentCount
  ) external onlyCore {
    _tournamentTypeNonce++;
    TournamentRegistration storage tReg = typeToRegistry[_tournamentTypeNonce];
    require(!tReg.active, Errors.REG_STARTED);
    require(deadline > _now(), Errors.INVALID_DEADLINE);
    tReg.cost = cost;
    tReg.active = true;
    tReg.details = details;
    tReg.entryDeadline = deadline;
    tReg.maxTournamentCount = maxTournamentCount;
    Reward rewardType = details.rewardType;
    if(rewardType == Reward.ERC20) {
      require(IERC20(details.rewardAddress).transferFrom(
        msg.sender,
        address(this),
        details.rewardAmount
      ), "Token checkout failed");
    }
    else if(rewardType == Reward.ERC721) {
      IERC721(details.rewardAddress).safeTransferFrom(
        msg.sender,
        address(this),
        details.rewardId
      );
    }
    else if(rewardType == Reward.ERC1155) {
      IERC1155(details.rewardAddress).safeTransferFrom(
        msg.sender,
        address(this),
        details.rewardId,
        details.rewardAmount,
        ""
      );
    }
    emit NewTournament(_tournamentTypeNonce);
  }
  function register(uint128 tournamentType) external {
    TournamentRegistration storage tReg = typeToRegistry[tournamentType];
    require(tReg.active, Errors.REG_NOT_STARTED);
    require(tReg.tournamentCount < tReg.maxTournamentCount, Errors.TOURNAMENT_LIMIT);
    require(tReg.entryDeadline >= _now(), Errors.LATE_FOR_QUEUE);
    require(!userToRegistry[msg.sender].registered, Errors.ALREADY_REGISTERED);
    userToRegistry[msg.sender] = UserRegistration(true);
    typeToQueue[tournamentType][tReg.playerCount] = msg.sender;
    uint256 playerLimit = 2 ** tReg.details.matchCount;
    if(tReg.playerCount % playerLimit == playerLimit - 1) {
      emit TournamentFull(tournamentType, tReg.tournamentCount);
      tReg.tournamentCount++;
    }
    tReg.playerCount++;
    registry.sp1155().burn(msg.sender, 11, tReg.cost);
    registry.management().checkStarters(
      msg.sender, 
      tReg.details.matchCount, 
      tReg.entryDeadline + (tReg.details.matchCount * TOURNAMENT_INTERVAL)
    );
    registry.management().lockDefaultFive(msg.sender);
  }
  function requestTournamentRandomness() external onlyCore {
    registry.rng().requestBlockRandom(msg.sender);
  }
  function createTournament(uint128 tournamentType, uint16 tournamentIndex) external onlyCore {
    TournamentRegistration storage tReg = typeToRegistry[tournamentType];
    require(tReg.active, Errors.REG_NOT_STARTED);
    require(tReg.tournamentCount > 0, Errors.NO_TOURNAMENTS);
    uint16 playerLimit = uint16(2**tReg.details.matchCount);
    _tournamentNonce++;
    idToTournament[_tournamentNonce] = Tournament({
      active:     true,
      j:          0,
      k:          playerLimit,
      start:      tReg.entryDeadline,
      interval:   TOURNAMENT_INTERVAL,
      details:    tReg.details
    });
    for (uint16 j = 0; j < 2**playerLimit; j++) {
      tournamentToPlayers[_tournamentNonce][j] = 
        typeToQueue[tournamentType][tournamentIndex * playerLimit + j];
    }
    emit TournamentCreated(_tournamentNonce, tournamentType);
  }
  function playTournamentRound(uint128 tournamentId) external onlyCore {
    Tournament memory tournament = idToTournament[tournamentId];
    require(_now() >= tournament.start, Errors.NEXT_MATCH_NOT_READY);
    registry.rng().checkBlockRandom(msg.sender);
    uint256 tournamentRandomness = registry.rng().getBlockRandom(msg.sender);
    uint256 remainingMatches = (tournament.k - tournament.j) / 2;
    for (uint256 i = 0; i < remainingMatches; i++) {
      tournament = idToTournament[tournamentId];
      (uint8 score, , ) = matchMaker({
        enableMorale: false,
        playerOne: tournamentToPlayers[tournamentId][tournament.j],
        playerTwo: tournamentToPlayers[tournamentId][tournament.j + 1],
        randomness: tournamentRandomness
      });
      uint8 gameOffset = score >= 4 ? 1 : 0;
      registry.management().afterTournamentRound({
        userOne: tournamentToPlayers[tournamentId][tournament.j],
        userTwo: tournamentToPlayers[tournamentId][tournament.j + 1]
      });
      tournamentToPlayers[tournamentId][tournament.k] = tournamentToPlayers[tournamentId][
        tournament.j + gameOffset
      ];
      idToTournament[tournamentId].k += 1;
      idToTournament[tournamentId].j += 2;
    }
    if (idToTournament[tournamentId].k != (2**tournament.details.matchCount) * 2 - 1) {
      idToTournament[tournamentId].start += tournament.interval;
    } 
    else {
      emit TournamentFinished(tournamentId);
    }
    registry.rng().resetBlockRandom(msg.sender);
  }
  function getWinner(uint128 tournamentId) external view returns(address) {
    Tournament memory tournament = idToTournament[tournamentId];
    require(tournament.k == (2**tournament.details.matchCount) * 2 - 1, 
      Errors.TOURNAMENT_NOT_FINISHED);
    uint16 winnerIdx = uint16(2**tournament.details.matchCount) * 2 - 2;
    address first = tournamentToPlayers[tournamentId][winnerIdx];
    return first;
  }
  function finishTournament(uint128 tournamentId) external onlyCore {
    Tournament memory tournament = idToTournament[tournamentId];
    require(tournament.k == (2**tournament.details.matchCount) * 2 - 1, Errors.TOURNAMENT_NOT_FINISHED);
    uint16 winnerIdx = uint16(2**tournament.details.matchCount) * 2 - 2;
    address first = tournamentToPlayers[tournamentId][winnerIdx];
    address rewardAddress = tournament.details.rewardAddress;
    Reward rewardType = tournament.details.rewardType;
    if(rewardType == Reward.ERC20) {
      require(ERC20(rewardAddress).approve({
        spender: first, 
        amount: tournament.details.rewardAmount
      }), Errors.TOKEN_APPROVE_FAIL);
    }
    else if(rewardType == Reward.ERC721) {
      ERC721(rewardAddress).safeTransferFrom({
        from: address(this), 
        to: first, 
        tokenId: tournament.details.rewardId
      });
    }
    else if(rewardType == Reward.ERC1155) {
      ERC1155(rewardAddress).safeTransferFrom({
        from: address(this), 
        to: first, 
        id: tournament.details.rewardId, 
        amount: tournament.details.rewardAmount, 
        data: ""
      });
    }
    delete idToTournament[tournamentId].details;
    delete idToTournament[tournamentId];
    registry.management().unlockDefaultFive(first);
  }
  function onERC721Received(address,address,uint256,bytes memory) public virtual returns (bytes4) {
    return this.onERC721Received.selector;
  }
  function onERC1155Received(address,address,uint256,uint256,bytes memory) public virtual returns (bytes4) {
    return this.onERC1155Received.selector;
  }
  function _now() private view returns(uint48) {
    return uint48(block.timestamp);
  }
}