pragma solidity =0.7.6;
interface IERC20 { event Approval(address indexed owner, address indexed spender, uint256 value); event Transfer(address indexed from, address indexed to, uint256 value); function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); function totalSupply() external view returns (uint256); function balanceOf(address owner) external view returns (uint256); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 value) external returns (bool); function transfer(address to, uint256 value) external returns (bool); function transferFrom( address from, address to, uint256 value ) external returns (bool); } interface IImpossibleWrappedToken is IERC20 { function deposit(address) external returns (uint256); function withdraw(address, uint256) external returns (uint256); function amtToUnderlyingAmt(uint256) external returns (uint256); } library SafeMath { function add(uint256 x, uint256 y) internal pure returns (uint256 z) { require((z = x + y) >= x, 'ds-math-add-overflow'); } function sub(uint256 x, uint256 y) internal pure returns (uint256 z) { require((z = x - y) <= x, 'ds-math-sub-underflow'); } function mul(uint256 x, uint256 y) internal pure returns (uint256 z) { require(y == 0 || (z = x * y) / y == x, 'ds-math-mul-overflow'); } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, 'SafeMath: division by zero'); } function div( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } }


contract ImpossibleWrappedToken is IImpossibleWrappedToken {
    using SafeMath for uint256;
    string public override name;
    string public override symbol;
    uint8 public override decimals = 18;
    uint256 public override totalSupply;
    address public underlying;
    uint256 public underlyingBalance;
    uint256 public ratioNum;
    uint256 public ratioDenom;
    mapping(address => uint256) public override balanceOf;
    mapping(address => mapping(address => uint256)) public override allowance;
    constructor(
        address _underlying,
        uint256 _ratioNum,
        uint256 _ratioDenom
    ) {
        underlying = _underlying;
        ratioNum = _ratioNum;
        ratioDenom = _ratioDenom;
        string memory desc = string(abi.encodePacked(IERC20(_underlying).symbol()));
        name = string(abi.encodePacked('IF-Wrapped ', desc));
        symbol = string(abi.encodePacked('WIF ', desc));
    }
    function deposit(address dst, uint256 wad) public returns (uint256 transferAmt) {
        transferAmt = wad.mul(ratioDenom).div(ratioNum);
        bool success = IERC20(underlying).transferFrom(msg.sender, address(this), transferAmt);
        require(success, 'ImpossibleWrapper: TRANSFERFROM_FAILED');
        _deposit(dst, wad);
        underlyingBalance = underlyingBalance.add(transferAmt);
        emit Transfer(address(0), msg.sender, wad);
    }
    function deposit(address dst) public override returns (uint256 transferAmt) {
        uint256 balance = IERC20(underlying).balanceOf(address(this));
        transferAmt = balance.sub(underlyingBalance);
        uint256 wad = transferAmt.mul(ratioNum).div(ratioDenom);
        _deposit(dst, wad);
        underlyingBalance = balance;
        emit Transfer(address(0), dst, wad);
    }
    function _deposit(address dst, uint256 wad) internal {
        balanceOf[dst] = balanceOf[dst].add(wad);
        totalSupply = totalSupply.add(wad);
    }
    function withdraw(address dst, uint256 wad) public override returns (uint256 transferAmt) {
        balanceOf[msg.sender] = balanceOf[msg.sender].sub(wad);
        emit Transfer(msg.sender, address(0), wad);
        return _withdraw(dst, wad);
    }
    function withdraw(
        address src,
        address dst,
        uint256 wad
    ) public returns (uint256 transferAmt) {
        allowance[src][msg.sender] = allowance[src][msg.sender].sub(wad);
        balanceOf[src] = balanceOf[src].sub(wad);
        emit Transfer(src, address(0), wad);
        return _withdraw(dst, wad);
    }
    function _withdraw(address dst, uint256 wad) internal returns (uint256 transferAmt) {
        totalSupply = totalSupply.sub(wad);
        transferAmt = wad.mul(ratioDenom).div(ratioNum);
        bool success = IERC20(underlying).transfer(dst, transferAmt);
        require(success, 'IF Wrapper: UNDERLYING_TRANSFER_FAIL');
        underlyingBalance = underlyingBalance.sub(transferAmt);
    }
    function amtToUnderlyingAmt(uint256 amt) public view override returns (uint256) {
        return amt.mul(ratioDenom).div(ratioNum);
    }
    function approve(address guy, uint256 wad) public override returns (bool) {
        allowance[msg.sender][guy] = wad;
        emit Approval(msg.sender, guy, wad);
        return true;
    }
    function transfer(address dst, uint256 wad) public override returns (bool) {
        return transferFrom(msg.sender, dst, wad);
    }
    function transferFrom(
        address src,
        address dst,
        uint256 wad
    ) public override returns (bool) {
        require(balanceOf[src] >= wad, '');
        if (src != msg.sender && allowance[src][msg.sender] != uint256(-1)) {
            require(allowance[src][msg.sender] >= wad, 'ImpossibleWrapper: INSUFF_ALLOWANCE');
            allowance[src][msg.sender] -= wad;
        }
        balanceOf[src] -= wad;
        balanceOf[dst] += wad;
        emit Transfer(src, dst, wad);
        return true;
    }
}