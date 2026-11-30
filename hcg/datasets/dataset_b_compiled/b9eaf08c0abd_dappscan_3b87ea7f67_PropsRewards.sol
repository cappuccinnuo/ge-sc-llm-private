pragma solidity ^0.4.24;
contract Initializable { bool private initialized; bool private initializing; modifier initializer() { require(initializing || isConstructor() || !initialized, "Contract instance has already been initialized"); bool isTopLevelCall = !initializing; if (isTopLevelCall) { initializing = true; initialized = true; } _; if (isTopLevelCall) { initializing = false; } } function isConstructor() private view returns (bool) { uint256 cs; assembly { cs := extcodesize(address) } return cs == 0; } uint256[50] private ______gap; } library SafeMath { function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { require(b > 0); uint256 c = a / b; return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { require(b <= a); uint256 c = a - b; return c; } function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a); return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { require(b != 0); return a % b; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address who) external view returns (uint256); function allowance(address owner, address spender) external view returns (uint256); function transfer(address to, uint256 value) external returns (bool); function approve(address spender, uint256 value) external returns (bool); function transferFrom(address from, address to, uint256 value) external returns (bool); event Transfer( address indexed from, address indexed to, uint256 value ); event Approval( address indexed owner, address indexed spender, uint256 value ); } contract ERC20 is Initializable, IERC20 { using SafeMath for uint256; mapping (address => uint256) private _balances; mapping (address => mapping (address => uint256)) private _allowed; uint256 private _totalSupply; function totalSupply() public view returns (uint256) { return _totalSupply; } function balanceOf(address owner) public view returns (uint256) { return _balances[owner]; } function allowance( address owner, address spender ) public view returns (uint256) { return _allowed[owner][spender]; } function transfer(address to, uint256 value) public returns (bool) { _transfer(msg.sender, to, value); return true; } function approve(address spender, uint256 value) public returns (bool) { require(spender != address(0)); _allowed[msg.sender][spender] = value; emit Approval(msg.sender, spender, value); return true; } function transferFrom( address from, address to, uint256 value ) public returns (bool) { require(value <= _allowed[from][msg.sender]); _allowed[from][msg.sender] = _allowed[from][msg.sender].sub(value); _transfer(from, to, value); return true; } function increaseAllowance( address spender, uint256 addedValue ) public returns (bool) { require(spender != address(0)); _allowed[msg.sender][spender] = ( _allowed[msg.sender][spender].add(addedValue)); emit Approval(msg.sender, spender, _allowed[msg.sender][spender]); return true; } function decreaseAllowance( address spender, uint256 subtractedValue ) public returns (bool) { require(spender != address(0)); _allowed[msg.sender][spender] = ( _allowed[msg.sender][spender].sub(subtractedValue)); emit Approval(msg.sender, spender, _allowed[msg.sender][spender]); return true; } function _transfer(address from, address to, uint256 value) internal { require(value <= _balances[from]); require(to != address(0)); _balances[from] = _balances[from].sub(value); _balances[to] = _balances[to].add(value); emit Transfer(from, to, value); } function _mint(address account, uint256 amount) internal { require(account != 0); _totalSupply = _totalSupply.add(amount); _balances[account] = _balances[account].add(amount); emit Transfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal { require(account != 0); require(amount <= _balances[account]); _totalSupply = _totalSupply.sub(amount); _balances[account] = _balances[account].sub(amount); emit Transfer(account, address(0), amount); } function _burnFrom(address account, uint256 amount) internal { require(amount <= _allowed[account][msg.sender]); _allowed[account][msg.sender] = _allowed[account][msg.sender].sub( amount); _burn(account, amount); } uint256[50] private ______gap; } library PropsRewardsLib { using SafeMath for uint256; enum ParameterName { ApplicationRewardsPercent, ApplicationRewardsMaxVariationPercent, ValidatorMajorityPercent, ValidatorRewardsPercent} enum RewardedEntityType { Application, Validator } struct Parameter { uint256 currentValue; uint256 previousValue; uint256 rewardsDay; } struct RewardedEntity { bytes32 name; address rewardsAddress; address sidechainAddress; bool isInitializedState; RewardedEntityType entityType; } struct RewardedEntityList { mapping (address => bool) current; mapping (address => bool) previous; address[] currentList; address[] previousList; uint256 rewardsDay; } struct DailyRewards { mapping (bytes32 => Submission) submissions; bytes32[] submittedRewardsHashes; uint256 totalSupply; bytes32 lastConfirmedRewardsHash; uint256 lastRewardsDay; } struct Submission { mapping (address => bool) validators; address[] validatorsList; uint256 confirmations; uint256 finalized; bool isInitializedState; } struct Data { mapping (address => RewardedEntity) applications; address[] applicationsList; mapping (address => RewardedEntity) validators; address[] validatorsList; mapping (uint256 => Parameter) parameters; RewardedEntityList selectedValidators; RewardedEntityList selectedApplications; DailyRewards dailyRewards; uint256 minSecondsBetweenDays; uint256 rewardsStartTimestamp; uint256 maxTotalSupply; uint256 lastRewardsDay; } modifier onlyOneRewardsHashPerValidator(Data storage _self, bytes32 _rewardsHash) { require( !_self.dailyRewards.submissions[_rewardsHash].validators[msg.sender], "Must be one submission per validator" ); _; } modifier onlyExistingApplications(Data storage _self, address[] _entities) { for (uint256 i = 0; i < _entities.length; i++) { require( _self.applications[_entities[i]].isInitializedState, "Application must exist" ); } _; } modifier onlyExistingValidators(Data storage _self, address[] _entities) { for (uint256 i = 0; i < _entities.length; i++) { require( _self.validators[_entities[i]].isInitializedState, "Validator must exist" ); } _; } modifier onlySelectedValidators(Data storage _self, uint256 _rewardsDay) { if (_getSelectedRewardedEntityListType(_self.selectedValidators, _rewardsDay) == 0) { require ( _self.selectedValidators.current[msg.sender], "Must be a current selected validator" ); } else { require ( _self.selectedValidators.previous[msg.sender], "Must be a previous selected validator" ); } _; } modifier onlyValidRewardsDay(Data storage _self, uint256 _rewardsDay) { require( _currentRewardsDay(_self) > _rewardsDay && _rewardsDay > _self.lastRewardsDay, "Must be for a previous day but after the last rewards day" ); _; } modifier onlyValidFutureRewardsDay(Data storage _self, uint256 _rewardsDay) { require( _rewardsDay >= _currentRewardsDay(_self), "Must be future rewardsDay" ); _; } modifier onlyValidAddresses(address _rewardsAddress, address _sidechainAddress) { require( _rewardsAddress != address(0) && _sidechainAddress != address(0), "Must have valid rewards and sidechain addresses" ); _; } function calculateValidatorRewards( Data storage _self, uint256 _rewardsDay, bytes32 _rewardsHash, bool _allValidators ) public view returns (uint256) { uint256 numOfValidators; if (_self.dailyRewards.submissions[_rewardsHash].finalized == 1) { if (_allValidators) { numOfValidators = _requiredValidatorsForValidatorsRewards(_self, _rewardsDay); if (numOfValidators > _self.dailyRewards.submissions[_rewardsHash].confirmations) return 0; } else { numOfValidators = _self.dailyRewards.submissions[_rewardsHash].confirmations; } uint256 rewardsPerValidator = _getValidatorRewardsDailyAmountPerValidator(_self, _rewardsDay, numOfValidators); return rewardsPerValidator; } return 0; } function calculateApplicationRewards( Data storage _self, uint256 _rewardsDay, bytes32 _rewardsHash, address[] _applications, uint256[] _amounts, uint256 _currentTotalSupply ) public onlyValidRewardsDay(_self, _rewardsDay) onlyOneRewardsHashPerValidator(_self, _rewardsHash) onlySelectedValidators(_self, _rewardsDay) returns (uint256) { require( _rewardsHashIsValid(_rewardsDay, _rewardsHash, _applications, _amounts), "Rewards Hash is invalid" ); if (!_self.dailyRewards.submissions[_rewardsHash].isInitializedState) { _self.dailyRewards.submissions[_rewardsHash].isInitializedState = true; _self.dailyRewards.submittedRewardsHashes.push(_rewardsHash); } _self.dailyRewards.submissions[_rewardsHash].validators[msg.sender] = true; _self.dailyRewards.submissions[_rewardsHash].validatorsList.push(msg.sender); _self.dailyRewards.submissions[_rewardsHash].confirmations++; if (_self.dailyRewards.submissions[_rewardsHash].confirmations == _requiredValidatorsForAppRewards(_self, _rewardsDay)) { uint256 sum = _validateSubmittedData(_self, _applications, _amounts); require( sum <= _getMaxAppRewardsDailyAmount(_self, _rewardsDay, _currentTotalSupply), "Rewards data is invalid - exceed daily variation" ); _finalizeDailyApplicationRewards(_self, _rewardsDay, _rewardsHash, _currentTotalSupply); return sum; } return 0; } function _finalizeDailyApplicationRewards(Data storage _self, uint256 _rewardsDay, bytes32 _rewardsHash, uint256 _currentTotalSupply) public returns (bool) { _self.dailyRewards.totalSupply = _currentTotalSupply; _self.dailyRewards.lastConfirmedRewardsHash = _rewardsHash; _self.dailyRewards.lastRewardsDay = _rewardsDay; _self.dailyRewards.submissions[_rewardsHash].finalized = 1; return true; } function getParameterValue( Data storage _self, ParameterName _name, uint256 _rewardsDay ) public view returns (uint256) { if (_rewardsDay >= _self.parameters[uint256(_name)].rewardsDay) { return _self.parameters[uint256(_name)].currentValue; } else { return _self.parameters[uint256(_name)].previousValue; } } function updateParameter( Data storage _self, ParameterName _name, uint256 _value, uint256 _rewardsDay ) public onlyValidFutureRewardsDay(_self, _rewardsDay) returns (bool) { if (_rewardsDay <= _self.parameters[uint256(_name)].rewardsDay) { _self.parameters[uint256(_name)].currentValue = _value; _self.parameters[uint256(_name)].rewardsDay = _rewardsDay; } else { _self.parameters[uint256(_name)].previousValue = _self.parameters[uint256(_name)].currentValue; _self.parameters[uint256(_name)].currentValue = _value; _self.parameters[uint256(_name)].rewardsDay = _rewardsDay; } return true; } function updateEntity( Data storage _self, RewardedEntityType _entityType, bytes32 _name, address _rewardsAddress, address _sidechainAddress ) public onlyValidAddresses(_rewardsAddress, _sidechainAddress) returns (bool) { if (_entityType == RewardedEntityType.Application) { updateApplication(_self, _name, _rewardsAddress, _sidechainAddress); } else { updateValidator(_self, _name, _rewardsAddress, _sidechainAddress); } return true; } function updateApplication( Data storage _self, bytes32 _name, address _rewardsAddress, address _sidechainAddress ) public returns (uint256) { _self.applications[msg.sender].name = _name; _self.applications[msg.sender].rewardsAddress = _rewardsAddress; _self.applications[msg.sender].sidechainAddress = _sidechainAddress; if (!_self.applications[msg.sender].isInitializedState) { _self.applicationsList.push(msg.sender); _self.applications[msg.sender].isInitializedState = true; _self.applications[msg.sender].entityType = RewardedEntityType.Application; } return uint256(RewardedEntityType.Application); } function updateValidator( Data storage _self, bytes32 _name, address _rewardsAddress, address _sidechainAddress ) public returns (uint256) { _self.validators[msg.sender].name = _name; _self.validators[msg.sender].rewardsAddress = _rewardsAddress; _self.validators[msg.sender].sidechainAddress = _sidechainAddress; if (!_self.validators[msg.sender].isInitializedState) { _self.validatorsList.push(msg.sender); _self.validators[msg.sender].isInitializedState = true; _self.validators[msg.sender].entityType = RewardedEntityType.Validator; } return uint256(RewardedEntityType.Validator); } function setValidators( Data storage _self, uint256 _rewardsDay, address[] _validators ) public onlyValidFutureRewardsDay(_self, _rewardsDay) onlyExistingValidators(_self, _validators) returns (bool) { if (_rewardsDay > _self.selectedValidators.rewardsDay && _self.selectedValidators.currentList.length > 0) _updatePreviousEntityList(_self.selectedValidators); _updateCurrentEntityList(_self.selectedValidators, _validators); _self.selectedValidators.rewardsDay = _rewardsDay; return true; } function setApplications( Data storage _self, uint256 _rewardsDay, address[] _applications ) public onlyValidFutureRewardsDay(_self, _rewardsDay) onlyExistingApplications(_self, _applications) returns (bool) { if (_rewardsDay > _self.selectedApplications.rewardsDay && _self.selectedApplications.currentList.length > 0) _updatePreviousEntityList(_self.selectedApplications); _updateCurrentEntityList(_self.selectedApplications, _applications); _self.selectedApplications.rewardsDay = _rewardsDay; return true; } function getEntities( Data storage _self, RewardedEntityType _entityType, uint256 _rewardsDay ) public view returns (address[]) { if (_entityType == RewardedEntityType.Application) { if (_getSelectedRewardedEntityListType(_self.selectedApplications, _rewardsDay) == 0) { return _self.selectedApplications.currentList; } else { return _self.selectedApplications.previousList; } } else { if (_getSelectedRewardedEntityListType(_self.selectedValidators, _rewardsDay) == 0) { return _self.selectedValidators.currentList; } else { return _self.selectedValidators.previousList; } } } function _getSelectedRewardedEntityListType(RewardedEntityList _rewardedEntitylist, uint256 _rewardsDay) internal pure returns (uint256) { if (_rewardsDay >= _rewardedEntitylist.rewardsDay) { return 0; } else { return 1; } } function _getMaxAppRewardsDailyAmount( Data storage _self, uint256 _rewardsDay, uint256 _currentTotalSupply ) public view returns (uint256) { return ((_self.maxTotalSupply.sub(_currentTotalSupply)).mul( getParameterValue(_self, ParameterName.ApplicationRewardsPercent, _rewardsDay)).mul( getParameterValue(_self, ParameterName.ApplicationRewardsMaxVariationPercent, _rewardsDay))).div(1e16); } function _getValidatorRewardsDailyAmountPerValidator( Data storage _self, uint256 _rewardsDay, uint256 _numOfValidators ) public view returns (uint256) { return (((_self.maxTotalSupply.sub(_self.dailyRewards.totalSupply)).mul( getParameterValue(_self, ParameterName.ValidatorRewardsPercent, _rewardsDay))).div(1e8)).div(_numOfValidators); } function _validateSubmittedData( Data storage _self, address[] _applications, uint256[] _amounts ) public view returns (uint256) { uint256 sum; bool valid = true; for (uint256 i = 0; i < _amounts.length; i++) { sum = sum.add(_amounts[i]); if (!_self.applications[_applications[i]].isInitializedState) valid = false; } require( sum > 0 && valid, "Sum zero or none existing app submitted" ); return sum; } function _rewardsHashIsValid( uint256 _rewardsDay, bytes32 _rewardsHash, address[] _applications, uint256[] _amounts ) public pure returns (bool) { return _applications.length > 0 && _applications.length == _amounts.length && keccak256(abi.encodePacked(_rewardsDay, _applications.length, _amounts.length, _applications, _amounts)) == _rewardsHash; } function _requiredValidatorsForValidatorsRewards(Data storage _self, uint256 _rewardsDay) public view returns (uint256) { if (_getSelectedRewardedEntityListType(_self.selectedValidators, _rewardsDay) == 0) { return _self.selectedValidators.currentList.length; } else { return _self.selectedValidators.previousList.length; } } function _requiredValidatorsForAppRewards(Data storage _self, uint256 _rewardsDay) public view returns (uint256) { if (_getSelectedRewardedEntityListType(_self.selectedValidators, _rewardsDay) == 0) { return ((_self.selectedValidators.currentList.length.mul(getParameterValue(_self, ParameterName.ValidatorMajorityPercent, _rewardsDay))).div(1e8)).add(1); } else { return ((_self.selectedValidators.previousList.length.mul(getParameterValue(_self, ParameterName.ValidatorMajorityPercent, _rewardsDay))).div(1e8)).add(1); } } function _currentRewardsDay(Data storage _self) public view returns (uint256) { if (_self.minSecondsBetweenDays > 0) { return (block.timestamp.sub(_self.rewardsStartTimestamp)).div(_self.minSecondsBetweenDays).add(1); } else { return 0; } } function _updateCurrentEntityList( RewardedEntityList storage _rewardedEntitylist, address[] _entities ) internal returns (bool) { bool emptyCurrentList = _rewardedEntitylist.currentList.length == 0; if (!emptyCurrentList && _rewardedEntitylist.currentList.length != _entities.length) { _deleteCurrentEntityList(_rewardedEntitylist); emptyCurrentList = true; } for (uint256 i = 0; i < _entities.length; i++) { if (emptyCurrentList) { _rewardedEntitylist.currentList.push(_entities[i]); } else { _rewardedEntitylist.currentList[i] = _entities[i]; } _rewardedEntitylist.current[_entities[i]] = true; } return true; } function _updatePreviousEntityList(RewardedEntityList storage _rewardedEntitylist) internal returns (bool) { bool emptyPreviousList = _rewardedEntitylist.previousList.length == 0; if ( !emptyPreviousList && _rewardedEntitylist.previousList.length != _rewardedEntitylist.currentList.length ) { _deletePreviousEntityList(_rewardedEntitylist); emptyPreviousList = true; } for (uint256 i = 0; i < _rewardedEntitylist.currentList.length; i++) { if (emptyPreviousList) { _rewardedEntitylist.previousList.push(_rewardedEntitylist.currentList[i]); } else { _rewardedEntitylist.previousList[i] = _rewardedEntitylist.currentList[i]; } _rewardedEntitylist.previous[_rewardedEntitylist.currentList[i]] = true; } return true; } function _deleteCurrentEntityList(RewardedEntityList storage _rewardedEntitylist) internal returns (bool) { for (uint256 i = 0; i < _rewardedEntitylist.currentList.length ; i++) { delete _rewardedEntitylist.current[_rewardedEntitylist.currentList[i]]; } delete _rewardedEntitylist.currentList; return true; } function _deletePreviousEntityList(RewardedEntityList storage _rewardedEntitylist) internal returns (bool) { for (uint256 i = 0; i < _rewardedEntitylist.previousList.length ; i++) { delete _rewardedEntitylist.previous[_rewardedEntitylist.previousList[i]]; } delete _rewardedEntitylist.previousList; return true; } function _resetDailyRewards( Data storage _self ) public returns (bool) { _self.lastRewardsDay = _self.dailyRewards.lastRewardsDay; bytes32[] memory rewardsHashes = _self.dailyRewards.submittedRewardsHashes; for (uint256 i = 0; i < rewardsHashes.length; i++) { for (uint256 j = 0; j < _self.dailyRewards.submissions[rewardsHashes[i]].validatorsList.length; j++) { delete( _self.dailyRewards.submissions[rewardsHashes[i]].validators[_self.dailyRewards.submissions[rewardsHashes[i]].validatorsList[j]] ); } delete _self.dailyRewards.submissions[rewardsHashes[i]].validatorsList; _self.dailyRewards.submissions[rewardsHashes[i]].confirmations = 0; _self.dailyRewards.submissions[rewardsHashes[i]].finalized = 0; _self.dailyRewards.submissions[rewardsHashes[i]].isInitializedState = false; } delete _self.dailyRewards.submittedRewardsHashes; } }



contract PropsRewards is Initializable, ERC20 {
    using SafeMath for uint256;
    event DailyRewardsSubmitted(
        uint256 indexed rewardsDay,
        bytes32 indexed rewardsHash,
        address indexed validator
    );
    event DailyRewardsApplicationsMinted(
        uint256 indexed rewardsDay,
        bytes32 indexed rewardsHash,
        uint256 numOfApplications,
        uint256 amount
    );
    event DailyRewardsValidatorsMinted(
        uint256 indexed rewardsDay,
        bytes32 indexed rewardsHash,
        uint256 numOfValidators,
        uint256 amount
    );
    event EntityUpdated(
        address indexed id,
        PropsRewardsLib.RewardedEntityType indexed entityType,
        bytes32 name,
        address rewardsAddress,
        address indexed sidechainAddress
    );
    event ParameterUpdated(
        PropsRewardsLib.ParameterName param,
        uint256 newValue,
        uint256 oldValue,
        uint256 rewardsDay
    );
    event ValidatorsListUpdated(
        address[] validatorsList,
        uint256 indexed rewardsDay
    );
    event ApplicationsListUpdated(
        address[] applicationsList,
        uint256 indexed rewardsDay
    );
    event ControllerUpdated(address indexed newController);
    PropsRewardsLib.Data internal rewardsLibData;
    uint256 public maxTotalSupply;
    uint256 public rewardsStartTimestamp;
    address public controller;  
    modifier onlyController() {
        require(
            msg.sender == controller,
            "Must be the controller"
        );
        _;
    }
    function initializePostRewardsUpgrade1(
        address _controller,
        uint256 _minSecondsBetweenDays,
        uint256 _rewardsStartTimestamp
    )
        public
    {
        uint256 decimals = 18;
        _initializePostRewardsUpgrade1(_controller, decimals, _minSecondsBetweenDays, _rewardsStartTimestamp);
    }
    function setValidators(uint256 _rewardsDay, address[] _validators)
        public
        onlyController
        returns (bool)
    {
        PropsRewardsLib.setValidators(rewardsLibData, _rewardsDay, _validators);
        emit ValidatorsListUpdated(_validators, _rewardsDay);
        return true;
    }
    function setApplications(uint256 _rewardsDay, address[] _applications)
        public
        onlyController
        returns (bool)
    {
        PropsRewardsLib.setApplications(rewardsLibData, _rewardsDay, _applications);
        emit ApplicationsListUpdated(_applications, _rewardsDay);
        return true;
    }
    function getEntities(PropsRewardsLib.RewardedEntityType _entityType, uint256 _rewardsDay)
        public
        view
        returns (address[])
    {
        return PropsRewardsLib.getEntities(rewardsLibData, _entityType, _rewardsDay);
    }
    function submitDailyRewards(
        uint256 _rewardsDay,
        bytes32 _rewardsHash,
        address[] _applications,
        uint256[] _amounts
    )
        public
        returns (bool)
    {
        if (_rewardsDay > 0 && (_rewardsDay > rewardsLibData.dailyRewards.lastRewardsDay)) {
            uint256 previousDayValidatorRewardsAmount = PropsRewardsLib.calculateValidatorRewards(
                rewardsLibData,
                rewardsLibData.dailyRewards.lastRewardsDay,
                rewardsLibData.dailyRewards.lastConfirmedRewardsHash,
                false
            );
            if (previousDayValidatorRewardsAmount > 0) {
                _mintDailyRewardsForValidators(rewardsLibData.dailyRewards.lastRewardsDay, rewardsLibData.dailyRewards.lastConfirmedRewardsHash, previousDayValidatorRewardsAmount);
            }
        }
        uint256 appRewardsSum = PropsRewardsLib.calculateApplicationRewards(
            rewardsLibData,
            _rewardsDay,
            _rewardsHash,
            _applications,
            _amounts,
            totalSupply()
        );
        if (appRewardsSum > 0) {
            _mintDailyRewardsForApps(_rewardsDay, _rewardsHash, _applications, _amounts, appRewardsSum);
        }
        uint256 validatorRewardsAmount = PropsRewardsLib.calculateValidatorRewards(
            rewardsLibData,
            _rewardsDay,
            _rewardsHash,
            true
        );
        if (validatorRewardsAmount > 0) {
            _mintDailyRewardsForValidators(_rewardsDay, _rewardsHash, validatorRewardsAmount);
        }
        emit DailyRewardsSubmitted(_rewardsDay, _rewardsHash, msg.sender);
        return true;
    }
    function updateController(
        address _controller
    )
        public
        onlyController
        returns (bool)
    {
        controller = _controller;
        emit ControllerUpdated
        (
            _controller
        );
        return true;
    }
    function getParameter(
        PropsRewardsLib.ParameterName _name,
        uint256 _rewardsDay
    )
        public
        view
        returns (uint256)
    {
        return PropsRewardsLib.getParameterValue(rewardsLibData, _name, _rewardsDay);
    }
    function updateParameter(
        PropsRewardsLib.ParameterName _name,
        uint256 _value,
        uint256 _rewardsDay
    )
        public
        onlyController
        returns (bool)
    {
        PropsRewardsLib.updateParameter(rewardsLibData, _name, _value, _rewardsDay);
        emit ParameterUpdated(
            _name,
            rewardsLibData.parameters[uint256(_name)].currentValue,
            rewardsLibData.parameters[uint256(_name)].previousValue,
            rewardsLibData.parameters[uint256(_name)].rewardsDay
        );
        return true;
    }
    function updateEntity(
        PropsRewardsLib.RewardedEntityType _entityType,
        bytes32 _name,
        address _rewardsAddress,
        address _sidechainAddress
    )
        public
        returns (bool)
    {
        PropsRewardsLib.updateEntity(rewardsLibData, _entityType, _name, _rewardsAddress, _sidechainAddress);
        emit EntityUpdated(msg.sender, _entityType, _name, _rewardsAddress, _sidechainAddress);
        return true;
    }
    function _initializePostRewardsUpgrade1(
        address _controller,
        uint256 _decimals,
        uint256 _minSecondsBetweenDays,
        uint256 _rewardsStartTimestamp
    )
        internal
    {
        require(maxTotalSupply==0, "Initialize rewards upgrade1 can happen only once");
        controller = _controller;
        PropsRewardsLib.updateParameter(rewardsLibData, PropsRewardsLib.ParameterName.ApplicationRewardsPercent, 34750, 0);
        PropsRewardsLib.updateParameter(rewardsLibData, PropsRewardsLib.ParameterName.ApplicationRewardsMaxVariationPercent, 150 * 1e6, 0);
        PropsRewardsLib.updateParameter(rewardsLibData, PropsRewardsLib.ParameterName.ValidatorMajorityPercent, 50 * 1e6, 0);
        PropsRewardsLib.updateParameter(rewardsLibData, PropsRewardsLib.ParameterName.ValidatorRewardsPercent, 1829, 0);
        rewardsLibData.maxTotalSupply = maxTotalSupply = 1 * 1e9 * (10 ** uint256(_decimals));
        rewardsLibData.rewardsStartTimestamp = rewardsStartTimestamp = _rewardsStartTimestamp;
        rewardsLibData.minSecondsBetweenDays = _minSecondsBetweenDays;
    }
    function _mintDailyRewardsForValidators(uint256 _rewardsDay, bytes32 _rewardsHash, uint256 _amount)
        internal
    {
        uint256 validatorsCount = rewardsLibData.dailyRewards.submissions[_rewardsHash].validatorsList.length;
        for (uint256 i = 0; i < validatorsCount; i++) {
            _mint(rewardsLibData.validators[rewardsLibData.dailyRewards.submissions[_rewardsHash].validatorsList[i]].rewardsAddress,_amount);
        }
        PropsRewardsLib._resetDailyRewards(rewardsLibData);
        emit DailyRewardsValidatorsMinted(
            _rewardsDay,
            _rewardsHash,
            validatorsCount,
            (_amount * validatorsCount)
        );
    }
    function _mintDailyRewardsForApps(
        uint256 _rewardsDay,
        bytes32 _rewardsHash,
        address[] _applications,
        uint256[] _amounts,
        uint256 _sum
    )
        internal
    {
        for (uint256 i = 0; i < _applications.length; i++) {
            _mint(rewardsLibData.applications[_applications[i]].rewardsAddress, _amounts[i]);
        }
        emit DailyRewardsApplicationsMinted(_rewardsDay, _rewardsHash, _applications.length, _sum);
    }
}