pragma solidity ^0.8.0;
pragma abicoder v2;
interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } function toUint256(int256 value) internal pure returns (uint256) { require(value >= 0, "SafeCast: value must be positive"); return uint256(value); } function toInt128(int256 value) internal pure returns (int128) { require(value >= -2**127 && value < 2**127, "SafeCast: value doesn\'t fit in 128 bits"); return int128(value); } function toInt64(int256 value) internal pure returns (int64) { require(value >= -2**63 && value < 2**63, "SafeCast: value doesn\'t fit in 64 bits"); return int64(value); } function toInt32(int256 value) internal pure returns (int32) { require(value >= -2**31 && value < 2**31, "SafeCast: value doesn\'t fit in 32 bits"); return int32(value); } function toInt16(int256 value) internal pure returns (int16) { require(value >= -2**15 && value < 2**15, "SafeCast: value doesn\'t fit in 16 bits"); return int16(value); } function toInt8(int256 value) internal pure returns (int8) { require(value >= -2**7 && value < 2**7, "SafeCast: value doesn\'t fit in 8 bits"); return int8(value); } function toInt256(uint256 value) internal pure returns (int256) { require(value < 2**255, "SafeCast: value doesn't fit in an int256"); return int256(value); } } interface IOracleMaster { function addLedger(address ledger) external; function removeLedger(address ledger) external; function getOracle(address ledger) view external returns (address); function eraId() view external returns (uint64); function setRelayParams(uint64 relayGenesisTs, uint64 relaySecondsPerEra) external; function setLido(address lido) external; } interface Types { struct Fee{ uint16 total; uint16 operators; uint16 developers; uint16 treasury; } struct Stash { bytes32 stashAccount; uint64 eraId; } enum LedgerStatus { Idle, Nominator, Validator, None } struct UnlockingChunk { uint128 balance; uint64 era; } struct OracleData { bytes32 stashAccount; bytes32 controllerAccount; LedgerStatus stakeStatus; uint128 activeBalance; uint128 totalBalance; UnlockingChunk[] unlocking; uint32[] claimedRewards; uint128 stashBalance; } struct RelaySpec { uint64 genesisTimestamp; uint64 secondsPerEra; uint64 unbondingPeriod; uint16 maxValidatorsPerLedger; uint128 minNominatorBalance; } } interface ILido { function distributeRewards(uint256 totalRewards, uint256 ledgerBalance) external; function distributeLosses(uint256 totalLosses, uint256 ledgerBalance) external; function getStashAccounts() external view returns (bytes32[] memory); function getLedgerAddresses() external view returns (address[] memory); function ledgerStake(address ledger) external view returns (uint256); function avaliableForStake() external view returns (uint256); function flushStakes() external; function findLedger(bytes32 stash) external view returns (address); function AUTH_MANAGER() external returns(address); function ORACLE_MASTER() external view returns (address); } interface IRelayEncoder { function encode_bond(uint256 controller_address, uint256 amount, bytes memory reward_destination) external pure returns (bytes memory result); function encode_bond_extra(uint256 amount) external pure returns (bytes memory result); function encode_unbond(uint256 amount) external pure returns (bytes memory result); function encode_withdraw_unbonded(uint32 slashes) external pure returns (bytes memory result); function encode_validate(uint256 comission, bool blocked) external pure returns (bytes memory result); function encode_nominate(uint256 [] memory nominees) external pure returns (bytes memory result); function encode_chill() external pure returns (bytes memory result); function encode_set_payee(bytes memory reward_destination) external pure returns (bytes memory result); function encode_set_controller(uint256 controller) external pure returns (bytes memory result); function encode_rebond(uint256 amount) external pure returns (bytes memory result); } interface IXcmTransactor { struct Multilocation { uint8 parents; bytes [] interior; } function index_to_account(uint16 index) external view returns(address); function transact_info(Multilocation memory multilocation) external view returns(uint64, uint256, uint64, uint64, uint256); function transact_through_derivative_multilocation( uint8 transactor, uint16 index, Multilocation memory fee_asset, uint64 weight, bytes memory inner_call ) external; function transact_through_derivative( uint8 transactor, uint16 index, address currency_id, uint64 weight, bytes memory inner_call ) external; } interface IController { function newSubAccount(uint16 index, bytes32 accountId, address paraAddress) external; function nominate(bytes32[] calldata _validators) external; function bond(bytes32 controller, uint256 amount) external; function bondExtra(uint256 amount) external; function unbond(uint256 amount) external; function withdrawUnbonded() external; function rebond(uint256 amount) external; function chill() external; function transferToParachain(uint256 amount) external; function transferToRelaychain(uint256 amount) external; } library LedgerUtils { function getTotalUnlocking(Types.OracleData memory report, uint64 _eraId) internal pure returns (uint128, uint128) { uint128 _total = 0; uint128 _withdrawble = 0; for (uint i = 0; i < report.unlocking.length; i++) { _total += report.unlocking[i].balance; if (report.unlocking[i].era <= _eraId) { _withdrawble += report.unlocking[i].balance; } } return (_total, _withdrawble); } function getFreeBalance(Types.OracleData memory report) internal pure returns (uint128) { return report.stashBalance - report.totalBalance; } function isConsistent(Types.OracleData memory report) internal pure returns (bool) { (uint128 _total,) = getTotalUnlocking(report, 0); return report.unlocking.length < type(uint8).max && report.totalBalance == (report.activeBalance + _total) && report.stashBalance >= report.totalBalance; } } library ReportUtils { uint256 constant internal COUNT_OUTMASK = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF00; function isDifferent(uint256 value, uint256 that) internal pure returns (bool) { return (value & COUNT_OUTMASK) != that; } function getCount(uint256 value) internal pure returns (uint8) { return uint8(value); } }









contract Ledger {
    using LedgerUtils for Types.OracleData;
    using SafeCast for uint256;
    event DownwardComplete(uint128 amount);
    event UpwardComplete(uint128 amount);
    event Rewards(uint128 amount, uint128 balance);
    event Slash(uint128 amount, uint128 balance);
    bytes32 public stashAccount;
    bytes32 public controllerAccount;
    uint128 public totalBalance;
    uint128 public lockedBalance;
    uint128 public activeBalance;
    Types.LedgerStatus public status;
    uint128 public cachedTotalBalance;
    uint128 public transferUpwardBalance;
    uint128 public transferDownwardBalance;
    IERC20 internal vKSM;
    IController internal controller;
    ILido public LIDO;
    uint128 public MIN_NOMINATOR_BALANCE;
    bytes32 internal constant GARANTOR = 0x00;
    modifier onlyLido() {
        require(msg.sender == address(LIDO), "LEDGED: NOT_LIDO");
        _;
    }
    modifier onlyOracle() {
        address oracle = IOracleMaster(ILido(LIDO).ORACLE_MASTER()).getOracle(address(this));
        require(msg.sender == oracle, "LEDGED: NOT_ORACLE");
        _;
    }
    function initialize(
        bytes32 _stashAccount,
        bytes32 _controllerAccount,
        address _vKSM,
        address _controller,
        uint128 _minNominatorBalance
    ) external {
        require(address(vKSM) == address(0), "LEDGED: ALREADY_INITIALIZED");
        stashAccount = _stashAccount;
        controllerAccount = _controllerAccount;
        status = Types.LedgerStatus.None;
        LIDO = ILido(msg.sender);
        vKSM = IERC20(_vKSM);
        controller = IController(_controller);
        MIN_NOMINATOR_BALANCE = _minNominatorBalance;
    }
    function setMinNominatorBalance(uint128 _minNominatorBalance) external onlyLido {
        MIN_NOMINATOR_BALANCE = _minNominatorBalance;
    }
    function refreshAllowances() external {
        vKSM.approve(address(controller), type(uint256).max);
    }
    function ledgerStake() public view returns (uint256) {
        return LIDO.ledgerStake(address(this));
    }
    function isEmpty() external view returns (bool) {
        return totalBalance == 0 && transferUpwardBalance == 0 && transferDownwardBalance == 0;
    }
    function nominate(bytes32[] calldata _validators) external onlyLido {
        require(activeBalance >= MIN_NOMINATOR_BALANCE, "LEDGED: NOT_ENOUGH_STAKE");
        controller.nominate(_validators);
    }
    function pushData(uint64 _eraId, Types.OracleData memory _report) external onlyOracle {
        require(stashAccount == _report.stashAccount, "LEDGED: STASH_ACCOUNT_MISMATCH");
        status = _report.stakeStatus;
        activeBalance = _report.activeBalance;
        (uint128 unlockingBalance, uint128 withdrawableBalance) = _report.getTotalUnlocking(_eraId);
        uint128 nonWithdrawableBalance = unlockingBalance - withdrawableBalance;
        if (!_processRelayTransfers(_report)) {
            return;
        }
        uint128 _cachedTotalBalance = cachedTotalBalance;
        if (_cachedTotalBalance < _report.stashBalance) {  
            uint128 reward = _report.stashBalance - _cachedTotalBalance;
            LIDO.distributeRewards(reward, _report.stashBalance);
            emit Rewards(reward, _report.stashBalance);
        }
        else if (_cachedTotalBalance > _report.stashBalance) {
            uint128 slash = _cachedTotalBalance - _report.stashBalance;
            LIDO.distributeLosses(slash, _report.stashBalance);
            emit Slash(slash, _report.stashBalance);
        }
        uint128 _ledgerStake = ledgerStake().toUint128();
        if (_report.stashBalance <= _ledgerStake) {
            uint128 deficit = _ledgerStake - _report.stashBalance;
            if (deficit > 0) {
                uint128 lidoBalance = uint128(LIDO.avaliableForStake());
                uint128 forTransfer = lidoBalance > deficit ? deficit : lidoBalance;
                if (forTransfer > 0) {
                    vKSM.transferFrom(address(LIDO), address(this), forTransfer);
                    controller.transferToRelaychain(forTransfer);
                    transferUpwardBalance += forTransfer;
                }
            }
            if (unlockingBalance > 0) {
                controller.rebond(unlockingBalance);
            }
            uint128 relayFreeBalance = _report.getFreeBalance();
            if (relayFreeBalance > 0 &&
                (_report.stakeStatus == Types.LedgerStatus.Nominator || _report.stakeStatus == Types.LedgerStatus.Idle)) {
                controller.bondExtra(relayFreeBalance);
            } else if (_report.stakeStatus == Types.LedgerStatus.None && relayFreeBalance >= MIN_NOMINATOR_BALANCE) {
                controller.bond(controllerAccount, relayFreeBalance);
            }
        }
        else if (_report.stashBalance > _ledgerStake) {  
            if (_ledgerStake < MIN_NOMINATOR_BALANCE && status != Types.LedgerStatus.Idle) {
                controller.chill();
            }
            uint128 deficit = _report.stashBalance - _ledgerStake;
            uint128 relayFreeBalance = _report.getFreeBalance();
            if (relayFreeBalance > 0) {
                uint128 forTransfer = relayFreeBalance > deficit ? deficit : relayFreeBalance;
                controller.transferToParachain(forTransfer);
                transferDownwardBalance += forTransfer;
                deficit -= forTransfer;
                relayFreeBalance -= forTransfer;
            }
            if (deficit > 0 && withdrawableBalance > 0) {
                controller.withdrawUnbonded();
                deficit -= withdrawableBalance > deficit ? deficit : withdrawableBalance;
            }
            if (nonWithdrawableBalance < deficit) {
                uint128 forUnbond = deficit - nonWithdrawableBalance;
                controller.unbond(forUnbond);
            }
            if (relayFreeBalance > 0) {
                controller.bondExtra(relayFreeBalance);
            }
        }
        cachedTotalBalance = _report.stashBalance;
    }
    function _processRelayTransfers(Types.OracleData memory _report) internal returns(bool) {
        uint128 _transferDownwardBalance = transferDownwardBalance;
        if (_transferDownwardBalance > 0) {
            uint128 totalDownwardTransferred = uint128(vKSM.balanceOf(address(this)));
            if (totalDownwardTransferred >= _transferDownwardBalance ) {
                vKSM.transfer(address(LIDO), _transferDownwardBalance);
                cachedTotalBalance -= _transferDownwardBalance;
                transferDownwardBalance = 0;
                emit DownwardComplete(_transferDownwardBalance);
                _transferDownwardBalance = 0;
            }
        }
        uint128 _transferUpwardBalance = transferUpwardBalance;
        if (_transferUpwardBalance > 0) {
            uint128 ledgerFreeBalance = (totalBalance - lockedBalance);
            uint128 freeBalanceIncrement = _report.getFreeBalance() - ledgerFreeBalance;
            if (freeBalanceIncrement >= _transferUpwardBalance) {
                cachedTotalBalance += _transferUpwardBalance;
                transferUpwardBalance = 0;
                emit UpwardComplete(_transferUpwardBalance);
                _transferUpwardBalance = 0;
            }
        }
        if (_transferDownwardBalance == 0 && _transferUpwardBalance == 0) {
            totalBalance = _report.stashBalance;
            lockedBalance = _report.totalBalance;
            return true;
        }
        return false;
    }
}