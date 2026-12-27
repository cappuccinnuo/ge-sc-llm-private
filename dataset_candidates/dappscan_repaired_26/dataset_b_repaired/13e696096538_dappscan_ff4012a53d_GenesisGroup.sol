pragma solidity 0.6.2;
pragma experimental ABIEncoderV2;
abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } contract ERC20 is Context, IERC20 { using SafeMath for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; constructor (string memory name_, string memory symbol_) public { _name = name_; _symbol = symbol_; _decimals = 18; } function name() public view virtual returns (string memory) { return _name; } function symbol() public view virtual returns (string memory) { return _symbol; } function decimals() public view virtual returns (uint8) { return _decimals; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal virtual { _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } } abstract contract ERC20Burnable is Context, ERC20 { using SafeMath for uint256; function burn(uint256 amount) public virtual { _burn(_msgSender(), amount); } function burnFrom(address account, uint256 amount) public virtual { uint256 decreasedAllowance = allowance(account, _msgSender()).sub(amount, "ERC20: burn amount exceeds allowance"); _approve(account, _msgSender(), decreasedAllowance); _burn(account, amount); } } library SafeMathCopy { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } }   library Decimal { using SafeMathCopy for uint256; uint256 private constant BASE = 10**18; struct D256 { uint256 value; } function zero() internal pure returns (D256 memory) { return D256({ value: 0 }); } function one() internal pure returns (D256 memory) { return D256({ value: BASE }); } function from( uint256 a ) internal pure returns (D256 memory) { return D256({ value: a.mul(BASE) }); } function ratio( uint256 a, uint256 b ) internal pure returns (D256 memory) { return D256({ value: getPartial(a, BASE, b) }); } function add( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.add(b.mul(BASE)) }); } function sub( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.mul(BASE)) }); } function sub( D256 memory self, uint256 b, string memory reason ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.mul(BASE), reason) }); } function mul( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.mul(b) }); } function div( D256 memory self, uint256 b ) internal pure returns (D256 memory) { return D256({ value: self.value.div(b) }); } function pow( D256 memory self, uint256 b ) internal pure returns (D256 memory) { if (b == 0) { return from(1); } D256 memory temp = D256({ value: self.value }); for (uint256 i = 1; i < b; i++) { temp = mul(temp, self); } return temp; } function add( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: self.value.add(b.value) }); } function sub( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.value) }); } function sub( D256 memory self, D256 memory b, string memory reason ) internal pure returns (D256 memory) { return D256({ value: self.value.sub(b.value, reason) }); } function mul( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: getPartial(self.value, b.value, BASE) }); } function div( D256 memory self, D256 memory b ) internal pure returns (D256 memory) { return D256({ value: getPartial(self.value, BASE, b.value) }); } function equals(D256 memory self, D256 memory b) internal pure returns (bool) { return self.value == b.value; } function greaterThan(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) == 2; } function lessThan(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) == 0; } function greaterThanOrEqualTo(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) > 0; } function lessThanOrEqualTo(D256 memory self, D256 memory b) internal pure returns (bool) { return compareTo(self, b) < 2; } function isZero(D256 memory self) internal pure returns (bool) { return self.value == 0; } function asUint256(D256 memory self) internal pure returns (uint256) { return self.value.div(BASE); } function getPartial( uint256 target, uint256 numerator, uint256 denominator ) private pure returns (uint256) { return target.mul(numerator).div(denominator); } function compareTo( D256 memory a, D256 memory b ) private pure returns (uint256) { if (a.value == b.value) { return 1; } return a.value > b.value ? 2 : 0; } }   interface IGenesisGroup { event Purchase(address indexed _to, uint _value); event Redeem(address indexed _to, uint _amountIn, uint _amountFei, uint _amountTribe); event Commit(address indexed _from, address indexed _to, uint _amount); event Launch(uint _timestamp); function purchase(address to, uint value) external payable; function redeem(address to) external; function commit(address from, address to, uint amount) external; function launch() external; function getAmountOut(uint amountIn, bool inclusive) external view returns (uint feiAmount, uint tribeAmount); function isAtMaxPrice() external view returns(bool); }   interface IDOInterface { event Deploy(uint _amountFei, uint _amountTribe); function deploy(Decimal.D256 calldata feiRatio) external; function swapFei(uint amountFei) external returns(uint); } library SafeMath32 { function add(uint32 a, uint32 b) internal pure returns (uint32) { uint32 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint32 a, uint32 b) internal pure returns (uint32) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint32 a, uint32 b, string memory errorMessage) internal pure returns (uint32) { require(b <= a, errorMessage); uint32 c = a - b; return c; } } library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } function toUint256(int256 value) internal pure returns (uint256) { require(value >= 0, "SafeCast: value must be positive"); return uint256(value); } function toInt128(int256 value) internal pure returns (int128) { require(value >= -2**127 && value < 2**127, "SafeCast: value doesn\'t fit in 128 bits"); return int128(value); } function toInt64(int256 value) internal pure returns (int64) { require(value >= -2**63 && value < 2**63, "SafeCast: value doesn\'t fit in 64 bits"); return int64(value); } function toInt32(int256 value) internal pure returns (int32) { require(value >= -2**31 && value < 2**31, "SafeCast: value doesn\'t fit in 32 bits"); return int32(value); } function toInt16(int256 value) internal pure returns (int16) { require(value >= -2**15 && value < 2**15, "SafeCast: value doesn\'t fit in 16 bits"); return int16(value); } function toInt8(int256 value) internal pure returns (int8) { require(value >= -2**7 && value < 2**7, "SafeCast: value doesn\'t fit in 8 bits"); return int8(value); } function toInt256(uint256 value) internal pure returns (int256) { require(value < 2**255, "SafeCast: value doesn't fit in an int256"); return int256(value); } }   abstract contract Timed { using SafeCast for uint; using SafeMath32 for uint32; uint32 public startTime; uint32 public duration; constructor(uint32 _duration) public { duration = _duration; } function isTimeEnded() public view returns (bool) { return remainingTime() == 0; } function remainingTime() public view returns (uint32) { return duration.sub(timestamp()); } function timestamp() public view returns (uint32) { uint32 d = duration; uint32 t = SafeMath32.sub(now.toUint32(), startTime); return t > d ? d : t; } function _initTimed() internal { startTime = now.toUint32(); } } interface IFei is IERC20 { event Minting(address indexed _to, address indexed _minter, uint _amount); event Burning(address indexed _to, address indexed _burner, uint _amount); event IncentiveContractUpdate(address indexed _incentivized, address indexed _incentiveContract); function burn(uint amount) external; function burnFrom(address account, uint amount) external; function mint(address account, uint amount) external; function setIncentiveContract(address account, address incentive) external; function incentiveContract(address account) external view returns(address); }   interface IPermissions { function createRole(bytes32 role, bytes32 adminRole) external; function grantMinter(address minter) external; function grantBurner(address burner) external; function grantPCVController(address pcvController) external; function grantGovernor(address governor) external; function grantRevoker(address revoker) external; function revokeMinter(address minter) external; function revokeBurner(address burner) external; function revokePCVController(address pcvController) external; function revokeGovernor(address governor) external; function revokeRevoker(address revoker) external; function revokeOverride(bytes32 role, address account) external; function isBurner(address _address) external view returns (bool); function isMinter(address _address) external view returns (bool); function isGovernor(address _address) external view returns (bool); function isRevoker(address _address) external view returns (bool); function isPCVController(address _address) external view returns (bool); }   interface ICore is IPermissions { event FeiUpdate(address indexed _fei); event TribeAllocation(address indexed _to, uint _amount); event GenesisPeriodComplete(uint _timestamp); function setFei(address token) external; function setGenesisGroup(address _genesisGroup) external; function allocateTribe(address to, uint amount) external; function completeGenesisGroup() external; function fei() external view returns (IFei); function tribe() external view returns (IERC20); function genesisGroup() external view returns(address); function hasGenesisGroupCompleted() external view returns(bool); }   interface ICoreRef { event CoreUpdate(address indexed _core); function setCore(address core) external; function core() external view returns (ICore); function fei() external view returns (IFei); function tribe() external view returns (IERC20); function feiBalance() external view returns(uint); function tribeBalance() external view returns(uint); }   abstract contract CoreRef is ICoreRef { ICore private _core; constructor(address core) public { _core = ICore(core); } modifier ifMinterSelf() { if (_core.isMinter(address(this))) { _; } } modifier ifBurnerSelf() { if (_core.isBurner(address(this))) { _; } } modifier onlyMinter() { require(_core.isMinter(msg.sender), "CoreRef: Caller is not a minter"); _; } modifier onlyBurner() { require(_core.isBurner(msg.sender), "CoreRef: Caller is not a burner"); _; } modifier onlyPCVController() { require(_core.isPCVController(msg.sender), "CoreRef: Caller is not a PCV controller"); _; } modifier onlyGovernor() { require(_core.isGovernor(msg.sender), "CoreRef: Caller is not a governor"); _; } modifier onlyFei() { require(msg.sender == address(fei()), "CoreRef: Caller is not FEI"); _; } modifier onlyGenesisGroup() { require(msg.sender == _core.genesisGroup(), "CoreRef: Caller is not GenesisGroup"); _; } modifier postGenesis() { require(_core.hasGenesisGroupCompleted(), "CoreRef: Still in Genesis Period"); _; } function setCore(address core) external override onlyGovernor { _core = ICore(core); emit CoreUpdate(core); } function core() public view override returns(ICore) { return _core; } function fei() public view override returns(IFei) { return _core.fei(); } function tribe() public view override returns(IERC20) { return _core.tribe(); } function feiBalance() public view override returns (uint) { return fei().balanceOf(address(this)); } function tribeBalance() public view override returns (uint) { return tribe().balanceOf(address(this)); } function _burnFeiHeld() internal { fei().burn(feiBalance()); } function _mintFei(uint amount) internal { fei().mint(address(this), amount); } }   interface IPool { event Claim(address indexed _from, address indexed _to, uint _amountReward); event Deposit(address indexed _from, address indexed _to, uint _amountStaked); event Withdraw(address indexed _from, address indexed _to, uint _amountStaked, uint _amountReward); function claim(address from, address to) external returns(uint); function deposit(address to, uint amount) external; function withdraw(address to) external returns(uint amountStaked, uint amountReward); function init() external; function rewardToken() external view returns(IERC20); function totalReward() external view returns (uint); function redeemableReward(address account) external view returns(uint amountReward, uint amountPool); function releasedReward() external view returns (uint); function unreleasedReward() external view returns (uint); function rewardBalance() external view returns (uint); function claimedRewards() external view returns(uint128); function stakedToken() external view returns(IERC20); function totalStaked() external view returns(uint128); function stakedBalance(address account) external view returns(uint); }   interface IOracle { event KillSwitchUpdate(bool _killSwitch); event Update(uint _peg); function update() external returns (bool); function setKillSwitch(bool _killSwitch) external; function read() external view returns (Decimal.D256 memory, bool); function killSwitch() external view returns (bool); }   interface IBondingCurve { event ScaleUpdate(uint _scale); event BufferUpdate(uint _buffer); event Purchase(address indexed _to, uint _amountIn, uint _amountOut); event Allocate(address indexed _caller, uint _amount); function purchase(address to, uint amountIn) external payable returns (uint amountOut); function allocate() external; function setBuffer(uint _buffer) external; function setScale(uint _scale) external; function setAllocation(address[] calldata pcvDeposits, uint[] calldata ratios) external; function getCurrentPrice() external view returns(Decimal.D256 memory); function getAveragePrice(uint amountIn) external view returns (Decimal.D256 memory); function getAmountOut(uint amountIn) external view returns (uint amountOut); function scale() external view returns (uint); function atScale() external view returns (bool); function buffer() external view returns(uint); function totalPurchased() external view returns(uint); function getTotalPCVHeld() external view returns(uint); function incentiveAmount() external view returns(uint); }   interface IBondingCurveOracle is IOracle { function init(Decimal.D256 calldata initialPeg) external; function uniswapOracle() external returns(IOracle); function bondingCurve() external returns(IBondingCurve); }








contract GenesisGroup is IGenesisGroup, CoreRef, ERC20, ERC20Burnable, Timed {
	using Decimal for Decimal.D256;
	IBondingCurve private bondingcurve;
	IBondingCurveOracle private bondingCurveOracle;
	IPool private pool;
	IDOInterface private ido;
	uint private exchangeRateDiscount;
	mapping(address => uint) public committedFGEN;
	uint public totalCommittedFGEN;
	uint public totalCommittedTribe;
	Decimal.D256 public maxGenesisPrice;
	constructor(
		address _core, 
		address _bondingcurve,
		address _ido,
		address _oracle,
		address _pool,
		uint32 _duration,
		uint _maxPriceBPs,
		uint _exchangeRateDiscount
	) public
		CoreRef(_core)
		ERC20("Fei Genesis Group", "FGEN")
		Timed(_duration)
	{
		bondingcurve = IBondingCurve(_bondingcurve);
		exchangeRateDiscount = _exchangeRateDiscount;
		ido = IDOInterface(_ido);
		fei().approve(_ido, uint(-1));
		pool = IPool(_pool);
		bondingCurveOracle = IBondingCurveOracle(_oracle);
		_initTimed();
		maxGenesisPrice = Decimal.ratio(_maxPriceBPs, 10000);
	}
	modifier onlyGenesisPeriod() {
		require(!isTimeEnded(), "GenesisGroup: Not in Genesis Period");
		_;
	}
	function purchase(address to, uint value) external override payable onlyGenesisPeriod {
		require(msg.value == value, "GenesisGroup: value mismatch");
		require(value != 0, "GenesisGroup: no value sent");
		_mint(to, value);
		emit Purchase(to, value);
	}
	function commit(address from, address to, uint amount) external override onlyGenesisPeriod {
		burnFrom(from, amount);
		committedFGEN[to] = amount;
		totalCommittedFGEN += amount;
		emit Commit(from, to, amount);
	}
	function redeem(address to) external override {
		(uint feiAmount, uint genesisTribe, uint idoTribe) = getAmountsToRedeem(to); 
		uint tribeAmount = genesisTribe + idoTribe;
		require(tribeAmount != 0, "GenesisGroup: No redeemable TRIBE");
		uint amountIn = balanceOf(to);
		burnFrom(to, amountIn);
		uint committed = committedFGEN[to];
		committedFGEN[to] = 0;
		totalCommittedFGEN -= committed;
		totalCommittedTribe -= idoTribe;
		if (feiAmount != 0) {
			fei().transfer(to, feiAmount);
		}
		tribe().transfer(to, tribeAmount);
		emit Redeem(to, amountIn, feiAmount, tribeAmount);
	}
	function getAmountsToRedeem(address to) public view postGenesis returns (uint feiAmount, uint genesisTribe, uint idoTribe) {
		uint userFGEN = balanceOf(to);
		uint userCommittedFGEN = committedFGEN[to];
		uint circulatingFGEN = totalSupply();
		uint totalFGEN = circulatingFGEN + totalCommittedFGEN;
		uint totalGenesisTribe = tribeBalance() - totalCommittedTribe;
		if (circulatingFGEN != 0) {
			feiAmount = feiBalance() * userFGEN / circulatingFGEN;
		}
		if (totalFGEN != 0) {
			genesisTribe = totalGenesisTribe * (userFGEN + userCommittedFGEN) / totalFGEN;
		}
		if (totalCommittedFGEN != 0) {
			idoTribe = totalCommittedTribe * userCommittedFGEN / totalCommittedFGEN;
		}
		return (feiAmount, genesisTribe, idoTribe);
	}
	function launch() external override {
		require(isTimeEnded() || isAtMaxPrice(), "GenesisGroup: Still in Genesis Period");
		core().completeGenesisGroup();
		address genesisGroup = address(this);
		uint balance = genesisGroup.balance;
		bondingCurveOracle.init(bondingcurve.getAveragePrice(balance));
		bondingcurve.purchase{value: balance}(genesisGroup, balance);
		bondingcurve.allocate();
		pool.init();
		ido.deploy(_feiTribeExchangeRate());
		uint amountFei = feiBalance() * totalCommittedFGEN / (totalSupply() + totalCommittedFGEN);
		if (amountFei != 0) {
			totalCommittedTribe = ido.swapFei(amountFei);
		}
		emit Launch(now);
	}
	function emergencyExit(address from, address to) external {
		require(now > (startTime + duration + 3 days), "GenesisGroup: Not in exit window");
		uint amountFGEN = balanceOf(from);
		uint total = amountFGEN + committedFGEN[from];
		require(total != 0, "GenesisGroup: No FGEN or committed balance");
		require(address(this).balance >= total, "GenesisGroup: Not enough ETH to redeem");
		require(msg.sender == from || allowance(from, msg.sender) >= total, "GenesisGroup: Not approved for emergency withdrawal");
		burnFrom(from, amountFGEN);
		committedFGEN[from] = 0;
		payable(to).transfer(total);
	}
	function getAmountOut(
		uint amountIn, 
		bool inclusive
	) public view override returns (uint feiAmount, uint tribeAmount) {
		uint totalIn = totalSupply();
		if (!inclusive) {
			totalIn += amountIn;
		}
		require(amountIn <= totalIn, "GenesisGroup: Not enough supply");
		uint totalFei = bondingcurve.getAmountOut(totalIn);
		uint totalTribe = tribeBalance();
		return (totalFei * amountIn / totalIn, totalTribe * amountIn / totalIn);
	}
	function isAtMaxPrice() public view override returns(bool) {
		uint balance = address(this).balance;
		require(balance != 0, "GenesisGroup: No balance");
		return bondingcurve.getAveragePrice(balance).greaterThanOrEqualTo(maxGenesisPrice);
	}
	function burnFrom(address account, uint amount) public override {
		if (msg.sender == account) {
			increaseAllowance(account, amount);
		}
		super.burnFrom(account, amount);
	}
	function _feiTribeExchangeRate() public view returns (Decimal.D256 memory) {
		return Decimal.ratio(feiBalance(), tribeBalance()).div(exchangeRateDiscount);
	}
}