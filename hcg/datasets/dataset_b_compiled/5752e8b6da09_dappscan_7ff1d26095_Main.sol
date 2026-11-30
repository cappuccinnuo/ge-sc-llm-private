pragma solidity 0.4.22;
library SafeMath { function mul(uint256 a, uint256 b) internal constant returns (uint256) { uint256 c = a * b; assert(a == 0 || c / a == b); return c; } function div(uint256 a, uint256 b) internal constant returns (uint256) { uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal constant returns (uint256) { assert(b <= a); return a - b; } function add(uint256 a, uint256 b) internal constant returns (uint256) { uint256 c = a + b; assert(c >= a); return c; } } contract Ownable { address public owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function Ownable() { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner); _; } } contract Pausable is Ownable { event Pause(); event Unpause(); bool public paused = false; modifier whenNotPaused() { require(!paused); _; } modifier whenPaused() { require(paused); _; } function pause() onlyOwner whenNotPaused public { paused = true; Pause(); } function unpause() onlyOwner whenPaused public { paused = false; Unpause(); } } contract ERC20Basic { uint256 public totalSupply; function balanceOf(address who) public constant returns (uint256); function transfer(address to, uint256 value) public returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); } contract ERC20 is ERC20Basic { function allowance(address owner, address spender) public constant returns (uint256); function transferFrom(address from, address to, uint256 value) public returns (bool); function approve(address spender, uint256 value) public returns (bool); event Approval(address indexed owner, address indexed spender, uint256 value); } contract BasicToken is ERC20Basic { using SafeMath for uint256; mapping(address => uint256) balances; function transfer(address _to, uint256 _value) public returns (bool) { require(_to != address(0)); balances[msg.sender] = balances[msg.sender].sub(_value); balances[_to] = balances[_to].add(_value); Transfer(msg.sender, _to, _value); return true; } function balanceOf(address _owner) public constant returns (uint256 balance) { return balances[_owner]; } } contract StandardToken is ERC20, BasicToken { mapping (address => mapping (address => uint256)) allowed; function transferFrom(address _from, address _to, uint256 _value) public returns (bool) { require(_to != address(0)); uint256 _allowance = 0; balances[_from] = balances[_from].sub(_value); balances[_to] = balances[_to].add(_value); if(_from != address(this)){ _allowance = allowed[_from][_to]; allowed[_from][_to] = _allowance.sub(_value); } emit Transfer(_from, _to, _value); return true; } function approve(address _spender, uint256 _value) public returns (bool) { allowed[msg.sender][_spender] = _value; emit Approval(msg.sender, _spender, _value); return true; } function allowance(address _owner, address _spender) public constant returns (uint256 remaining) { return allowed[_owner][_spender]; } function increaseApproval (address _spender, uint _addedValue) returns (bool success) { allowed[msg.sender][_spender] = allowed[msg.sender][_spender].add(_addedValue); Approval(msg.sender, _spender, allowed[msg.sender][_spender]); return true; } function decreaseApproval (address _spender, uint _subtractedValue) returns (bool success) { uint oldValue = allowed[msg.sender][_spender]; if (_subtractedValue > oldValue) { allowed[msg.sender][_spender] = 0; } else { allowed[msg.sender][_spender] = oldValue.sub(_subtractedValue); } Approval(msg.sender, _spender, allowed[msg.sender][_spender]); return true; } } contract BurnableToken is StandardToken { event Burn(address indexed burner, uint256 value); function burn(uint256 _value) public { require(_value > 0); address burner = msg.sender; balances[burner] = balances[burner].sub(_value); totalSupply = totalSupply.sub(_value); Burn(burner, _value); } } contract CoalichainToken is StandardToken, BurnableToken, Ownable { string public constant name = "Coalichain Token"; string public constant symbol = "ZUZ"; uint8 public constant decimals = 18; uint256 public constant INITIAL_SUPPLY = 770000000 * (10 ** uint256(decimals)); uint256 public constant CROWDSALE_ALLOWANCE = 462000000 * (10 ** uint256(decimals)); uint256 public constant ADMIN_ALLOWANCE = 308000000 * (10 ** uint256(decimals)); uint256 public crowdSaleAllowance; uint256 public adminAllowance; address public crowdSaleAddr = 0xd742955953f5c510f21a65c90ab87823d0b12683; address public adminAddr; bool public transferEnabled = false; modifier onlyWhenTransferEnabled() { if (!transferEnabled) { require(msg.sender == adminAddr || msg.sender == crowdSaleAddr); } _; } modifier validDestination(address _to) { require(_to != address(0x0)); require(_to != address(this)); require(_to != owner); require(_to != address(adminAddr)); require(_to != address(crowdSaleAddr)); _; } function CoalichainToken() { totalSupply = INITIAL_SUPPLY; crowdSaleAllowance = CROWDSALE_ALLOWANCE; adminAllowance = ADMIN_ALLOWANCE; adminAddr = msg.sender; balances[msg.sender] = totalSupply; Transfer(address(0x0), msg.sender, totalSupply); approve(adminAddr, adminAllowance); } function transferToContract(address _from, uint256 _value) returns (bool) { return super.transferFrom(_from, address(this), _value); } function transferFromContract(address _to, uint256 _value) returns (bool) { return super.transferFrom(address(this), _to, _value); } function setCrowdsale(address _crowdSaleAddr, uint256 _amountForSale) external onlyOwner { require(!transferEnabled); require(_amountForSale <= crowdSaleAllowance); uint amount = (_amountForSale == 0) ? crowdSaleAllowance : _amountForSale; approve(crowdSaleAddr, 0); approve(_crowdSaleAddr, amount); crowdSaleAddr = _crowdSaleAddr; } function enableTransfer() external onlyOwner { transferEnabled = true; approve(crowdSaleAddr, 0); approve(adminAddr, 0); crowdSaleAllowance = 0; adminAllowance = 0; } function transfer(address _to, uint256 _value) public onlyWhenTransferEnabled validDestination(_to) returns (bool) { return super.transfer(_to, _value); } function burn(uint256 _value) public { require(transferEnabled || msg.sender == owner); require(balances[msg.sender] >= _value); super.burn(_value); Transfer(msg.sender, address(0x0), _value); } } library Types{ enum Service { CREATE_BALLOT, VOTE, UNVOTE, CHANGE_VOTE } } contract Voting { using SafeMath for uint256; enum Stages { UNREGISTERED, REGISTERED, VOTED } struct Voter { address voterAddress; Stages state; address votedFor; } mapping (address => Voter) private voterInfo; address private owner; Main private mainContract; address private mainAddress; mapping (address => uint256) public votesReceived; address[] public candidateList; address private coaliWallet; uint256 public _balloutDBId = 0; event Voted(address voterAddress, address candidate, uint256 newVotesReceived, uint256 correlationID); event Unvoted(address voterAddress, address candidate, uint256 newVotesReceived, uint256 correlationID); event voterApproved(address voterAddress); constructor( address _owner, address[] candidateNames, address _coaliWallet, uint256 balloutDBId) public { candidateList = candidateNames; coaliWallet = _coaliWallet; mainContract = Main(msg.sender); mainAddress = msg.sender; owner = _owner; _balloutDBId = balloutDBId; voterInfo[_owner].state = Stages.VOTED; } function getCandidatesList() view public returns (address[], uint256[]){ uint256[] memory votes = new uint256[](candidateList.length); for (uint index = 0; index < candidateList.length; index++) { votes[index] = votesReceived[candidateList[index]]; } return (candidateList, votes); } function getMyVoterState() public view returns (uint8) { return (uint8(voterInfo[msg.sender].state) + 1); } function totalVotesFor(address candidate) view public returns (uint256) { require(validCandidate(candidate)); return votesReceived[candidate]; } function getBalloutDBID() view public returns (uint256){ return _balloutDBId; } function voteForCandidate(address candidate, uint256 correlationID) public returns (bool) { require(validCandidate(candidate)); if(voterInfo[msg.sender].votedFor != candidate) { voterInfo[msg.sender].votedFor = candidate; votesReceived[candidate] = votesReceived[candidate].add(1); emit Voted(msg.sender, candidate, votesReceived[candidate], correlationID); mainContract.payForService(msg.sender, 1000000); } return true; } function changeVote(address newCandidate, uint256 correlationID) public returns (bool) { require(msg.sender != owner); address oldCandidate = voterInfo[msg.sender].votedFor; require(validCandidate(newCandidate)); require(validCandidate(oldCandidate)); votesReceived[oldCandidate] = votesReceived[oldCandidate].sub(1); votesReceived[newCandidate] = votesReceived[newCandidate].add(1); voterInfo[msg.sender].votedFor = newCandidate; emit Unvoted(msg.sender, oldCandidate, votesReceived[oldCandidate], correlationID); emit Voted(msg.sender, newCandidate, votesReceived[newCandidate], correlationID); if (mainContract.chargeZuz()) { mainContract.payForService(msg.sender, uint256(Types.Service.CHANGE_VOTE)); } return true; } function unvoteForCandidate(uint256 correlationID) public returns (bool) { require(msg.sender != owner); address candidate = voterInfo[msg.sender].votedFor; votesReceived[candidate] = votesReceived[candidate].sub(1); voterInfo[msg.sender].state = Stages(uint(voterInfo[msg.sender].state).sub(1)); emit Unvoted(msg.sender, candidate, votesReceived[candidate], correlationID); if (mainContract.chargeZuz()) { mainContract.payForService(msg.sender, uint256(Types.Service.UNVOTE)); } return true; } function validCandidate(address candidate) view public returns (bool) { for(uint i = 0; i < candidateList.length; i++) { if (candidateList[i] == candidate) { return true; } } return false; } }


contract Main{
    using SafeMath for uint256;
    mapping (uint256 => uint256) public prices;  
    address private owner = msg.sender;
    address private ZuzOwner;
    address[] private ballotAddresses;
    CoalichainToken private ZuzToken;
    bool public chargeZuz = true;
	uint256 balloutId = 0;
   event balloutCreated(address balloutAddress, uint256 correlationId);
     event Log(string message, address from, address to, uint256 value);
    modifier onlyOwner(address sender) {
        require(sender == owner);
        _;
    }
    modifier onlyKnownContract(address sender) {
        assert(isKnownContract(sender));
        _;
    }
    constructor(address ZuzAddress) public {
        ZuzToken = CoalichainToken(ZuzAddress);
        ZuzOwner = ZuzToken.adminAddr();
        prices[uint(Types.Service.CREATE_BALLOT)] = 5000000;
    }
    function changeOwner(address newOwner) public onlyOwner(msg.sender) {
        require(newOwner != address(0));
        owner = newOwner;
    }
    function createBallot(address[] candidates, uint256 correlationId) public returns (bool){
        Voting bl = new Voting(msg.sender, candidates, owner, correlationId);
        ballotAddresses.push(bl);
		emit balloutCreated(bl, correlationId);
		    bool isSuccessful = ZuzToken.transferFrom(
            msg.sender,
           owner,
            prices[uint(Types.Service.CREATE_BALLOT)]
        );
        require(isSuccessful == true);
		return true;
    }
    function payForService(address voterAddress, uint256 amount)
        external
        onlyKnownContract(msg.sender) {
        bool isSuccessful = ZuzToken.transferFrom(
            voterAddress,
            owner,
            amount
        );
       require(isSuccessful == true);
    }
    function updateBallotPrice(uint256 newPrice) public onlyOwner(msg.sender) {
        prices[uint(Types.Service.CREATE_BALLOT)] = newPrice;
    }
    function getBallotsAddresses() view public returns (address[]) {
        return ballotAddresses;
    }
    function isKnownContract(address contractAddress) view public returns (bool){
        for (uint i = 0; i < ballotAddresses.length; i++){
            if (ballotAddresses[i] == contractAddress){
                return true;
            }
        }
        return false;
  }
}