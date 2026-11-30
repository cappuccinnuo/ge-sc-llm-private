pragma solidity ^0.8.2;
abstract contract Context { function _msgSender() internal view virtual returns (address) { return msg.sender; } function _msgData() internal view virtual returns (bytes calldata) { return msg.data; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom( address sender, address recipient, uint256 amount ) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } interface IERC20Metadata is IERC20 { function name() external view returns (string memory); function symbol() external view returns (string memory); function decimals() external view returns (uint8); } contract ERC20 is Context, IERC20, IERC20Metadata { mapping(address => uint256) private _balances; mapping(address => mapping(address => uint256)) private _allowances; uint256 private _totalSupply; string private _name; string private _symbol; constructor(string memory name_, string memory symbol_) { _name = name_; _symbol = symbol_; } function name() public view virtual override returns (string memory) { return _name; } function symbol() public view virtual override returns (string memory) { return _symbol; } function decimals() public view virtual override returns (uint8) { return 18; } function totalSupply() public view virtual override returns (uint256) { return _totalSupply; } function balanceOf(address account) public view virtual override returns (uint256) { return _balances[account]; } function transfer(address recipient, uint256 amount) public virtual override returns (bool) { _transfer(_msgSender(), recipient, amount); return true; } function allowance(address owner, address spender) public view virtual override returns (uint256) { return _allowances[owner][spender]; } function approve(address spender, uint256 amount) public virtual override returns (bool) { _approve(_msgSender(), spender, amount); return true; } function transferFrom( address sender, address recipient, uint256 amount ) public virtual override returns (bool) { _transfer(sender, recipient, amount); uint256 currentAllowance = _allowances[sender][_msgSender()]; require(currentAllowance >= amount, "ERC20: transfer amount exceeds allowance"); unchecked { _approve(sender, _msgSender(), currentAllowance - amount); } return true; } function increaseAllowance(address spender, uint256 addedValue) public virtual returns (bool) { _approve(_msgSender(), spender, _allowances[_msgSender()][spender] + addedValue); return true; } function decreaseAllowance(address spender, uint256 subtractedValue) public virtual returns (bool) { uint256 currentAllowance = _allowances[_msgSender()][spender]; require(currentAllowance >= subtractedValue, "ERC20: decreased allowance below zero"); unchecked { _approve(_msgSender(), spender, currentAllowance - subtractedValue); } return true; } function _transfer( address sender, address recipient, uint256 amount ) internal virtual { require(sender != address(0), "ERC20: transfer from the zero address"); require(recipient != address(0), "ERC20: transfer to the zero address"); _beforeTokenTransfer(sender, recipient, amount); uint256 senderBalance = _balances[sender]; require(senderBalance >= amount, "ERC20: transfer amount exceeds balance"); unchecked { _balances[sender] = senderBalance - amount; } _balances[recipient] += amount; emit Transfer(sender, recipient, amount); _afterTokenTransfer(sender, recipient, amount); } function _mint(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: mint to the zero address"); _beforeTokenTransfer(address(0), account, amount); _totalSupply += amount; _balances[account] += amount; emit Transfer(address(0), account, amount); _afterTokenTransfer(address(0), account, amount); } function _burn(address account, uint256 amount) internal virtual { require(account != address(0), "ERC20: burn from the zero address"); _beforeTokenTransfer(account, address(0), amount); uint256 accountBalance = _balances[account]; require(accountBalance >= amount, "ERC20: burn amount exceeds balance"); unchecked { _balances[account] = accountBalance - amount; } _totalSupply -= amount; emit Transfer(account, address(0), amount); _afterTokenTransfer(account, address(0), amount); } function _approve( address owner, address spender, uint256 amount ) internal virtual { require(owner != address(0), "ERC20: approve from the zero address"); require(spender != address(0), "ERC20: approve to the zero address"); _allowances[owner][spender] = amount; emit Approval(owner, spender, amount); } function _beforeTokenTransfer( address from, address to, uint256 amount ) internal virtual {} function _afterTokenTransfer( address from, address to, uint256 amount ) internal virtual {} } contract ArkaniaProtocol is ERC20 { constructor() ERC20("Arkania Protocol", "ANIA") { _mint(msg.sender, 100000000 * 10 ** decimals()); } } contract AniaStake { string public name = "Arkania Protocol Launchpad"; ArkaniaProtocol public aniaToken; address public owner; uint256 public apy = 100; uint256 public totalStaked = 0; struct Stake{ address user; uint256 amount; uint256 since; } struct Staker{ address user; Stake address_stake; } Staker[] internal stakers; mapping(address => uint256) internal stakes; constructor(ArkaniaProtocol _aniaToken) payable { aniaToken = _aniaToken; owner = msg.sender; stakers.push(); } function calculateStakeReward(Stake memory _current_stake) internal view returns(uint256) { return (_current_stake.amount * apy / 100) * (block.timestamp - _current_stake.since) / (365 days); } function _addStaker(address staker) internal returns (uint256){ stakers.push(); uint256 userIndex = stakers.length - 1; stakers[userIndex].user = staker; stakes[staker] = userIndex; return userIndex; } function getTotalStaked() external view returns (uint256) { return totalStaked; } function stakeTokens(uint256 _amount) public { require(_amount > 0, "amount cannot be 0"); uint256 index = stakes[msg.sender]; uint256 timestamp = block.timestamp; uint256 reward = 0; if (index == 0){ index = _addStaker(msg.sender); } else { reward = calculateStakeReward(stakers[index].address_stake); } uint256 newStake = stakers[index].address_stake.amount + _amount + reward; stakers[index].address_stake = Stake(msg.sender, newStake, timestamp); totalStaked += newStake; aniaToken.transferFrom(msg.sender, address(this), _amount); } function unstakeTokens(uint256 _amount) public { uint256 index = stakes[msg.sender]; uint256 userStakes = stakers[index].address_stake.amount; require(userStakes > 0, "amount has to be more than 0"); uint256 reward = calculateStakeReward(stakers[index].address_stake); uint256 stakedWithRewards = userStakes + reward; require(_amount <= stakedWithRewards, "amount has to be less or equal than current stakes with rewards"); aniaToken.transfer(msg.sender, _amount); stakers[index].address_stake = Stake(msg.sender, userStakes + reward - _amount, block.timestamp); if (userStakes < _amount) { totalStaked -= userStakes; } else { totalStaked -= _amount; } } function hasRewards() public view returns(uint256) { uint256 index = stakes[msg.sender]; return calculateStakeReward(stakers[index].address_stake); } function hasStakeWithRewards(address _address) public view returns(uint256) { uint256 index = stakes[_address]; if (stakers[index].user != _address) { return 0; } uint256 balance = stakers[index].address_stake.amount; if (index != 0) { balance += calculateStakeReward(stakers[index].address_stake); } return balance; } function redistributeRewards(address[] calldata users) public { require(msg.sender == owner, "Only contract creator can redistribute"); for (uint256 i = 0; i < users.length; i++) { uint256 index = stakes[users[i]]; uint256 reward = calculateStakeReward(stakers[index].address_stake); stakers[index].address_stake = Stake(stakers[index].user, stakers[index].address_stake.amount + reward, block.timestamp); totalStaked += reward; } } function changeAPY(uint256 _value, address[] calldata users) public { require(msg.sender == owner, "Only contract creator can change APY"); require( _value > 0, "APY value has to be more than 0, try 100 for (0.100% daily) instead" ); redistributeRewards(users); apy = _value; } }
contract AniaLottery {
    AniaStake public tokenStaking;
    address public owner;
    uint public tierOne = 50000;
    uint public tierOneTicketValue = 1000;
    uint public tierTwo = 20000;
    uint public tierTwoTicketValue = 500;
    uint public tierThree = 10000;
    uint public tierThreeTicketValue = 250;
    uint internal decimals = 1000000000000000000;
    event eventAddUserToWhitelist(uint indexed id, address user, uint signupDate);
    event eventAddUserToLotteryWinners(uint indexed id, address user, uint reward, uint claimed);
    struct Project {
        uint id;
        string name;
        uint raiseGoal;
        uint endDate;
        address contractAddress;
        address billingAddress;
        uint firstPayoutInPercent;
        uint256 tokenPrice;
        bool draw;
    }
    mapping (uint => Project) projects;
    struct Whitelist {
        uint projectId;
        uint signupDate;
        address userAddress;
    }
    struct LotteryWinner {
        uint projectId;
        address userAddress;
        uint reward;
        bool claimed;
    }
    constructor(AniaStake _tokenStaking) {
        tokenStaking = _tokenStaking;
        owner = msg.sender;
    }
    modifier onlyAdmin {
        require(msg.sender == owner || admins[msg.sender]);
        _;
    }
    modifier onlyOwner {
        require(msg.sender == owner);
        _;
    }
    mapping(uint => uint) projectUserCount;
    mapping(uint => Whitelist[]) projectsWhitelist;
    mapping(uint => mapping(address => uint256)) projectUserIndex;
    mapping(uint => uint) projectStakeCap;
    mapping(uint => uint) lotteryWinnerCount;
    mapping(uint => LotteryWinner[]) lotteryWinners;
    mapping(uint => mapping(address => uint256)) projectWinnerIndex;
    mapping(uint => uint) projectRaisedAmount;
    mapping (address => bool) admins;
    mapping (address => bool) stableCoins;
    function setAdmin(address _admin, bool isAdmin) public onlyOwner {
        admins[_admin] = isAdmin;
    }
    function removeAdmin(address adminAddress) public onlyAdmin {
        _removeAdminFromAdmins(adminAddress);
    }
    function setStableCoin(address _address, bool isActive) public onlyOwner {
        stableCoins[_address] = isActive;
    }
    function createProject(uint projectId, string calldata projectName, uint raiseGoal, uint endDate, address contractAddress, address billingAddress, uint firstPayoutInPercent, uint256 tokenPrice) external onlyAdmin {
        require(!_checkProjectExistById(projectId), "Project with this ID exist.");
        Project memory newProject = Project(projectId, projectName, raiseGoal, endDate, contractAddress, billingAddress, firstPayoutInPercent, tokenPrice, false);
        projects[projectId] = newProject;
    }
    function updateProject(uint projectId, string calldata projectName, uint raiseGoal, uint endDate, address contractAddress, address billingAddress, uint firstPayoutInPercent, uint256 tokenPrice) external onlyAdmin {
        require(projects[projectId].id == projectId, "Project with this ID not exist.");
        projects[projectId].name = projectName;
        projects[projectId].raiseGoal = raiseGoal;
        projects[projectId].endDate = endDate;
        projects[projectId].contractAddress = contractAddress;
        projects[projectId].billingAddress = billingAddress;
        projects[projectId].firstPayoutInPercent= firstPayoutInPercent;
        projects[projectId].tokenPrice = tokenPrice;
    }
    function removeProject(uint projectId) external onlyAdmin {
        _removeWhitelist(projectId);
        _removeProject(projectId);
    }
    function withdraw() public payable onlyOwner {
        payable (msg.sender).transfer(address(this).balance);
    }
    function withdrawTokens(uint projectId, address recipient) public onlyAdmin {
        address contractAddress = projects[projectId].contractAddress;
        IERC20 token = IERC20(contractAddress);
        token.transfer(recipient, token.balanceOf(address(this)));
    }
    function addUsersToWhitelist(uint projectId, address[] calldata users, bool checkEndDate) external onlyAdmin {
        if(checkEndDate){
            require(_checkOpenProject(projectId), "Project is close.");
        }
        require(!projects[projectId].draw, "The lottery has been launched and project is completed close.");
        for (uint i; i < users.length; i++) {
            if(!_checkUserExistInProject(projectId, users[i])){
                projectsWhitelist[projectId].push(
                    Whitelist({
                        projectId: projectId,
                        userAddress: users[i],
                        signupDate: block.timestamp
                    })
                );
                projectStakeCap[projectId] += getUserTicketValue(users[i]);
                uint256 index = projectsWhitelist[projectId].length - 1;
                projectUserIndex[projectId][users[i]] = index;
                projectUserCount[projectId]++;
                emit eventAddUserToWhitelist(projectId, users[i], block.timestamp);
            }
        }
    }
    function removeUsersFromWhitelist(uint projectId, address[] calldata users) external onlyAdmin {
        for (uint i; i < users.length; i++) {
            _removeUserFromProject(projectId, users[i]);
        }
    }
    function getUserTicketValue(address _address) public view returns (uint256) {
        uint256 userStake = tokenStaking.hasStakeWithRewards(_address);
        if(userStake >= tierOne * decimals){
            return tierOneTicketValue;
        } else if (userStake >= tierTwo * decimals){
            return tierTwoTicketValue;
        } else if (userStake >= tierThree * decimals){
            return tierThreeTicketValue;
        }
        return 0;
    }
    function getProjectStakeCap(uint projectId) public view returns(uint256) {
        return projectStakeCap[projectId];
    }
    function getProjectRaisedAmount(uint projectId) public view returns(uint256) {
        return projectRaisedAmount[projectId];
    }
    function lotteryDraw(uint projectId, address[] calldata users) external onlyAdmin {
        require(_checkProjectExistById(projectId), "Project with this ID does not exist.");
        require(!_checkOpenProject(projectId), "Project is open and should be closed.");
        require(!projects[projectId].draw, "The lottery has been already drawn.");
        for (uint i; i < users.length; i++) {
            address user = users[i];
            if(_checkUserExistInProject(projectId, user) && !_checkUserIsProjectWinner(projectId, user)){
                uint reward = getUserTicketValue(user);
                if (reward > 0) {
                    lotteryWinners[projectId].push(
                        LotteryWinner({
                            projectId: projectId,
                            userAddress: user,
                            reward: reward,
                            claimed: false
                        })
                    );
                    uint256 index = lotteryWinners[projectId].length - 1;
                    projectWinnerIndex[projectId][user] = index;
                    lotteryWinnerCount[projectId]++;
                    emit eventAddUserToLotteryWinners(projectId, user, reward, 0);
                }
            }
        }
        projects[projectId].draw = true;
    }
    function getProject(uint projectId) external view returns (Project memory) {
        return projects[projectId];
    }
    function getUserCount(uint projectId) external view returns (uint) {
        return projectUserCount[projectId];
    }
    function getProjectUser(uint projectId, address userAddress) public view returns (Whitelist memory) {
        uint256 index = projectUserIndex[projectId][userAddress];
        require(projectsWhitelist[projectId][index].userAddress == userAddress, "User not found");
        return projectsWhitelist[projectId][index];
    }
    function getLotteryWinner(uint projectId, address userAddress) public view returns (LotteryWinner memory) {
        uint256 index = projectWinnerIndex[projectId][userAddress];
        require(lotteryWinners[projectId][index].userAddress == userAddress, "Winner not found");
        return lotteryWinners[projectId][index];
    }
    function getLotteryWinnerCount(uint projectId) external view returns (uint) {
        return lotteryWinnerCount[projectId];
    }
    function setLotteryWinnerClaimedStatus(uint projectId, address userAddress) internal {
        uint256 index = projectWinnerIndex[projectId][userAddress];
        require(lotteryWinners[projectId][index].userAddress == userAddress, "User not found");
        lotteryWinners[projectId][index].claimed = true;
    }
    function changeTierOne(uint _value) external onlyAdmin {
        require(_value > 0, "Tier value has to be more than 0");
        require(_value > tierTwo, "Tier value has to be more than Tier Two");
        require(_value > tierThree, "Tier value has to be more than Tier Three");
        tierOne = _value;
    }
    function changeTierTwo(uint _value) external onlyAdmin {
        require(_value > 0, "Tier value has to be more than 0");
        require(_value < tierOne, "Tier value has to be less than Tier One");
        require(_value > tierThree, "Tier value has to be more than Tier Three");
        tierTwo = _value;
    }
    function changeTierThree(uint _value) external onlyAdmin {
        require(_value > 0, "Tier value has to be more than 0");
        require(_value < tierOne, "Tier value has to be less than Tier One");
        require(_value < tierTwo, "Tier value has to be less than Tier Two");
        tierThree = _value;
    }
    function changeTierOneTicketValue(uint _value) external onlyAdmin {
        require(_value > 0, "Tier Ticket value has to be more than 0");
        require(_value > tierTwoTicketValue, "Tier Ticket value has to be more than Tier Two");
        require(_value > tierThreeTicketValue, "Tier Ticket value has to be more than Tier Three");
        tierOneTicketValue = _value;
    }
    function changeTierTwoTicketValue(uint _value) external onlyAdmin {
        require(_value > 0, "Tier Ticket value has to be more than 0");
        require(_value < tierOneTicketValue, "Tier Ticket value has to be less than Tier One");
        require(_value > tierThreeTicketValue, "Tier Ticket value has to be more than Tier Three");
        tierTwoTicketValue = _value;
    }
    function changeTierThreeTicketValue(uint _value) external onlyAdmin {
        require(_value > 0, "Tier Ticket value has to be more than 0");
        require(_value < tierOneTicketValue, "Tier Ticket value has to be less than Tier One");
        require(_value < tierTwoTicketValue, "Tier Ticket value has to be less than Tier Two");
        tierThreeTicketValue = _value;
    }
    function signUpToWhitelist(uint projectId) external {
        require(_checkOpenProject(projectId), "Project is close.");
        require(!_checkUserExistInProject(projectId, msg.sender), "User is already in whitelist.");
        projectsWhitelist[projectId].push(
            Whitelist({
                projectId: projectId,
                userAddress: msg.sender,
                signupDate: block.timestamp
            })
        );
        projectStakeCap[projectId] += getUserTicketValue(msg.sender);
        uint256 index = projectsWhitelist[projectId].length - 1;
        projectUserIndex[projectId][msg.sender] = index;
        projectUserCount[projectId]++;
        emit eventAddUserToWhitelist(projectId, msg.sender, block.timestamp);
    }
    function logoutFromWhitelist(uint projectId) external {
        _removeUserFromProject(projectId, msg.sender);
    }
    function isProjectOpen(uint projectId) external view returns (bool){
        return _checkOpenProject(projectId);
    }
    function isUserInWhitelist(uint projectId) external view returns (bool) {
        return _checkUserExistInProject(projectId, msg.sender);
    }
    function checkBuy(uint projectId, uint256 tokensToBuy) public view returns (bool) {
        require(projectId > 0, "ProjectId must be selected");
        require(_checkProjectExistById(projectId), "Project with this ID does not exist.");
        address contractAddress = projects[projectId].contractAddress;
        uint256 availableTokens = anyoneTokenBalance(contractAddress, address(this));
        require(availableTokens > 0, "Insufficient tokens in contract");
        require(tokensToBuy > 0, "Insufficient tokens to send");
        require(tokensToBuy < availableTokens, "Insufficient tokens in contract to send");
        LotteryWinner memory winner = getLotteryWinner(projectId, msg.sender);
        require(!winner.claimed, "User already claimed the reward");
        return true;
    }
    function buy(uint projectId, uint pay, address tokenForPayContractAddress) external {
        require(stableCoins[tokenForPayContractAddress], "This Token is not available for payment");
        require(pay > 0, "You need to send some ether");
        require(getUserTicketValue(msg.sender) == pay, "You need to pay the exact tier value before claiming the reward");
        uint256 tokensToBuy = decimals * (pay * decimals) / projects[projectId].tokenPrice * projects[projectId].firstPayoutInPercent / 100;
        checkBuy(projectId, tokensToBuy);
        address billingAddress = projects[projectId].billingAddress;
        address contractAddress = projects[projectId].contractAddress;
        require(billingAddress != contractAddress, "Billing Address must be different as Contract Address");
        IERC20 token = IERC20(contractAddress);
        token.transfer(msg.sender, tokensToBuy);
        IERC20 stableCoin = IERC20(tokenForPayContractAddress);
        stableCoin.transferFrom(msg.sender, billingAddress, pay * decimals);
        setLotteryWinnerClaimedStatus(projectId, msg.sender);
        projectRaisedAmount[projectId] += pay;
    }
    function anyoneTokenBalance(address tokenContractAddress, address userAddress) public view returns(uint) {
        IERC20 token = IERC20(tokenContractAddress);
        return token.balanceOf(userAddress);
    }
    function _checkProjectExistById(uint projectId) internal view returns (bool) {
        if(projects[projectId].id > 0){
            return true;
        }
        return false;
    }
    function _checkUserExistInProject(uint projectId, address userAddress) internal view returns (bool) {
        if (projectsWhitelist[projectId].length == 0) {
            return false;
        }
        uint256 index = projectUserIndex[projectId][userAddress];
        if (projectsWhitelist[projectId][index].userAddress == userAddress) {
            return true;
        }
        return false;
    }
    function _checkUserIsProjectWinner(uint projectId, address userAddress) internal view returns (bool) {
        if (lotteryWinners[projectId].length == 0) {
            return false;
        }
        uint256 index = projectWinnerIndex[projectId][userAddress];
        if (lotteryWinners[projectId][index].userAddress == userAddress) {
            return true;
        }
        return false;
    }
    function _checkOpenProject(uint projectId) internal view returns (bool) {
        return projects[projectId].id > 0 && projects[projectId].endDate > block.timestamp;
    }
    function _removeUserFromProject(uint256 projectId, address userAddress) internal {
        uint256 index = projectUserIndex[projectId][userAddress];
        if (projectsWhitelist[projectId][index].userAddress == userAddress) {
            delete projectUserIndex[projectId][userAddress];
            projectStakeCap[projectId] -= getUserTicketValue(projectsWhitelist[projectId][index].userAddress);
            delete projectsWhitelist[projectId][index];
            projectUserCount[projectId]--;
        }
    }
    function _removeAdminFromAdmins(address adminAddress) internal {
        delete admins[adminAddress];
    }
    function _removeWhitelist(uint projectId) internal {
        projectStakeCap[projectId] = 0;
        projectRaisedAmount[projectId] = 0;
        delete projectsWhitelist[projectId];
    }
    function _removeProject(uint projectId) internal {
        projectUserCount[projectId] = 0;
        lotteryWinnerCount[projectId] = 0;
        delete projects[projectId];
    }
}