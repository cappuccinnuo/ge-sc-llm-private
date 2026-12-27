pragma solidity 0.5.11;
library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, 'mul'); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, 'div'); uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, 'sub'); uint256 c = a - b; return c; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, 'add'); return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0); return a % b; } } interface ISettings { function oracleAddress() external view returns(address); function MIN_DEPO() external view returns(uint256); function SYS_COMM() external view returns(uint256); function USER_COMM() external view returns(uint256); function ratio() external view returns(uint256); function globalTargetCollateralization() external view returns(uint256); function tmvAddress() external view returns(uint256); function maxStability() external view returns(uint256); function minStability() external view returns(uint256); function isFeeManager(address account) external view returns (bool); function logicManager() external view returns(address); } interface ILogic { function create(uint256 withdraw) external payable returns (uint256); function precision() external view returns (uint256); function rate() external view returns (uint256); function transferFrom(address from, address to, uint256 tokenId) external; function close(uint256 id) external; function withdrawPercent(uint256 _collateral) external view returns(uint256); function boxes(uint256 id) external view returns(uint256, uint256); function withdrawEth(uint256 _id, uint256 _amount) external; function withdrawTmv(uint256 _id, uint256 _amount) external; function withdrawableEth(uint256 id) external view returns(uint256); function withdrawableTmv(uint256 collateral) external view returns(uint256); function maxCapAmount(uint256 _id) external view returns (uint256); function capitalize(uint256 _id, uint256 _tmv) external; function boxWithdrawableTmv(uint256 _id) external view returns(uint256); function addEth(uint256 _id) external payable; } interface IToken { function burnLogic(address from, uint256 value) external; function balanceOf(address who) external view returns (uint256); function mint(address to, uint256 value) external returns (bool); function totalSupply() external view returns (uint256); function transfer(address to, uint256 value) external returns (bool); function transferFrom(address from, address to, uint256 tokenId) external; }



contract ExchangeService {
    using SafeMath for uint256;
    address public admin;
    uint256 public systemETH;
    uint256 public commission;
    uint256 public divider = 100000;
    uint256 public minEther;
    ISettings public settings;
    Ask[] public asks;
    struct Ask {
        address owner;
        uint256 pack;
    }
    event AskCreated(uint256 id, address owner, uint256 pack);
    event AskClosed(uint256 id, address who);
    event AskMatched(uint256 id, uint256 tBox, address who, address owner);
    event ExchangeFeeUpdated(uint256 _value);
    event ExchangeMinEtherUpdated(uint256 _value);
    modifier onlyAdmin() {
        require(admin == msg.sender, "You have no access");
        _;
    }
    modifier onlyOwner(uint256 _id) {
        require(asks[_id].owner == msg.sender, "Ask isn't your");
        _;
    }
    modifier onlyExists(uint256 _id) {
        require(asks[_id].owner != address(0), "Ask doesn't exist");
        _;
    }
    constructor(ISettings _settings) public {
        admin = msg.sender;
        settings = ISettings(_settings);
        commission = 500;  
        emit ExchangeFeeUpdated(commission);
        minEther = 1 ether;
        emit ExchangeMinEtherUpdated(minEther);
    }
    function withdrawSystemETH(address payable _beneficiary) external onlyAdmin {
        require(_beneficiary != address(0), "Zero address, be careful");
        require(systemETH > 0, "There is no available ETH");
        uint256 _systemETH = systemETH;
        systemETH = 0;
        _beneficiary.transfer(_systemETH);
    }
    function reclaimERC20(address _token, address _beneficiary) external onlyAdmin {
        require(_beneficiary != address(0), "Zero address, be careful");
        uint256 _amount = IToken(_token).balanceOf(address(this));
        require(_amount > 0, "There are no tokens");
        IToken(_token).transfer(_beneficiary, _amount);
    }
    function setCommission(uint256 _value) external onlyAdmin {
        require(_value <= 10000, "Too much");
        commission = _value;
        emit ExchangeFeeUpdated(_value);
    }
    function setMinEther(uint256 _value) external onlyAdmin {
        require(_value <= 100 ether, "Too much");
        minEther = _value;
        emit ExchangeMinEtherUpdated(_value);
    }
    function changeAdmin(address _newAdmin) external onlyAdmin {
        require(_newAdmin != address(0), "Zero address, be careful");
        admin = _newAdmin;
    }
    function create() public payable returns (uint256) {
        require(msg.value >= minEther, "Too small funds");
        Ask memory _ask = Ask(
            tx.origin,
            msg.value
        );
        uint256 _id = SafeMath.sub(asks.push(_ask), 1);
        emit AskCreated(_id, tx.origin, msg.value);
        return _id;
    }
    function close(uint256 _id) external onlyOwner(_id) {
        uint256 _eth = asks[_id].pack;
        delete asks[_id];
        msg.sender.transfer(_eth);
        emit AskClosed(_id, msg.sender);
    }
    function take(uint256 _id) external payable onlyExists(_id) returns(uint256) {
        address _owner = asks[_id].owner;
        uint256 _eth = asks[_id].pack;
        uint256 _sysEth = _eth.mul(commission).div(divider);
        systemETH = systemETH.add(_sysEth);
        uint256 _tmv = _eth.mul(ILogic(settings.logicManager()).rate()).div(ILogic(settings.logicManager()).precision());
        uint256 _box = ILogic(settings.logicManager()).create.value(msg.value)(_tmv);
        uint256 _sysTmv = _tmv.mul(commission).div(divider);
        delete asks[_id];
        msg.sender.transfer(_eth.sub(_sysEth));
        ILogic(settings.logicManager()).transferFrom(address(this), msg.sender, _box);
        IToken(settings.tmvAddress()).transfer(_owner, _tmv.sub(_sysTmv));
        emit AskMatched(_id, _box, msg.sender, _owner);
        return _tmv.sub(_sysTmv);
    }
}