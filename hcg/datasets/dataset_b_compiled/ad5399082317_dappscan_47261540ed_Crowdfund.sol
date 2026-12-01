pragma solidity 0.4.24;
library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; assert(c / a == b); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { assert(b <= a); return a - b; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; assert(c >= a); return c; } } contract Ownable { address public owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() public { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner, "sender must be owner"); _; } function transferOwnership(address newOwner) public onlyOwner { require(newOwner != address(0), "new owner can't be empty"); emit OwnershipTransferred(owner, newOwner); owner = newOwner; } } contract ERC20Basic { function totalSupply() public view returns (uint256); function balanceOf(address who) public view returns (uint256); function transfer(address to, uint256 value) public returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); } contract ERC20 is ERC20Basic { function allowance(address owner, address spender) public view returns (uint256); function transferFrom(address from, address to, uint256 value) public returns (bool); function approve(address spender, uint256 value) public returns (bool); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeERC20 { function safeTransfer(ERC20Basic token, address to, uint256 value) internal { assert(token.transfer(to, value)); } function safeTransferFrom(ERC20 token, address from, address to, uint256 value) internal { assert(token.transferFrom(from, to, value)); } function safeApprove(ERC20 token, address spender, uint256 value) internal { assert(token.approve(spender, value)); } } contract CanReclaimToken is Ownable { using SafeERC20 for ERC20Basic; function reclaimToken(ERC20Basic token) external onlyOwner { uint256 balance = token.balanceOf(this); token.safeTransfer(owner, balance); } } contract NonZero { modifier nonZeroAddress(address _address) { require(_address != address(0), "address can't be empty"); _; } modifier nonZeroAmount(uint _amount) { require(_amount > 0, "amount must be greater than 0"); _; } modifier nonZeroValue() { require(msg.value > 0, "msg value must be greater than 0"); _; } } contract BasicToken is ERC20Basic { using SafeMath for uint256; mapping(address => uint256) balances; uint256 totalSupply_; function totalSupply() public view returns (uint256) { return totalSupply_; } function transfer(address _to, uint256 _value) public returns (bool) { require(_to != address(0), "address can't be empty"); require(_value <= balances[msg.sender], "value must be less than or equal to balance"); balances[msg.sender] = balances[msg.sender].sub(_value); balances[_to] = balances[_to].add(_value); emit Transfer(msg.sender, _to, _value); return true; } function balanceOf(address _owner) public view returns (uint256 balance) { return balances[_owner]; } } contract StandardToken is ERC20, BasicToken { mapping (address => mapping (address => uint256)) internal allowed; function transferFrom(address _from, address _to, uint256 _value) public returns (bool) { require(_to != address(0), "address can't be empty"); require(_value <= balances[_from], "value must be less than or equal to balance"); require(_value <= allowed[_from][msg.sender], "value must less than or equal to allowance"); balances[_from] = balances[_from].sub(_value); balances[_to] = balances[_to].add(_value); allowed[_from][msg.sender] = allowed[_from][msg.sender].sub(_value); emit Transfer(_from, _to, _value); return true; } function approve(address _spender, uint256 _value) public returns (bool) { allowed[msg.sender][_spender] = _value; emit Approval(msg.sender, _spender, _value); return true; } function allowance(address _owner, address _spender) public view returns (uint256) { return allowed[_owner][_spender]; } function increaseApproval(address _spender, uint _addedValue) public returns (bool) { allowed[msg.sender][_spender] = allowed[msg.sender][_spender].add(_addedValue); emit Approval(msg.sender, _spender, allowed[msg.sender][_spender]); return true; } function decreaseApproval(address _spender, uint _subtractedValue) public returns (bool) { uint oldValue = allowed[msg.sender][_spender]; if (_subtractedValue > oldValue) { allowed[msg.sender][_spender] = 0; } else { allowed[msg.sender][_spender] = oldValue.sub(_subtractedValue); } emit Approval(msg.sender, _spender, allowed[msg.sender][_spender]); return true; } } contract Token is StandardToken, Ownable { using SafeMath for uint; string public name = "NAME"; string public symbol = "SYMBOL"; uint8 public decimals = 18; struct Allocation { uint256 balance; uint256 timeLock; } mapping (address => Allocation) public allocations; uint256 public crowdfundSupply; address public crowdfundAddress; bool public tokensLocked = true; uint256 public crowdFundStartTime; modifier onlyUnlocked() { require(tokensLocked == false, "tokens must be unlocked"); _; } modifier onlyCrowdfund() { require(msg.sender == crowdfundAddress, "sender must be the crowdfund address"); _; } function transfer(address _to, uint256 _amount) public onlyUnlocked returns (bool success) { return super.transfer(_to, _amount); } function transferFrom(address _from, address _to, uint256 _amount) public onlyUnlocked returns (bool success) { return super.transferFrom(_from, _to, _amount); } constructor( address _owner, uint256 _totalSupply, address[] memory _allocAddresses, uint256[] memory _allocBalances, uint256[] memory _timelocks ) public { require( _allocAddresses.length == _allocBalances.length && _allocAddresses.length == _timelocks.length && _allocAddresses.length <= 10, "array must be of equal length and at most 10 elements" ); owner = _owner; totalSupply_ = _totalSupply; crowdfundAddress = msg.sender; uint256 totalTokens = 0; for (uint8 i = 0; i < _allocBalances.length; i++) { uint256 alloc = _allocBalances[i]; if (_allocAddresses[i] == address(0)) { _allocAddresses[i] = crowdfundAddress; crowdfundSupply = alloc; _timelocks[i] = 0; } allocations[_allocAddresses[i]] = Allocation(alloc, _timelocks[i]); totalTokens = totalTokens.add(alloc); } assert(totalTokens == totalSupply_); } function changeCrowdfundStartTime(uint256 _crowdFundStartTime) external onlyCrowdfund returns(bool) { crowdFundStartTime = _crowdFundStartTime; return true; } function moveAllocation(address _to, uint256 _amount) public returns(bool) { require(crowdFundStartTime > 0, "start time must be greater than 0"); require( now > allocations[msg.sender].timeLock.add(crowdFundStartTime) || msg.sender == crowdfundAddress, "timelock must be up for msg.sender or sender must be crowdfund" ); allocations[msg.sender].balance = allocations[msg.sender].balance.sub(_amount); balances[_to] = balances[_to].add(_amount); emit Transfer(0x0, _to, _amount); return true; } function unlockTokens() external onlyCrowdfund returns (bool) { tokensLocked = false; return true; } function ownerMoveAllocation(address _to, uint256 _amount) public onlyOwner returns (bool) { require(crowdFundStartTime > 0, "start time must be greater than 0"); require(now > allocations[_to].timeLock.add(crowdFundStartTime), "current time must be greater than timelock"); allocations[_to].balance = allocations[_to].balance.sub(_amount); balances[_to] = balances[_to].add(_amount); emit Transfer(address(0), _to, _amount); return true; } }



contract Crowdfund is NonZero, CanReclaimToken {
    using SafeMath for uint;
    uint256 public weiRaised = 0;
    uint256 public startsAt;
    uint256 public endsAt;
    Token public token;
    bool public isActivated = false;
    bool public crowdfundFinalized = false;
    address public wallet;
    address public forwardTokensTo;
    uint256 public crowdfundLength;
    bool public withWhitelist;
    struct Rate {
        uint256 price;
        uint256 amountOfDays;
    }
    Rate[] public rates;
    mapping (address => bool) public whitelist;
    event TokenPurchase(address indexed purchaser, uint256 value, uint256 amount);
    modifier duringCrowdfund() {
        require(now >= startsAt && now <= endsAt, "time must be greater than start but less than end");
        _;
    }
    modifier onlyAfterCrowdfund() {
        require(endsAt > 0, "crowdfund end time must be greater than 0");
        require(now > endsAt || getCrowdFundAllocation() == 0, "current time must be greater than 0 or there must be 0 tokens left");
        _;
    }
    modifier onlyBeforeCrowdfund() {
        require(now <= startsAt, "time must be less than or equal to start time");
        _;
    }
    modifier isWhitelisted(address _beneficiary) {
        if (withWhitelist == true) {
            require(whitelist[_beneficiary], "address must be whitelisted");
        }
        _;
    }
    constructor(
        address _owner,
        uint256[] memory _epochs,
        uint256[] memory _prices,
        address _wallet,
        address _forwardTokensTo,
        uint256 _totalDays,
        uint256 _totalSupply,
        bool _withWhitelist,
        address[] memory _allocAddresses,
        uint256[] memory _allocBalances,
        uint256[] memory _timelocks
        ) public {
        owner = _owner;
        withWhitelist = _withWhitelist;
        wallet = _wallet;
        forwardTokensTo = _forwardTokensTo; 
        crowdfundLength = _totalDays.mul(1 days);
        require(_epochs.length == _prices.length && _prices.length <= 10, "array lengths must be equal and at most 10 elements");
        uint256 totalAmountOfDays = 0;
        for (uint8 i = 0; i < _epochs.length; i++) {
            totalAmountOfDays = totalAmountOfDays.add(_epochs[i]);
            rates.push(Rate(_prices[i], totalAmountOfDays));
        }
        assert(totalAmountOfDays == _totalDays);
        token = new Token(owner, _totalSupply, _allocAddresses, _allocBalances, _timelocks);  
    }
    function scheduleCrowdfund(uint256 _startDate) external onlyOwner returns(bool) {
        require(isActivated == false);
        startsAt = _startDate;
        if (!token.changeCrowdfundStartTime(startsAt)) {
            revert();
        }
        endsAt = startsAt.add(crowdfundLength);
        isActivated = true;
        assert(startsAt >= now && endsAt > startsAt);
        return true;
    }
    function reScheduleCrowdfund(uint256 _startDate) external onlyOwner returns(bool) {
        require(now < startsAt.sub(4 hours) && isActivated == true, "must be 4 hours less than start and must be activated");
        startsAt = _startDate;
        if (!token.changeCrowdfundStartTime(startsAt)) {
            revert();
        }
        endsAt = startsAt.add(crowdfundLength);
        assert(startsAt >= now && endsAt > startsAt);
        return true;
    }
    function changeWalletAddress(address _wallet) external onlyOwner nonZeroAddress(_wallet) {
        wallet = _wallet;
    }
    function changeForwardAddress(address _forwardTokensTo) external onlyOwner {
        forwardTokensTo = _forwardTokensTo;
    }
    function buyTokens(address _to) public payable duringCrowdfund nonZeroAddress(_to) nonZeroValue isWhitelisted(msg.sender)  {
        uint256 weiAmount = msg.value;
        uint256 tokens = weiAmount.mul(getRate());
        weiRaised = weiRaised.add(weiAmount);
        wallet.transfer(weiAmount);
        if (!token.moveAllocation(_to, tokens)) {
            revert("failed to move allocation");
        }
        emit TokenPurchase(_to, weiAmount, tokens);
    }
    function closeCrowdfund() external onlyAfterCrowdfund onlyOwner returns (bool success) {
        require(crowdfundFinalized == false, "crowdfund must not be finalized");
        uint256 amount = getCrowdFundAllocation();
        if (amount > 0) {
            if (!token.moveAllocation(forwardTokensTo, amount)) {
                revert("failed to move allocation");
            }
        }
        if (!token.unlockTokens()) {
            revert("failed to move allocation");
        }
        crowdfundFinalized = true;
        return true;
    }
    function deliverPresaleTokens(
        address[] _batchOfAddresses,
        uint256[] _amountOfTokens) 
        external 
        onlyBeforeCrowdfund 
        onlyOwner returns (bool success) {
        require(_batchOfAddresses.length == _amountOfTokens.length, "array lengths must be equal");
        for (uint256 i = 0; i < _batchOfAddresses.length; i++) {
            if (!token.moveAllocation(_batchOfAddresses[i], _amountOfTokens[i])) {
                revert("failed to move allocation");
            }
        }
        return true;
    }
    function kill() external onlyOwner {
        uint256 amount = getCrowdFundAllocation();
        require(crowdfundFinalized == true && amount == 0, "crowdfund must be finalized and there must be 0 tokens remaining");
        selfdestruct(owner);
    }
    function addToWhitelist(address _beneficiary) external onlyOwner {
        whitelist[_beneficiary] = true;
    }
    function addManyToWhitelist(address[] _beneficiaries) external onlyOwner {
        for (uint256 i = 0; i < _beneficiaries.length; i++) {
            whitelist[_beneficiaries[i]] = true;
        }
    }
    function removeManyFromWhitelist(address[] _beneficiaries) external onlyOwner {
        for (uint256 i = 0; i < _beneficiaries.length; i++) {
            whitelist[_beneficiaries[i]] = false;
        }
    }
    function removeFromWhitelist(address _beneficiary) external onlyOwner {
        whitelist[_beneficiary] = false;
    }
    function () external payable {
        buyTokens(msg.sender);
    }
    function getRate() public view returns (uint) {  
        uint256 daysPassed = (now.sub(startsAt)).div(1 days);
        for (uint8 i = 0; i < rates.length; i++) {
            if (daysPassed < rates[i].amountOfDays) {
                return rates[i].price;
            }
        }
        return 0;
    }
    function getCrowdFundAllocation() public view returns (uint256 allocation) {
        (allocation, ) = token.allocations(this);
    }
}