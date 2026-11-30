pragma solidity ^0.6.10;
library Math { function max(uint256 a, uint256 b) internal pure returns (uint256) { return a >= b ? a : b; } function min(uint256 a, uint256 b) internal pure returns (uint256) { return a < b ? a : b; } function average(uint256 a, uint256 b) internal pure returns (uint256) { return (a / 2) + (b / 2) + ((a % 2 + b % 2) / 2); } } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } interface IVat { function hope(address) external; function nope(address) external; function live() external view returns (uint); function ilks(bytes32) external view returns (uint, uint, uint, uint, uint); function urns(bytes32, address) external view returns (uint, uint); function gem(bytes32, address) external view returns (uint); function frob(bytes32, address, address, address, int, int) external; function fork(bytes32, address, address, int, int) external; function move(address, address, uint) external; function flux(bytes32, address, address, uint) external; } interface IPot { function chi() external view returns (uint256); function pie(address) external view returns (uint256); function rho() external returns (uint256); function drip() external returns (uint256); function join(uint256) external; function exit(uint256) external; } interface ITreasury { function debt() external view returns(uint256); function savings() external view returns(uint256); function pushDai(address user, uint256 dai) external; function pullDai(address user, uint256 dai) external; function pushChai(address user, uint256 chai) external; function pullChai(address user, uint256 chai) external; function pushWeth(address to, uint256 weth) external; function pullWeth(address to, uint256 weth) external; function shutdown() external; function live() external view returns(bool); } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IYDai is IERC20 { function isMature() external view returns(bool); function maturity() external view returns(uint); function chi0() external view returns(uint); function rate0() external view returns(uint); function chiGrowth() external view returns(uint); function rateGrowth() external view returns(uint); function mature() external; function mint(address, uint) external; function burn(address, uint) external; function flashMint(address, uint, bytes calldata) external; } interface IController { function series(uint256) external view returns (IYDai); function seriesIterator(uint256) external view returns (uint256); function totalSeries() external view returns (uint256); function containsSeries(uint256) external view returns (bool); function posted(bytes32, address) external view returns (uint256); function debtYDai(bytes32, uint256, address) external view returns (uint256); function totalDebtDai(bytes32, address) external view returns (uint256); function isCollateralized(bytes32, address) external view returns (bool); function inDai(bytes32, uint256, uint256) external view returns (uint256); function inYDai(bytes32, uint256, uint256) external view returns (uint256); function erase(bytes32, address) external returns (uint256, uint256); function shutdown() external; function post(bytes32, address, address, uint256) external; function withdraw(bytes32, address, address, uint256) external; function borrow(bytes32, uint256, address, address, uint256) external; function repayYDai(bytes32, uint256, address, address, uint256) external; function repayDai(bytes32, uint256, address, address, uint256) external; } contract Delegable { event Delegate(address indexed user, address indexed delegate, bool enabled); mapping(address => mapping(address => bool)) public delegated; modifier onlyHolderOrDelegate(address holder, string memory errorMessage) { require( msg.sender == holder || delegated[holder][msg.sender], errorMessage ); _; } function addDelegate(address delegate) public { delegated[msg.sender][delegate] = true; emit Delegate(msg.sender, delegate, true); } function revokeDelegate(address delegate) public { delegated[msg.sender][delegate] = false; emit Delegate(msg.sender, delegate, false); } } contract DecimalMath { using SafeMath for uint256; uint256 constant public UNIT = 1000000000000000000000000000; function muld(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(y).div(UNIT); } function divd(uint256 x, uint256 y) internal pure returns (uint256) { return x.mul(UNIT).div(y); } function divdrup(uint256 x, uint256 y) internal pure returns (uint256) { uint256 z = x.mul(10000000000000000000000000000).div(y); if (z % 10 > 0) return z / 10 + 1; else return z / 10; } } abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } contract Orchestrated is Ownable { event GrantedAccess(address access); mapping(address => bool) public authorized; constructor () public Ownable() {} modifier onlyOrchestrated(string memory err) { require(authorized[msg.sender], err); _; } function orchestrate(address user) public onlyOwner { authorized[user] = true; emit GrantedAccess(user); } }









contract Controller is IController, Orchestrated(), Delegable(), DecimalMath {
    using SafeMath for uint256;
    event Posted(bytes32 indexed collateral, address indexed user, int256 amount);
    event Borrowed(bytes32 indexed collateral, uint256 indexed maturity, address indexed user, int256 amount);
    bytes32 public constant CHAI = "CHAI";
    bytes32 public constant WETH = "ETH-A";
    uint256 public constant DUST = 50000000000000000;  
    uint256 public constant THREE_MONTHS = 7776000;
    IVat internal _vat;
    IPot internal _pot;
    ITreasury internal _treasury;
    mapping(uint256 => IYDai) public override series;                  
    uint256[] public override seriesIterator;                          
    mapping(bytes32 => mapping(address => uint256)) public override posted;                         
    mapping(bytes32 => mapping(uint256 => mapping(address => uint256))) public override debtYDai;   
    bool public live = true;
    constructor (
        address vat_,
        address pot_,
        address treasury_
    ) public {
        _vat = IVat(vat_);
        _pot = IPot(pot_);
        _treasury = ITreasury(treasury_);
    }
    modifier onlyLive() {
        require(live == true, "Controller: Not available during unwind");
        _;
    }
    modifier validCollateral(bytes32 collateral) {
        require(
            collateral == WETH || collateral == CHAI,
            "Controller: Unrecognized collateral"
        );
        _;
    }
    modifier validSeries(uint256 maturity) {
        require(
            containsSeries(maturity),
            "Controller: Unrecognized series"
        );
        _;
    }
    function toInt256(uint256 x) internal pure returns(int256) {
        require(
            x <= 57896044618658097711785492504343953926634992332820282019728792003956564819967,
            "Controller: Cast overflow"
        );
        return int256(x);
    }
    function shutdown() public override {
        require(
            _treasury.live() == false,
            "Controller: Treasury is live"
        );
        live = false;
    }
    function isCollateralized(bytes32 collateral, address user) public view override returns (bool) {
        return powerOf(collateral, user) >= totalDebtDai(collateral, user);
    }
    function aboveDustOrZero(bytes32 collateral, address user) public view returns (bool) {
        uint256 postedCollateral = posted[collateral][user];
        return postedCollateral == 0 || DUST < postedCollateral;
    }
    function totalSeries() public view override returns (uint256) {
        return seriesIterator.length;
    }
    function containsSeries(uint256 maturity) public view override returns (bool) {
        return address(series[maturity]) != address(0);
    }
    function addSeries(address yDaiContract) public onlyOwner {
        uint256 maturity = IYDai(yDaiContract).maturity();
        require(
            !containsSeries(maturity),
            "Controller: Series already added"
        );
        series[maturity] = IYDai(yDaiContract);
        seriesIterator.push(maturity);
    }
    function inDai(bytes32 collateral, uint256 maturity, uint256 yDaiAmount)
        public view override
        validCollateral(collateral)
        returns (uint256)
    {
        IYDai yDai = series[maturity];
        if (yDai.isMature()){
            if (collateral == WETH){
                return muld(yDaiAmount, yDai.rateGrowth());
            } else if (collateral == CHAI) {
                return muld(yDaiAmount, yDai.chiGrowth());
            }
        } else {
            return yDaiAmount;
        }
    }
    function inYDai(bytes32 collateral, uint256 maturity, uint256 daiAmount)
        public view override
        validCollateral(collateral)
        returns (uint256)
    {
        IYDai yDai = series[maturity];
        if (yDai.isMature()){
            if (collateral == WETH){
                return divd(daiAmount, yDai.rateGrowth());
            } else if (collateral == CHAI) {
                return divd(daiAmount, yDai.chiGrowth());
            }
        } else {
            return daiAmount;
        }
    }
    function debtDai(bytes32 collateral, uint256 maturity, address user) public view returns (uint256) {
        return inDai(collateral, maturity, debtYDai[collateral][maturity][user]);
    }
    function totalDebtDai(bytes32 collateral, address user) public view override returns (uint256) {
        uint256 totalDebt;
        uint256[] memory _seriesIterator = seriesIterator;
        for (uint256 i = 0; i < _seriesIterator.length; i += 1) {
            if (debtYDai[collateral][_seriesIterator[i]][user] > 0) {
                totalDebt = totalDebt + debtDai(collateral, _seriesIterator[i], user);
            }
        }  
        return totalDebt;
    }
    function powerOf(bytes32 collateral, address user) public view returns (uint256) {
        if (collateral == WETH){
            (,, uint256 spot,,) = _vat.ilks(WETH);   
            return muld(posted[collateral][user], spot);
        } else if (collateral == CHAI) {
            uint256 chi = _pot.chi();
            return muld(posted[collateral][user], chi);
        }
        return 0;
    }
    function locked(bytes32 collateral, address user)
        public view
        validCollateral(collateral)
        returns (uint256)
    {
        if (collateral == WETH){
            (,, uint256 spot,,) = _vat.ilks(WETH);   
            return divdrup(totalDebtDai(collateral, user), spot);
        } else if (collateral == CHAI) {
            return divdrup(totalDebtDai(collateral, user), _pot.chi());
        }
    }
    function post(bytes32 collateral, address from, address to, uint256 amount)
        public override 
        validCollateral(collateral)
        onlyHolderOrDelegate(from, "Controller: Only Holder Or Delegate")
        onlyLive
    {
        posted[collateral][to] = posted[collateral][to].add(amount);
        if (collateral == WETH){
            require(
                aboveDustOrZero(collateral, to),
                "Controller: Below dust"
            );
            _treasury.pushWeth(from, amount);
        } else if (collateral == CHAI) {
            _treasury.pushChai(from, amount);
        }
        emit Posted(collateral, to, toInt256(amount));
    }
    function withdraw(bytes32 collateral, address from, address to, uint256 amount)
        public override
        validCollateral(collateral)
        onlyHolderOrDelegate(from, "Controller: Only Holder Or Delegate")
        onlyLive
    {
        posted[collateral][from] = posted[collateral][from].sub(amount);  
        require(
            isCollateralized(collateral, from),
            "Controller: Too much debt"
        );
        if (collateral == WETH){
            require(
                aboveDustOrZero(collateral, to),
                "Controller: Below dust"
            );
            _treasury.pullWeth(to, amount);
        } else if (collateral == CHAI) {
            _treasury.pullChai(to, amount);
        }
        emit Posted(collateral, from, -toInt256(amount));
    }
    function borrow(bytes32 collateral, uint256 maturity, address from, address to, uint256 yDaiAmount)
        public override
        validCollateral(collateral)
        validSeries(maturity)
        onlyHolderOrDelegate(from, "Controller: Only Holder Or Delegate")
        onlyLive
    {
        IYDai yDai = series[maturity];
        debtYDai[collateral][maturity][from] = debtYDai[collateral][maturity][from].add(yDaiAmount);
        require(
            isCollateralized(collateral, from),
            "Controller: Too much debt"
        );
        yDai.mint(to, yDaiAmount);
        emit Borrowed(collateral, maturity, from, toInt256(yDaiAmount));
    }
    function repayYDai(bytes32 collateral, uint256 maturity, address from, address to, uint256 yDaiAmount)
        public override
        validCollateral(collateral)
        validSeries(maturity)
        onlyHolderOrDelegate(from, "Controller: Only Holder Or Delegate")
        onlyLive
    {
        uint256 toRepay = Math.min(yDaiAmount, debtYDai[collateral][maturity][to]);
        series[maturity].burn(from, toRepay);
        _repay(collateral, maturity, to, toRepay);
    }
    function repayDai(bytes32 collateral, uint256 maturity, address from, address to, uint256 daiAmount)
        public override
        validCollateral(collateral)
        validSeries(maturity)
        onlyHolderOrDelegate(from, "Controller: Only Holder Or Delegate")
        onlyLive
    {
        uint256 toRepay = Math.min(daiAmount, debtDai(collateral, maturity, to));
        _treasury.pushDai(from, toRepay);                                       
        _repay(collateral, maturity, to, inYDai(collateral, maturity, toRepay));
    }
    function _repay(bytes32 collateral, uint256 maturity, address user, uint256 yDaiAmount) internal {
        debtYDai[collateral][maturity][user] = debtYDai[collateral][maturity][user].sub(yDaiAmount);
        emit Borrowed(collateral, maturity, user, -toInt256(yDaiAmount));
    }
    function erase(bytes32 collateral, address user)
        public override
        validCollateral(collateral)
        onlyOrchestrated("Controller: Not Authorized")
        returns (uint256, uint256)
    {
        uint256 userCollateral = posted[collateral][user];
        delete posted[collateral][user];
        uint256 userDebt;
        uint256[] memory _seriesIterator = seriesIterator;
        for (uint256 i = 0; i < _seriesIterator.length; i += 1) {
            uint256 maturity = _seriesIterator[i];
            userDebt = userDebt.add(debtDai(collateral, maturity, user));  
            delete debtYDai[collateral][maturity][user];
        }  
        return (userCollateral, userDebt);
    }
}