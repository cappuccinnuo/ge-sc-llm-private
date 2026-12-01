pragma solidity ^0.6.6;
library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } } contract Context { constructor () internal { } function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{value:amount}(""); require(success, "Address: unable to send value, recipient may have reverted"); } } contract ERC20 is Context, IERC20 { using SafeMath for uint256; using Address for address; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; constructor (string memory name, string memory symbol) public { _name = name; _symbol = symbol; _decimals = 18; } function name() public view returns (string memory) { return _name; } function symbol() public view returns (string memory) { return _symbol; } function decimals() public view returns (uint8) { return _decimals; } function totalSupply() public view override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal { require(!address(this).isContract(), "ERC20: decimals cannot be changed after construction"); _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } } contract ReentrancyGuard { bool private _notEntered; constructor () internal { _notEntered = true; } modifier nonReentrant() { require(_notEntered, "ReentrancyGuard: reentrant call"); _notEntered = false; _; _notEntered = true; } } library Utils { function getStringLen(string memory str) internal pure returns (uint){ bytes memory tempEmptyStringTest = bytes(str); return tempEmptyStringTest.length; } function uint2str(uint _i) internal pure returns (string memory _uintAsString) { if (_i == 0) { return "0"; } uint j = _i; uint len; while (j != 0) { len++; j /= 10; } bytes memory bstr = new bytes(len); uint k = len - 1; while (_i != 0) { bstr[k--] = byte(uint8(48 + _i % 10)); _i /= 10; } return string(bstr); } function append(string memory a, string memory b, string memory c, string memory d, string memory e) internal pure returns (string memory) { return string(abi.encodePacked(a, b, c, d, e)); } function checkEven(uint testNo) internal pure returns(bool){ uint remainder = testNo%2; if(remainder==0) return true; else return false; } } contract Owners is Context{ using SafeMath for uint256; struct Sowners { address account; uint8 flag; } uint256 internal _lastIndexSowners; mapping(uint256 => Sowners) internal _Sowners; mapping(address => uint256) internal _IDSownersIndex; uint256 internal _SownersCount; constructor () internal { _lastIndexSowners = 0; _SownersCount = 0; address msgSender = _msgSender(); addOwner( msgSender); } function getOwnersCount() public view returns (uint256) { return _SownersCount; } function OwnerExist(address account) public view returns (bool) { return _SownersExist( _IDSownersIndex[account]); } function SownersIndexExist(uint256 index) internal view returns (bool) { if(_SownersCount==0) return false; if(index < (_lastIndexSowners + 1) ) return true; return false; } function _SownersExist(uint256 SownersID)internal view returns (bool) { if(_Sowners[SownersID].flag == 1 ){ return true; } return false; } modifier onlyNewOwners(address account) { require(!this.OwnerExist(account), "Ow:!exist"); _; } modifier onlyOwnersExist(address account) { require(this.OwnerExist(account), "Ow:!exist"); _; } modifier onlySownersIndexExist(uint256 index) { require(SownersIndexExist(index), "Ow:!iexist"); _; } modifier onlyIsInOwners() { require(OwnerExist( _msgSender()) , "Own:!owners"); _; } event addNewInOwners(address account); function addOwner(address account) private returns(uint256){ _lastIndexSowners=_lastIndexSowners.add(1); _SownersCount= _SownersCount.add(1); _Sowners[_lastIndexSowners].account = account; _Sowners[_lastIndexSowners].flag = 1; _IDSownersIndex[account] = _lastIndexSowners; emit addNewInOwners(account); return _lastIndexSowners; } function newInOwners(address account ) public onlyIsInOwners onlyNewOwners(account) returns (uint256){ return addOwner( account); } event RemovedFromOwners(address account); function removeFromOwners(address account) public onlyIsInOwners onlyOwnersExist(account) { _Sowners[ _IDSownersIndex[account] ].flag = 2; _Sowners[ _IDSownersIndex[account] ].account=address(0); _SownersCount= _SownersCount.sub(1); emit RemovedFromOwners( account); } function getOwnerByIndex(uint256 index) public view returns( address) { if(!SownersIndexExist( index)) return address(0); Sowners memory p= _Sowners[ index ]; return ( p.account); } function getAllOwners() public view returns(uint256[] memory, address[] memory ) { uint256[] memory indexs=new uint256[](_SownersCount); address[] memory pACCs=new address[](_SownersCount); uint256 ind=0; for (uint32 i = 0; i < (_lastIndexSowners +1) ; i++) { Sowners memory p= _Sowners[ i ]; if(p.flag == 1 ){ indexs[ind]=i; pACCs[ind]=p.account; ind++; } } return (indexs, pACCs); } } contract Pausabled is Owners { bool internal _paused; modifier Active() { require(!isPaused(), "paused"); _; } function isPaused() public view returns (bool) { return _paused; } event Paused(bool paused); function _setPause(bool paused) internal virtual returns (bool) { _paused = paused; emit Paused(_paused); return true; } function setPause(bool paused) public virtual onlyIsInOwners returns (bool) { return _setPause(paused); } } contract Erc20Manager is Context { using SafeMath for uint256; struct E20 { address sc; uint8 flag; } uint256 internal _lastIndexE20s; mapping(uint256 => E20) internal _E20s; mapping(address => uint256) internal _IDE20sIndex; uint256 internal _E20Count; modifier onlyNewERC20(address sc) { require(!this.ERC20Exist(sc), "E2 Exist"); _; } modifier onlyERC20Exist(address sc) { require(this.ERC20Exist(sc), "E2 !Exist"); _; } modifier onlyERC20IndexExist(uint256 index) { require(this.ERC20IndexExist(index), "E2I !Exist"); _; } event NewERC20(address sc); event ERC20Removed(address sc); constructor() internal { _lastIndexE20s = 0; _E20Count = 0; } function hasContracts() external view returns (bool) { return (_E20Count > 0); } function getERC20Count() external view returns (uint256) { return _E20Count; } function getLastIndexERC20s() external view returns (uint256) { return _lastIndexE20s; } function ERC20Exist(address sc) public view returns (bool) { return _E20Exist(_IDE20sIndex[sc]); } function ERC20IndexExist(uint256 index) public view returns (bool) { return (index < (_lastIndexE20s + 1)); } function _E20Exist(uint256 E20ID) internal view returns (bool) { return (_E20s[E20ID].flag == 1); } function newERC20(address sc) internal onlyNewERC20(sc) returns (uint256) { _lastIndexE20s = _lastIndexE20s.add(1); _E20Count = _E20Count.add(1); _E20s[_lastIndexE20s].sc = sc; _E20s[_lastIndexE20s].flag = 1; _IDE20sIndex[sc] = _lastIndexE20s; emit NewERC20(sc); return _lastIndexE20s; } function removeERC20(address sc) internal onlyERC20Exist(sc) { _E20s[_IDE20sIndex[sc]].flag = 2; _E20s[_IDE20sIndex[sc]].sc = address(0); _E20Count = _E20Count.sub(1); emit ERC20Removed(sc); } function getERC20ByIndex(uint256 index) external view returns (address) { return _E20s[index].sc; } function getAllERC20() external view returns (uint256[] memory, address[] memory) { uint256[] memory indexs = new uint256[](_E20Count); address[] memory pACCs = new address[](_E20Count); uint256 ind = 0; for (uint32 i = 0; i < (_lastIndexE20s + 1); i++) { E20 memory p = _E20s[i]; if (p.flag == 1) { indexs[ind] = i; pACCs[ind] = p.sc; ind++; } } return (indexs, pACCs); } } contract StakeManager is Owners, ERC20 { using SafeMath for uint256; struct Stake { address account; bool autoCompound; uint8 flag; } uint256 internal _lastIndexStakes; mapping(uint256 => Stake) internal _Stakes; mapping(address => uint256) internal _IDStakesIndex; uint256 internal _StakeCount; modifier onlyNewStake(address account) { require(!this.StakeExist(account), "This Stake account exist"); _; } modifier onlyStakeExist(address account) { require(StakeExist(account), "This Stake account not exist"); _; } modifier onlyStakeIndexExist(uint256 index) { require(StakeIndexExist(index), "This Stake index not exist"); _; } event addNewStake(address account, uint256 amount); event StakeAdded(address account, uint256 oldAmount, uint256 newAmount); event StakeReNewed(address account, uint256 oldAmount, uint256 newAmount); event AutoCompoundChanged(address account, bool active); event StakeRemoved(address account); event AllStakeRemoved(); constructor(string memory name, string memory symbol) public ERC20(name, symbol) { _lastIndexStakes = 0; _StakeCount = 0; } function _transfer( address sender, address recipient, uint256 amount ) internal virtual override { require(false); } function getStakeCount() public view returns (uint256) { return _StakeCount; } function getLastIndexStakes() public view returns (uint256) { return _lastIndexStakes; } function StakeExist(address account) public view returns (bool) { return _StakeExist(_IDStakesIndex[account]); } function StakeIndexExist(uint256 index) public view returns (bool) { return (index < (_lastIndexStakes + 1)); } function _StakeExist(uint256 StakeID) internal view returns (bool) { return (_Stakes[StakeID].flag == 1); } function newStake(address account, uint256 amount) external onlyIsInOwners onlyNewStake(account) returns (uint256) { _lastIndexStakes = _lastIndexStakes.add(1); _StakeCount = _StakeCount.add(1); _Stakes[_lastIndexStakes].account = account; _Stakes[_lastIndexStakes].autoCompound = false; _Stakes[_lastIndexStakes].flag = 1; _IDStakesIndex[account] = _lastIndexStakes; if (amount > 0) { _mint(account, amount); } emit addNewStake(account, amount); return _lastIndexStakes; } function addToStake(address account, uint256 addAmount) public onlyIsInOwners onlyStakeExist(account) returns (uint256) { uint256 oldAmount = balanceOf(account); if (addAmount > 0) { _mint(account, addAmount); } emit StakeAdded(account, oldAmount, addAmount); return _IDStakesIndex[account]; } function renewStake(address account, uint256 newAmount) external onlyIsInOwners onlyStakeExist(account) returns (uint256) { uint256 oldAmount = balanceOf(account); if (oldAmount > 0) { _burn(account, oldAmount); } if (newAmount > 0) { _mint(account, newAmount); } emit StakeReNewed(account, oldAmount, newAmount); return _IDStakesIndex[account]; } function setAutoCompound(address account, bool active) public onlyIsInOwners onlyStakeExist(account) returns (uint256) { _Stakes[_IDStakesIndex[account]].autoCompound = active; emit AutoCompoundChanged( account, _Stakes[_IDStakesIndex[account]].autoCompound ); return _IDStakesIndex[account]; } function removeStake(address account) external onlyIsInOwners onlyStakeExist(account) { _Stakes[_IDStakesIndex[account]].flag = 2; _Stakes[_IDStakesIndex[account]].account = address(0); _Stakes[_IDStakesIndex[account]].autoCompound = false; uint256 bl = balanceOf(account); if (bl > 0) { _burn(account, bl); } _StakeCount = _StakeCount.sub(1); emit StakeRemoved(account); } function getAutoCompoundStatus(address account) public view returns (bool) { if (!StakeExist(account)) return false; Stake memory p = _Stakes[_IDStakesIndex[account]]; return p.autoCompound; } function getStake(address account) public view returns (uint256, bool) { if (!StakeExist(account)) return (0, false); Stake memory p = _Stakes[_IDStakesIndex[account]]; return (balanceOf(account), p.autoCompound); } function getStakeByIndex(uint256 index) public view returns ( address, uint256, bool, uint8 ) { if (!StakeIndexExist(index)) return (address(0), 0, false, 0); Stake memory p = _Stakes[index]; return (p.account, balanceOf(p.account), p.autoCompound, p.flag); } function getAllStake() public view returns ( uint256[] memory, address[] memory, uint256[] memory, bool[] memory ) { uint256[] memory indexs = new uint256[](_StakeCount); address[] memory pACCs = new address[](_StakeCount); uint256[] memory pAmounts = new uint256[](_StakeCount); bool[] memory pAuto = new bool[](_StakeCount); uint256 ind = 0; for (uint32 i = 0; i < (_lastIndexStakes + 1); i++) { Stake memory p = _Stakes[i]; if (p.flag == 1) { indexs[ind] = i; pACCs[ind] = p.account; pAmounts[ind] = balanceOf(p.account); pAuto[ind] = p.autoCompound; ind++; } } return (indexs, pACCs, pAmounts, pAuto); } function removeAllStake() external onlyIsInOwners returns (bool) { for (uint32 i = 0; i < (_lastIndexStakes + 1); i++) { _IDStakesIndex[_Stakes[i].account] = 0; address acc = _Stakes[i].account; _Stakes[i].flag = 0; _Stakes[i].account = address(0); _Stakes[i].autoCompound = false; uint256 bl = balanceOf(acc); if (bl > 0) { _burn(acc, bl); } } _lastIndexStakes = 0; _StakeCount = 0; emit AllStakeRemoved(); return true; } } interface IWStaked{ function NotifyAddStake(address account, uint256 amount) external returns(bool); function NotifyWithdrawFunds(address account, uint256 amount) external returns(uint256); function NotifyActiveChanged(bool activeStatus) external returns(bool); function StakeExist(address account) external view returns (bool) ; function setAutoCompound(address account, bool active) external returns(uint256); function addToStake(address account, uint256 addAmount) external returns(uint256); function newStake(address account,uint256 amount ) external returns (uint256); function getStake(address account) external view returns( uint256 ,bool); function removeStake(address account) external; function renewStake(address account, uint256 newAmount) external returns(uint256); function getStakeCount() external view returns(uint256) ; function getLastIndexStakes() external view returns (uint256) ; function getStakeByIndex(uint256 index) external view returns(address, uint256,bool,uint8) ; function getAutoCompoundStatus(address account) external view returns(bool); function removeAllStake() external returns(bool); function balanceOf(address account) external view returns(uint256) ; } interface IInvestable{ function getFreezeCount() external view returns(uint256) ; function getLastIndexFreezes() external view returns(uint256); function FreezeExist(address account) external view returns(bool); function FreezeIndexExist(uint256 index) external view returns(bool); function newFreeze(address account,uint256 amount,uint256 date ) external returns(uint256); function removeFreeze(address account) external; function getFreeze(address account) external view returns( uint256 , uint256 , uint256 ); function getFreezeByIndex(uint256 index) external view returns( uint256 , uint256 , uint256 ); function getAllFreeze() external view returns(uint256[] memory, address[] memory ,uint256[] memory , uint256[] memory , uint256[] memory ); function updateFund(address account,uint256 withdraw) external returns(bool); function canWithdrawFunds(address account,uint256 withdraw,uint256 currentFund) external view returns(bool); function howMuchCanWithdraw(address account,uint256 currentFund) external view returns(uint256); }








contract WOOPStake is Owners, Pausabled, Erc20Manager, ReentrancyGuard {
    using SafeMath for uint256;
    struct Stake {
        address account;
        uint256 bal;
        bool autoCompound;
        uint8 flag;  
    }
    struct processRewardInfo {
        uint256 remainder;
        uint256 woopsRewards;
        uint256 dealed;
        address me;
        bool resp;
    }
    struct Stadistic {
        uint256 ind;
        uint256 funds;
        uint256 rews;
        uint256 rewsCOIN;
        uint256 autocs;
    }
    address internal _remainder;
    address internal _woopERC20;
    uint256 internal _distributedCOIN;
    IInvestable internal _inv;
    IWStaked internal _stakes;
    address internal _investable;
    address internal _stakeable;
    uint256 _factor;
    mapping(address => mapping(address => uint256)) private _rewards;
    mapping(address => uint256) private _rewardsCOIN;
    mapping(address => uint256) private _distributeds;
    modifier IhaveEnoughTokens(address sc, uint256 token_amount) {
        uint256 amount = getMyTokensBalance(sc);
        require(token_amount <= amount, "-tk");
        _;
    }
    modifier IhaveEnoughCoins(uint256 coins) {
        uint256 amount = getMyCoinBalance();
        require(coins <= amount, "-coin");
        _;
    }
    modifier hasApprovedTokens(
        address sc,
        address sender,
        uint256 token_amount
    ) {
        IERC20 _token = IERC20(sc);
        require(
            _token.allowance(sender, address(this)) >= token_amount,
            "!aptk"
        );  
        _;
    }
    modifier ProviderHasToken(address sc, uint256 amount) {
        uint256 total = calcTotalRewards(amount);
        require(total <= getTokensBalanceOf(sc, _msgSender()), "WOO:tk-");
        _;
    }
    modifier IhaveAprovedRewardTokens(address sc, uint256 amount) {
        uint256 total = calcTotalRewards(amount);
        IERC20 _token = IERC20(sc);
        require(
            _token.allowance(_msgSender(), address(this)) >= total,
            "WOO:-apt"
        );
        _;
    }
    modifier Solvency(address sc) {
        bool isSolvency;
        uint256 solvent;
        (isSolvency, solvent) = getSolvency(sc);
        require(isSolvency, "WO:sol!");
        _;
    }
    modifier SolvencyCOIN() {
        bool isSolvency;
        uint256 solvent;
        (isSolvency, solvent) = getSolvencyCOIN();
        require(isSolvency, "WO:sol!");
        _;
    }
    event RewardedCOIN(address account, uint256 reward);
    event Rewarded(address sc, address account, uint256 reward);
    event CoinReceived(uint256 coins);
    event FactorChanged(uint256 oldf, uint256 newf);
    event DistributedReseted(address sc, uint256 old);
    event DistributedCOINReseted(uint256 old);
    event RemaninderAccChanged(address old, address newr);
    event ERC20WOOPChanged(address old, address newr);
    event VestingChanged(address old, address newi);
    event StakeAddrChanged(address old, address news);
    event WithdrawFunds(address account, uint256 amount, uint256 remainder);
    event RewardWithdrawed(
        address sc,
        address account,
        uint256 amount,
        uint256 remainder
    );
    event RewardToCompound(address account, uint256 amount);
    event RewardCOINWithdrawed(
        address account,
        uint256 amount,
        uint256 remainder
    );
    event InsuficientRewardFund(address sc, address account);
    event NewLeftover(address sc, address account, uint256 leftover);
    event InsuficientRewardFundCOIN(address account);
    event NewLeftoverCOIN(address account, uint256 leftover);
    event StakeClosed(
        uint256 csc,
        uint256 stakes,
        uint256 totFunds,
        uint256 totRew
    );
    constructor(
        address remAcc,
        address woopERC20,
        address inv,
        address stake
    ) public {
        _paused = false;
        _remainder = remAcc;
        _factor = 100000000;
        _distributedCOIN = 0;
        _woopERC20 = woopERC20;
        _investable = inv;
        _inv = IInvestable(inv);
        _stakeable = stake;
        _stakes = IWStaked(stake);
    }
    function _dorewardCOIN(address account, uint256 reward) internal {
        require(account != address(0), "WO:0addr");
        _rewardsCOIN[account] = reward;
        emit RewardedCOIN(account, reward);
    }
    function rewardedCOIN(address account) public view returns (uint256) {
        return _rewardsCOIN[account];
    }
    function _rewardCOIN(address account, uint256 amount)
        internal
        returns (bool)
    {
        _dorewardCOIN(account, amount);
        return true;
    }
    function _increaseRewardsCOIN(address account, uint256 addedValue)
        internal
        returns (bool)
    {
        _dorewardCOIN(account, _rewardsCOIN[account].add(addedValue));
        return true;
    }
    function _decreaseRewardsCOIN(address account, uint256 subtractedValue)
        internal
        returns (bool)
    {
        _dorewardCOIN(
            account,
            _rewardsCOIN[account].sub(subtractedValue, "WO:-0")
        );
        return true;
    }
    function _doreward(
        address sc,
        address account,
        uint256 reward
    ) internal {
        require(sc != address(0), "WO:0addr");
        require(account != address(0), "WO:0addr");
        _rewards[sc][account] = reward;
        emit Rewarded(sc, account, reward);
    }
    function rewarded(address sc, address account)
        public
        view
        returns (uint256)
    {
        return _rewards[sc][account];
    }
    function _reward(
        address sc,
        address account,
        uint256 amount
    ) internal returns (bool) {
        _doreward(sc, account, amount);
        return true;
    }
    function _increaseRewards(
        address sc,
        address account,
        uint256 addedValue
    ) internal returns (bool) {
        _doreward(sc, account, _rewards[sc][account].add(addedValue));
        return true;
    }
    function _decreaseRewards(
        address sc,
        address account,
        uint256 subtractedValue
    ) internal returns (bool) {
        _doreward(
            sc,
            account,
            _rewards[sc][account].sub(subtractedValue, "WO:-0")
        );
        return true;
    }
    receive() external payable {
        _processRewardCOIN(msg.value);
        emit CoinReceived(msg.value);
    }
    fallback() external payable {
    }
    function getMyCoinBalance() public view returns (uint256) {
        address payable self = address(this);
        uint256 bal = self.balance;
        return bal;
    }
    function getMyTokensBalance(address sc) public view returns (uint256) {
        IERC20 _token = IERC20(sc);
        return _token.balanceOf(address(this));
    }
    function getTokensBalanceOf(address sc, address account)
        public
        view
        returns (uint256)
    {
        IERC20 _token = IERC20(sc);
        return _token.balanceOf(account);
    }
    function addErc20STK(address sc) public onlyIsInOwners returns (bool) {
        newERC20(sc);
        return true;
    }
    function removeErc20STK(address sc) public onlyIsInOwners returns (bool) {
        removeERC20(sc);
        return true;
    }
    function setFactor(uint256 newf) public onlyIsInOwners {
        require(newf <= 1000000000, ">lim");
        emit FactorChanged(_factor, newf);
        _factor = newf;
    }
    function getFactor() public view returns (uint256) {
        return _factor;
    }
    function getfractionUnit() public view returns (uint256) {
        return uint256(1000000000000000000000000000).div(_factor);
    }
    function getDistributed(address sc) public view returns (uint256) {
        return _distributeds[sc];
    }
    function resetDistributed(address sc) public onlyIsInOwners returns (bool) {
        uint256 old = _distributeds[sc];
        _distributeds[sc] = 0;
        emit DistributedReseted(sc, old);
        return true;
    }
    function getDistributedCOIN() public view returns (uint256) {
        return _distributedCOIN;
    }
    function resetDistributedCOIN() public onlyIsInOwners returns (bool) {
        uint256 old = _distributedCOIN;
        _distributedCOIN = 0;
        emit DistributedCOINReseted(old);
        return true;
    }
    function getRemaninderAcc() public view returns (address) {
        return _remainder;
    }
    function setRemaniderAcc(address newr)
        public
        onlyIsInOwners
        returns (bool)
    {
        require(newr != address(0), "!0ad");
        address old = _remainder;
        _remainder = newr;
        emit RemaninderAccChanged(old, newr);
        return true;
    }
    function getERC20WOOP() public view returns (address) {
        return _woopERC20;
    }
    function setERC20WOOP(address newr) public onlyIsInOwners returns (bool) {
        require(newr != address(0), "!0ad");
        address old = _woopERC20;
        _woopERC20 = newr;
        emit ERC20WOOPChanged(old, newr);
        return true;
    }
    function getVesting() public view returns (address) {
        return _investable;
    }
    function setVesting(address newi) public onlyIsInOwners returns (bool) {
        require(newi != address(0), "!0ad");
        address old = _investable;
        _investable = newi;
        _inv = IInvestable(newi);
        emit VestingChanged(old, newi);
        return true;
    }
    function getStakeAddr() public view returns (address) {
        return _stakeable;
    }
    function setStakeAddr(address news) public onlyIsInOwners returns (bool) {
        require(news != address(0), "!0ad");
        address old = _stakeable;
        _stakeable = news;
        _stakes = IWStaked(news);
        emit StakeAddrChanged(old, news);
        return true;
    }
    function setMyCompoundStatus(bool status)
        public
        nonReentrant
        returns (bool)
    {
        require(_stakes.StakeExist(_msgSender()), "WO:!");
        _stakes.setAutoCompound(_msgSender(), status);
        if (status == true)
            _compoundReward(_msgSender(), rewarded(_woopERC20, _msgSender()));
        return true;
    }
    function addStake(uint256 amount)
        public
        Active
        hasApprovedTokens(_woopERC20, _msgSender(), amount)
        returns (bool)
    {
        require(amount >= getfractionUnit(), "WO:-am");
        IERC20 _token = IERC20(_woopERC20);
        require(
            _token.transferFrom(_msgSender(), address(this), amount),
            "WO:-etf"
        );
        require(_addStake(_msgSender(), amount), "WO:eas");
        return true;
    }
    function _addStake(address account, uint256 amount)
        internal
        Active
        returns (bool)
    {
        if (!_stakes.StakeExist(account)) {
            _stakes.newStake(account, amount);
        } else {
            _stakes.addToStake(account, amount);
        }
        return true;
    }
    function _withdrawFunds(address account, uint256 amount)
        internal
        Active
        returns (uint256)
    {
        require(_stakes.StakeExist(account), "WO:!");
        uint256 fund;
        bool autoC;
        (fund, autoC) = _stakes.getStake(account);
        require(amount <= fund, "WO:eef");
        uint256 remainder = fund.sub(amount);
        if (remainder == 0) {
            _stakes.removeStake(account);
        } else {
            _stakes.renewStake(account, remainder);
        }
        emit WithdrawFunds(account, amount, remainder);
        return amount;
    }
    function withdrawFunds(uint256 amount)
        public
        Active
        nonReentrant
        returns (bool)
    {
        require(_stakes.StakeExist(_msgSender()), "WO:!");
        require(
            _inv.canWithdrawFunds(
                _msgSender(),
                amount,
                _stakes.balanceOf(_msgSender())
            ),
            "WO:!i"
        );
        IERC20 _token = IERC20(_woopERC20);
        require(_token.transfer(_msgSender(), amount), "WO:ewf");
        _withdrawFunds(_msgSender(), amount);
        _inv.updateFund(_msgSender(), amount);
        return true;
    }
    function _withdrawReward(
        address sc,
        address account,
        uint256 amount
    ) internal Active nonReentrant returns (uint256) {
        IERC20 _token = IERC20(sc);
        uint256 rew = rewarded(sc, account);
        require(amount <= rew, "WO:amew");
        require(amount <= getMyTokensBalance(sc), "WO:-tk");
        require(_token.transfer(account, amount));
        uint256 remainder = rew.sub(amount);
        _doreward(sc, account, remainder);
       emit RewardWithdrawed(sc, account, amount, remainder);
        return amount;
    }
    function _compoundReward(address account, uint256 amount)
        internal
        Active
        returns (uint256)
    {
        uint256 rew = rewarded(_woopERC20, account);
        require(amount <= rew, "WO: am>w");
        require(amount <= getMyTokensBalance(_woopERC20), "WO:-tk");
        uint256 remainder = rew.sub(amount);
        _doreward(_woopERC20, account, remainder);
        _stakes.addToStake(account, amount);
        emit RewardToCompound(account, amount);
        return amount;
    }
    function WithdrawReward(address sc, uint256 amount)
        public
        Active
        returns (bool)
    {
        _withdrawReward(sc, _msgSender(), amount);
        return true;
    }
    function CompoundReward(uint256 amount)
        public
        Active
        nonReentrant
        returns (bool)
    {
        _compoundReward(_msgSender(), amount);
        return true;
    }
    function _withdrawRewardCOIN(address account, uint256 amount)
        internal
        Active
        nonReentrant
        returns (uint256)
    {
        uint256 rew = rewardedCOIN(account);
        require(amount <= rew, "WO:am++");
        require(amount <= getMyCoinBalance(), "WO:tk-");
        address payable acc = address(uint160(address(account)));
        acc.transfer(amount);
        uint256 remainder = rew.sub(amount);
        _dorewardCOIN(account,remainder);
        emit RewardCOINWithdrawed(account, amount, remainder);
        return amount;
    }
    function WithdrawRewardCOIN(uint256 amount) public Active returns (bool) {
        _withdrawRewardCOIN(_msgSender(), amount);
        return true;
    }
    function getCalcRewardAmount(address account, uint256 amount)
        public
        view
        returns (uint256, uint256)
    {
        if (!_stakes.StakeExist(account)) return (0, 0);
        uint256 fund = 0;
        bool autoC;
        (fund, autoC) = _stakes.getStake(account);
        if (fund < getfractionUnit()) return (0, 0);
        uint256 factor = fund.div(getfractionUnit());
        if (factor < 1) return (0, 0);
        uint256 remainder = fund.sub(factor.mul(getfractionUnit()));
        uint256 woopsRewards = calcReward(amount, factor);
        if (woopsRewards < 1) return (0, 0);
        return (woopsRewards, remainder);
    }
    function calcReward(uint256 amount, uint256 factor)
        public
        view
        returns (uint256)
    {
        return amount.mul(factor).div(_factor);
    }
    function calcTotalRewards(uint256 amount) public view returns (uint256) {
        uint256 remainder;
        uint256 woopsRewards;
        uint256 ind = 0;
        uint256 total = 0;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                (woopsRewards, remainder) = getCalcRewardAmount(
                    p.account,
                    amount
                );
                if (woopsRewards > 0) {
                    total = total.add(woopsRewards);
                }
                ind++;
            }
        }
        return total;
    }
    function _processReward_1(
        IERC20 _token,
        address account,
        uint256 amount
    ) internal returns (bool) {
        require(_token.transferFrom(account, address(this), amount), "WO:etr");
        return true;
    }
    function _processReward_2(address sc, uint256 amount)
        internal
        returns (uint256)
    {
        processRewardInfo memory slot;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                (slot.woopsRewards, slot.remainder) = getCalcRewardAmount(
                    p.account,
                    amount
                );
                if (slot.woopsRewards > 0) {
                    if (
                        _stakes.getAutoCompoundStatus(p.account) &&
                        sc == _woopERC20
                    ) {
                        _stakes.addToStake(p.account, slot.woopsRewards);
                    } else {
                        _increaseRewards(sc, p.account, slot.woopsRewards);
                    }
                    slot.dealed = slot.dealed.add(slot.woopsRewards);
                } else {
                    emit InsuficientRewardFund(sc, p.account);
                }
            }
        }  
        _distributeds[sc] = _distributeds[sc].add(slot.dealed);
        return slot.dealed;
    }
    function processReward(address sc, uint256 amount)
        public
        nonReentrant
        Active
        hasApprovedTokens(sc, _msgSender(), amount)
        ProviderHasToken(sc, amount)
        returns (bool)
    {
        if (!ERC20Exist(sc)) {
            newERC20(sc);
        }
        processRewardInfo memory slot;
        IERC20 _token = IERC20(sc);
        _processReward_1(_token, _msgSender(), amount);
        slot.dealed = _processReward_2(sc, amount);
        uint256 leftover = amount.sub(slot.dealed);
        if (leftover > 0) {
            require(_token.transfer(_remainder, leftover), "WO:trf");
            emit NewLeftover(sc, _remainder, leftover);
        }
        return true;
    }
    function _processReward_2COIN(uint256 amount) internal returns (uint256) {
        processRewardInfo memory slot;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                (slot.woopsRewards, slot.remainder) = getCalcRewardAmount(
                    p.account,
                    amount
                );
                if (slot.woopsRewards > 0) {
                    _increaseRewardsCOIN(p.account, slot.woopsRewards);
                    slot.dealed = slot.dealed.add(slot.woopsRewards);
                } else {
                    emit InsuficientRewardFundCOIN(p.account);
                }
            }
        }  
        return slot.dealed;
    }
    function _processRewardCOIN(uint256 amount)
        internal
        nonReentrant
        Active
        returns (bool)
    {
        processRewardInfo memory slot;
        address payable nrem = address(uint160(_remainder));
        slot.dealed = _processReward_2COIN(amount);
        _distributedCOIN = _distributedCOIN.add(slot.dealed);
        uint256 leftover = amount.sub(slot.dealed);
        if (leftover > 0) {
            nrem.transfer(leftover);
            emit NewLeftoverCOIN(_remainder, leftover);
        }
        return true;
    }
    function closeStakes() public onlyIsInOwners nonReentrant returns (bool) {
        uint256 totRew = 0;
        uint256 toSC = _lastIndexE20s + 1;
        for (uint32 i = 0; i < (_lastIndexE20s + 1); i++) {
            E20 memory p = _E20s[i];
            if (p.flag == 1) {
                totRew = totRew.add(_withdrawAllrewards(p.sc));
            }
        }
        totRew = totRew.add(_withdrawAllrewardsCOIN());
        uint256 fund;
        bool autoC;
        uint256 funds = 0;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                (fund, autoC) = _stakes.getStake(p.account);
                _withdrawFunds(p.account, fund);
                funds = funds.add(fund);
            }
        }
        setPause(true);
        _stakes.removeAllStake();
        emit StakeClosed(toSC, (last + 1), funds, totRew);
        return true;
    }
    function _withdrawAllrewardsCOIN()
        internal
        SolvencyCOIN()
        nonReentrant
        returns (uint256)
    {
        uint256 total = 0;
        uint256 rew = 0;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                rew = rewardedCOIN(p.account);
                if (rew > 0) {
                    _withdrawRewardCOIN(p.account, rew);
                    total = total.add(rew);
                }
            }
        }
        uint256 eth_reserve = address(this).balance;
        if (eth_reserve > 0) {
            address payable ow = address(uint160(_remainder));
            ow.transfer(eth_reserve);
        }
        return total;
    }
    function _withdrawAllrewards(address sc)
        internal
        Solvency(sc)
        returns (uint256)
    {
        uint256 total = 0;
        uint256 rew = 0;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                rew = rewarded(sc, p.account);
                if (rew > 0) {
                    _withdrawReward(sc, p.account, rew);
                    total = total.add(rew);
                }
            }
        }
        IERC20 _token = IERC20(sc);
        uint256 token_reserve = _token.balanceOf(address(this));
        if (token_reserve > 0) {
            require(_token.transfer(_remainder, token_reserve), "WO:trf");
        }
        return total;
    }
    function getSolvencyCOIN() public view returns (bool, uint256) {
        uint256 ind = 0;
        uint256 funds = 0;
        uint256 rews = 0;
        uint256 rewsc = 0;
        uint256 autos = 0;
        (ind, funds, rews, rewsc, autos) = getStatistics(_woopERC20);
        uint256 coins = getMyCoinBalance();
        if (coins < rewsc) {
            return (false, rewsc - coins);
        } else {
            return (true, coins - rewsc);
        }
    }
    function getSolvency(address sc) public view returns (bool, uint256) {
        Stadistic memory s;
        (s.ind, s.funds, s.rews, , ) = getStatistics(sc);
        uint256 tokens = getMyTokensBalance(sc);
        uint256 tot = s.funds + s.rews;
        if (tokens < tot) {
            return (false, tot - tokens);
        } else {
            return (true, tokens - tot);
        }
    }
    function getStatistics(address sc)
        public
        view
        returns (
            uint256,
            uint256,
            uint256,
            uint256,
            uint256
        )
    {
        uint256 fund;
        bool autoC;
        Stadistic memory s;
        Stake memory p;
        uint256 last = _stakes.getLastIndexStakes();
        for (uint256 i = 0; i < (last + 1); i++) {
            (p.account, p.bal, p.autoCompound, p.flag) = _stakes
                .getStakeByIndex(i);
            if (p.flag == 1) {
                (fund, autoC) = _stakes.getStake(p.account);
                if (sc == _woopERC20) {
                    s.funds = s.funds.add(fund);
                }
                fund = rewarded(sc, p.account);
                s.rews = s.rews.add(fund);
                fund = rewardedCOIN(p.account);
                s.rewsCOIN = s.rewsCOIN.add(fund);
                if (autoC) {
                    s.autocs++;
                }
                s.ind++;
            }
        }
        return (s.ind, s.funds, s.rews, s.rewsCOIN, s.autocs);
    }
}