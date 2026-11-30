pragma solidity 0.7.6;
pragma abicoder v2;
library SafeMath { function tryAdd(uint256 a, uint256 b) internal pure returns (bool, uint256) { uint256 c = a + b; if (c < a) return (false, 0); return (true, c); } function trySub(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b > a) return (false, 0); return (true, a - b); } function tryMul(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (a == 0) return (true, 0); uint256 c = a * b; if (c / a != b) return (false, 0); return (true, c); } function tryDiv(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a / b); } function tryMod(uint256 a, uint256 b) internal pure returns (bool, uint256) { if (b == 0) return (false, 0); return (true, a % b); } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a, "SafeMath: subtraction overflow"); return a - b; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) return 0; uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: division by zero"); return a / b; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0, "SafeMath: modulo by zero"); return a % b; } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); return a - b; } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a / b; } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); return a % b; } }   interface IWithdrawHandler { function handleWithdrawal(address staker, uint256 reduceAmount) external; }   interface IVotingPowerStrategy is IWithdrawHandler { function handleProposalCreation( uint256 proposalId, uint256 startTime, uint256 endTime ) external; function handleProposalCancellation(uint256 proposalId) external; function handleVote( address voter, uint256 proposalId, uint256 choice ) external returns (uint256 votingPower); function getVotingPower(address voter, uint256 timestamp) external view returns (uint256 votingPower); function validateProposalCreation(uint256 startTime, uint256 endTime) external view returns (bool); function getMaxVotingPower() external view returns (uint256); }   interface IExecutorWithTimelock { event NewPendingAdmin(address newPendingAdmin); event NewAdmin(address newAdmin); event NewDelay(uint256 delay); event QueuedAction( bytes32 actionHash, address indexed target, uint256 value, string signature, bytes data, uint256 executionTime, bool withDelegatecall ); event CancelledAction( bytes32 actionHash, address indexed target, uint256 value, string signature, bytes data, uint256 executionTime, bool withDelegatecall ); event ExecutedAction( bytes32 actionHash, address indexed target, uint256 value, string signature, bytes data, uint256 executionTime, bool withDelegatecall, bytes resultData ); function queueTransaction( address target, uint256 value, string memory signature, bytes memory data, uint256 executionTime, bool withDelegatecall ) external returns (bytes32); function executeTransaction( address target, uint256 value, string memory signature, bytes memory data, uint256 executionTime, bool withDelegatecall ) external payable returns (bytes memory); function cancelTransaction( address target, uint256 value, string memory signature, bytes memory data, uint256 executionTime, bool withDelegatecall ) external returns (bytes32); function getAdmin() external view returns (address); function getPendingAdmin() external view returns (address); function getDelay() external view returns (uint256); function isActionQueued(bytes32 actionHash) external view returns (bool); function isProposalOverGracePeriod(IKyberGovernance governance, uint256 proposalId) external view returns (bool); function GRACE_PERIOD() external view returns (uint256); function MINIMUM_DELAY() external view returns (uint256); function MAXIMUM_DELAY() external view returns (uint256); }   interface IKyberGovernance { enum ProposalState { Pending, Canceled, Active, Failed, Succeeded, Queued, Expired, Executed, Finalized } enum ProposalType {Generic, Binary} struct Vote { uint32 optionBitMask; uint224 votingPower; } struct ProposalWithoutVote { uint256 id; ProposalType proposalType; address creator; IExecutorWithTimelock executor; IVotingPowerStrategy strategy; address[] targets; uint256[] weiValues; string[] signatures; bytes[] calldatas; bool[] withDelegatecalls; string[] options; uint256[] voteCounts; uint256 totalVotes; uint256 maxVotingPower; uint256 startTime; uint256 endTime; uint256 executionTime; string link; bool executed; bool canceled; } struct Proposal { ProposalWithoutVote proposalData; mapping(address => Vote) votes; } struct BinaryProposalParams { address[] targets; uint256[] weiValues; string[] signatures; bytes[] calldatas; bool[] withDelegatecalls; } event BinaryProposalCreated( uint256 proposalId, address indexed creator, IExecutorWithTimelock indexed executor, IVotingPowerStrategy indexed strategy, address[] targets, uint256[] weiValues, string[] signatures, bytes[] calldatas, bool[] withDelegatecalls, uint256 startTime, uint256 endTime, string link, uint256 maxVotingPower ); event GenericProposalCreated( uint256 proposalId, address indexed creator, IExecutorWithTimelock indexed executor, IVotingPowerStrategy indexed strategy, string[] options, uint256 startTime, uint256 endTime, string link, uint256 maxVotingPower ); event ProposalCanceled(uint256 proposalId); event ProposalQueued( uint256 indexed proposalId, uint256 executionTime, address indexed initiatorQueueing ); event ProposalExecuted(uint256 proposalId, address indexed initiatorExecution); event VoteEmitted( uint256 indexed proposalId, address indexed voter, uint32 indexed voteOptions, uint224 votingPower ); event VotingPowerChanged( uint256 indexed proposalId, address indexed voter, uint32 indexed voteOptions, uint224 oldVotingPower, uint224 newVotingPower ); event DaoOperatorTransferred(address indexed newDaoOperator); event ExecutorAuthorized(address indexed executor); event ExecutorUnauthorized(address indexed executor); event VotingPowerStrategyAuthorized(address indexed strategy); event VotingPowerStrategyUnauthorized(address indexed strategy); function handleVotingPowerChanged( address staker, uint256 newVotingPower, uint256[] calldata proposalIds ) external; function createBinaryProposal( IExecutorWithTimelock executor, IVotingPowerStrategy strategy, BinaryProposalParams memory executionParams, uint256 startTime, uint256 endTime, string memory link ) external returns (uint256 proposalId); function createGenericProposal( IExecutorWithTimelock executor, IVotingPowerStrategy strategy, string[] memory options, uint256 startTime, uint256 endTime, string memory link ) external returns (uint256 proposalId); function cancel(uint256 proposalId) external; function queue(uint256 proposalId) external; function execute(uint256 proposalId) external payable; function submitVote(uint256 proposalId, uint256 optionBitMask) external; function submitVoteBySignature( uint256 proposalId, uint256 choice, uint8 v, bytes32 r, bytes32 s ) external; function authorizeExecutors(address[] calldata executors) external; function unauthorizeExecutors(address[] calldata executors) external; function authorizeVotingPowerStrategies(address[] calldata strategies) external; function unauthorizeVotingPowerStrategies(address[] calldata strategies) external; function isExecutorAuthorized(address executor) external view returns (bool); function isVotingPowerStrategyAuthorized(address strategy) external view returns (bool); function getDaoOperator() external view returns (address); function getProposalsCount() external view returns (uint256); function getProposalById(uint256 proposalId) external view returns (ProposalWithoutVote memory); function getProposalVoteDataById(uint256 proposalId) external view returns ( uint256, uint256[] memory, string[] memory ); function getVoteOnProposal(uint256 proposalId, address voter) external view returns (Vote memory); function getProposalState(uint256 proposalId) external view returns (ProposalState); } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IEpochUtils { function epochPeriodInSeconds() external view returns (uint256); function firstEpochStartTime() external view returns (uint256); function getCurrentEpochNumber() external view returns (uint256); function getEpochNumber(uint256 timestamp) external view returns (uint256); }   interface IKyberStaking is IEpochUtils { event Delegated( address indexed staker, address indexed representative, uint256 indexed epoch, bool isDelegated ); event Deposited(uint256 curEpoch, address indexed staker, uint256 amount); event Withdraw(uint256 indexed curEpoch, address indexed staker, uint256 amount); function initAndReturnStakerDataForCurrentEpoch(address staker) external returns ( uint256 stake, uint256 delegatedStake, address representative ); function deposit(uint256 amount) external; function delegate(address dAddr) external; function withdraw(uint256 amount) external; function getStakerData(address staker, uint256 epoch) external view returns ( uint256 stake, uint256 delegatedStake, address representative ); function getLatestStakerData(address staker) external view returns ( uint256 stake, uint256 delegatedStake, address representative ); function getStakerRawData(address staker, uint256 epoch) external view returns ( uint256 stake, uint256 delegatedStake, address representative ); function kncToken() external view returns (IERC20); } contract EpochUtils is IEpochUtils { using SafeMath for uint256; uint256 public immutable override epochPeriodInSeconds; uint256 public immutable override firstEpochStartTime; constructor(uint256 _epochPeriod, uint256 _startTime) { require(_epochPeriod > 0, 'ctor: epoch period is 0'); epochPeriodInSeconds = _epochPeriod; firstEpochStartTime = _startTime; } function getCurrentEpochNumber() public override view returns (uint256) { return getEpochNumber(block.timestamp); } function getEpochNumber(uint256 currentTime) public override view returns (uint256) { if (currentTime < firstEpochStartTime || epochPeriodInSeconds == 0) { return 0; } return ((currentTime.sub(firstEpochStartTime)).div(epochPeriodInSeconds)).add(1); } }




contract EpochVotingPowerStrategy is IVotingPowerStrategy, EpochUtils {
  using SafeMath for uint256;
  uint256 public constant MAX_PROPOSAL_PER_EPOCH = 10;
  IKyberStaking public immutable staking;
  IKyberGovernance public immutable governance;
  mapping(uint256 => uint256[]) internal epochProposals;
  constructor(IKyberGovernance _governance, IKyberStaking _staking)
    EpochUtils(_staking.epochPeriodInSeconds(), _staking.firstEpochStartTime())
  {
    staking = _staking;
    governance = _governance;
  }
  modifier onlyStaking() {
    require(msg.sender == address(staking), 'only staking');
    _;
  }
  modifier onlyGovernance() {
    require(msg.sender == address(governance), 'only governance');
    _;
  }
  function handleProposalCreation(
    uint256 proposalId,
    uint256 startTime,
    uint256  
  ) external override onlyGovernance {
    uint256 epoch = getEpochNumber(startTime);
    epochProposals[epoch].push(proposalId);
  }
  function handleProposalCancellation(uint256 proposalId) external override onlyGovernance {
    IKyberGovernance.ProposalWithoutVote memory proposal = governance.getProposalById(proposalId);
    uint256 epoch = getEpochNumber(proposal.startTime);
    uint256[] storage proposalIds = epochProposals[epoch];
    for (uint256 i = 0; i < proposalIds.length; i++) {
      if (proposalIds[i] == proposalId) {
        proposalIds[i] = proposalIds[proposalIds.length - 1];
        proposalIds.pop();
        break;
      }
    }
  }
  function handleVote(
    address voter,
    uint256,  
    uint256  
  ) external override onlyGovernance returns (uint256 votingPower) {
    (uint256 stake, uint256 dStake, address representative) = staking
      .initAndReturnStakerDataForCurrentEpoch(voter);
    return representative == voter ? stake.add(dStake) : dStake;
  }
  function handleWithdrawal(
    address user,
    uint256  
  ) external override onlyStaking {
    uint256 currentEpoch = getCurrentEpochNumber();
    (uint256 stake, uint256 dStake, address representative) = staking.getStakerData(
      user,
      currentEpoch
    );
    uint256 votingPower = representative == user ? stake.add(dStake) : dStake;
    governance.handleVotingPowerChanged(user, votingPower, epochProposals[currentEpoch]);
  }
  function getVotingPower(address voter, uint256 timestamp)
    external
    override
    view
    returns (uint256 votingPower)
  {
    uint256 currentEpoch = getEpochNumber(timestamp);
    (uint256 stake, uint256 dStake, address representative) = staking.getStakerData(
      voter,
      currentEpoch
    );
    votingPower = representative == voter ? stake.add(dStake) : dStake;
  }
  function validateProposalCreation(uint256 startTime, uint256 endTime)
    external
    override
    view
    returns (bool)
  {
    if (startTime < block.timestamp) {
      return false;
    }
    uint256 startEpoch = getEpochNumber(startTime);
    if (startEpoch != getEpochNumber(endTime)) {
      return false;
    }
    if (startEpoch > getCurrentEpochNumber().add(1)) {
      return false;
    }
    if (epochProposals[startEpoch].length >= MAX_PROPOSAL_PER_EPOCH) {
      return false;
    }
    return true;
  }
  function getMaxVotingPower() external override view returns (uint256) {
    return staking.kncToken().totalSupply();
  }
  function getListProposalIds(uint256 epoch) external view returns (uint256[] memory proposalIds) {
    return epochProposals[epoch];
  }
}