pragma solidity 0.8.4;
interface IERC165 { function supportsInterface(bytes4 interfaceId) external view returns (bool); } interface IERC721 is IERC165 { event Transfer(address indexed from, address indexed to, uint256 indexed tokenId); event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId); event ApprovalForAll(address indexed owner, address indexed operator, bool approved); function balanceOf(address owner) external view returns (uint256 balance); function ownerOf(uint256 tokenId) external view returns (address owner); function safeTransferFrom( address from, address to, uint256 tokenId ) external; function transferFrom( address from, address to, uint256 tokenId ) external; function approve(address to, uint256 tokenId) external; function getApproved(uint256 tokenId) external view returns (address operator); function setApprovalForAll(address operator, bool _approved) external; function isApprovedForAll(address owner, address operator) external view returns (bool); function safeTransferFrom( address from, address to, uint256 tokenId, bytes calldata data ) external; } interface IERC721Receiver { function onERC721Received( address operator, address from, uint256 tokenId, bytes calldata data ) external returns (bytes4); } interface IStakefishServicesContract { enum State { NotInitialized, PreDeposit, PostDeposit, Withdrawn } event Approval( address indexed owner, address indexed spender, uint256 amount ); event Transfer( address indexed from, address indexed to, uint256 amount ); event WithdrawalApproval( address indexed owner, address indexed spender, uint256 amount ); event Withdrawal( address indexed owner, address indexed to, uint256 amount, uint256 value ); event ValidatorDeposited( bytes pubkey ); event ServiceEnd( uint256 timestamp ); event Deposit( address from, uint256 amount ); function updateExitDate(uint64 newExitDate) external; function createValidator( bytes calldata validatorPubKey, bytes calldata depositSignature, bytes32 depositDataRoot, uint64 exitDate ) external; function deposit() external payable returns (uint256 surplus); function depositOnBehalfOf(address depositor) external payable returns (uint256 surplus); function endOperatorServices() external; function withdrawAll() external returns (uint256); function withdraw(uint256 amount) external returns (uint256); function withdrawTo(uint256 amount, address payable beneficiary) external returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function approveWithdrawal(address spender, uint256 amount) external; function withdrawFrom( address depositor, address payable beneficiary, uint256 amount ) external returns (uint256); function transferDeposit(address to, uint256 amount) external returns (bool); function transferDepositFrom( address from, address to, uint256 amount ) external returns (bool); function withdrawalAllowance(address depositor, address spender) external view returns (uint256); function getCommissionRate() external view returns (uint256); function getExitDate() external view returns (uint256); function getState() external view returns (State); function getOperatorAddress() external view returns (address); function getDeposit(address depositor) external view returns (uint256); function getTotalDeposits() external view returns (uint256); function getAllowance(address owner, address spender) external view returns (uint256); function getOperatorDataCommitment() external view returns (bytes32); } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value: amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue( address target, bytes memory data, uint256 value ) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{value: value}(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall( address target, bytes memory data, string memory errorMessage ) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult( bool success, bytes memory returndata, string memory errorMessage ) private pure returns (bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } abstract contract ReentrancyGuard { uint256 private constant _NOT_ENTERED = 1; uint256 private constant _ENTERED = 2; uint256 private _status; constructor() { _status = _NOT_ENTERED; } modifier nonReentrant() { require(_status != _ENTERED, "ReentrancyGuard: reentrant call"); _status = _ENTERED; _; _status = _NOT_ENTERED; } }




contract StakefishERC721Wrapper is IERC721, ReentrancyGuard {
    using Address for address;
    mapping(uint256 => address) private _servicesContracts;
    mapping(uint256 => uint256) private _deposits;
    mapping(uint256 => address) private _owners;
    mapping(uint256 => address) private _tokenApprovals;
    mapping(address => uint256) private _balances;
    mapping(address => mapping(address => bool)) private _operatorApprovals;
    uint256 private _totalMinted;
    event Mint(address indexed servicesContract, address indexed sender, address indexed to, uint256 amount, uint256 tokenId);
    event Redeem(address indexed servicesContract, address indexed sender, address indexed to, uint256 amount, uint256 tokenId);
    function supportsInterface(bytes4 interfaceId) public pure override returns (bool) {
        return 
            interfaceId == type(IERC721).interfaceId ||
            interfaceId == type(IERC165).interfaceId;
    }
    function mintTo(address servicesContract, address to, uint256 amount) public nonReentrant returns (uint256) {
        require(amount > 0, "Amount can't be 0");
        uint256 tokenId = _safeMint(to, "");
        _servicesContracts[tokenId] = servicesContract;
        _deposits[tokenId] = amount;
        bool success = IStakefishServicesContract(payable(servicesContract)).transferDepositFrom(
            msg.sender,
            address(this),
            amount
        );
        require(success, "Transfer deposit failed");
        emit Mint(servicesContract, msg.sender, to, amount, tokenId);
        return tokenId;
    }
    function mint(address servicesContract, uint256 amount) external returns (uint256) {
        return mintTo(servicesContract, msg.sender, amount);
    }
    function redeemTo(uint256 tokenId, address to) public nonReentrant {
        require(msg.sender == _owners[tokenId], "Not token owner");
        _burn(tokenId);
        address servicesContract = _servicesContracts[tokenId];
        uint256 amount = _deposits[tokenId];
        bool success = IStakefishServicesContract(payable(servicesContract)).transferDeposit(
            to,
            amount
        );
        require(success, "Transfer deposit failed");
        emit Redeem(servicesContract, msg.sender, to, amount, tokenId);
    }
    function redeem(uint256 tokenId) external {
        redeemTo(tokenId, msg.sender);
    }
    function getTotalMinted() public view returns (uint256) {
        return _totalMinted;
    }
    function getDeposit(uint256 tokenId) public view returns (uint256) {
        require(_owners[tokenId] != address(0), "Token does not exist");
        return _deposits[tokenId];
    }
    function getServicesContract(uint256 tokenId) public view returns (address) {
        require(_owners[tokenId] != address(0), "Token does not exist");
        return _servicesContracts[tokenId];
    }
    function transferFrom(
        address from,
        address to,
        uint256 tokenId
    ) public override {
        require(_isApprovedOrOwner(msg.sender, tokenId), "Not owner nor approved");
        _transfer(from, to, tokenId);
    }
    function safeTransferFrom(
        address from,
        address to,
        uint256 tokenId,
        bytes memory data
    ) public override {
        require(_isApprovedOrOwner(msg.sender, tokenId), "Not owner nor approved");
        _safeTransfer(from, to, tokenId, data);
    }
    function safeTransferFrom(
        address from,
        address to,
        uint256 tokenId
    ) public override {
        safeTransferFrom(from, to, tokenId, "");
    }
    function approve(address to, uint256 tokenId) public override {
        address owner = _owners[tokenId];
        require(to != owner, "Approval to current owner");
        require(
            msg.sender == owner || isApprovedForAll(owner, msg.sender),
            "Not owner nor approved for all"
        );
        _approve(to, tokenId);
    }
    function setApprovalForAll(address operator, bool approved) public override {
        require(operator != msg.sender, "Approve to caller");
        _operatorApprovals[msg.sender][operator] = approved;
        emit ApprovalForAll(msg.sender, operator, approved);
    }
    function balanceOf(address owner) public view override returns (uint256) {
        require(owner != address(0), "Balance query for the zero address");
        return _balances[owner];
    }
    function ownerOf(uint256 tokenId) public view override returns (address) {
        address owner = _owners[tokenId];
        require(owner != address(0), "Owner query for non-existent token");
        return owner;
    }
    function getApproved(uint256 tokenId) public view override returns (address) {
        require(_owners[tokenId] != address(0), "Approved query for non-existent token");
        return _tokenApprovals[tokenId];
    }
    function isApprovedForAll(address owner, address operator) public view override returns (bool) {
        return _operatorApprovals[owner][operator];
    }
    function _mint(address to) internal returns (uint256) {
        require(to != address(0), "Mint to the zero address");
        uint256 tokenId = _totalMinted;
        _totalMinted += 1;
        _balances[to] += 1;
        _owners[tokenId] = to; 
        emit Transfer(address(0), to, tokenId);
        return tokenId;
    }
    function _safeMint(address to, bytes memory data) internal returns (uint256 tokenId) {
        tokenId = _mint(to);
        require(
            _checkOnERC721Received(address(0), to, tokenId, data),
            "Transfer to non ERC721Receiver"
        );
    }
    function _burn(uint256 tokenId) internal {
        address owner = _owners[tokenId];
        _approve(address(0), tokenId);
        _balances[owner] -= 1;
        delete _owners[tokenId];
        emit Transfer(owner, address(0), tokenId);
    }
    function _transfer(
        address from,
        address to,
        uint256 tokenId
    ) internal {
        require(_owners[tokenId] == from, "From is not token owner");
        _approve(address(0), tokenId);
        _balances[from] -= 1;
        _balances[to] += 1;
        _owners[tokenId] = to;
        emit Transfer(from, to, tokenId);
    }
    function _safeTransfer(
        address from,
        address to,
        uint256 tokenId,
        bytes memory data
    ) internal {
        _transfer(from, to, tokenId);
        require(_checkOnERC721Received(from, to, tokenId, data), "Transfer to non ERC721Receiver");
    }
    function _approve(address to, uint256 tokenId) internal {
        _tokenApprovals[tokenId] = to;
        emit Approval(_owners[tokenId], to, tokenId);
    }
    function _isApprovedOrOwner(address spender, uint256 tokenId) internal view returns (bool) {
        address owner = _owners[tokenId];
        require(owner != address(0), "Operator query for non-existent token");
        return (spender == owner || getApproved(tokenId) == spender || isApprovedForAll(owner, spender));
    }
    function _checkOnERC721Received(
        address from,
        address to,
        uint256 tokenId,
        bytes memory data
    ) internal returns (bool) {
        if (to.isContract()) {
            try IERC721Receiver(to).onERC721Received(msg.sender, from, tokenId, data) returns (bytes4 retval) {
                return retval == IERC721Receiver.onERC721Received.selector;
            } catch (bytes memory reason) {
                if (reason.length == 0) {
                    revert("Transfer to non ERC721Receiver");
                } else {
                    assembly {
                        revert(add(32, reason), mload(reason))
                    }
                }
            }
        } else {
            return true;
        }
    }
}