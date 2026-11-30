pragma solidity 0.8.8;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address to, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address from, address to, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address to, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _transfer(owner, to, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { address owner = _msgSender(); _approve(owner, spender, amount); return true; } function transferFrom( address from, address to, uint256 amount ) public virtual override returns (bool) { address spender = _msgSender(); _spendAllowance(from, spender, amount); _transfer(from, to, amount); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { address owner = _msgSender(); _approve(owner, spender, _allowances[owner][spender] + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { address owner = _msgSender(); uint256 currentAllowance = _allowances[owner][spender]; require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(owner, spender, currentAllowance - subtractedValue); } return true; } function _transfer( address from, address to, uint256 amount ) internal virtual { require(from != address(0), "ERC20: transfer from the zero address"); require(to != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(from, to, amount); uint256 fromBalance = _balances[from]; require(fromBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[from] = fromBalance - amount; } _balances[to] += amount; emit Transfer(from, to, amount); _afterTokenTransfer(from, to, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; _balances[account] += amount; emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; } _totalSupply -= amount; emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve( address owner, address spender, uint256 amount ) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _spendAllowance( address owner, address spender, uint256 amount ) internal virtual { uint256 currentAllowance = allowance(owner, spender); if (currentAllowance != type(uint256).max) { require(currentAllowance >= amount, "ERC20: insufficient allowance"); unchecked { _approve(owner, spender, currentAllowance - amount); } } } function _beforeTokenTransfer( address from, address to, uint256 amount ) internal virtual {} function _afterTokenTransfer( address from, address to, uint256 amount ) internal virtual {} } library AddressArray { struct Data { mapping(uint256 => uint256) _raw; } function length(Data storage self) internal view returns(uint256) { return self._raw[0] >> 160; } function at(Data storage self, uint i) internal view returns(address) { return address(uint160(self._raw[i])); } function get(Data storage self) internal view returns(address[] memory arr) { uint256 lengthAndFirst = self._raw[0]; arr = new address[](lengthAndFirst >> 160); _get(self, arr, lengthAndFirst); } function get(Data storage self, address[] memory output) internal view returns(address[] memory) { return _get(self, output, self._raw[0]); } function _get(Data storage self, address[] memory output, uint256 lengthAndFirst) private view returns(address[] memory) { uint256 len = lengthAndFirst >> 160; require(len <= output.length, "AddressArray: too small output"); if (len > 0) { output[0] = address(uint160(lengthAndFirst)); for (uint i = 1; i < len; i++) { output[i] = address(uint160(self._raw[i])); } } return output; } function push(Data storage self, address account) internal returns(uint256) { uint256 lengthAndFirst = self._raw[0]; uint256 len = lengthAndFirst >> 160; if (len == 0) { self._raw[0] = (1 << 160) + uint160(account); } else { self._raw[0] = lengthAndFirst + (1 << 160); self._raw[len] = uint160(account); } return len + 1; } function pop(Data storage self) internal { uint256 lengthAndFirst = self._raw[0]; uint256 len = lengthAndFirst >> 160; require(len > 0, "AddressArray: popping from empty"); self._raw[len - 1] = 0; if (len > 1) { self._raw[0] = lengthAndFirst - (1 << 160); } } function set(Data storage self, uint256 index, address account) internal { uint256 len = length(self); require(index < len, "AddressArray: index out of range"); if (index == 0) { self._raw[0] = (len << 160) | uint160(account); } else { self._raw[index] = uint160(account); } } } library AddressSet { using AddressArray for AddressArray.Data; struct Data { AddressArray.Data items; mapping(address => uint256) lookup; } function length(Data storage s) internal view returns(uint) { return s.items.length(); } function at(Data storage s, uint index) internal view returns(address) { return s.items.at(index); } function contains(Data storage s, address item) internal view returns(bool) { return s.lookup[item] != 0; } function add(Data storage s, address item) internal returns(bool) { if (s.lookup[item] > 0) { return false; } s.lookup[item] = s.items.push(item); return true; } function remove(Data storage s, address item) internal returns(bool) { uint index = s.lookup[item]; if (index == 0) { return false; } if (index < s.items.length()) { address lastItem = s.items.at(s.items.length() - 1); s.items.set(index - 1, lastItem); s.lookup[lastItem] = index; } s.items.pop(); delete s.lookup[item]; return true; } } interface IFarm { function farmedSinceCheckpointScaled(uint256 checkpoint) external view returns(uint256 amount); function claimFor(address account, uint256 amount) external; } interface IERC20Farmable is IERC20 { function farmTotalSupply(address farm_) external view returns(uint256); function userIsFarming(address account, address farm_) external view returns(bool); function userFarmsCount(address account) external view returns(uint256); function userFarmsAt(address account, uint256 index) external view returns(address); function userFarms(address account) external view returns(address[] memory); function farmedPerToken(address farm_) external view returns (uint256 fpt); function farmed(address farm_, address account) external view returns (uint256); function join(address farm_) external returns(uint256); function quitAll() external; function quit(address farm_) external returns(uint256); function claimAll() external returns(uint256[] memory amounts); function claim(address farm_) external returns(uint256); function updateCheckpoint() external; } library UserAccounting { struct Info { uint40 checkpoint; uint216 farmedPerTokenStored; mapping(address => int256) corrections; } function farmedPerToken( Info storage info, address context, function(address) internal view returns(uint256) lazyGetSupply, function(address, uint256) internal view returns(uint256) lazyGetFarmed ) internal view returns(uint256) { (uint256 checkpoint, uint256 fpt) = (info.checkpoint, info.farmedPerTokenStored); if (block.timestamp != checkpoint) { uint256 supply = lazyGetSupply(context); if (supply > 0) { fpt += lazyGetFarmed(context, checkpoint) / supply; } } return fpt; } function farmed(Info storage info, address account, uint256 balance, uint256 fpt) internal view returns(uint256) { return uint256(int256(balance * fpt) - info.corrections[account]) / 1e18; } function eraseFarmed(Info storage info, address account, uint256 balance, uint256 fpt) internal { info.corrections[account] = int256(balance * fpt); } function updateCheckpoint(Info storage info, uint256 fpt) internal { (info.checkpoint, info.farmedPerTokenStored) = (uint40(block.timestamp), uint216(fpt)); } function updateBalances(Info storage info, uint256 fpt, address from, address to, uint256 amount, bool inFrom, bool inTo) internal { if (amount > 0 && (inFrom || inTo)) { if (inFrom != inTo) { updateCheckpoint(info, fpt); } if (inFrom) { info.corrections[from] -= int256(amount * fpt); } if (inTo) { info.corrections[to] += int256(amount * fpt); } } } } library Math { function max(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function average(uint256 a, uint256 b) internal pure returns (uint256) { return (a & b) + (a ^ b) / 2; } function ceilDiv(uint256 a, uint256 b) internal pure returns (uint256) { return a / b + (a % b == 0 ? 0 : 1); } } library FarmAccounting { struct Info { uint40 finished; uint32 duration; uint184 reward; } uint256 constant internal _MAX_REWARD_AMOUNT = 1e42; function farmedSinceCheckpointScaled(Info memory info, uint256 checkpoint) internal view returns(uint256 amount) { require(checkpoint >= info.finished - info.duration, "FA: checkpoint < started"); if (info.duration > 0) { uint256 elapsed = Math.min(block.timestamp, info.finished) - Math.min(checkpoint, info.finished); return elapsed * info.reward * 1e18 / info.duration; } } function startFarming(Info storage info, uint256 amount, uint256 period, function() internal updateCheckpoint) internal returns(uint256) { Info memory prev = info; if (block.timestamp < prev.finished) { amount += prev.reward - farmedSinceCheckpointScaled(prev, prev.finished - prev.duration) / 1e18; } updateCheckpoint(); require(period <= type(uint32).max, "FA: duration too large"); require(amount <= _MAX_REWARD_AMOUNT, "FA: amount too large"); (info.finished, info.duration, info.reward) = (uint40(block.timestamp + period), uint32(period), uint184(amount)); return amount; } }




abstract contract ERC20Farmable is ERC20, IERC20Farmable {
    using AddressArray for AddressArray.Data;
    using AddressSet for AddressSet.Data;
    using UserAccounting for UserAccounting.Info;
    mapping(address => UserAccounting.Info) private _userInfo;
    mapping(address => uint256) private _farmTotalSupply;
    mapping(address => AddressSet.Data) private _userFarms;
    function onError(string memory  ) external view {
        require(msg.sender == address(this), "ERC20F: access denied");
    }
    function farmTotalSupply(address farm_) public view virtual returns(uint256) {
        return _farmTotalSupply[farm_];
    }
    function farmBalanceOf(address farm_, address account) public view virtual returns (uint256) {
        return _userFarms[account].contains(farm_) ? balanceOf(account) : 0;
    }
    function userIsFarming(address account, address farm_) public view virtual returns(bool) {
        return _userFarms[account].contains(farm_);
    }
    function userFarmsCount(address account) public view virtual returns(uint256) {
        return _userFarms[account].length();
    }
    function userFarmsAt(address account, uint256 index) public view virtual returns(address) {
        return _userFarms[account].at(index);
    }
    function userFarms(address account) public view virtual returns(address[] memory) {
        return _userFarms[account].items.get();
    }
    function farmedPerToken(address farm_) public view virtual returns(uint256 fpt) {
        return _userInfo[farm_].farmedPerToken(farm_, _lazyGetSupply, _lazyGetFarmed);
    }
    function farmed(address farm_, address account) public view virtual returns(uint256) {
        return _userInfo[farm_].farmed(account, farmBalanceOf(farm_, account), farmedPerToken(farm_));
    }
    function join(address farm_) public virtual returns(uint256) {
        require(farm_ != address(0), "ERC20F: farm is zero");
        require(_userFarms[msg.sender].add(farm_), "ERC20F: already farming");
        uint256 balance = balanceOf(msg.sender);
        _userInfo[farm_].updateBalances(farmedPerToken(farm_), address(0), msg.sender, balance, false, true);
        _farmTotalSupply[farm_] += balance;
        return _userFarms[msg.sender].length();
    }
    function quitAll() public virtual {
        address[] memory farms = _userFarms[msg.sender].items.get();
        for (uint256 i = 0; i < farms.length; i++) {
            quit(farms[i]);
        }
    }
    function quit(address farm_) public virtual returns(uint256) {
        require(farm_ != address(0), "ERC20F: farm is zero");
        require(_userFarms[msg.sender].remove(address(farm_)), "ERC20F: already exited");
        uint256 balance = balanceOf(msg.sender);
        _userInfo[farm_].updateBalances(farmedPerToken(farm_), msg.sender, address(0), balance, true, false);
        _farmTotalSupply[farm_] -= balance;
        return _userFarms[msg.sender].length();
    }
    function claimAll() public virtual returns(uint256[] memory amounts) {
        address[] memory farms = _userFarms[msg.sender].items.get();
        amounts = new uint256[](farms.length);
        for (uint256 i = 0; i < farms.length; i++) {
            amounts[i] = claim(farms[i]);
        }
    }
    function claim(address farm_) public virtual returns(uint256) {
        uint256 fpt = farmedPerToken(farm_);
        uint256 balance = farmBalanceOf(farm_, msg.sender);
        uint256 amount = _userInfo[farm_].farmed(msg.sender, balance, fpt);
        if (amount > 0) {
            _userInfo[farm_].eraseFarmed(msg.sender, balance, fpt);
            IFarm(farm_).claimFor(msg.sender, amount);
        }
        return amount;
    }
    function updateCheckpoint() public virtual {
        _userInfo[msg.sender].updateCheckpoint(farmedPerToken(msg.sender));
    }
    function _beforeTokenTransfer(address from, address to, uint256 amount) internal override virtual {
        super._beforeTokenTransfer(from, to, amount);
        if (amount > 0 && from != to) {
            address[] memory a = _userFarms[from].items.get();
            address[] memory b = _userFarms[to].items.get();
            for (uint256 i = 0; i < a.length; i++) {
                address farm_ = a[i];
                uint256 j;
                for (j = 0; j < b.length; j++) {
                    if (farm_ == b[j]) {
                        _userInfo[farm_].updateBalances(farmedPerToken(farm_), from, to, amount, true, true);
                        b[j] = address(0);
                        break;
                    }
                }
                if (j == b.length) {
                    _userInfo[farm_].updateBalances(farmedPerToken(farm_), from, to, amount, true, false);
                    _farmTotalSupply[farm_] -= amount;
                }
            }
            for (uint256 j = 0; j < b.length; j++) {
                address farm_ = b[j];
                if (farm_ != address(0)) {
                    _userInfo[farm_].updateBalances(farmedPerToken(farm_), from, to, amount, false, true);
                    _farmTotalSupply[farm_] += amount;
                }
            }
        }
    }
    function _lazyGetSupply(address farm_) internal view returns(uint256) {
        return _farmTotalSupply[farm_];
    }
    function _lazyGetFarmed(address farm_, uint256 checkpoint) internal view returns(uint256) {
        try IFarm(farm_).farmedSinceCheckpointScaled{ gas: 200_000 }(checkpoint) returns(uint256 amount) {
            if (amount <= FarmAccounting._MAX_REWARD_AMOUNT * 1e18) {
                return amount;
            }
            else {
                this.onError("farm.farmedSinceCheckpoint() result overflowed");
            }
        }
        catch {
            this.onError("farm.farmedSinceCheckpoint() failed");
        }
        return 0;
    }
}