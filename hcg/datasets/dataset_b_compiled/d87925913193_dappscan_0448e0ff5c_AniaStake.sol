pragma solidity ^0.8.2;
abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom( address sender, address recipient, uint256 amount ) public virtual override returns (bool) { _transfer(sender, recipient, amount); uint256 currentAllowance = _allowances[sender][_msgSender()]; require(currentAllowance >= amount, "ERC20: transfer amount exceeds allowance"); unchecked { _approve(sender, _msgSender(), currentAllowance - amount); } return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender] + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { uint256 currentAllowance = _allowances[_msgSender()][spender]; require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(_msgSender(), spender, currentAllowance - subtractedValue); } return true; } function _transfer( address sender, address recipient, uint256 amount ) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); uint256 senderBalance = _balances[sender]; require(senderBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[sender] = senderBalance - amount; } _balances[recipient] += amount; emit Transfer(sender, recipient, amount); _afterTokenTransfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; _balances[account] += amount; emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; } _totalSupply -= amount; emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve( address owner, address spender, uint256 amount ) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _beforeTokenTransfer( address from, address to, uint256 amount ) internal virtual {} function _afterTokenTransfer( address from, address to, uint256 amount ) internal virtual {} } contract ArkaniaProtocol is ERC20 { constructor() ERC20("Arkania Protocol", "ANIA") { _mint(msg.sender, 100000000 * 10 ** decimals()); } }
contract AniaStake {
    string public name = "Arkania Protocol Launchpad";
    ArkaniaProtocol public aniaToken;
    address public owner;
    uint256 public apy = 100;
    uint256 public totalStaked = 0;
    struct Stake{
        address user;
        uint256 amount;
        uint256 since;
    }
    struct Staker{
        address user;
        Stake address_stake;
    }
    Staker[] internal stakers;
    mapping(address => uint256) internal stakes;
    constructor(ArkaniaProtocol _aniaToken) payable {
        aniaToken = _aniaToken;
        owner = msg.sender;
        stakers.push();
    }
    function calculateStakeReward(Stake memory _current_stake) internal view returns(uint256) {
        return (_current_stake.amount * apy / 100) * (block.timestamp - _current_stake.since) / (365 days);
    }
    function _addStaker(address staker) internal returns (uint256){
        stakers.push();
        uint256 userIndex = stakers.length - 1;
        stakers[userIndex].user = staker;
        stakes[staker] = userIndex;
        return userIndex;
    }
    function getTotalStaked() external view returns (uint256) {
        return totalStaked;
    }
    function stakeTokens(uint256 _amount) public {
        require(_amount > 0, "amount cannot be 0");
        uint256 index = stakes[msg.sender];
        uint256 timestamp = block.timestamp;
        uint256 reward = 0;
        if (index == 0){
            index = _addStaker(msg.sender);
        } else {
            reward = calculateStakeReward(stakers[index].address_stake);
        }
        uint256 newStake = stakers[index].address_stake.amount + _amount + reward;
        stakers[index].address_stake = Stake(msg.sender, newStake, timestamp);
        totalStaked += newStake;
        aniaToken.transferFrom(msg.sender, address(this), _amount);
    }
    function unstakeTokens(uint256 _amount) public {
        uint256 index = stakes[msg.sender];
        uint256 userStakes = stakers[index].address_stake.amount;
        require(userStakes > 0, "amount has to be more than 0");
        uint256 reward = calculateStakeReward(stakers[index].address_stake);
        uint256 stakedWithRewards = userStakes + reward;
        require(_amount <= stakedWithRewards, "amount has to be less or equal than current stakes with rewards");
        aniaToken.transfer(msg.sender, _amount);
        stakers[index].address_stake = Stake(msg.sender, userStakes + reward - _amount, block.timestamp);
        if (userStakes < _amount) {
            totalStaked -= userStakes;   
        } else {
            totalStaked -= _amount;
        }
    }
    function hasRewards() public view returns(uint256) {
        uint256 index = stakes[msg.sender];
        return calculateStakeReward(stakers[index].address_stake);
    }
    function hasStakeWithRewards(address _address) public view returns(uint256) {
        uint256 index = stakes[_address];
        if (stakers[index].user != _address) {
            return 0;
        }
        uint256 balance = stakers[index].address_stake.amount;
        if (index != 0) {
            balance += calculateStakeReward(stakers[index].address_stake);
        }
        return balance;
    }
    function redistributeRewards(address[] calldata users) public {
        require(msg.sender == owner, "Only contract creator can redistribute");
        for (uint256 i = 0; i < users.length; i++) {
            uint256 index = stakes[users[i]];
            uint256 reward = calculateStakeReward(stakers[index].address_stake);
            stakers[index].address_stake = Stake(stakers[index].user, stakers[index].address_stake.amount + reward, block.timestamp);
            totalStaked += reward;
        }
    }
    function changeAPY(uint256 _value, address[] calldata users) public {
        require(msg.sender == owner, "Only contract creator can change APY");
        require(
            _value > 0,
            "APY value has to be more than 0, try 100 for (0.100% daily) instead"
        );
        redistributeRewards(users);
        apy = _value;
    }
}