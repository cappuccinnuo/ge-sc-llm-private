pragma solidity =0.6.12;
pragma experimental ABIEncoderV2;
abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } } contract ERC20 is Context, IERC20 { using SafeMath for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; uint8 private _decimals; constructor (string memory name_, string memory symbol_) public { _name = name_; _symbol = symbol_; _decimals = 18; } function name() public view virtual returns (string memory) { return _name; } function symbol() public view virtual returns (string memory) { return _symbol; } function decimals() public view virtual returns (uint8) { return _decimals; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom(address sender, address recipient, uint256 amount) public virtual override returns (bool) { _transfer(sender, recipient, amount); _approve(sender, _msgSender(), _allowances[sender][_msgSender()].sub(amount, "ERC20: transfer amount exceeds allowance")); return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].add(addedValue)); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender].sub(subtractedValue, "ERC20: decreased allowance below zero")); return true; } function _transfer(address sender, address recipient, uint256 amount) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); _balances[sender] = _balances[sender].sub(amount, "ERC20: transfer amount exceeds balance"); _balances[recipient] = _balances[recipient].add(amount); emit Transfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); _balances[account] = _balances[account].sub(amount, "ERC20: burn amount exceeds balance"); _totalSupply = _totalSupply.sub(amount); emit Transfer(account, address(0), amount); } function _approve(address owner, address spender, uint256 amount) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _setupDecimals(uint8 decimals_) internal virtual { _decimals = decimals_; } function _beforeTokenTransfer(address from, address to, uint256 amount) internal virtual { } } library Address { function isContract(address account) internal view returns (bool) { uint256 size; assembly { size := extcodesize(account) } return size > 0; } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call{ value: amount }(""); require(success, "Address: unable to send value, recipient may have reverted"); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, "Address: low-level call failed"); } function functionCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { return functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue(address target, bytes memory data, uint256 value) internal returns (bytes memory) { return functionCallWithValue(target, data, value, "Address: low-level call with value failed"); } function functionCallWithValue(address target, bytes memory data, uint256 value, string memory errorMessage) internal returns (bytes memory) { require(address(this).balance >= value, "Address: insufficient balance for call"); require(isContract(target), "Address: call to non-contract"); (bool success, bytes memory returndata) = target.call{ value: value }(data); return _verifyCallResult(success, returndata, errorMessage); } function functionStaticCall(address target, bytes memory data) internal view returns (bytes memory) { return functionStaticCall(target, data, "Address: low-level static call failed"); } function functionStaticCall(address target, bytes memory data, string memory errorMessage) internal view returns (bytes memory) { require(isContract(target), "Address: static call to non-contract"); (bool success, bytes memory returndata) = target.staticcall(data); return _verifyCallResult(success, returndata, errorMessage); } function functionDelegateCall(address target, bytes memory data) internal returns (bytes memory) { return functionDelegateCall(target, data, "Address: low-level delegate call failed"); } function functionDelegateCall(address target, bytes memory data, string memory errorMessage) internal returns (bytes memory) { require(isContract(target), "Address: delegate call to non-contract"); (bool success, bytes memory returndata) = target.delegatecall(data); return _verifyCallResult(success, returndata, errorMessage); } function _verifyCallResult(bool success, bytes memory returndata, string memory errorMessage) private pure returns(bytes memory) { if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IERC20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function renounceOwnership() public virtual onlyOwner { emit OwnershipTransferred(_owner, address(0)); _owner = address(0); } function transferOwnership(address newOwner) public virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } }   library MySafeMath { using SafeMath for uint256; function divCeil(uint256 a, uint256 b) internal pure returns (uint256) { uint256 quotient = a.div(b); uint256 remainder = a - quotient * b; if (remainder > 0) { return quotient + 1; } else { return quotient; } } } library DecimalMath { using SafeMath for uint256; uint256 internal constant ONE = 10**18; uint256 internal constant ONE2 = 10**36; function mulFloor(uint256 target, uint256 d) internal pure returns (uint256) { return target.mul(d) / (10**18); } function mulCeil(uint256 target, uint256 d) internal pure returns (uint256) { return MySafeMath.divCeil(target.mul(d), 10**18); } function divFloor(uint256 target, uint256 d) internal pure returns (uint256) { return target.mul(10**18).div(d); } function divCeil(uint256 target, uint256 d) internal pure returns (uint256) { return MySafeMath.divCeil(target.mul(10**18), d); } function reciprocalFloor(uint256 target) internal pure returns (uint256) { return uint256(10**36).div(target); } function reciprocalCeil(uint256 target) internal pure returns (uint256) { return MySafeMath.divCeil(uint256(10**36), target); } } interface IDsgToken is IERC20 { function decimals() external view returns (uint8); function mint(address account, uint256 amount) external; function burn(uint256 amount) external; }





contract vDSGToken is Ownable {
    using SafeMath for uint256;
    using SafeERC20 for IERC20;
    string public name = "vDSG Membership Token";
    string public symbol = "vDSG";
    uint8 public decimals = 18;
    uint256 public _MIN_PENALTY_RATIO_ = 15 * 10**16;  
    uint256 public _MAX_PENALTY_RATIO_ = 80 * 10**16;  
    uint256 public _MIN_MINT_RATIO_ = 10 * 10**16;  
    uint256 public _MAX_MINT_RATIO_ = 80 * 10**16;  
    mapping(address => mapping(address => uint256)) internal _allowed;
    address public _dsgToken;
    address public _dsgTeam;
    address public _dsgReserve;
    bool public _canTransfer;
    uint256 public _dsgPerBlock;
    uint256 public constant _superiorRatio = 10**17;  
    uint256 public constant _dsgRatio = 100;  
    uint256 public _dsgFeeBurnRatio = 30 * 10**16;  
    uint256 public _dsgFeeReserveRatio = 20 * 10**16;  
    uint112 public alpha = 10**18;  
    uint112 public _totalBlockDistribution;
    uint32 public _lastRewardBlock;
    uint256 public _totalBlockReward;
    uint256 public _totalStakingPower;
    mapping(address => UserInfo) public userInfo;
    uint256 public _superiorMinDSG = 1000e18;  
    struct UserInfo {
        uint128 stakingPower;
        uint128 superiorSP;
        address superior;
        uint256 credit;
        uint256 creditDebt;
    }
    event MintVDSG(address user, address superior, uint256 mintDSG);
    event RedeemVDSG(address user, uint256 receiveDSG, uint256 burnDSG, uint256 feeDSG, uint256 reserveDSG);
    event DonateDSG(address user, uint256 donateDSG);
    event SetCanTransfer(bool allowed);
    event PreDeposit(uint256 dsgAmount);
    event ChangePerReward(uint256 dsgPerBlock);
    event UpdateDSGFeeBurnRatio(uint256 dsgFeeBurnRatio);
    event Transfer(address indexed from, address indexed to, uint256 amount);
    event Approval(address indexed owner, address indexed spender, uint256 amount);
    modifier canTransfer() {
        require(_canTransfer, "vDSGToken: not allowed transfer");
        _;
    }
    modifier balanceEnough(address account, uint256 amount) {
        require(availableBalanceOf(account) >= amount, "vDSGToken: available amount not enough");
        _;
    }
    constructor(
        address dsgToken,
        address dsgTeam,
        address dsgReserve
    ) public {
        _dsgToken = dsgToken;
        _dsgTeam = dsgTeam;
        _dsgReserve = dsgReserve;
        changePerReward(15*10**18);
    }
    function setCanTransfer(bool allowed) public onlyOwner {
        _canTransfer = allowed;
        emit SetCanTransfer(allowed);
    }
    function changePerReward(uint256 dsgPerBlock) public onlyOwner {
        _updateAlpha();
        _dsgPerBlock = dsgPerBlock;
        emit ChangePerReward(dsgPerBlock);
    }
    function updateDSGFeeBurnRatio(uint256 dsgFeeBurnRatio) public onlyOwner {
        _dsgFeeBurnRatio = dsgFeeBurnRatio;
        emit UpdateDSGFeeBurnRatio(_dsgFeeBurnRatio);
    }
    function updateDSGFeeReserveRatio(uint256 dsgFeeReserve) public onlyOwner {
        _dsgFeeReserveRatio = dsgFeeReserve;
    }
    function updateTeamAddress(address team) public onlyOwner {
        _dsgTeam = team;
    }
    function updateReserveAddress(address newAddress) public onlyOwner {
        _dsgReserve = newAddress;
    }
    function setSuperiorMinDSG(uint256 val) public onlyOwner {
        _superiorMinDSG = val;
    }
    function emergencyWithdraw() public onlyOwner {
        uint256 dsgBalance = IERC20(_dsgToken).balanceOf(address(this));
        IERC20(_dsgToken).safeTransfer(owner(), dsgBalance);
    }
    function mint(uint256 dsgAmount, address superiorAddress) public {
        require(
            superiorAddress != address(0) && superiorAddress != msg.sender,
            "vDSGToken: Superior INVALID"
        );
        require(dsgAmount >= 1e18, "vDSGToken: must mint greater than 1");
        UserInfo storage user = userInfo[msg.sender];
        if (user.superior == address(0)) {
            require(
                superiorAddress == _dsgTeam || userInfo[superiorAddress].superior != address(0),
                "vDSGToken: INVALID_SUPERIOR_ADDRESS"
            );
            user.superior = superiorAddress;
        }
        if(_superiorMinDSG > 0) {
            uint256 curDSG = dsgBalanceOf(user.superior);
            if(curDSG < _superiorMinDSG) {
                user.superior = _dsgTeam;
            }
        }
        _updateAlpha();
        IERC20(_dsgToken).safeTransferFrom(msg.sender, address(this), dsgAmount);
        uint256 newStakingPower = DecimalMath.divFloor(dsgAmount, alpha);
        _mint(user, newStakingPower);
        emit MintVDSG(msg.sender, superiorAddress, dsgAmount);
    }
    function redeem(uint256 vDsgAmount, bool all) public balanceEnough(msg.sender, vDsgAmount) {
        _updateAlpha();
        UserInfo storage user = userInfo[msg.sender];
        uint256 dsgAmount;
        uint256 stakingPower;
        if (all) {
            stakingPower = uint256(user.stakingPower).sub(DecimalMath.divFloor(user.credit, alpha));
            dsgAmount = DecimalMath.mulFloor(stakingPower, alpha);
        } else {
            dsgAmount = vDsgAmount.mul(_dsgRatio);
            stakingPower = DecimalMath.divFloor(dsgAmount, alpha);
        }
        _redeem(user, stakingPower);
        (uint256 dsgReceive, uint256 burnDsgAmount, uint256 withdrawFeeAmount, uint256 reserveAmount) = getWithdrawResult(dsgAmount);
        IERC20(_dsgToken).safeTransfer(msg.sender, dsgReceive);
        if (burnDsgAmount > 0) {
            IDsgToken(_dsgToken).burn(burnDsgAmount);
        }
        if (reserveAmount > 0) {
            IERC20(_dsgToken).safeTransfer(_dsgReserve, reserveAmount);
        }
        if (withdrawFeeAmount > 0) {
            alpha = uint112(
                uint256(alpha).add(
                    DecimalMath.divFloor(withdrawFeeAmount, _totalStakingPower)
                )
            );
        }
        emit RedeemVDSG(msg.sender, dsgReceive, burnDsgAmount, withdrawFeeAmount, reserveAmount);
    }
    function donate(uint256 dsgAmount) public {
        IERC20(_dsgToken).safeTransferFrom(msg.sender, address(this), dsgAmount);
        alpha = uint112(
            uint256(alpha).add(DecimalMath.divFloor(dsgAmount, _totalStakingPower))
        );
        emit DonateDSG(msg.sender, dsgAmount);
    }
    function totalSupply() public view returns (uint256 vDsgSupply) {
        uint256 totalDsg = IERC20(_dsgToken).balanceOf(address(this));
        (,uint256 curDistribution) = getLatestAlpha();
        uint256 actualDsg = totalDsg.add(curDistribution);
        vDsgSupply = actualDsg / _dsgRatio;
    }
    function balanceOf(address account) public view returns (uint256 vDsgAmount) {
        vDsgAmount = dsgBalanceOf(account) / _dsgRatio;
    }
    function transfer(address to, uint256 vDsgAmount) public returns (bool) {
        _updateAlpha();
        _transfer(msg.sender, to, vDsgAmount);
        return true;
    }
    function approve(address spender, uint256 vDsgAmount) canTransfer public returns (bool) {
        _allowed[msg.sender][spender] = vDsgAmount;
        emit Approval(msg.sender, spender, vDsgAmount);
        return true;
    }
    function transferFrom(
        address from,
        address to,
        uint256 vDsgAmount
    ) public returns (bool) {
        require(vDsgAmount <= _allowed[from][msg.sender], "ALLOWANCE_NOT_ENOUGH");
        _updateAlpha();
        _transfer(from, to, vDsgAmount);
        _allowed[from][msg.sender] = _allowed[from][msg.sender].sub(vDsgAmount);
        return true;
    }
    function allowance(address owner, address spender) public view returns (uint256) {
        return _allowed[owner][spender];
    }
    function getLatestAlpha() public view returns (uint256 newAlpha, uint256 curDistribution) {
        if (_lastRewardBlock == 0) {
            curDistribution = 0;
        } else {
            curDistribution = _dsgPerBlock * (block.number - _lastRewardBlock);
        }
        if (_totalStakingPower > 0) {
            newAlpha = uint256(alpha).add(DecimalMath.divFloor(curDistribution, _totalStakingPower));
        } else {
            newAlpha = alpha;
        }
    }
    function availableBalanceOf(address account) public view returns (uint256 vDsgAmount) {
        vDsgAmount = balanceOf(account);
    }
    function dsgBalanceOf(address account) public view returns (uint256 dsgAmount) {
        UserInfo memory user = userInfo[account];
        (uint256 newAlpha,) = getLatestAlpha();
        uint256 nominalDsg =  DecimalMath.mulFloor(uint256(user.stakingPower), newAlpha);
        if(nominalDsg > user.credit) {
            dsgAmount = nominalDsg - user.credit;
        } else {
            dsgAmount = 0;
        }
    }
    function getWithdrawResult(uint256 dsgAmount)
    public
    view
    returns (
        uint256 dsgReceive,
        uint256 burnDsgAmount,
        uint256 withdrawFeeDsgAmount,
        uint256 reserveDsgAmount
    )
    {
        uint256 feeRatio = getDsgWithdrawFeeRatio();
        withdrawFeeDsgAmount = DecimalMath.mulFloor(dsgAmount, feeRatio);
        dsgReceive = dsgAmount.sub(withdrawFeeDsgAmount);
        burnDsgAmount = DecimalMath.mulFloor(withdrawFeeDsgAmount, _dsgFeeBurnRatio);
        reserveDsgAmount = DecimalMath.mulFloor(withdrawFeeDsgAmount, _dsgFeeReserveRatio);
        withdrawFeeDsgAmount = withdrawFeeDsgAmount.sub(burnDsgAmount);
        withdrawFeeDsgAmount = withdrawFeeDsgAmount.sub(reserveDsgAmount);
    }
    function getDsgWithdrawFeeRatio() public view returns (uint256 feeRatio) {
        uint256 dsgCirculationAmount = getCirculationSupply();
        uint256 x =
        DecimalMath.divCeil(
            totalSupply() * 100,
            dsgCirculationAmount
        );
        feeRatio = getRatioValue(x);
    }
    function setRatioValue(uint256 min, uint256 max) public onlyOwner {
        require(max > min, "bad num");
        _MIN_PENALTY_RATIO_ = min;
        _MAX_PENALTY_RATIO_ = max;
    }
    function setMintLimitRatio(uint256 min, uint256 max) public onlyOwner {
        require(max < 10**18, "bad max");
        require( (max - min)/10**16 > 0, "bad max - min");
        _MIN_MINT_RATIO_ = min;
        _MAX_MINT_RATIO_ = max;
    }
    function getRatioValue(uint256 input) public view returns (uint256) {
        if (input <= _MIN_MINT_RATIO_) {
            return _MAX_PENALTY_RATIO_;
        } else if (input >= _MAX_MINT_RATIO_) {
            return _MIN_PENALTY_RATIO_;
        } else {
            uint256 step = (_MAX_PENALTY_RATIO_ - _MIN_PENALTY_RATIO_) * 10 / ((_MAX_MINT_RATIO_ - _MIN_MINT_RATIO_) / 1e16);
            return _MAX_PENALTY_RATIO_ + step - DecimalMath.mulFloor(input, step*10);
        }
    }
    function getSuperior(address account) public view returns (address superior) {
        return userInfo[account].superior;
    }
    function _updateAlpha() internal {
        (uint256 newAlpha, uint256 curDistribution) = getLatestAlpha();
        uint256 newTotalDistribution = curDistribution.add(_totalBlockDistribution);
        require(newAlpha <= uint112(-1) && newTotalDistribution <= uint112(-1), "OVERFLOW");
        alpha = uint112(newAlpha);
        _totalBlockDistribution = uint112(newTotalDistribution);
        _lastRewardBlock = uint32(block.number);
        if( curDistribution > 0) {
            IDsgToken(_dsgToken).mint(address(this), curDistribution);
            _totalBlockReward = _totalBlockReward.add(curDistribution);
            emit PreDeposit(curDistribution);
        }
    }
    function _mint(UserInfo storage to, uint256 stakingPower) internal {
        require(stakingPower <= uint128(-1), "OVERFLOW");
        UserInfo storage superior = userInfo[to.superior];
        uint256 superiorIncreSP = DecimalMath.mulFloor(stakingPower, _superiorRatio);
        uint256 superiorIncreCredit = DecimalMath.mulFloor(superiorIncreSP, alpha);
        to.stakingPower = uint128(uint256(to.stakingPower).add(stakingPower));
        to.superiorSP = uint128(uint256(to.superiorSP).add(superiorIncreSP));
        superior.stakingPower = uint128(uint256(superior.stakingPower).add(superiorIncreSP));
        superior.credit = uint128(uint256(superior.credit).add(superiorIncreCredit));
        _totalStakingPower = _totalStakingPower.add(stakingPower).add(superiorIncreSP);
    }
    function _redeem(UserInfo storage from, uint256 stakingPower) internal {
        from.stakingPower = uint128(uint256(from.stakingPower).sub(stakingPower));
        uint256 userCreditSP = DecimalMath.divFloor(from.credit, alpha);
        if(from.stakingPower > userCreditSP) {
            from.stakingPower = uint128(uint256(from.stakingPower).sub(userCreditSP));
        } else {
            userCreditSP = from.stakingPower;
            from.stakingPower = 0;
        }
        from.creditDebt = from.creditDebt.add(from.credit);
        from.credit = 0;
        uint256 superiorDecreSP = DecimalMath.mulFloor(stakingPower, _superiorRatio);
        superiorDecreSP = from.superiorSP <= superiorDecreSP ? from.superiorSP : superiorDecreSP;
        from.superiorSP = uint128(uint256(from.superiorSP).sub(superiorDecreSP));
        uint256 superiorDecreCredit = DecimalMath.mulFloor(superiorDecreSP, alpha);
        UserInfo storage superior = userInfo[from.superior];
        if(superiorDecreCredit > superior.creditDebt) {
            uint256 dec = DecimalMath.divFloor(superior.creditDebt, alpha);
            superiorDecreSP = dec >= superiorDecreSP ? 0 : superiorDecreSP.sub(dec);
            superiorDecreCredit = superiorDecreCredit.sub(superior.creditDebt);
            superior.creditDebt = 0;
        } else {
            superior.creditDebt = superior.creditDebt.sub(superiorDecreCredit);
            superiorDecreCredit = 0;
            superiorDecreSP = 0;
        }
        uint256 creditSP = DecimalMath.divFloor(superior.credit, alpha);
        if (superiorDecreSP >= creditSP) {
            superior.credit = 0;
            superior.stakingPower = uint128(uint256(superior.stakingPower).sub(creditSP));
        } else {
            superior.credit = uint128(
                uint256(superior.credit).sub(superiorDecreCredit)
            );
            superior.stakingPower = uint128(uint256(superior.stakingPower).sub(superiorDecreSP));
        }
        _totalStakingPower = _totalStakingPower.sub(stakingPower).sub(superiorDecreSP).sub(userCreditSP);
    }
    function _transfer(
        address from,
        address to,
        uint256 vDsgAmount
    ) internal canTransfer balanceEnough(from, vDsgAmount) {
        require(from != address(0), "transfer from the zero address");
        require(to != address(0), "transfer to the zero address");
        require(from != to, "transfer from same with to");
        uint256 stakingPower = DecimalMath.divFloor(vDsgAmount * _dsgRatio, alpha);
        UserInfo storage fromUser = userInfo[from];
        UserInfo storage toUser = userInfo[to];
        _redeem(fromUser, stakingPower);
        _mint(toUser, stakingPower);
        emit Transfer(from, to, vDsgAmount);
    }
     function getCirculationSupply() public view returns (uint256 supply) {
        supply = IERC20(_dsgToken).totalSupply();
    }
}