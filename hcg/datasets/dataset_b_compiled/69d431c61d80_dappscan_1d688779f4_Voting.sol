pragma solidity ^0.4.19;
contract ERC20Interface { string public name; string public symbol; uint8 public decimals; function totalSupply() external view returns (uint256); function balanceOf(address who) external view returns (uint256); function transfer(address to, uint256 value) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function transferFrom(address from, address to, uint256 value) external returns (bool); function approve(address spender, uint256 value) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; assert(c / a == b); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return a / b; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { assert(b <= a); return a - b; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; assert(c >= a); return c; } } contract Ownable { address public owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); function Ownable() public { owner = msg.sender; } modifier onlyOwner() { require(msg.sender == owner); _; } function transferOwnership(address newOwner) public onlyOwner { require(newOwner != address(0)); OwnershipTransferred(owner, newOwner); owner = newOwner; } } contract DaicoPool is Ownable { using SafeMath for uint256; address public tokenSaleAddr; address public votingAddr; address public votingTokenAddr; uint256 public tap; uint256 public initialTap; uint256 public initialRelease; uint256 public releasedBalance; uint256 public withdrawnBalance; uint256 public lastUpdatedTime; uint256 public fundRaised; mapping (address => uint256) deposits; uint256 public closingRelease = 30 days; uint256 public refundRateNano = 0; enum Status { Initializing, ProjectInProgress, Destructed } Status public status; event TapHistory(uint256 new_tap); event WithdrawalHistory(string token, uint256 amount); event Refund(address receiver, uint256 amount); modifier onlyTokenSaleContract { require(msg.sender == tokenSaleAddr); _; } modifier onlyVoting { require(msg.sender == votingAddr); _; } modifier poolInitializing { require(status == Status.Initializing); _; } modifier poolDestructed { require(status == Status.Destructed); _; } function DaicoPool(address _votingTokenAddr, uint256 tap_amount, uint256 _initialRelease) public { require(_votingTokenAddr != 0x0); initialTap = tap_amount; votingTokenAddr = _votingTokenAddr; status = Status.Initializing; initialRelease = _initialRelease; votingAddr = new Voting(ERC20Interface(_votingTokenAddr), address(this)); } function () external payable {} function setTokenSaleContract(address _tokenSaleAddr) external { require(tokenSaleAddr == address(0x0)); require(_tokenSaleAddr != address(0x0)); tokenSaleAddr = _tokenSaleAddr; } function startProject() external onlyTokenSaleContract { require(status == Status.Initializing); status = Status.ProjectInProgress; lastUpdatedTime = block.timestamp; releasedBalance = initialRelease; updateTap(initialTap); fundRaised = this.balance; } function withdraw(uint256 amount) public onlyOwner { require(amount > 0); updateReleasedBalance(); uint256 available_balance = getAvailableBalance(); if (amount > available_balance) { amount = available_balance; } withdrawnBalance = withdrawnBalance.add(amount); owner.transfer(amount); WithdrawalHistory("ETH", amount); } function raiseTap(uint256 tapMultiplierRate) external onlyVoting { updateReleasedBalance(); updateTap(tap.mul(tapMultiplierRate.div(100))); } function selfDestruction() external onlyVoting { status = Status.Destructed; updateReleasedBalance(); releasedBalance.add(closingRelease.mul(tap)); updateTap(0); uint256 _totalSupply = ERC20Interface(votingTokenAddr).totalSupply(); refundRateNano = address(this).balance.sub(getAvailableBalance()).mul(10**9).div(_totalSupply); } function refund(uint256 tokenAmount) external poolDestructed { require(ERC20Interface(votingTokenAddr).transferFrom(msg.sender, this, tokenAmount)); uint256 refundingEther = tokenAmount.mul(refundRateNano).div(10**9); Refund(msg.sender, tokenAmount); msg.sender.transfer(refundingEther); } function getReleasedBalance() public constant returns(uint256) { uint256 time_elapsed = block.timestamp.sub(lastUpdatedTime); return releasedBalance.add(time_elapsed.mul(tap)); } function getAvailableBalance() public constant returns(uint256) { uint256 available_balance = getReleasedBalance() - withdrawnBalance; if (available_balance > address(this).balance) { available_balance = address(this).balance; } return available_balance; } function updateReleasedBalance() internal { releasedBalance = getReleasedBalance(); lastUpdatedTime = block.timestamp; } function updateTap(uint256 new_tap) private { tap = new_tap; TapHistory(new_tap); } }


contract Voting{
    using SafeMath for uint256;
    address public votingTokenAddr;
    address public poolAddr;
    mapping (uint256 => mapping(address => uint256)) deposits;
    mapping (uint => bool) queued;
    uint256 proposalCostWei = 1 * 10**18;
    uint256 public constant VOTING_PERIOD = 14 days;
    struct Proposal {
        uint256 start_time;
        uint256 end_time;
        Subject subject;
        string reason;
        mapping (bool => uint256) votes; 
        uint256 voter_count;
        bool isFinalized;
        uint256 tapMultiplierRate;
    }
    Proposal[] public proposals;
    enum Subject {
        RaiseTap,
        Destruction
    }
    function Voting (
        address _votingTokenAddr,
        address _poolAddr
    ) public {
        require(_votingTokenAddr != address(0x0));
        votingTokenAddr = _votingTokenAddr;
        poolAddr = _poolAddr;
    }
    function addRaiseTapProposal (
        string _reason,
        uint256 _tapMultiplierRate
    ) external payable returns(uint256) {
        require(!queued[uint(Subject.RaiseTap)]);
        require(100 < _tapMultiplierRate && _tapMultiplierRate <= 200);
        uint256 newID = addProposal(Subject.RaiseTap, _reason);
        proposals[newID].tapMultiplierRate = _tapMultiplierRate;
        queued[uint(Subject.RaiseTap)] = true;
    }
    function addDestructionProposal (string _reason) external payable returns(uint256) {
        require(!queued[uint(Subject.Destruction)]);
        uint256 newID = addProposal(Subject.Destruction, _reason);
        queued[uint(Subject.Destruction)] = true;
    }
    function vote (bool agree, uint256 amount) external {
        require(ERC20Interface(votingTokenAddr).transferFrom(msg.sender, this, amount));
        uint256 pid = this.getCurrentVoting();
        require(proposals[pid].start_time >= block.timestamp);
        require(proposals[pid].end_time < block.timestamp);
        if (deposits[pid][msg.sender] == 0) {
            proposals[pid].voter_count = proposals[pid].voter_count.add(1);
        }
        deposits[pid][msg.sender] = deposits[pid][msg.sender].add(amount);
        proposals[pid].votes[agree] = proposals[pid].votes[agree].add(amount);
    }
    function finalizeVoting () external {
        uint256 pid = this.getCurrentVoting();
        require(proposals[pid].end_time <= block.timestamp);
        require(!proposals[pid].isFinalized);
        proposals[pid].isFinalized = true;
        if (isPassed(pid)) {
            if (isSubjectRaiseTap(pid)) {
                DaicoPool(poolAddr).raiseTap(proposals[pid].tapMultiplierRate);
                queued[uint(Subject.RaiseTap)] = false;
            } else if (isSubjectDestruction(pid)) {
                DaicoPool(poolAddr).selfDestruction();
                queued[uint(Subject.Destruction)] = false;
            } else {
                revert();
            }
        }
    }
    function returnToken (address account) external returns(bool) {
        uint256 amount = 0;
        for (uint256 pid = 0; pid < this.getCurrentVoting(); pid++) {
            amount = amount.add(deposits[pid][account]);
            deposits[pid][account] = 0;
        }
        if(amount <= 0){
           return false;
        }
        return ERC20Interface(votingTokenAddr).transfer(msg.sender, amount);
    }
    function returnTokenMulti (address[] accounts) external {
        for(uint256 i = 0; i < accounts.length; i++){
            this.returnToken(accounts[i]);
        }
    }
    function getCurrentVoting () public constant returns(uint256) {
        for (uint256 i = 0; i < proposals.length; i++) {
            if (!proposals[i].isFinalized) {
                return i;
            }
        }
        revert();
    }
    function isPassed (uint256 pid) public constant returns(bool) {
        require(proposals[pid].isFinalized);
        uint256 ayes = getAyes(pid);
        uint256 nays = getNays(pid);
        uint256 absent = ERC20Interface(votingTokenAddr).totalSupply().sub(ayes).sub(nays);
        return (ayes.sub(nays).add(absent.div(6)) > 0);
    }
    function isStarted (uint256 pid) public constant returns(bool) {
        if (pid > getCurrentVoting()) {
            return false;
        } else if (block.timestamp >= proposals[pid].start_time) {
            return true;
        }
        return false;
    }
    function isEnded (uint256 pid) public constant returns(bool) {
        if (pid > getCurrentVoting()) {
            return false;
        } else if (block.timestamp >= proposals[pid].end_time) {
            return true;
        }
        return false;
    }
    function getReason (uint256 pid) external constant returns(string) {
        require(pid <= getCurrentVoting());
        return proposals[pid].reason;
    }
    function isSubjectRaiseTap (uint256 pid) public constant returns(bool) {
        require(pid <= getCurrentVoting());
        return proposals[pid].subject == Subject.RaiseTap;
    }
    function isSubjectDestruction (uint256 pid) public constant returns(bool) {
        require(pid <= getCurrentVoting());
        return proposals[pid].subject == Subject.Destruction;
    }
    function getVoterCount (uint256 pid) external constant returns(uint256) {
        require(pid <= getCurrentVoting());
        return proposals[pid].voter_count;
    }
    function getAyes (uint256 pid) public constant returns(uint256) {
        require(pid <= getCurrentVoting());
        require(proposals[pid].isFinalized);
        return proposals[pid].votes[true];
    }
    function getNays (uint256 pid) public constant returns(uint256) {
        require(pid <= getCurrentVoting());
        require(proposals[pid].isFinalized);
        return proposals[pid].votes[false];
    }
    function addProposal (Subject _subject, string _reason) internal returns(uint256) {
        require(msg.value == proposalCostWei);
        poolAddr.transfer(msg.value);
        Proposal memory proposal;
        proposal.subject = _subject;
        proposal.reason = _reason;
        uint256 newID = proposals.length;
        proposals[newID] = proposal;
        return newID;
    }
}