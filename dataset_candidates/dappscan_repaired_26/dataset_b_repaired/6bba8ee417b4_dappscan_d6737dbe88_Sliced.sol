pragma solidity =0.8.12;
abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } function _contextSuffixLength() internal view virtual returns (uint256) { return 0; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() { _transferOwnership(_msgSender()); } modifier onlyOwner() { _checkOwner(); _; } function owner() public view virtual returns (address) { return _owner; } function _checkOwner() internal view virtual { require(owner() == _msgSender(), "Ownable: caller is not the owner"); } function renounceOwnership() public virtual onlyOwner { _transferOwnership(address(0)); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal virtual { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } } interface IERC20 { event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address from, address to, uint256 amount) external returns (bool); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address to, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _transfer(owner, to, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _approve(owner, spender, amount); return true; } function transferFrom(address from, address to, uint256 amount) public virtual override returns (bool) { address spender = _msgSender(); _spendAllowance(from, spender, amount); _transfer(from, to, amount); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { address owner = _msgSender(); _approve(owner, spender, allowance(owner, spender) + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { address owner = _msgSender(); uint256 currentAllowance = allowance(owner, spender); require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(owner, spender, currentAllowance - subtractedValue); } return true; } function _transfer(address from, address to, uint256 amount) internal virtual { require(from != address(0), "ERC20: transfer from the zero address"); require(to != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(from, to, amount); uint256 fromBalance = _balances[from]; require(fromBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[from] = fromBalance - amount; _balances[to] += amount; } emit Transfer(from, to, amount); _afterTokenTransfer(from, to, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; unchecked { _balances[account] += amount; } emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; _totalSupply -= amount; } emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _spendAllowance(address owner, address spender, uint256 amount) internal virtual { uint256 currentAllowance = allowance(owner, spender); if (currentAllowance != type(uint256).max) { require(currentAllowance >= amount, "ERC20: insufficient allowance"); unchecked { _approve(owner, spender, currentAllowance - amount); } } } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual {} function _afterTokenTransfer(address from, address to, uint256 amount) internal virtual {} } abstract contract ERC20Burnable is Context, ERC20 { function burn(uint256 amount) public virtual { _burn(_msgSender(), amount); } function burnFrom(address account, uint256 amount) public virtual { _spendAllowance(account, _msgSender(), amount); _burn(account, amount); } } abstract contract Pausable is Context { event Paused(address account); event Unpaused(address account); bool private _paused; constructor() { _paused = false; } modifier whenNotPaused() { _requireNotPaused(); _; } modifier whenPaused() { _requirePaused(); _; } function paused() public view virtual returns (bool) { return _paused; } function _requireNotPaused() internal view virtual { require(!paused(), "Pausable: paused"); } function _requirePaused() internal view virtual { require(paused(), "Pausable: not paused"); } function _pause() internal virtual whenNotPaused { _paused = true; emit Paused(_msgSender()); } function _unpause() internal virtual whenPaused { _paused = false; emit Unpaused(_msgSender()); } }


contract Sliced is ERC20Burnable,Ownable,Pausable {
	uint public duration = 30 days; 
	address public community = 0x24742f95e0707714e9C9cEb909f59089709fCec8; 
	address public reward = 0x75920cfEccF81295babf2d20a0540b7479fFE3DD;
        address public marketing = 0x4d38527924f9E5d0CE071fB56B4863540aDD6113;
	address public dev = 0x0f79cFE940D2CCEfa2D8fd94Baa41E9B5e857eED;
	address public team = 0x61d14eb8b42E44402da1B02e1399bD9c01af4d59;
	address public legal = 0x96f7c22178deDFDFc1Ea421E2B105B199AbE6419;
	address public launchpad = 0xabade3a7c3a790A4Db3C106568f545aDE17A0CaC;
    struct Account {
		string name;
		address wallet;
		uint balancePrc;
		uint balancePrcPerRound;
		uint totalAmountclaimed;
	}
	mapping(address=>bool) public blacklistedAddresses;
	mapping(address=>bool) public admins;
	uint private lastTransferDate;
	Account[] accounts;
	 constructor(string memory _name, string memory _symbol,uint _supply) ERC20(_name, _symbol) {
		_initAccounts();
		uint distributedAmount = 0;
        for (uint i=0; i< 7; i++)
		{
			uint amount = (_supply*accounts[i].balancePrc)/100;
        	if(accounts[i].balancePrcPerRound>0) amount = (amount*accounts[i].balancePrcPerRound)/100;
           	distributedAmount+=amount;
		   	accounts[i].totalAmountclaimed += amount;
		   	_mint(accounts[i].wallet, amount);
		}
		lastTransferDate = block.timestamp;
		_mint(address(this), _supply-distributedAmount);
    }
    modifier isNotBlacklisted(address _from,address _to) {
      require(!blacklistedAddresses[_from], "SLICED::Sender is blacklisted");
	  require(!blacklistedAddresses[_to], "SLICED::Receiver is blacklisted");
      _;
    }
	 modifier onlyAdmin() {
	   require(admins[msg.sender], "SLICED::You Are not Admin");
      _;
    }
    function _initAccounts() internal  {
      accounts.push(Account('community',community,40,0,0));
	  accounts.push(Account('reward',reward,20,10,0));
	  accounts.push(Account('marketing',marketing,15,5,0));
	  accounts.push(Account('dev',dev,10,5,0));
	  accounts.push(Account('team',team,5,10,0));
	  accounts.push(Account('legal',legal,5,5,0));
	  accounts.push(Account('launchpad',launchpad,5,0,0));
    }
	function sendTokens() public onlyAdmin{
		require(block.timestamp>=lastTransferDate+duration,"SLICED::You already transfered tokens this month");
		for (uint i=0; i< 7; i++) {
				if(accounts[i].totalAmountclaimed < totalSupply()*accounts[i].balancePrc/100){
                    uint amount = ((totalSupply()*accounts[i].balancePrc/100)*accounts[i].balancePrcPerRound/100);
                    accounts[i].totalAmountclaimed+=amount;
		           _transfer(address(this),accounts[i].wallet,amount);
				}
		}
		lastTransferDate += duration;
	}
    function updateUserState(address _user,bool _state) public onlyAdmin {
		require(_user!=address(0),"SLICED::Address NULL");
        blacklistedAddresses[_user] = _state;
    }
	function updateAdmin(address _user,bool _state) public onlyOwner {
		require(_user!=address(0),"SLICED::Address NULL");
        admins[_user] = _state;
    }    
    function _beforeTokenTransfer(address _from, address _to, uint256 _amount) internal isNotBlacklisted(_from,_to) virtual  override(ERC20) {
		require(!paused(), "SLICED::Token transfer while paused");
        super._beforeTokenTransfer(_from, _to, _amount);
    }
	function pause() public  onlyOwner {
        _pause();
    }
	function unpause() public  onlyOwner {
        _unpause();
    }
}