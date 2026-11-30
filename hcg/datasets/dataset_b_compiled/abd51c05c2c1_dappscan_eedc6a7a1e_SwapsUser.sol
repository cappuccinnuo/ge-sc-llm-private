pragma solidity 0.5.17;
interface IWeth { function deposit() external payable; function withdraw(uint256 wad) external; } contract IERC20 { string public name; uint8 public decimals; string public symbol; function totalSupply() public view returns (uint256); function balanceOf(address _who) public view returns (uint256); function allowance(address _owner, address _spender) public view returns (uint256); function approve(address _spender, uint256 _value) public returns (bool); function transfer(address _to, uint256 _value) public returns (bool); function transferFrom(address _from, address _to, uint256 _value) public returns (bool); event Transfer(address indexed from, address indexed to, uint256 value); event Approval(address indexed owner, address indexed spender, uint256 value); } contract IWethERC20 is IWeth, IERC20 {} contract Constants { uint256 internal constant WEI_PRECISION = 10**18; uint256 internal constant WEI_PERCENT_PRECISION = 10**20; uint256 internal constant DAYS_IN_A_YEAR = 365; uint256 internal constant ONE_MONTH = 2628000; string internal constant UserRewardsID = "UserRewards"; string internal constant LoanDepositValueID = "LoanDepositValue"; IWethERC20 public constant wethToken = IWethERC20(0x0BCd83DF58a1BfD25b1347F9c9dA1b7118b648a6); address public constant nbuTokenAddress = 0xEB58343b36C7528F23CAAe63a150240241310049; } contract LoanStruct { struct Loan { bytes32 id; bytes32 loanParamsId; bytes32 pendingTradesId; uint256 principal; uint256 collateral; uint256 startTimestamp; uint256 endTimestamp; uint256 startMargin; uint256 startRate; address borrower; address lender; bool active; } } contract LoanParamsStruct { struct LoanParams { bytes32 id; bool active; address owner; address loanToken; address collateralToken; uint256 minInitialMargin; uint256 maintenanceMargin; uint256 maxLoanTerm; } } contract OrderStruct { struct Order { uint256 lockedAmount; uint256 interestRate; uint256 minLoanTerm; uint256 maxLoanTerm; uint256 createdTimestamp; uint256 expirationTimestamp; } } contract LenderInterestStruct { struct LenderInterest { uint256 principalTotal; uint256 owedPerDay; uint256 owedTotal; uint256 paidTotal; uint256 updatedTimestamp; } } contract LoanInterestStruct { struct LoanInterest { uint256 owedPerDay; uint256 depositTotal; uint256 updatedTimestamp; } } contract Objects is LoanStruct, LoanParamsStruct, OrderStruct, LenderInterestStruct, LoanInterestStruct {} library EnumerableBytes32Set { struct Bytes32Set { mapping (bytes32 => uint256) index; bytes32[] values; } function addAddress(Bytes32Set storage set, address addrvalue) internal returns (bool) { bytes32 value; assembly { value := addrvalue } return addBytes32(set, value); } function addBytes32(Bytes32Set storage set, bytes32 value) internal returns (bool) { if (!contains(set, value)){ set.index[value] = set.values.push(value); return true; } else { return false; } } function removeAddress(Bytes32Set storage set, address addrvalue) internal returns (bool) { bytes32 value; assembly { value := addrvalue } return removeBytes32(set, value); } function removeBytes32(Bytes32Set storage set, bytes32 value) internal returns (bool) { if (contains(set, value)){ uint256 toDeleteIndex = set.index[value] - 1; uint256 lastIndex = set.values.length - 1; if (lastIndex != toDeleteIndex) { bytes32 lastValue = set.values[lastIndex]; set.values[toDeleteIndex] = lastValue; set.index[lastValue] = toDeleteIndex + 1; } delete set.index[value]; set.values.pop(); return true; } else { return false; } } function contains(Bytes32Set storage set, bytes32 value) internal view returns (bool) { return set.index[value] != 0; } function containsAddress(Bytes32Set storage set, address addrvalue) internal view returns (bool) { bytes32 value; assembly { value := addrvalue } return set.index[value] != 0; } function enumerate(Bytes32Set storage set, uint256 start, uint256 count) internal view returns (bytes32[] memory output) { uint256 end = start + count; require(end >= start, "addition overflow"); end = set.values.length < end ? set.values.length : end; if (end == 0 || start >= end) { return output; } output = new bytes32[](end-start); for (uint256 i = start; i < end; i++) { output[i-start] = set.values[i]; } return output; } function length(Bytes32Set storage set) internal view returns (uint256) { return set.values.length; } function get(Bytes32Set storage set, uint256 index) internal view returns (bytes32) { return set.values[index]; } function getAddress(Bytes32Set storage set, uint256 index) internal view returns (address) { bytes32 value = set.values[index]; address addrvalue; assembly { addrvalue := value } return addrvalue; } } contract ReentrancyGuard { uint256 internal constant REENTRANCY_GUARD_FREE = 1; uint256 internal constant REENTRANCY_GUARD_LOCKED = 2; uint256 internal reentrancyLock = REENTRANCY_GUARD_FREE; modifier nonReentrant() { require(reentrancyLock == REENTRANCY_GUARD_FREE, "nonReentrant"); reentrancyLock = REENTRANCY_GUARD_LOCKED; _; reentrancyLock = REENTRANCY_GUARD_FREE; } } contract Context { constructor () internal { } function _msgSender() internal view returns (address payable) { return msg.sender; } function _msgData() internal view returns (bytes memory) { this; return msg.data; } } contract Ownable is Context { address private _owner; event OwnershipTransferred(address indexed previousOwner, address indexed newOwner); constructor () internal { address msgSender = _msgSender(); _owner = msgSender; emit OwnershipTransferred(address(0), msgSender); } function owner() public view returns (address) { return _owner; } modifier onlyOwner() { require(isOwner(), "unauthorized"); _; } function isOwner() public view returns (bool) { return _msgSender() == _owner; } function transferOwnership(address newOwner) public onlyOwner { _transferOwnership(newOwner); } function _transferOwnership(address newOwner) internal { require(newOwner != address(0), "Ownable: new owner is the zero address"); emit OwnershipTransferred(_owner, newOwner); _owner = newOwner; } } library SafeMath { function add(uint256 a, uint256 b) internal pure returns (uint256) { uint256 c = a + b; require(c >= a, "SafeMath: addition overflow"); return c; } function sub(uint256 a, uint256 b) internal pure returns (uint256) { return sub(a, b, "SafeMath: subtraction overflow"); } function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b <= a, errorMessage); uint256 c = a - b; return c; } function mul(uint256 a, uint256 b) internal pure returns (uint256) { if (a == 0) { return 0; } uint256 c = a * b; require(c / a == b, "SafeMath: multiplication overflow"); return c; } function div(uint256 a, uint256 b) internal pure returns (uint256) { return div(a, b, "SafeMath: division by zero"); } function div(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); uint256 c = a / b; return c; } function divCeil(uint256 a, uint256 b) internal pure returns (uint256) { return divCeil(a, b, "SafeMath: division by zero"); } function divCeil(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); if (a == 0) { return 0; } uint256 c = ((a - 1) / b) + 1; return c; } function mod(uint256 a, uint256 b) internal pure returns (uint256) { return mod(a, b, "SafeMath: modulo by zero"); } function mod(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) { require(b != 0, errorMessage); return a % b; } function min256(uint256 _a, uint256 _b) internal pure returns (uint256) { return _a < _b ? _a : _b; } } contract State is Constants, Objects, ReentrancyGuard, Ownable { using SafeMath for uint256; using EnumerableBytes32Set for EnumerableBytes32Set.Bytes32Set; address public priceFeeds; address public swapsImpl; mapping (bytes4 => address) public logicTargets; mapping (bytes32 => Loan) public loans; mapping (bytes32 => LoanParams) public loanParams; mapping (address => mapping (bytes32 => Order)) public lenderOrders; mapping (address => mapping (bytes32 => Order)) public borrowerOrders; mapping (bytes32 => mapping (address => bool)) public delegatedManagers; mapping (address => mapping (address => LenderInterest)) public lenderInterest; mapping (bytes32 => LoanInterest) public loanInterest; EnumerableBytes32Set.Bytes32Set internal logicTargetsSet; EnumerableBytes32Set.Bytes32Set internal activeLoansSet; mapping (address => EnumerableBytes32Set.Bytes32Set) internal lenderLoanSets; mapping (address => EnumerableBytes32Set.Bytes32Set) internal borrowerLoanSets; mapping (address => EnumerableBytes32Set.Bytes32Set) internal userLoanParamSets; address public feesController; uint256 public lendingFeePercent = 10 ether; mapping (address => uint256) public lendingFeeTokensHeld; mapping (address => uint256) public lendingFeeTokensPaid; uint256 public tradingFeePercent = 0.15 ether; mapping (address => uint256) public tradingFeeTokensHeld; mapping (address => uint256) public tradingFeeTokensPaid; uint256 public borrowingFeePercent = 0.09 ether; mapping (address => uint256) public borrowingFeeTokensHeld; mapping (address => uint256) public borrowingFeeTokensPaid; uint256 public protocolTokenHeld; uint256 public protocolTokenPaid; uint256 public affiliateFeePercent = 30 ether; mapping (address => mapping (address => uint256)) public liquidationIncentivePercent; mapping (address => address) public loanPoolToUnderlying; mapping (address => address) public underlyingToLoanPool; EnumerableBytes32Set.Bytes32Set internal loanPoolsSet; mapping (address => bool) public supportedTokens; uint256 public maxDisagreement = 5 ether; uint256 public sourceBufferPercent = 5 ether; uint256 public maxSwapSize = 1500 ether; function _setTarget( bytes4 sig, address target) internal { logicTargets[sig] = target; if (target != address(0)) { logicTargetsSet.addBytes32(bytes32(sig)); } else { logicTargetsSet.removeBytes32(bytes32(sig)); } } } interface IPriceFeeds { function queryRate( address sourceToken, address destToken) external view returns (uint256 rate, uint256 precision); function queryPrecision( address sourceToken, address destToken) external view returns (uint256 precision); function queryReturn( address sourceToken, address destToken, uint256 sourceAmount) external view returns (uint256 destAmount); function checkPriceDisagreement( address sourceToken, address destToken, uint256 sourceAmount, uint256 destAmount, uint256 maxSlippage) external view returns (uint256 sourceToDestSwapRate); function amountInEth( address Token, uint256 amount) external view returns (uint256 ethAmount); function getMaxDrawdown( address loanToken, address collateralToken, uint256 loanAmount, uint256 collateralAmount, uint256 maintenanceMargin) external view returns (uint256); function getCurrentMarginAndCollateralSize( address loanToken, address collateralToken, uint256 loanAmount, uint256 collateralAmount) external view returns (uint256 currentMargin, uint256 collateralInEthAmount); function getCurrentMargin( address loanToken, address collateralToken, uint256 loanAmount, uint256 collateralAmount) external view returns (uint256 currentMargin, uint256 collateralToLoanRate); function shouldLiquidate( address loanToken, address collateralToken, uint256 loanAmount, uint256 collateralAmount, uint256 maintenanceMargin) external view returns (bool); function getFastGasPrice( address payToken) external view returns (uint256); } contract SwapsEvents { event LoanSwap( bytes32 indexed loanId, address indexed sourceToken, address indexed destToken, address borrower, uint256 sourceAmount, uint256 destAmount ); event ExternalSwap( address indexed user, address indexed sourceToken, address indexed destToken, uint256 sourceAmount, uint256 destAmount ); } library Address { function isContract(address account) internal view returns (bool) { bytes32 codehash; bytes32 accountHash = 0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470; assembly { codehash := extcodehash(account) } return (codehash != accountHash && codehash != 0x0); } function toPayable(address account) internal pure returns (address payable) { return address(uint160(account)); } function sendValue(address recipient, uint256 amount) internal { require(address(this).balance >= amount, "Address: insufficient balance"); (bool success, ) = recipient.call.value(amount)(""); require(success, "Address: unable to send value, recipient may have reverted"); } } library SafeERC20 { using SafeMath for uint256; using Address for address; function safeTransfer(IERC20 token, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transfer.selector, to, value)); } function safeTransferFrom(IERC20 token, address from, address to, uint256 value) internal { callOptionalReturn(token, abi.encodeWithSelector(token.transferFrom.selector, from, to, value)); } function safeApprove(IERC20 token, address spender, uint256 value) internal { require((value == 0) || (token.allowance(address(this), spender) == 0), "SafeERC20: approve from non-zero to non-zero allowance" ); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, value)); } function safeIncreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).add(value); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function safeDecreaseAllowance(IERC20 token, address spender, uint256 value) internal { uint256 newAllowance = token.allowance(address(this), spender).sub(value, "SafeERC20: decreased allowance below zero"); callOptionalReturn(token, abi.encodeWithSelector(token.approve.selector, spender, newAllowance)); } function callOptionalReturn(IERC20 token, bytes memory data) private { require(address(token).isContract(), "SafeERC20: call to non-contract"); (bool success, bytes memory returndata) = address(token).call(data); require(success, "SafeERC20: low-level call failed"); if (returndata.length > 0) { require(abi.decode(returndata, (bool)), "SafeERC20: ERC20 operation did not succeed"); } } } contract FeesEvents { enum FeeType { Lending, Trading, Borrowing, SettleInterest } event PayLendingFee( address indexed payer, address indexed token, uint256 amount ); event SettleFeeRewardForInterestExpense( address indexed payer, address indexed token, bytes32 indexed loanId, uint256 amount ); event PayTradingFee( address indexed payer, address indexed token, bytes32 indexed loanId, uint256 amount ); event PayBorrowingFee( address indexed payer, address indexed token, bytes32 indexed loanId, uint256 amount ); event EarnReward( address indexed receiver, bytes32 indexed loanId, FeeType indexed feeType, address token, uint256 amount ); } contract FeesHelper is State, FeesEvents { using SafeERC20 for IERC20; function _getTradingFee( uint256 feeTokenAmount) internal view returns (uint256) { return feeTokenAmount .mul(tradingFeePercent) .divCeil(WEI_PERCENT_PRECISION); } function _getBorrowingFee( uint256 feeTokenAmount) internal view returns (uint256) { return feeTokenAmount .mul(borrowingFeePercent) .divCeil(WEI_PERCENT_PRECISION); } function _payTradingFee( address user, bytes32 loanId, address feeToken, uint256 tradingFee) internal { if (tradingFee != 0) { tradingFeeTokensHeld[feeToken] = tradingFeeTokensHeld[feeToken] .add(tradingFee); emit PayTradingFee( user, feeToken, loanId, tradingFee ); _payFeeReward( user, loanId, feeToken, tradingFee, FeeType.Trading ); } } function _payBorrowingFee( address user, bytes32 loanId, address feeToken, uint256 borrowingFee) internal { if (borrowingFee != 0) { borrowingFeeTokensHeld[feeToken] = borrowingFeeTokensHeld[feeToken] .add(borrowingFee); emit PayBorrowingFee( user, feeToken, loanId, borrowingFee ); _payFeeReward( user, loanId, feeToken, borrowingFee, FeeType.Borrowing ); } } function _payLendingFee( address user, address feeToken, uint256 lendingFee) internal { if (lendingFee != 0) { lendingFeeTokensHeld[feeToken] = lendingFeeTokensHeld[feeToken] .add(lendingFee); emit PayLendingFee( user, feeToken, lendingFee ); } } function _settleFeeRewardForInterestExpense( LoanInterest storage loanInterestLocal, bytes32 loanId, address feeToken, address user, uint256 interestTime) internal { uint256 updatedTimestamp = loanInterestLocal.updatedTimestamp; uint256 interestExpenseFee; if (updatedTimestamp != 0) { interestExpenseFee = interestTime .sub(updatedTimestamp) .mul(loanInterestLocal.owedPerDay) .mul(lendingFeePercent) .div(1 days * WEI_PERCENT_PRECISION); } loanInterestLocal.updatedTimestamp = interestTime; if (interestExpenseFee != 0) { emit SettleFeeRewardForInterestExpense( user, feeToken, loanId, interestExpenseFee ); _payFeeReward( user, loanId, feeToken, interestExpenseFee, FeeType.SettleInterest ); } } function _payFeeReward( address user, bytes32 loanId, address feeToken, uint256 feeAmount, FeeType feeType) internal { uint256 rewardAmount; address _priceFeeds = priceFeeds; (bool success, bytes memory data) = _priceFeeds.staticcall( abi.encodeWithSelector( IPriceFeeds(_priceFeeds).queryReturn.selector, feeToken, nbuTokenAddress, feeAmount / 2 ) ); assembly { if eq(success, 1) { rewardAmount := mload(add(data, 32)) } } if (rewardAmount != 0) { uint256 tokenBalance = protocolTokenHeld; if (rewardAmount > tokenBalance) { rewardAmount = tokenBalance; } if (rewardAmount != 0) { protocolTokenHeld = tokenBalance .sub(rewardAmount); bytes32 slot = keccak256(abi.encodePacked(user, UserRewardsID)); assembly { sstore(slot, add(sload(slot), rewardAmount)) } emit EarnReward( user, loanId, feeType, nbuTokenAddress, rewardAmount ); } } } } interface ISwapsImpl { function dexSwap( address sourceTokenAddress, address destTokenAddress, address receiverAddress, address returnToSenderAddress, uint256 minSourceTokenAmount, uint256 maxSourceTokenAmount, uint256 requiredDestTokenAmount) external returns (uint256 destTokenAmountReceived, uint256 sourceTokenAmountUsed); function dexExpectedRate( address sourceTokenAddress, address destTokenAddress, uint256 sourceTokenAmount) external view returns (uint256); }




contract SwapsUser is State, SwapsEvents, FeesHelper {
    function _loanSwap(
        bytes32 loanId,
        address sourceToken,
        address destToken,
        address user,
        uint256 minSourceTokenAmount,
        uint256 maxSourceTokenAmount,
        uint256 requiredDestTokenAmount,
        bool bypassFee,
        bytes memory loanDataBytes)
        internal
        returns (uint256 destTokenAmountReceived, uint256 sourceTokenAmountUsed, uint256 sourceToDestSwapRate)
    {
        (destTokenAmountReceived, sourceTokenAmountUsed) = _swapsCall(
            [
                sourceToken,
                destToken,
                address(this),  
                address(this),  
                user
            ],
            [
                minSourceTokenAmount,
                maxSourceTokenAmount,
                requiredDestTokenAmount
            ],
            loanId,
            bypassFee,
            loanDataBytes
        );
        _checkSwapSize(sourceToken, sourceTokenAmountUsed);
        sourceToDestSwapRate = IPriceFeeds(priceFeeds).checkPriceDisagreement(
            sourceToken,
            destToken,
            sourceTokenAmountUsed,
            destTokenAmountReceived,
            maxDisagreement
        );
        emit LoanSwap(
            loanId,
            sourceToken,
            destToken,
            user,
            sourceTokenAmountUsed,
            destTokenAmountReceived
        );
    }
    function _swapsCall(
        address[5] memory addrs,
        uint256[3] memory vals,
        bytes32 loanId,
        bool miscBool,  
        bytes memory loanDataBytes)
        internal
        returns (uint256, uint256)
    {
        require(vals[0] != 0, "sourceAmount == 0");
        uint256 destTokenAmountReceived;
        uint256 sourceTokenAmountUsed;
        uint256 tradingFee;
        if (!miscBool) {  
            if (vals[2] == 0) {
                tradingFee = _getTradingFee(vals[0]);
                if (tradingFee != 0) {
                    _payTradingFee(
                        addrs[4],  
                        loanId,
                        addrs[0],  
                        tradingFee
                    );
                    vals[0] = vals[0]
                        .sub(tradingFee);
                }
            } else {
                tradingFee = _getTradingFee(vals[2]);
                if (tradingFee != 0) {
                    vals[2] = vals[2]
                        .add(tradingFee);
                }
            }
        }
        if (vals[1] == 0) {
            vals[1] = vals[0];
        } else {
            require(vals[0] <= vals[1], "min greater than max");
        }
        require(loanDataBytes.length == 0, "invalid state");
        (destTokenAmountReceived, sourceTokenAmountUsed) = _swapsCall_internal(
            addrs,
            vals
        );
        if (vals[2] == 0) {
            require(sourceTokenAmountUsed == vals[0], "swap too large to fill");
            if (tradingFee != 0) {
                sourceTokenAmountUsed = sourceTokenAmountUsed + tradingFee;  
            }
        } else {
            require(sourceTokenAmountUsed <= vals[1], "swap fill too large");
            require(destTokenAmountReceived >= vals[2], "insufficient swap liquidity");
            if (tradingFee != 0) {
                _payTradingFee(
                    addrs[4],  
                    loanId,  
                    addrs[1],  
                    tradingFee
                );
                destTokenAmountReceived = destTokenAmountReceived - tradingFee;  
            }
        }
        return (destTokenAmountReceived, sourceTokenAmountUsed);
    }
    function _swapsCall_internal(
        address[5] memory addrs,
        uint256[3] memory vals)
        internal
        returns (uint256 destTokenAmountReceived, uint256 sourceTokenAmountUsed)
    {
        bytes memory data = abi.encodeWithSelector(
            ISwapsImpl(swapsImpl).dexSwap.selector,
            addrs[0],  
            addrs[1],  
            addrs[2],  
            addrs[3],  
            vals[0],   
            vals[1],   
            vals[2]    
        );
        bool success;
        (success, data) = swapsImpl.delegatecall(data);
        require(success, "swap failed");
        (destTokenAmountReceived, sourceTokenAmountUsed) = abi.decode(data, (uint256, uint256));
    }
    function _swapsExpectedReturn(
        address sourceToken,
        address destToken,
        uint256 sourceTokenAmount)
        internal
        view
        returns (uint256)
    {
        uint256 tradingFee = _getTradingFee(sourceTokenAmount);
        if (tradingFee != 0) {
            sourceTokenAmount = sourceTokenAmount
                .sub(tradingFee);
        }
        uint256 sourceToDestRate = ISwapsImpl(swapsImpl).dexExpectedRate(
            sourceToken,
            destToken,
            sourceTokenAmount
        );
        uint256 sourceToDestPrecision = IPriceFeeds(priceFeeds).queryPrecision(
            sourceToken,
            destToken
        );
        return sourceTokenAmount
            .mul(sourceToDestRate)
            .div(sourceToDestPrecision);
    }
    function _checkSwapSize(
        address tokenAddress,
        uint256 amount)
        internal
        view
    {
        uint256 _maxSwapSize = maxSwapSize;
        if (_maxSwapSize != 0) {
            uint256 amountInEth;
            if (tokenAddress == address(wethToken)) {
                amountInEth = amount;
            } else {
                amountInEth = IPriceFeeds(priceFeeds).amountInEth(tokenAddress, amount);
            }
            require(amountInEth <= _maxSwapSize, "swap too large");
        }
    }
}