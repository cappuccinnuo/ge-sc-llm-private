pragma solidity 0.6.12;
library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, 'SafeMath: addition overflow'); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, 'SafeMath: subtraction overflow'); } function sub( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, 'SafeMath: multiplication overflow'); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, 'SafeMath: division by zero'); } function div( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, 'SafeMath: modulo by zero'); } function mod( uint256 a, uint256 b, string memory errorMessage ) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } function min(uint256 x, uint256 y) internal pure returns (uint256 z) { z = x < y ? x : y; } function sqrt(uint256 y) internal pure returns (uint256 z) { if (y > 3) { z = y; uint256 x = y / 2 + 1; while (x < z) { z = x; x = (y / x + x) / 2; } } else if (y != 0) { z = 1; } } } interface IBEP20 { function totalSupply() external view returns (uint256); function decimals() external view returns (uint8); function symbol() external view returns (string memory); function name() external view returns (string memory); function getOwner() external view returns (address); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address _owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, 'Address: insufficient balance'); (bool success, ) = recipient.call{value: amount}(''); require(success, 'Address: unable to send value, recipient may have reverted'); } function functionCall(address target, bytes memory data) internal returns (bytes memory) { return functionCall(target, data, 'Address: low-level call failed'); } function functionCall( address target, bytes memory data, string memory errorMessage ) internal returns (bytes memory) { return _functionCallWithValue(target, data, 0, errorMessage); } function functionCallWithValue( address target, bytes memory data, uint256 value ) internal returns (bytes memory) { return functionCallWithValue(target, data, value, 'Address: low-level call with value failed'); } function functionCallWithValue( address target, bytes memory data, uint256 value, string memory errorMessage ) internal returns (bytes memory) { require(address(this).balance >= value, 'Address: insufficient balance for call'); return _functionCallWithValue(target, data, value, errorMessage); } function _functionCallWithValue( address target, bytes memory data, uint256 weiValue, string memory errorMessage ) private returns (bytes memory) { require(isContract(target), 'Address: call to non-contract'); (bool success, bytes memory returndata) = target.call{value: weiValue}(data); if (success) { return returndata; } else { if (returndata.length > 0) { assembly { let returndata_size := mload(returndata) revert(add(32, returndata), returndata_size) } } else { revert(errorMessage); } } } } library SafeBEP20 { using SafeMath for uint256; using Address for address; function safeTransfer( IBEP20 token, address to, uint256 value ) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom( IBEP20 token, address from, address to, uint256 value ) internal { _callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove( IBEP20 token, address spender, uint256 value ) internal { require( (value == 0) || (token.allowance(address(this), spender) == 0), 'SafeBEP20: approve from non-zero to non-zero allowance' ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance( IBEP20 token, address spender, uint256 value ) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance( IBEP20 token, address spender, uint256 value ) internal { uint256 newAllowance = token.allowance(address(this), spender).sub( value, 'SafeBEP20: decreased allowance below zero' ); _callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function _callOptionalReturn(IBEP20 token, bytes memory data) private { bytes memory returndata = address(token).functionCall(data, 'SafeBEP20: low-level call failed'); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), 'SafeBEP20: BEP20 operation did not succeed'); } } } abstract contract Context { function _msgSender() internal view virtual returns (address payable) { return msg.sender; } function _msgData() internal view virtual returns (bytes memory) { this; return msg.data; } } abstract contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor() public { _setOwner(_msgSender()); } function owner() public view virtual returns (address) { return _owner; } modifier onlyOwner() { require(owner() == _msgSender(), "Ownable: caller is not the owner"); _; } function transferOwnership(address newOwner) external virtual onlyOwner { require(newOwner != address(0), "Ownable: new owner is the zero address"); _setOwner(newOwner); } function _setOwner(address newOwner) private { address oldOwner = _owner; _owner = newOwner; emit OwnershipTransferred(oldOwner, newOwner); } }



interface IMigratorChef {
    function migrate(IBEP20 token) external returns (IBEP20);
}
contract MasterChef is Ownable {
    using SafeMath for uint256;
    using SafeBEP20 for IBEP20;
    struct UserInfo {
        uint256 amount;      
        uint256 rewardDebt;  
    }
    struct PoolInfo {
        IBEP20 lpToken;            
        uint256 allocPoint;        
        uint256 lastRewardBlock;   
        uint256 accXttPerShare;  
        uint256 executeTimestamp;  
        bool withUpdate;
        bool executed;
    }
    struct PoolAllocPointInfo {
        uint256 pid;        
        uint256 allocPoint;   
        uint256 executeTimestamp;  
        bool withUpdate;
        bool executed;
    }
    IBEP20 public xtt;  
    uint256 public xttPerBlock;
    uint256 public BONUS_MULTIPLIER = 1;
    uint256 public NEW_BONUS_MULTIPLIER = 1;
    uint256 public NEW_BONUS_MULTIPLIER_TIMESTAMP = 0;
    IMigratorChef public migrator;
    IMigratorChef public newMigrator;
    uint256 public newMigratorExecuteTimestamp = 0;
    PoolInfo[] public poolInfo;
    PoolInfo[] public waitingPoolInfo;  
    PoolAllocPointInfo[] public poolAllocPointInfo;  
    mapping (uint256 => mapping (address => UserInfo)) public userInfo;
    uint256 public totalAllocPoint = 0;
    uint256 public startBlock;
    uint256 public constant MIN_TIME_LOCK_PERIOD = 24 hours;  
    uint256 public constant MAX_ARRAY_LENGTH = 100;  
    event Deposit(address indexed user, uint256 indexed pid, uint256 amount);
    event Withdraw(address indexed user, uint256 indexed pid, uint256 amount);
    event EmergencyWithdraw(address indexed user, uint256 indexed pid, uint256 amount);
    event SetMigrator(address indexed user, IMigratorChef migrator);
    event UpdateMultiplier(address indexed user, uint256 multiplierNumber);
    constructor(
        IBEP20 _xtt,
        uint256 _xttPerBlock,
        uint256 _startBlock
    ) public {
        xtt = _xtt;
        xttPerBlock = _xttPerBlock;
        startBlock = _startBlock;
        poolInfo.push(PoolInfo({
            lpToken: _xtt,
            allocPoint: 1000,
            lastRewardBlock: startBlock,
            accXttPerShare: 0,
            executeTimestamp: block.timestamp,
            withUpdate: false,
            executed: true
        }));
        totalAllocPoint = 1000;
    }
    function updateMultiplier(uint256 multiplierNumber, uint256 executeTimestamp) external onlyOwner {
        require(
            executeTimestamp >= block.timestamp.add(MIN_TIME_LOCK_PERIOD),
            "executeTimestamp cannot be sooner than MIN_TIME_LOCK_PERIOD"
        );
        if(NEW_BONUS_MULTIPLIER_TIMESTAMP > 0 && block.timestamp >= NEW_BONUS_MULTIPLIER_TIMESTAMP){
            if(BONUS_MULTIPLIER != NEW_BONUS_MULTIPLIER){
                BONUS_MULTIPLIER = NEW_BONUS_MULTIPLIER;
            }
        }
        NEW_BONUS_MULTIPLIER = multiplierNumber;
        NEW_BONUS_MULTIPLIER_TIMESTAMP = executeTimestamp;
        emit UpdateMultiplier(msg.sender, multiplierNumber);
    }
    function poolLength() external view returns (uint256) {
        return poolInfo.length;
    }
    function add(uint256 _allocPoint, IBEP20 _lpToken, bool _withUpdate, uint256 _executeTimestamp) external onlyOwner {
        require(
            _executeTimestamp >= block.timestamp.add(MIN_TIME_LOCK_PERIOD),
            "_executeTimestamp cannot be sooner than MIN_TIME_LOCK_PERIOD"
        );
        require(
            waitingPoolInfo.length < MAX_ARRAY_LENGTH,
            "Please call executeAddPools function to process adding previous pools before adding more pools"
        );
        waitingPoolInfo.push(PoolInfo({
            lpToken: _lpToken,
            allocPoint: _allocPoint,
            lastRewardBlock: 0,
            accXttPerShare: 0,
            executeTimestamp: _executeTimestamp,
            withUpdate: _withUpdate,
            executed: false
        }));
    }
    function executeAddPools() external onlyOwner {
        uint256 length = waitingPoolInfo.length;
        if(length > 0){
            for (uint256 pid = 0; pid < length; ++pid) {
                PoolInfo storage pool = waitingPoolInfo[pid];
                if(!pool.executed && pool.executeTimestamp <= block.timestamp){
                    if (pool.withUpdate) {
                        massUpdatePools();
                    }
                    uint256 lastRewardBlock = block.number > startBlock ? block.number : startBlock;
                    totalAllocPoint = totalAllocPoint.add(pool.allocPoint);
                    poolInfo.push(PoolInfo({
                        lpToken: pool.lpToken,
                        allocPoint: pool.allocPoint,
                        lastRewardBlock: lastRewardBlock,
                        accXttPerShare: 0,
                        executeTimestamp: pool.executeTimestamp,
                        withUpdate: pool.withUpdate,
                        executed: true
                    }));
                    pool.executed = true;
                    updateStakingPool();
                    removeWaitingPool(pid);
                    pid--;
                    length--;   
                }
            }    
        }
    }
    function removeWaitingPool(uint index)  internal onlyOwner {
        if (index >= waitingPoolInfo.length) return;
        for (uint i = index; i<waitingPoolInfo.length-1; i++){
            waitingPoolInfo[i] = waitingPoolInfo[i+1];
        }
        waitingPoolInfo.pop();
    }
    function set(uint256 _pid, uint256 _allocPoint, bool _withUpdate, uint256 _executeTimestamp) external onlyOwner {
        require(
            _executeTimestamp >= block.timestamp.add(MIN_TIME_LOCK_PERIOD),
            "_executeTimestamp cannot be sooner than MIN_TIME_LOCK_PERIOD"
        );
        require(
            poolAllocPointInfo.length < MAX_ARRAY_LENGTH,
            "Please call executeUpdateAllocPoint function to process previous data before updating more pools"
        );
        poolAllocPointInfo.push(PoolAllocPointInfo({
            pid: _pid,
            allocPoint: _allocPoint,
            executeTimestamp: _executeTimestamp,
            withUpdate: _withUpdate,
            executed: false
        }));
    }
    function executeUpdateAllocPoint() external onlyOwner {
        uint256 length = poolAllocPointInfo.length;
        if(length > 0){
            for (uint256 index = 0; index < length; ++index) {
                PoolAllocPointInfo storage poolAllocPoint = poolAllocPointInfo[index];
                if(!poolAllocPoint.executed && poolAllocPoint.executeTimestamp <= block.timestamp){
                    if (poolAllocPoint.withUpdate) {
                        massUpdatePools();
                    }else{
                        updatePool(poolAllocPoint.pid);
                    }
                    uint256 prevAllocPoint = poolInfo[poolAllocPoint.pid].allocPoint;
                    if (prevAllocPoint != poolAllocPoint.allocPoint) {
                        poolInfo[poolAllocPoint.pid].allocPoint = poolAllocPoint.allocPoint;
                        totalAllocPoint = totalAllocPoint.sub(prevAllocPoint).add(poolAllocPoint.allocPoint);
                        updateStakingPool();
                    }
                    poolAllocPoint.executed = true;
                    removeAllocPoint(index);
                    index--;
                    length--;
                }
            }
        }
    }
    function removeAllocPoint(uint index)  internal onlyOwner {
        if (index >= poolAllocPointInfo.length) return;
        for (uint i = index; i<poolAllocPointInfo.length-1; i++){
            poolAllocPointInfo[i] = poolAllocPointInfo[i+1];
        }
        poolAllocPointInfo.pop();
    }
    function updateStakingPool() internal {
        uint256 length = poolInfo.length;
        uint256 points = 0;
        for (uint256 pid = 1; pid < length; ++pid) {
            points = points.add(poolInfo[pid].allocPoint);
        }
        if (points != 0) {
            points = points.div(3);
            totalAllocPoint = totalAllocPoint.sub(poolInfo[0].allocPoint).add(points);
            poolInfo[0].allocPoint = points;
        }
    }
    function setMigrator(IMigratorChef _migrator, uint256 _executeTimestamp) external onlyOwner {
        require(
            _executeTimestamp >= block.timestamp.add(MIN_TIME_LOCK_PERIOD),
            "_executeTimestamp cannot be sooner than MIN_TIME_LOCK_PERIOD"
        );
        newMigrator = _migrator;
        newMigratorExecuteTimestamp = _executeTimestamp;
        emit SetMigrator(msg.sender, _migrator);
    }
    function executeSetMigrator() external onlyOwner {
        if(newMigratorExecuteTimestamp > 0 && newMigratorExecuteTimestamp <= block.timestamp){
            migrator = newMigrator;
            newMigratorExecuteTimestamp = 0;
            emit SetMigrator(msg.sender, newMigrator);
        }
    }
    function migrate(uint256 _pid) external {
        require(address(migrator) != address(0), "migrate: no migrator");
        PoolInfo storage pool = poolInfo[_pid];
        IBEP20 lpToken = pool.lpToken;
        uint256 bal = lpToken.balanceOf(address(this));
        lpToken.safeApprove(address(migrator), bal);
        IBEP20 newLpToken = migrator.migrate(lpToken);
        require(bal == newLpToken.balanceOf(address(this)), "migrate: bad");
        pool.lpToken = newLpToken;
    }
    function getMultiplier(uint256 _from, uint256 _to) public view returns (uint256) {
        if(NEW_BONUS_MULTIPLIER_TIMESTAMP > 0 && block.timestamp >= NEW_BONUS_MULTIPLIER_TIMESTAMP){
            return _to.sub(_from).mul(NEW_BONUS_MULTIPLIER);
        }
        return _to.sub(_from).mul(BONUS_MULTIPLIER);
    }
    function pendingCake(uint256 _pid, address _user) external view returns (uint256) {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][_user];
        uint256 accXttPerShare = pool.accXttPerShare;
        uint256 lpSupply = pool.lpToken.balanceOf(address(this));
        if (block.number > pool.lastRewardBlock && lpSupply != 0) {
            uint256 multiplier = getMultiplier(pool.lastRewardBlock, block.number);
            uint256 cakeReward = multiplier.mul(xttPerBlock).mul(pool.allocPoint).div(totalAllocPoint);
            accXttPerShare = accXttPerShare.add(cakeReward.mul(1e12).div(lpSupply));
        }
        return user.amount.mul(accXttPerShare).div(1e12).sub(user.rewardDebt);
    }
    function massUpdatePools() public {
        uint256 length = poolInfo.length;
        for (uint256 pid = 0; pid < length; ++pid) {
            updatePool(pid);
        }
    }
    function updatePool(uint256 _pid) public {
        PoolInfo storage pool = poolInfo[_pid];
        if (block.number <= pool.lastRewardBlock) {
            return;
        }
        uint256 lpSupply = pool.lpToken.balanceOf(address(this));
        if (lpSupply == 0) {
            pool.lastRewardBlock = block.number;
            return;
        }
        uint256 multiplier = getMultiplier(pool.lastRewardBlock, block.number);
        uint256 xttReward = multiplier.mul(xttPerBlock).mul(pool.allocPoint).div(totalAllocPoint);
        pool.accXttPerShare = pool.accXttPerShare.add(xttReward.mul(1e12).div(lpSupply));
        pool.lastRewardBlock = block.number;
    }
    function deposit(uint256 _pid, uint256 _amount) external {
        require (_pid != 0, 'deposit XTT by staking');
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        updatePool(_pid);
        if (user.amount > 0) {
            uint256 pending = user.amount.mul(pool.accXttPerShare).div(1e12).sub(user.rewardDebt);
            if(pending > 0) {
                safeXttTransfer(msg.sender, pending);
            }
        }
        if (_amount > 0) {
            pool.lpToken.safeTransferFrom(address(msg.sender), address(this), _amount);
            user.amount = user.amount.add(_amount);
        }
        user.rewardDebt = user.amount.mul(pool.accXttPerShare).div(1e12);
        emit Deposit(msg.sender, _pid, _amount);
    }
    function withdraw(uint256 _pid, uint256 _amount) external {
        require (_pid != 0, 'withdraw XTT by unstaking');
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        require(user.amount >= _amount, "withdraw: not good");
        updatePool(_pid);
        uint256 pending = user.amount.mul(pool.accXttPerShare).div(1e12).sub(user.rewardDebt);
        if(pending > 0) {
            safeXttTransfer(msg.sender, pending);
        }
        if(_amount > 0) {
            user.amount = user.amount.sub(_amount);
            pool.lpToken.safeTransfer(address(msg.sender), _amount);
        }
        user.rewardDebt = user.amount.mul(pool.accXttPerShare).div(1e12);
        emit Withdraw(msg.sender, _pid, _amount);
    }
    function enterStaking(uint256 _amount) external {
        PoolInfo storage pool = poolInfo[0];
        UserInfo storage user = userInfo[0][msg.sender];
        updatePool(0);
        if (user.amount > 0) {
            uint256 pending = user.amount.mul(pool.accXttPerShare).div(1e12).sub(user.rewardDebt);
            if(pending > 0) {
                safeXttTransfer(msg.sender, pending);
            }
        }
        if(_amount > 0) {
            pool.lpToken.safeTransferFrom(address(msg.sender), address(this), _amount);
            user.amount = user.amount.add(_amount);
        }
        user.rewardDebt = user.amount.mul(pool.accXttPerShare).div(1e12);
        emit Deposit(msg.sender, 0, _amount);
    }
    function leaveStaking(uint256 _amount) external {
        PoolInfo storage pool = poolInfo[0];
        UserInfo storage user = userInfo[0][msg.sender];
        require(user.amount >= _amount, "withdraw: not good");
        updatePool(0);
        uint256 pending = user.amount.mul(pool.accXttPerShare).div(1e12).sub(user.rewardDebt);
        if(pending > 0) {
            safeXttTransfer(msg.sender, pending);
        }
        if(_amount > 0) {
            user.amount = user.amount.sub(_amount);
            pool.lpToken.safeTransfer(address(msg.sender), _amount);
        }
        user.rewardDebt = user.amount.mul(pool.accXttPerShare).div(1e12);
        emit Withdraw(msg.sender, 0, _amount);
    }
    function emergencyWithdraw(uint256 _pid) external {
        PoolInfo storage pool = poolInfo[_pid];
        UserInfo storage user = userInfo[_pid][msg.sender];
        pool.lpToken.safeTransfer(address(msg.sender), user.amount);
        emit EmergencyWithdraw(msg.sender, _pid, user.amount);
        user.amount = 0;
        user.rewardDebt = 0;
    }
    function safeXttTransfer(address _to, uint256 _amount) internal {
        xtt.safeTransfer(_to, _amount);
    }
}