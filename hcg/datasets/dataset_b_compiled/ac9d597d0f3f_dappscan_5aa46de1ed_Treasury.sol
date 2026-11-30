pragma solidity 0.5.17;
library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b > 0, errorMessage); uint256 c = a / b; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } } interface IERC20 { function totalSupply() external view returns (uint256); function balanceOf(address account) external view returns (uint256); function transfer(address recipient, uint256 amount) external returns (bool); function allowance(address owner, address spender) external view returns (uint256); function approve(address spender, uint256 amount) external returns (bool); function transferFrom(address sender, address recipient, uint256 amount) external returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } function toPayable(address account) internal pure returns (address payable) { return address(uint160(account)); } function sendValue(address payable recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call.value(amount)(""); require(success, "Address: unable to send value, recipient may have reverted"); } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function callOptionalReturn(IERC20 token, bytes memory data) private { require(address(token).isContract(), "SafeERC20: call to non-contract"); (bool success, bytes memory returndata) = address(token).call(data); require(success, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } library SafeCast { function toUint128(uint256 value) internal pure returns (uint128) { require(value < 2**128, "SafeCast: value doesn\'t fit in 128 bits"); return uint128(value); } function toUint64(uint256 value) internal pure returns (uint64) { require(value < 2**64, "SafeCast: value doesn\'t fit in 64 bits"); return uint64(value); } function toUint32(uint256 value) internal pure returns (uint32) { require(value < 2**32, "SafeCast: value doesn\'t fit in 32 bits"); return uint32(value); } function toUint16(uint256 value) internal pure returns (uint16) { require(value < 2**16, "SafeCast: value doesn\'t fit in 16 bits"); return uint16(value); } function toUint8(uint256 value) internal pure returns (uint8) { require(value < 2**8, "SafeCast: value doesn\'t fit in 8 bits"); return uint8(value); } } contract Context { constructor () internal { } function _msgSender() internal view returns (address payable) { return msg.sender; } function _msgData() internal view returns (bytes memory) { this; return msg.data; } } contract ReentrancyGuard { bool private _notEntered; constructor () internal { _notEntered = true; } modifier nonReentrant() { require(_notEntered, "ReentrancyGuard: reentrant call"); _notEntered = false; _; _notEntered = true; } } contract Crowdsale is Context, ReentrancyGuard { using SafeMath for uint256; using SafeERC20 for IERC20; IERC20 private _token; address payable private _wallet; uint256 private _rate; uint256 private _weiRaised; event TokensPurchased(address indexed purchaser, address indexed beneficiary, uint256 value, uint256 amount); constructor (uint256 rate, address payable wallet, IERC20 token) public { require(rate > 0, "Crowdsale: rate is 0"); require(wallet != address(0), "Crowdsale: wallet is the zero address"); require(address(token) != address(0), "Crowdsale: token is the zero address"); _rate = rate; _wallet = wallet; _token = token; } function () external payable { buyTokens(_msgSender()); } function token() public view returns (IERC20) { return _token; } function wallet() public view returns (address payable) { return _wallet; } function rate() public view returns (uint256) { return _rate; } function weiRaised() public view returns (uint256) { return _weiRaised; } function buyTokens(address beneficiary) public nonReentrant payable { uint256 weiAmount = msg.value; _preValidatePurchase(beneficiary, weiAmount); uint256 tokens = _getTokenAmount(weiAmount); _weiRaised = _weiRaised.add(weiAmount); _processPurchase(beneficiary, tokens); emit TokensPurchased(_msgSender(), beneficiary, weiAmount, tokens); _updatePurchasingState(beneficiary, weiAmount); _forwardFunds(); _postValidatePurchase(beneficiary, weiAmount); } function _preValidatePurchase(address beneficiary, uint256 weiAmount) internal view { require(beneficiary != address(0), "Crowdsale: beneficiary is the zero address"); require(weiAmount != 0, "Crowdsale: weiAmount is 0"); this; } function _postValidatePurchase(address beneficiary, uint256 weiAmount) internal view { } function _deliverTokens(address beneficiary, uint256 tokenAmount) internal { _token.safeTransfer(beneficiary, tokenAmount); } function _processPurchase(address beneficiary, uint256 tokenAmount) internal { _deliverTokens(beneficiary, tokenAmount); } function _updatePurchasingState(address beneficiary, uint256 weiAmount) internal { } function _getTokenAmount(uint256 weiAmount) internal view returns (uint256) { return weiAmount.mul(_rate); } function _forwardFunds() internal { _wallet.transfer(msg.value); } } contract TimedCrowdsale is Crowdsale { using SafeMath for uint256; uint256 private _openingTime; uint256 private _closingTime; event TimedCrowdsaleExtended(uint256 prevClosingTime, uint256 newClosingTime); modifier onlyWhileOpen { require(isOpen(), "TimedCrowdsale: not open"); _; } constructor (uint256 openingTime, uint256 closingTime) public { require(openingTime >= block.timestamp, "TimedCrowdsale: opening time is before current time"); require(closingTime > openingTime, "TimedCrowdsale: opening time is not before closing time"); _openingTime = openingTime; _closingTime = closingTime; } function openingTime() public view returns (uint256) { return _openingTime; } function closingTime() public view returns (uint256) { return _closingTime; } function isOpen() public view returns (bool) { return block.timestamp >= _openingTime && block.timestamp <= _closingTime; } function hasClosed() public view returns (bool) { return block.timestamp > _closingTime; } function _preValidatePurchase(address beneficiary, uint256 weiAmount) internal onlyWhileOpen view { super._preValidatePurchase(beneficiary, weiAmount); } function _extendTime(uint256 newClosingTime) internal { require(!hasClosed(), "TimedCrowdsale: already closed"); require(newClosingTime > _closingTime, "TimedCrowdsale: new closing time is before current closing time"); emit TimedCrowdsaleExtended(_closingTime, newClosingTime); _closingTime = newClosingTime; } } library Roles { struct Role { mapping (address => bool) bearer; } function add(Role storage role, address account) internal { require(!has(role, account), "Roles: account already has role"); role.bearer[account] = true; } function remove(Role storage role, address account) internal { require(has(role, account), "Roles: account does not have role"); role.bearer[account] = false; } function has(Role storage role, address account) internal view returns (bool) { require(account != address(0), "Roles: account is the zero address"); return role.bearer[account]; } } contract WhitelistAdminRole is Context { using Roles for Roles.Role; event WhitelistAdminAdded(address indexed account); event WhitelistAdminRemoved(address indexed account); Roles.Role private _whitelistAdmins; constructor () internal { _addWhitelistAdmin(_msgSender()); } modifier onlyWhitelistAdmin() { require(isWhitelistAdmin(_msgSender()), "WhitelistAdminRole: caller does not have the WhitelistAdmin role"); _; } function isWhitelistAdmin(address account) public view returns (bool) { return _whitelistAdmins.has(account); } function addWhitelistAdmin(address account) public onlyWhitelistAdmin { _addWhitelistAdmin(account); } function renounceWhitelistAdmin() public { _removeWhitelistAdmin(_msgSender()); } function _addWhitelistAdmin(address account) internal { _whitelistAdmins.add(account); emit WhitelistAdminAdded(account); } function _removeWhitelistAdmin(address account) internal { _whitelistAdmins.remove(account); emit WhitelistAdminRemoved(account); } } contract WhitelistedRole is Context, WhitelistAdminRole { using Roles for Roles.Role; event WhitelistedAdded(address indexed account); event WhitelistedRemoved(address indexed account); Roles.Role private _whitelisteds; modifier onlyWhitelisted() { require(isWhitelisted(_msgSender()), "WhitelistedRole: caller does not have the Whitelisted role"); _; } function isWhitelisted(address account) public view returns (bool) { return _whitelisteds.has(account); } function addWhitelisted(address account) public onlyWhitelistAdmin { _addWhitelisted(account); } function removeWhitelisted(address account) public onlyWhitelistAdmin { _removeWhitelisted(account); } function renounceWhitelisted() public { _removeWhitelisted(_msgSender()); } function _addWhitelisted(address account) internal { _whitelisteds.add(account); emit WhitelistedAdded(account); } function _removeWhitelisted(address account) internal { _whitelisteds.remove(account); emit WhitelistedRemoved(account); } } contract WhitelistCrowdsale is WhitelistedRole, Crowdsale { function _preValidatePurchase(address _beneficiary, uint256 _weiAmount) internal view { require(isWhitelisted(_beneficiary), "WhitelistCrowdsale: beneficiary doesn't have the Whitelisted role"); super._preValidatePurchase(_beneficiary, _weiAmount); } } interface AggregatorV3Interface { function decimals() external view returns (uint8); function description() external view returns (string memory); function version() external view returns (uint256); function getRoundData(uint80 _roundId) external view returns ( uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound ); function latestRoundData() external view returns ( uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound ); } contract BCubePrivateSale is TimedCrowdsale, WhitelistCrowdsale { using SafeMath for uint256; using SafeCast for uint256; using SafeERC20 for IERC20; struct UserInfo { uint256 dollarUnitsPayed; uint256 allocatedBcube; uint256 currentAllowance; uint256 shareWithdrawn; } mapping(address => UserInfo) public bcubeAllocationRegistry; uint256 public netAllocatedBcube; uint256 public constant HARD_CAP = 10_000_000e18; AggregatorV3Interface internal priceFeedETH; AggregatorV3Interface internal priceFeedUSDT; IERC20 public usdt; event LogEtherReceived(address indexed sender, uint256 value); event LogBcubeBuyUsingEth( address indexed buyer, uint256 incomingWei, uint256 allocation ); event LogBcubeBuyUsingUsdt( address indexed buyer, uint256 incomingUsdtUnits, uint256 allocation ); event LogETHPriceFeedChange(address indexed newChainlinkETHPriceFeed); event LogUSDTPriceFeedChange(address indexed newChainlinkUSDTPriceFeed); event LogUSDTInstanceChange(address indexed newUsdtContract); event LogPrivateSaleTimeExtension( uint256 previousClosingTime, uint256 newClosingTime ); modifier tokensRemaining() { require(netAllocatedBcube < HARD_CAP, "All tokens allocated"); _; } function() external payable { emit LogEtherReceived(_msgSender(), msg.value); } constructor( address payable wallet_, IERC20 token_, uint256 openingTime_, uint256 closingTime_, address _chainlinkETHPriceFeed, address _chainlinkUSDTPriceFeed, address _usdtContract ) public TimedCrowdsale(openingTime_, closingTime_) Crowdsale(1, wallet_, token_) { priceFeedETH = AggregatorV3Interface(_chainlinkETHPriceFeed); priceFeedUSDT = AggregatorV3Interface(_chainlinkUSDTPriceFeed); usdt = IERC20(_usdtContract); } function rate() public view returns (uint256) { revert("BCubePrivateSale: rate() called"); } function buyTokens() public pure returns (uint256) { revert("BCubePrivateSale: buyTokens() called"); } function fetchETHPrice() public view returns (int256) { (, int256 price, , , ) = priceFeedETH.latestRoundData(); return price; } function fetchUSDTPrice() public view returns (int256) { (, int256 price, , , ) = priceFeedUSDT.latestRoundData(); int256 ethUSD = fetchETHPrice(); return (price * ethUSD) / 1e18; } function calcRate() private view returns (uint256, uint8) { if (netAllocatedBcube < 2_500_000e18) { return (25e10, 1); } else if (netAllocatedBcube < 5_000_000e18) { return (222222222222, 2); } else if (netAllocatedBcube < 7_500_000e18) { return (20e10, 3); } else if (netAllocatedBcube <= 10_000_000e18) { return (181818181818, 4); } } function setETHPriceFeed(address _newChainlinkETHPriceFeed) external onlyWhitelistAdmin { priceFeedETH = AggregatorV3Interface(_newChainlinkETHPriceFeed); emit LogETHPriceFeedChange(_newChainlinkETHPriceFeed); } function setUSDTPriceFeed(address _newChainlinkUSDTPriceFeed) external onlyWhitelistAdmin { priceFeedUSDT = AggregatorV3Interface(_newChainlinkUSDTPriceFeed); emit LogUSDTPriceFeedChange(_newChainlinkUSDTPriceFeed); } function setUSDTInstance(address _newUsdtContract) external onlyWhitelistAdmin { usdt = IERC20(_newUsdtContract); emit LogUSDTInstanceChange(_newUsdtContract); } function extendClosingTime(uint256 _newClosingTime) external onlyWhitelistAdmin { _extendTime(_newClosingTime); emit LogPrivateSaleTimeExtension(closingTime(), _newClosingTime); } function buyBcubeUsingETH() external payable onlyWhitelisted onlyWhileOpen tokensRemaining { uint256 allocation; uint256 ethPrice = uint256(fetchETHPrice()); uint256 dollarUnits = ethPrice.mul(msg.value).div(1e18); super._preValidatePurchase(_msgSender(), msg.value); allocation = executeAllocation(dollarUnits); _forwardFunds(); emit LogBcubeBuyUsingEth(_msgSender(), msg.value, allocation); } function buyBcubeUsingUSDT(uint256 incomingUsdt) external onlyWhitelisted onlyWhileOpen tokensRemaining { uint256 allocation; uint256 usdtPrice = uint256(fetchUSDTPrice()); uint256 dollarUnits = usdtPrice.mul(incomingUsdt).div(1e6); super._preValidatePurchase(_msgSender(), incomingUsdt); allocation = executeAllocation(dollarUnits); usdt.safeTransferFrom(_msgSender(), wallet(), incomingUsdt); emit LogBcubeBuyUsingUsdt(_msgSender(), incomingUsdt, allocation); } function executeAllocation(uint256 dollarUnits) private returns (uint256) { uint256 finalAllocation; uint256 bcubeAllocatedToUser; uint256 minDollarUnits; uint256 netUserDollarUnits; uint256 rate_; uint8 stage; uint256 stageCap; uint256 a1; uint256 a2; uint256 dollarUnitsUnused; (rate_, stage) = calcRate(); stageCap = 2_500_000e18 * stage; if (netAllocatedBcube <= 2_500_000e18) { minDollarUnits = 1000_0000_0000; } else if (netAllocatedBcube <= 5_000_000e18) { minDollarUnits = 500_0000_0000; } else if (netAllocatedBcube <= 7_500_000e18) { minDollarUnits = 250_0000_0000; } else if (netAllocatedBcube <= 10_000_000e18) { minDollarUnits = 100_0000_0000; } require( (minDollarUnits <= dollarUnits) && (dollarUnits <= 25000_0000_0000), "Contribution range for this round exceeded" ); netUserDollarUnits = bcubeAllocationRegistry[_msgSender()] .dollarUnitsPayed .add(dollarUnits); require( netUserDollarUnits <= 25000_0000_0000, "Contribution upper limit exceeded" ); bcubeAllocatedToUser = rate_.mul(dollarUnits); finalAllocation = netAllocatedBcube.add(bcubeAllocatedToUser); require(finalAllocation <= HARD_CAP, "Hard cap exceeded"); bcubeAllocationRegistry[_msgSender()] .dollarUnitsPayed = netUserDollarUnits; if (finalAllocation <= stageCap) { netAllocatedBcube = finalAllocation; bcubeAllocationRegistry[_msgSender()] .allocatedBcube = bcubeAllocationRegistry[_msgSender()] .allocatedBcube .add(bcubeAllocatedToUser); return bcubeAllocatedToUser; } else { uint256 total; a1 = stageCap.sub(netAllocatedBcube); dollarUnitsUnused = dollarUnits.sub(a1.div(rate_)); netAllocatedBcube = stageCap; (rate_, stage) = calcRate(); a2 = dollarUnitsUnused.mul(rate_); netAllocatedBcube = netAllocatedBcube.add(a2); total = a1.add(a2); bcubeAllocationRegistry[_msgSender()] .allocatedBcube = bcubeAllocationRegistry[_msgSender()] .allocatedBcube .add(total); return total; } } }



contract Treasury is BCubePrivateSale {
    using SafeMath for uint256;
    using SafeERC20 for IERC20;
    struct Advisor {
        uint256 increaseInAllowance;
        uint256 currentAllowance;
        uint256 shareWithdrawn;
    }
    mapping(address => Advisor) public advisors;
    uint256 public teamShareWithdrawn;
    uint256 public teamAllowance;
    uint256 public devFundShareWithdrawn;
    uint256 public devFundAllowance;
    uint256 public reservesWithdrawn;
    uint256 public communityShareWithdrawn;
    uint256 public bountyWithdrawn;
    uint256 public publicSaleShareWithdrawn;
    uint256 public listingTime;
    event LogEtherReceived(address indexed sender, uint256 value);
    event LogListingTimeChange(uint256 prevListingTime, uint256 newListingTime);
    event LogAdvisorAddition(
        address indexed newAdvisor,
        uint256 newNetAllowance
    );
    event LogAdvisorAllowanceChange(
        address indexed advisor,
        uint256 prevNetAllowance,
        uint256 newNetAllowance
    );
    event LogAdvisorRemoval(address indexed removedAdvisor);
    event LogAdvisorShareWithdrawn(
        address indexed advisor,
        uint256 bcubeAmountWithdrawn
    );
    event LogTeamShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogDevFundShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogReservesShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogCommunityShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogBountyShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogPublicSaleShareWithdrawn(uint256 bcubeAmountWithdrawn);
    event LogPrivateSaleShareWithdrawn(
        address indexed participant,
        uint256 bcubeAmountWithdrawn
    );
    modifier onlyTeam() {
        require(_msgSender() == wallet(), "Only team can call");
        _;
    }
    modifier onlyAfterListing() {
        require(now >= listingTime, "Only callable after listing");
        _;
    }
    function() external payable {
        emit LogEtherReceived(_msgSender(), msg.value);
    }
    constructor(
        address payable wallet_,
        IERC20 token_,
        uint256 openingTime_,
        uint256 closingTime_,
        address _chainlinkETHPriceFeed,
        address _chainlinkUSDTPriceFeed,
        address _usdtContract,
        uint256 _listingTime
    )
        public
        BCubePrivateSale(
            wallet_,
            token_,
            openingTime_,
            closingTime_,
            _chainlinkETHPriceFeed,
            _chainlinkUSDTPriceFeed,
            _usdtContract
        )
    {
        listingTime = _listingTime;
    }
    function setListingTime(uint256 _startTime) external onlyWhitelistAdmin {
        require(now < listingTime, "listingTime unchangable after listing");
        uint256 prevListingTime = listingTime;
        listingTime = _startTime;
        emit LogListingTimeChange(prevListingTime, listingTime);
    }
    function addAdvisor(address _newAdvisor, uint256 _netAllowance)
        external
        onlyWhitelistAdmin
    {
        require(_newAdvisor != address(0), "Invalid advisor address");
        advisors[_newAdvisor].increaseInAllowance = _netAllowance.div(4);
        emit LogAdvisorAddition(_newAdvisor, _netAllowance);
    }
    function setAdvisorAllowance(address _advisor, uint256 _newNetAllowance)
        external
        onlyWhitelistAdmin
    {
        uint256 prevNetAllowance;
        require(advisors[_advisor].increaseInAllowance > 0, "Invalid advisor");
        prevNetAllowance = advisors[_advisor].increaseInAllowance.mul(4);
        advisors[_advisor].increaseInAllowance = _newNetAllowance.div(4);
        emit LogAdvisorAllowanceChange(
            _advisor,
            prevNetAllowance,
            _newNetAllowance
        );
    }
    function removeAdvisor(address _advisor) external onlyWhitelistAdmin {
        require(advisors[_advisor].increaseInAllowance > 0, "Invalid advisor");
        delete advisors[_advisor];
        emit LogAdvisorRemoval(_advisor);
    }
    function advisorShareWithdraw(uint256 bcubeAmount)
        external
        onlyAfterListing
    {
        uint256 allowance;
        require(advisors[_msgSender()].increaseInAllowance > 0, "!advisor");
        uint256 increase = advisors[_msgSender()].increaseInAllowance;
        if (now >= listingTime + 104 weeks) allowance = increase * 4;
        else if (now >= listingTime + 78 weeks) allowance = increase * 3;
        else if (now >= listingTime + 52 weeks) allowance = increase * 2;
        else if (now >= listingTime + 26 weeks) allowance = increase;
        if (allowance != advisors[_msgSender()].currentAllowance)
            advisors[_msgSender()].currentAllowance = allowance;
        uint256 finalAdvisorShareWithdrawn;
        finalAdvisorShareWithdrawn = advisors[_msgSender()].shareWithdrawn.add(
            bcubeAmount
        );
        require(
            finalAdvisorShareWithdrawn <=
                advisors[_msgSender()].currentAllowance,
            "Out of advisor share"
        );
        advisors[_msgSender()].shareWithdrawn = finalAdvisorShareWithdrawn;
        token().safeTransfer(_msgSender(), bcubeAmount);
        emit LogAdvisorShareWithdrawn(_msgSender(), bcubeAmount);
    }
    function devFundShareWithdraw(uint256 bcubeAmount)
        external
        onlyTeam
        onlyAfterListing
    {
        uint256 allowance;
        if (now >= listingTime + 104 weeks) allowance = 1_875_000e18 * 4;
        else if (now >= listingTime + 78 weeks) allowance = 1_875_000e18 * 3;
        else if (now >= listingTime + 52 weeks) allowance = 1_875_000e18 * 2;
        else if (now >= listingTime + 26 weeks) allowance = 1_875_000e18;
        if (allowance != devFundAllowance) devFundAllowance = allowance;
        uint256 finalDevFundShareWithdrawn;
        finalDevFundShareWithdrawn = devFundShareWithdrawn.add(bcubeAmount);
        require(
            finalDevFundShareWithdrawn <= devFundAllowance,
            "Out of dev fund share"
        );
        devFundShareWithdrawn = finalDevFundShareWithdrawn;
        token().safeTransfer(wallet(), bcubeAmount);
        emit LogDevFundShareWithdrawn(bcubeAmount);
    }
    function teamShareWithdraw(uint256 bcubeAmount)
        external
        onlyTeam
        onlyAfterListing
    {
        uint256 allowance;
        if (now >= listingTime + 208 weeks) allowance = 625_000e18 * 8;
        else if (now >= listingTime + 182 weeks) allowance = 625_000e18 * 7;
        else if (now >= listingTime + 156 weeks) allowance = 625_000e18 * 6;
        else if (now >= listingTime + 130 weeks) allowance = 625_000e18 * 5;
        else if (now >= listingTime + 104 weeks) allowance = 625_000e18 * 4;
        else if (now >= listingTime + 78 weeks) allowance = 625_000e18 * 3;
        else if (now >= listingTime + 52 weeks) allowance = 625_000e18 * 2;
        else if (now >= listingTime + 26 weeks) allowance = 625_000e18;
        if (allowance != teamAllowance) teamAllowance = allowance;
        uint256 finalTeamShareWithdrawn;
        finalTeamShareWithdrawn = teamShareWithdrawn.add(bcubeAmount);
        require(finalTeamShareWithdrawn <= teamAllowance, "Out of team share");
        teamShareWithdrawn = finalTeamShareWithdrawn;
        token().safeTransfer(wallet(), bcubeAmount);
        emit LogTeamShareWithdrawn(bcubeAmount);
    }
    function reservesShareWithdraw(uint256 bcubeAmount)
        external
        onlyTeam
        onlyAfterListing
    {
        shareWithdraw(
            bcubeAmount,
            reservesWithdrawn,
            7_000_000e18,
            "Out of reserves share",
            0
        );
        emit LogReservesShareWithdrawn(bcubeAmount);
    }
    function communityShareWithdraw(uint256 bcubeAmount) external onlyTeam {
        shareWithdraw(
            bcubeAmount,
            communityShareWithdrawn,
            2_500_000e18,
            "Out of community share",
            1
        );
        emit LogCommunityShareWithdrawn(bcubeAmount);
    }
    function bountyShareWithdraw(uint256 bcubeAmount) external onlyTeam {
        shareWithdraw(
            bcubeAmount,
            bountyWithdrawn,
            500_000e18,
            "Out of bounty share",
            2
        );
        emit LogBountyShareWithdrawn(bcubeAmount);
    }
    function publicSaleShareWithdraw(uint256 bcubeAmount) external onlyTeam {
        shareWithdraw(
            bcubeAmount,
            publicSaleShareWithdrawn,
            25_000_000e18 - netAllocatedBcube,
            "Out of publicSale share",
            3
        );
        emit LogPublicSaleShareWithdrawn(bcubeAmount);
    }
    function shareWithdraw(
        uint256 bcubeAmount,
        uint256 specificShareWithdrawn,
        uint256 cap,
        string memory errMsg,
        uint256 flag
    ) private {
        uint256 finalShareWithdrawn;
        finalShareWithdrawn = specificShareWithdrawn.add(bcubeAmount);
        require(finalShareWithdrawn <= cap, errMsg);
        if (flag == 0) reservesWithdrawn = finalShareWithdrawn;
        else if (flag == 1) communityShareWithdrawn = finalShareWithdrawn;
        else if (flag == 2) bountyWithdrawn = finalShareWithdrawn;
        else if (flag == 3) publicSaleShareWithdrawn = finalShareWithdrawn;
        token().safeTransfer(wallet(), bcubeAmount);
    }
    function privateSaleShareWithdraw(uint256 bcubeAmount)
        external
        onlyAfterListing
    {
        require(
            bcubeAllocationRegistry[_msgSender()].allocatedBcube > 0,
            "!privateSaleParticipant || 0 BCUBE allocated"
        );
        uint256 allowance;
        uint256 increase =
            bcubeAllocationRegistry[_msgSender()].allocatedBcube.div(4);
        if (now >= listingTime + 120 days) allowance = increase * 4;
        else if (now >= listingTime + 90 days) allowance = increase * 3;
        else if (now >= listingTime + 60 days) allowance = increase * 2;
        else if (now >= listingTime + 30 days) allowance = increase;
        if (allowance != bcubeAllocationRegistry[_msgSender()].currentAllowance)
            bcubeAllocationRegistry[_msgSender()].currentAllowance = allowance;
        uint256 finalPSSWithdrawn;
        finalPSSWithdrawn = bcubeAllocationRegistry[_msgSender()]
            .shareWithdrawn
            .add(bcubeAmount);
        require(
            finalPSSWithdrawn <=
                bcubeAllocationRegistry[_msgSender()].currentAllowance,
            "Insufficient allowance"
        );
        bcubeAllocationRegistry[_msgSender()]
            .shareWithdrawn = finalPSSWithdrawn;
        token().safeTransfer(_msgSender(), bcubeAmount);
        emit LogPrivateSaleShareWithdrawn(_msgSender(), bcubeAmount);
    }
}